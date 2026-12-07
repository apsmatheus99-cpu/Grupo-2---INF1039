(function () {
    const modal = document.getElementById("modal-denuncia");
    const abrir = document.getElementById("abrir-modal-denuncia");
    const fechar = document.getElementById("fechar-modal-denuncia");

    if (!modal || !abrir || !fechar) {
        console.error("Modal ou botão não encontrado.");
        return;
    }

    function fecharModal() {
        modal.classList.remove("ativo");
        abrir.focus();
    }

    abrir.addEventListener("click", function (evento) {
        evento.preventDefault();
        modal.classList.add("ativo");
        fechar.focus();
    });

    fechar.addEventListener("click", fecharModal);

    modal.addEventListener("click", function (evento) {
        if (evento.target === modal) {
            fecharModal();
        }
    });

    document.addEventListener("keydown", function (evento) {
        if (evento.key === "Escape" && modal.classList.contains("ativo")) {
            fecharModal();
        }
    });
})();
