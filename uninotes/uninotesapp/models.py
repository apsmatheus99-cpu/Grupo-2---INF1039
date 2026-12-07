from django.db import models
from django.conf import settings
from django.utils import timezone


class Curso(models.Model):
    name = models.CharField(max_length=50)

    def __str__(self):
        return self.name

class Faculdade(models.Model):
    name = models.CharField(max_length=50)

    def __str__(self):
        return self.name

class Professor(models.Model):
    name = models.CharField(max_length=50)

    def __str__(self):
        return self.name

class Aluno(models.Model):
    usuario= models.OneToOneField(settings.AUTH_USER_MODEL,on_delete=models.CASCADE, null=True, blank=True)
    name = models.CharField(max_length=50)
    curso= models.ForeignKey(Curso, on_delete=models.PROTECT, null=True, blank=True)
    instituicao= models.ForeignKey(Faculdade, on_delete=models.PROTECT, null=True, blank=True)
    periodo= models.IntegerField(null=True, blank=True)
    sobre_voce= models.TextField(max_length=1000, blank=True, default="")
    foto = models.FileField(upload_to="fotos_perfil/", blank=True)


    def __str__(self):
        return self.name

class Avaliacao(models.Model):
    ESTRELAS = [
            (0, 'Sem avaliação'),
            (1, '⭐'),
            (2, '⭐⭐'),
            (3, '⭐⭐⭐'),
            (4, '⭐⭐⭐⭐'),
            (5, '⭐⭐⭐⭐⭐'),
        ]   
    avaliacao = models.IntegerField( default=0, choices= ESTRELAS)
    material = models.ForeignKey('Material',on_delete=models.CASCADE,related_name='avaliacoes')
    aluno = models.ForeignKey(Aluno,on_delete=models.PROTECT,null=True,blank=True)
    usuario = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, null=True, blank=True)

    class Meta:
        constraints = [
            models.UniqueConstraint(
                fields=('material', 'usuario'),
                name='uma_avaliacao_por_usuario_e_material',
            ),
        ]

    def __str__(self):
        return str(self.avaliacao)    

class Material(models.Model):
    titulo = models.CharField(max_length=100)
    disciplina = models.CharField(max_length=100)

    TIPOS = [
        ('txt', 'Texto'),
        ('exerc', 'Exercício'),
        ('pr', 'Prova'),
        ('slide', 'Slide'),
        ('anot', 'Anotação'),
        ('resumo', 'Resumo'),
    ]
    tipo = models.CharField(max_length=20, choices=TIPOS)

    curso = models.ForeignKey(Curso, on_delete=models.PROTECT)
    faculdade = models.ForeignKey(Faculdade, on_delete=models.PROTECT)
    professor = models.ForeignKey(Professor,on_delete=models.PROTECT,null=True,blank=True)
    
    usuario = models.ForeignKey(
    settings.AUTH_USER_MODEL,
    on_delete=models.CASCADE,
    )

    arquivo = models.FileField(upload_to='materiais/')
    data_publicacao = models.DateTimeField(auto_now_add=True)
    
    def __str__(self):
        return self.titulo

class Materiais_salvos(models.Model):
    aluno = models.ForeignKey(Aluno, on_delete=models.CASCADE, related_name = 'Meus_materiais',null=True,blank=True)
    material = models.ForeignKey(Material, on_delete= models.CASCADE, related_name = 'publicacoes')
    visualizacoes = models.PositiveIntegerField(default=0)
    downloads = models.PositiveIntegerField(default=0)
    usuario = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, null=True, blank=True)

    class Meta:
        constraints = [
            models.UniqueConstraint(
                fields=('material', 'usuario'),
                name='material_salvo_uma_vez_por_usuario',
            ),
        ]

    def __str__(self):
        return self.material.titulo

class Comentario(models.Model):

    material = models.ForeignKey(
        Material,
        on_delete=models.CASCADE
    )

    usuario = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE
    )

    texto = models.TextField(max_length=1000)

    criado_em = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return f"{self.usuario} - {self.material}"

class Mensagem(models.Model):
    remetente= models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name='mensagens_enviadas')
    destinatario= models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name='mensagens_recebidas')
    conteudo= models.TextField()
    data_envio= models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return f'{self.remetente}->{self.destinatario}'

class Denuncia(models.Model):
    usuario = models.ForeignKey(settings.AUTH_USER_MODEL,on_delete=models.CASCADE,related_name='denuncias')
    material = models.ForeignKey('Material',on_delete=models.CASCADE,related_name='denuncias')
    descricao = models.TextField()
    data_criacao = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return f'Denúncia do material: {self.material.titulo}'

class Visualizacao(models.Model):
    usuario = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE)
    material = models.ForeignKey(Material, on_delete=models.CASCADE)
    visualizado_em = models.DateTimeField(default=timezone.now)

    class Meta:
        constraints = [
            models.UniqueConstraint(
                fields=['usuario', 'material'],
                name='visualizacao_unica_por_usuario_material'
            )
        ]

    def __str__(self):
        return f'{self.usuario} visualizou {self.material}'

class Notificacao(models.Model):

    TIPOS = [
        ('material', 'Novo material'),
        ('mensagem', 'Nova mensagem'),
        ('avaliacao', 'Nova avaliação'),
        ('comentario', 'Novo comentário'),
    ]

    usuario = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name='notificacoes')
    titulo = models.CharField(max_length=20,choices=TIPOS)
    mensagem = models.TextField()
    lida = models.BooleanField(default=False)
    criada_em = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return f'{self.get_titulo_display()} - {self.usuario}'

    
class Seguidor(models.Model):
    seguido = models.ForeignKey(Aluno,on_delete=models.CASCADE,related_name='seguidores')
    seguidor = models.ForeignKey(Aluno,on_delete=models.CASCADE,related_name='seguindo')

    class Meta:
        constraints = [
            models.UniqueConstraint(
                fields=['seguido', 'seguidor'],
                name='seguir_uma_vez_por_usuario'
            )
        ]


class Notificacao(models.Model):

    TIPOS = [
        ('material', 'Novo material'),
        ('mensagem', 'Nova mensagem'),
        ('avaliacao', 'Nova avaliação'),
        ('comentario', 'Novo comentário'),
    ]

    usuario = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name='notificacoes')
    titulo = models.CharField(max_length=20,choices=TIPOS)
    mensagem = models.TextField()
    lida = models.BooleanField(default=False)
    criada_em = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return f'{self.get_titulo_display()} - {self.usuario}'
