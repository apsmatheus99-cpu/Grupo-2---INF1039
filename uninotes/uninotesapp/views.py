from uuid import uuid4
from django.shortcuts import redirect, render, get_object_or_404
from django.contrib.auth.models import User
from django.contrib.auth import authenticate, login as fazer_login, logout as fazer_logout
from django.contrib.auth.decorators import login_required
from django.contrib import messages
from django.db.models import Avg, Count, Sum, F
from django.http import JsonResponse, request
from django.views.decorators.http import require_POST
from .models import Curso, Denuncia, Faculdade, Material, Comentario, Mensagem, Professor, Seguidor, Visualizacao, Avaliacao, Materiais_salvos, Aluno, Notificacao
from django.urls import reverse
from django.http import FileResponse, Http404
from django.utils import timezone
from django.contrib.auth.decorators import login_required
from django.contrib.auth import update_session_auth_hash
from django.contrib.auth.password_validation import validate_password
from django.core.exceptions import ValidationError
from PIL import Image
from django.db.models.functions import TruncMonth
import calendar
from django.db.models import Avg, Count, Sum, F, Q
import unicodedata
from difflib import SequenceMatcher

def login(request):
    return render(request, 'tela_login.html')

def cadastro(request):
    cursos = Curso.objects.all()
    faculdades = Faculdade.objects.all()

    return render(request, 'tela_cadastro.html',{
        'cursos': cursos,
        'faculdades': faculdades
    })

@login_required(login_url='login')
def material(request, material_id):

    material = get_object_or_404(
        Material.objects.select_related(
            'curso',
            'faculdade',
            'professor'
        ),
        id=material_id
    )

    if request.method == 'POST' and 'nota' in request.POST:
        nota = request.POST['nota']
        if nota in ('1', '2', '3', '4', '5'):
            avaliacao, criada = Avaliacao.objects.update_or_create(
                material=material,
                usuario=request.user,
                defaults={'avaliacao': int(nota)},
            )
            if criada and material.usuario != request.user:
                Notificacao.objects.create(
                    usuario=material.usuario,
                    titulo='avaliacao',
                    mensagem=f'{request.user.username} avaliou seu material "{material.titulo}" com nota {nota}.'
                )
        return redirect('material', material_id=material.id)

    Visualizacao.objects.update_or_create(
        usuario=request.user,
        material=material,
        defaults={'visualizado_em': timezone.now()},
    )

    avaliacoes = material.avaliacoes.filter(usuario__isnull=False, avaliacao__range=(1, 5))
    resumo = avaliacoes.aggregate(media=Avg('avaliacao'), quantidade=Count('id'))
    minha_nota = avaliacoes.filter(usuario=request.user).values_list('avaliacao', flat=True).first()
    esta_salvo = Materiais_salvos.objects.filter(material=material, usuario=request.user).exists()
    seguidor, _ = Aluno.objects.get_or_create(
        usuario=request.user,
        defaults={
            'name': (request.user.get_full_name() or request.user.username)[:50]
        }
    )

    seguido, _ = Aluno.objects.get_or_create(
        usuario=material.usuario,
        defaults={
            'name': (material.usuario.get_full_name() or material.usuario.username)[:50]
        }
    )
    esta_seguindo = Seguidor.objects.filter(seguidor=seguidor,seguido=seguido).exists()

    notificacoes = busca_notificacoes(request)

    return render(request, 'material.html', {
        'material': material,
        'opcoes_de_nota': range(1, 6),
        'minha_nota': minha_nota or 0,
        'media_avaliacoes': resumo['media'],
        'quantidade_avaliacoes': resumo['quantidade'],
        'preenchimento_estrelas': round((resumo['media'] or 0) * 20),
        'esta_salvo': esta_salvo,
        'esta_seguindo': esta_seguindo,
        'autor': seguido,
        'notificacoes': notificacoes,
    })


@login_required(login_url='login')
def mensagens(request):
    if request.method== 'POST':
        destinatario_id= request.POST.get('destinatario')
        conteudo= request.POST.get('conteudo', '').strip()
        if destinatario_id and conteudo:
            destinatario = get_object_or_404(User, id=destinatario_id)
            if destinatario== request.user:
                return redirect('mensagens')
            Mensagem.objects.create(remetente= request.user, destinatario= destinatario, conteudo= conteudo)
        return redirect(f"{reverse('mensagens')}?contato={destinatario_id}")
    contato_id= request.GET.get('contato')
    contato_selecionado= None
    mensagens_conversa=[]
    if contato_id:
        contato_selecionado= get_object_or_404(User, id= contato_id)
        mensagens_enviadas= Mensagem.objects.filter(remetente= request.user, destinatario= contato_selecionado)
        mensagens_recebidas= Mensagem.objects.filter(remetente= contato_selecionado, destinatario= request.user)
        mensagens_conversa= (mensagens_enviadas | mensagens_recebidas).order_by('data_envio')
    contatos = User.objects.filter(
    id__in=Seguidor.objects.filter(
        seguidor__usuario=request.user
    ).values_list('seguido__usuario_id', flat=True)
)

    notificacoes = busca_notificacoes(request)
    return render(request, 'tela_mensagem.html', {'contatos': contatos, 'contato_selecionado': contato_selecionado, 'mensagens_conversa': mensagens_conversa, 'notificacoes': notificacoes})

    
def esqueci_senha(request):
    return render(request, 'esqueci_senha.html')

def normalizar(texto):
    texto = unicodedata.normalize('NFD', texto)
    texto = ''.join(
        c for c in texto if not unicodedata.combining(c)
    )
    return texto.lower()

def comparar(pesquisa, texto):
    palavras_pesquisa = normalizar(pesquisa).split()
    palavras_texto = normalizar(texto).split()

    for palavra in palavras_pesquisa:
        encontrou = False

        for termo in palavras_texto:
            if palavra in termo:
                encontrou = True
                break

            if len(palavra) >= 4:
                semelhanca = SequenceMatcher(
                    None, palavra, termo
                ).ratio()

                if semelhanca >= 0.80:
                    encontrou = True
                    break

        if not encontrou:
            return False

    return True

@login_required(login_url='login')
def inicio(request):
    pesquisa = request.GET.get('q', '').strip()

    curso_id = request.GET.get('curso', '')
    faculdade_id = request.GET.get('faculdade', '')
    tipos_selecionados = request.GET.getlist('tipo')

    materiais = Material.objects.select_related(
        'professor', 'curso', 'faculdade'
    ).all()

    if not pesquisa:
        aluno = Aluno.objects.filter(usuario=request.user).first()
        if aluno and aluno.curso:
            materiais = materiais.filter(curso=aluno.curso)

    if curso_id.isdigit():
        materiais = materiais.filter(curso_id=curso_id)

    if faculdade_id.isdigit():
        materiais = materiais.filter(faculdade_id=faculdade_id)

    if tipos_selecionados:
        materiais = materiais.filter(tipo__in=tipos_selecionados)

    if pesquisa:
        resultados = []

        for material in materiais:
            texto = ' '.join([
                material.titulo,
                material.disciplina,
                material.professor.name if material.professor else '',
                material.curso.name,
                material.faculdade.name,
                material.get_tipo_display()
            ])

            if comparar(pesquisa, texto):
                resultados.append(material)

        materiais = resultados

    recentes = Visualizacao.objects.filter(
        usuario=request.user
    ).select_related('material').order_by('-visualizado_em')[:3]

    notificacoes = busca_notificacoes(request)

    return render(request, 'telaInicio.html', {
        'materiais': materiais,
        'recentes': recentes,
        'notificacoes': notificacoes,
        'pesquisa': pesquisa,
        'cursos': Curso.objects.all().order_by('name'),
        'faculdades': Faculdade.objects.all().order_by('name'),
        'tipos': Material.TIPOS,
        'curso_selecionado': curso_id,
        'faculdade_selecionada': faculdade_id,
        'tipos_selecionados': tipos_selecionados,
    })

@login_required(login_url='login')
def configuracoes(request):

    notificacoes = busca_notificacoes(request)
    return render(request, 'pagina_configuracoes.html', {'notificacoes': notificacoes})

@login_required(login_url='login')
def estatisticas(request):
    materiais = Material.objects.filter(usuario=request.user)

    total_materiais = materiais.count()

    visualizacoes = Visualizacao.objects.filter(
        material__usuario=request.user
    ).count()

    comentarios = Comentario.objects.filter(
        material__usuario=request.user
    ).count()

    downloads = materiais.aggregate(
        total=Sum('downloads')
    )['total'] or 0

    materiais_salvos = Materiais_salvos.objects.filter(
        material__usuario=request.user
    ).count()

    aluno, _ = Aluno.objects.get_or_create(
        usuario=request.user,
        defaults={'name': request.user.username}
    )

    seguidores = Seguidor.objects.filter(
        seguido=aluno
    ).count()

    avaliacao_media = Avaliacao.objects.filter(
        material__usuario=request.user,
        avaliacao__range=(1, 5)
    ).aggregate(
        media=Avg('avaliacao')
    )['media'] or 0

    ano_atual = timezone.now().year

    publicacoes = materiais.filter(
        data_publicacao__year=ano_atual
    ).annotate(
        mes=TruncMonth('data_publicacao')
    ).values('mes').annotate(
        total=Count('id')
    ).order_by('mes')

    totais_por_mes = {
        item['mes'].month: item['total']
        for item in publicacoes
    }

    materiais_por_mes = [
        {
            'mes': calendar.month_name[mes],
            'total': totais_por_mes.get(mes, 0)
        }
        for mes in range(1, 13)
    ]

    contexto = {
        'total_materiais': total_materiais,
        'visualizacoes': visualizacoes,
        'downloads': downloads,
        'materiais_salvos': materiais_salvos,
        'seguidores': seguidores,
        'comentarios': comentarios,
        'avaliacao_media': round(avaliacao_media, 1),
        'materiais_por_mes': materiais_por_mes,
    }

    return render(request, 'tela_estatistica.html', contexto)

@login_required(login_url='login')
def meus_materiais(request):
    notificacoes = busca_notificacoes(request)
    
    materiais= Material.objects.filter(usuario=request.user)
    contexto={'notificacoes': notificacoes, 'materiais': materiais, 'quantidade_publicados': materiais.count()}
    return render(request, 'meus materiais.html', contexto)


@login_required(login_url='login')
def salvos(request):
    usuario = request.user
    materiais_salvos = Materiais_salvos.objects.filter(usuario=usuario)

    notificacoes = busca_notificacoes(request)
    return render(request, 'salvos.html',{
        'materiais_salvos': materiais_salvos,
        'notificacoes': notificacoes
    })

@login_required(login_url='login')
def publicar(request):
    cursos= Curso.objects.all()
    faculdades= Faculdade.objects.all()
    if request.method == 'POST':
        titulo= request.POST.get('titulo')
        disciplina= request.POST.get('disciplina')
        tipo= request.POST.get('tipo')
        curso_id= request.POST.get('curso')
        faculdade_id= request.POST.get('instituicao')
        professor_nome= request.POST.get('professor')
        arquivo= request.FILES.get('arquivo')

        if titulo and disciplina and tipo and curso_id and faculdade_id and arquivo:
            curso= get_object_or_404(Curso, id=curso_id)
            faculdade= get_object_or_404(Faculdade, id=faculdade_id)
            professor= None
            if professor_nome:
                professor, criado= Professor.objects.get_or_create(name=professor_nome)
            if arquivo.size <= 20*1024*1024:
                Material.objects.create(
                    titulo=titulo,
                    disciplina=disciplina,
                    tipo=tipo,
                    curso=curso,
                    faculdade=faculdade,
                    professor=professor,
                    usuario=request.user,
                    arquivo=arquivo
                )
                return redirect('inicio')
            else: 
                messages.error(request, "O arquivo excede o tamanho permitido de 20MB.")
    
    notificacoes = busca_notificacoes(request)
    return render(request, 'pagina de publica.html', {'cursos': cursos, 'faculdades' : faculdades, 'tipos': Material.TIPOS,'notificacoes': notificacoes})

def login_usuario(request):
    if request.method == "POST":
        email = request.POST["username"]
        usuario = User.objects.filter(email=email).first()

        if usuario:
            user = authenticate(
                request,
                username=usuario.username,
                password=request.POST["password"]
            )

            if user is not None:
                fazer_login(request, user)
                return redirect("inicio")
            
        messages.error(request, "E-mail ou senha incorretos.")

    return render(request, "tela_login.html")

def logout_usuario(request):
    if request.method == "POST":
        fazer_logout(request)
        return redirect("login")
    
    return redirect("login")        



def cadastro_usuario(request):
    if request.method == 'POST':
        password = request.POST.get('password')
        confirmpassword = request.POST.get('confirmpassword')

        if password != confirmpassword:
            messages.error(request, "As senhas não coincidem.")
            return redirect("cadastro")

        nome = request.POST.get('name')
        email = request.POST.get('email')
        curso_id = request.POST.get('curso')
        instituicao_id = request.POST.get('instituicao')
        periodo = request.POST.get('periodo')


        if not nome or not email or not curso_id or not instituicao_id or not periodo:
            messages.error(request, "Preencha todos os campos.")
            return redirect("cadastro")

        if not periodo.isdecimal() or int(periodo) <= 0:
            messages.error(request, "Informe um período válido.")
            return redirect("cadastro")

        
        curso = get_object_or_404(Curso, id=curso_id)
        faculdade = get_object_or_404(Faculdade, id=instituicao_id)

        
        user = User.objects.create_user(
            username=nome,
            email=email,
            password=password
        )

        
        Aluno.objects.create(
            usuario=user,
            name=nome,
            curso=curso,
            instituicao=faculdade,
            periodo=int(periodo)
        )

        return redirect("login")

    return redirect("tela_cadastro")


@login_required
@require_POST
def criar_comentario(request, material_id):

    material = get_object_or_404(Material, id=material_id)

    texto = request.POST.get("texto", "").strip()

    if not texto:
        return JsonResponse(
            {"erro": "O comentário não pode estar vazio."},
            status=400
        )

    if len(texto) > 1000:
        return JsonResponse(
            {"erro": "O comentário deve ter no máximo 1000 caracteres."},
            status=400
        )

    comentario = Comentario.objects.create(
        material=material,
        usuario=request.user,
        texto=texto
    )

    nome_usuario = (
        request.user.get_full_name()
        or request.user.username
    )

    data_formatada = timezone.localtime(
        comentario.criado_em
    ).strftime("%d/%m/%Y %H:%M")

    if material.usuario != request.user:
        Notificacao.objects.create(
            usuario=material.usuario,
            titulo='comentario',
            mensagem=f'{request.user.username} comentou no seu material "{material.titulo}".'
        )

    return JsonResponse({
        "id": comentario.id,
        "usuario": nome_usuario,
        "texto": comentario.texto,
        "data": data_formatada
    }, status=201)



@login_required
def salvar_denuncia(request):
    if request.method == "POST":
        descricao = request.POST.get("descricao", "").strip()
        material_id = request.POST.get("material_id")

        if descricao and material_id:
            material = get_object_or_404(Material, pk=material_id)

            Denuncia.objects.create(usuario=request.user,material=material,descricao=descricao)
        return redirect(request.META.get("HTTP_REFERER", "/"))

        return redirect(
            request.META.get('HTTP_REFERER', '/'))

    return redirect('/')


def modal_denuncia(request, material_id):
    material = get_object_or_404(Material, id=material_id)

    return render(request, 'modal_denuncia.html', {'material': material, 'denuncia_avulsa': True})


@login_required(login_url='login')
def baixar_material(request, material_id):
    material = get_object_or_404(Material, id=material_id)

    if not material.arquivo:
        raise Http404("Este material não possui arquivo.")

    nome_arquivo = material.arquivo.name.rsplit('/', 1)[-1]

    try:
        arquivo = material.arquivo.open('rb')
    except (FileNotFoundError, OSError):
        raise Http404("O arquivo deste material não foi encontrado.")

    Material.objects.filter(id=material.id).update(
        downloads=F('downloads') + 1
    )

    return FileResponse(arquivo, as_attachment=True, filename=nome_arquivo)


@login_required
def editar_dados(request):
    cursos= Curso.objects.all()
    instituicoes= Faculdade.objects.all()
    aluno, criado=Aluno.objects.get_or_create(usuario=request.user, defaults={'name': request.user.username})
    if request.method=='POST':
        nome_completo= request.POST.get('nome_completo')
        curso_id= request.POST.get('curso')
        instituicao= request.POST.get('instituicao')
        periodo= request.POST.get('periodo')
        sobre_voce=request.POST.get('sobre_voce', '').strip()
        if len(sobre_voce) > 100:
            messages.error(request, "O campo 'Sobre você' deve ter no máximo 100 caracteres.")
            return redirect('editar_dados')
        if not periodo or not periodo.isdecimal() or int(periodo)<=0:
            messages.error(request, "Informe um periodo valido")
        elif nome_completo and curso_id and instituicao and periodo: 
            aluno.name= nome_completo
            curso_busca= get_object_or_404(Curso, id=curso_id)
            aluno.curso= curso_busca
            instituicao_busca= get_object_or_404(Faculdade, id=instituicao)
            aluno.instituicao= instituicao_busca
            aluno.periodo= int(periodo)
            aluno.sobre_voce= sobre_voce
            aluno.save()
            messages.success(request, "Dados alterados com sucesso.")
            return redirect('configuracoes')
        else: 
            messages.error(request, "Faltou preencher um campo")
                
    contexto={
        'cursos': cursos,
        'instituicoes': instituicoes,
        'aluno': aluno 
    }
    return render(request, 'editar_dados_pessoais.html', contexto)



@login_required(login_url="login")
def alterar_foto(request):
    aluno = Aluno.objects.filter(usuario=request.user).first()
    if request.method == "POST":
        foto = request.FILES.get("foto")
        if foto:
            cabecalho = foto.read(12)
            foto.seek(0)
            if cabecalho.startswith(b"\x89PNG\r\n\x1a\n"):
                extensao = "png"
            elif cabecalho.startswith(b"\xff\xd8\xff"):
                extensao = "jpg"
            elif cabecalho.startswith((b"GIF87a", b"GIF89a")):
                extensao = "gif"
            elif cabecalho[:4] == b"RIFF" and cabecalho[8:12] == b"WEBP":
                extensao = "webp"
            else:
                messages.error(request, "Envie uma imagem PNG, JPEG, GIF ou WebP.")
                return render(request, "alterar_foto.html", {"aluno": aluno})

            aluno, _ = Aluno.objects.get_or_create(
                usuario=request.user, defaults={"name": request.user.username}
            )
            aluno.foto.save(f"perfil.{extensao}", foto)
            messages.success(request, "Foto alterada com sucesso.")
            return redirect("alterar_foto")
        messages.error(request, "Selecione uma foto.")

    return render(request, "alterar_foto.html", {"aluno": aluno})


@login_required
def alterar_senha(request):
    if request.method == "POST":
        senha_atual = request.POST.get("senha_atual")
        nova_senha = request.POST.get("nova_senha")
        confirmar_senha = request.POST.get("confirmar_senha")

        if not request.user.check_password(senha_atual):
            messages.error(request, "Senha atual incorreta.")
            return redirect("alterar_senha")

        if nova_senha != confirmar_senha:
            messages.error(request, "As novas senhas não coincidem.")
            return redirect("alterar_senha")

        try:
            validate_password(nova_senha, request.user)
        except ValidationError as erro:
            for mensagem in erro.messages:
                messages.error(request, mensagem)
            return redirect("alterar_senha")

        request.user.set_password(nova_senha)
        request.user.save()

        update_session_auth_hash(request, request.user)

        messages.success(request, "Senha alterada com sucesso.")
        return redirect("configuracoes")

    return render(request, "alterar_senha.html")

@login_required(login_url='login')
@require_POST
def salvar_material(request, material_id):
    material = get_object_or_404(Material,id=material_id)
    usuario = request.user
    Materiais_salvos.objects.get_or_create(material=material, usuario=usuario)
    return redirect('material', material_id=material_id)

@login_required(login_url='login')
@require_POST
def dessalvar_material(request, material_id):
    material = get_object_or_404(Material, id=material_id)
    usuario = request.user

    Materiais_salvos.objects.filter(
        material=material,
        usuario=usuario
    ).delete()

    if request.POST.get('origem') == 'salvos':
        return redirect('salvos')

    return redirect('material', material_id=material_id)







@login_required(login_url='login')
def perfil(request):
    usuario = request.user
    aluno = Aluno.objects.filter(usuario=usuario).select_related('curso', 'instituicao').first()
    materiais_publicados = Material.objects.filter(usuario=usuario)
    materiais_salvos = Materiais_salvos.objects.filter(usuario=usuario)

    notificacoes = busca_notificacoes(request)
    
    contexto = {'usuario': usuario,
        'aluno': aluno,
        'curso_nome': aluno.curso.name if aluno and aluno.curso else '',
        'periodo': aluno.periodo if aluno else '',
        'instituicao_nome': aluno.instituicao.name if aluno and aluno.instituicao else '',
        'materiais_publicados': materiais_publicados,
        'quantidade_publicados': materiais_publicados.count(),
        'quantidade_salvos': materiais_salvos.count(),
        'notificacoes': notificacoes,
    }

    return render(request, 'tela_de_perfil.html', contexto)

@login_required(login_url='login')
@require_POST
def seguir_aluno(request,material_id):
    seguidor = Aluno.objects.get(usuario=request.user)
    material = get_object_or_404(Material, id=material_id)
    seguido = Aluno.objects.get(usuario=material.usuario)
    if seguidor==seguido:
        return redirect('perfil')  
    Seguidor.objects.get_or_create(seguidor=seguidor,seguido=seguido)
    return redirect('material',material_id=material_id)

@login_required(login_url='login')
@require_POST
def deixar_de_seguir(request,material_id):
    seguidor = Aluno.objects.get(usuario=request.user)
    material = get_object_or_404(Material, id=material_id)
    seguido = Aluno.objects.get(usuario=material.usuario)
    Seguidor.objects.filter(
        seguidor=seguidor,
        seguido=seguido
    ).delete()
    return redirect('material',material_id=material_id)

@login_required(login_url='login')
def alterar_foto(request):
    aluno, criado = Aluno.objects.get_or_create(
        usuario=request.user,
        defaults={'name': request.user.username}
    )

    if request.method == 'POST':
        foto = request.FILES.get('foto')

        if foto:
            if foto.size <= 5 * 1024 * 1024:
                try:
                    imagem = Image.open(foto)
                    imagem.verify()
                except (OSError, ValueError, Image.DecompressionBombError):
                    messages.error(request, "O arquivo enviado não é uma imagem válida.")
                else:
                    foto.seek(0)
                    aluno.foto = foto
                    aluno.save()
                    messages.success(request, "Imagem alterada com sucesso.")
                    return redirect("configuracoes")
            else:
                messages.error(request, "A foto excede o limite de 5 MB.")
        else:
            messages.error(request, "Selecione uma foto.")

    contexto = {
        'aluno': aluno
    }

    return render(request, 'alterar_foto.html', contexto)

@login_required(login_url='login')
def busca_notificacoes(request):

    notificacoes = Notificacao.objects.filter(usuario=request.user).order_by('-criada_em')

    return notificacoes

@login_required(login_url='login')
@require_POST
def excluir_material(request, material_id):
    material = get_object_or_404(Material, id=material_id, usuario=request.user)
    material.delete()
    messages.success(request, "Material excluído com sucesso.")
    return redirect('meus_materiais')
