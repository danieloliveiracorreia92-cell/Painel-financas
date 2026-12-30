const campoValor = document.getElementById('valor');
const campoParcelas = document.getElementById('parcelas');
const previa = document.getElementById('previa');
const busca = document.getElementById('busca');

// Formata centavos como R$
const reais = (centavos) =>
  (centavos / 100).toLocaleString('pt-BR', { style: 'currency', currency: 'BRL' });

// Mostra o valor das parcelas antes de salvar
function mostrarPrevia() {
  const total = Math.round(Number(campoValor.value) * 100);
  const n = Number(campoParcelas.value);

  if (!Number.isInteger(n) || n < 2 || n > 60 || total < n) {
    previa.textContent = '';
    return;
  }

  const base = Math.floor(total / n);
  const resto = total % n;

  previa.textContent = resto
    ? `${resto}x de ${reais(base + 1)} e ${n - resto}x de ${reais(base)}`
    : `${n}x de ${reais(base)}`;
}

campoValor.addEventListener('input', mostrarPrevia);
campoParcelas.addEventListener('input', mostrarPrevia);

// Pesquisa nos lançamentos
if (busca) {
  busca.addEventListener('input', () => {
    const termo = busca.value.toLowerCase();

    document.querySelectorAll('table tr').forEach((linha) => {
      if (linha.querySelector('th')) return; // mantém o cabeçalho
      linha.hidden = !linha.textContent.toLowerCase().includes(termo);
    });
  });
}