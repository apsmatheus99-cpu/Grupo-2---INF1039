document.addEventListener("DOMContentLoaded", function () {
    const botaoAbrir = document.getElementById("abrir-modal-compartilhar");
    const modal = document.getElementById("modal-compartilhar");
    const botaoFechar = document.getElementById("fechar-modal-compartilhar");
    const botaoCopiar = document.getElementById("copiar-link");
    const botaoWhatsApp = document.getElementById("compartilhar-whatsapp");
    const mensagem = document.getElementById("mensagem-compartilhar");

    if (!botaoAbrir || !modal) {
        console.error("Botão ou modal de compartilhar não encontrado.");
        return;
    }

    botaoAbrir.addEventListener("click", function () {
        modal.classList.add("ativo");
    });

    botaoFechar.addEventListener("click", function () {
        modal.classList.remove("ativo");
    });

    modal.addEventListener("click", function (evento) {
        if (evento.target === modal) {
            modal.classList.remove("ativo");
        }
    })

    document.addEventListener("keydown", function (evento) {
        if (evento.key === "Escape") {
            modal.classList.remove("ativo");
        }
    });

    botaoCopiar.addEventListener("click", async function () {
        try {
            await navigator.clipboard.writeText(window.location.href);
            mensagem.textContent = "Link copiado com sucesso!";
        } catch (erro) {
            mensagem.textContent =
                "Não foi possível copiar automaticamente. Copie o link da barra de endereço.";
        }
    });

    botaoWhatsApp.addEventListener("click", function () {
        const link = window.location.href;
        const titulo = document.title;
        const texto = "Confira este material no Uninotes: "
            + titulo + "\n" + link;

        const urlWhatsApp ="https://api.whatsapp.com/send?text="+ encodeURIComponent(texto);

        window.open(urlWhatsApp, "_blank");
    });
});
