document.addEventListener('DOMContentLoaded', function () {

    const botaoAbrir = document.getElementById('abrir-modal-notificacoes');
    const botaoFechar = document.getElementById('fechar-modal');
    const modal = document.getElementById('modal-notificacoes');

    botaoAbrir.addEventListener('click', function () {
        modal.classList.add('ativo');
    });

    botaoFechar.addEventListener('click', function () {
        modal.classList.remove('ativo');
    });

});