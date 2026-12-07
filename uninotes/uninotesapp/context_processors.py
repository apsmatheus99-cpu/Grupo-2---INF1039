from .models import Notificacao


def notificacoes(request):
    if not request.user.is_authenticated:
        return {}

    return {
        'notificacoes': Notificacao.objects.filter(usuario=request.user).order_by('-criada_em'),
    }
