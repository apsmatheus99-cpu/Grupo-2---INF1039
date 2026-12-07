document.addEventListener('DOMContentLoaded', function () {

    const botaoAbrir = document.getElementById('abrir-modal-notificacoes');
    const botaoFechar = document.getElementById('fechar-modal');
    const modal = document.getElementById('modal-notificacoes');

    botaoAbrir.addEventListener('click', function () {
        modal.classList.add('ativo');
        botaoFechar.focus();
    });

    function fecharModal() {
        modal.classList.remove('ativo');
        botaoAbrir.focus();
    }

    botaoFechar.addEventListener('click', fecharModal);
    modal.addEventListener('keydown', function (event) {
        if (event.key === 'Escape') {
            fecharModal();
        } else if (event.key === 'Tab') {
            event.preventDefault();
        }
    });

});
    

