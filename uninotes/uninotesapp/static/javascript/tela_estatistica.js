document.addEventListener('DOMContentLoaded', function () {

    const meses = [
        'Jan', 'Fev', 'Mar', 'Abr',
        'Maio', 'Jun', 'Jul', 'Ago',
        'Set', 'Out', 'Nov', 'Dez'
    ];

    const elementos = document.querySelectorAll('.grafico .mes');

    const totais = Array.from(elementos).map(elemento => {
        return Number(elemento.querySelector('.barra').dataset.total);
    });

    const maiorTotal = Math.max(...totais, 1);

    elementos.forEach((elemento, indice) => {

        const barra = elemento.querySelector('.barra');
        const legenda = elemento.querySelector('span');

        const total = totais[indice];

        const altura = total > 0
            ? (total / maiorTotal) * 100
            : 0;

        barra.style.height = altura + '%';

        legenda.textContent = meses[indice];

        barra.title = total + (total === 1
            ? ' material publicado'
            : ' materiais publicados');

    });

});