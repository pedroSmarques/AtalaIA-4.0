// campo_setor.js — "Outro (digitar)" do campo de setor (só gestor e técnico recebem essa opção).
// Mostra o campo de texto, confere tamanho e nome repetido (ignora acento e maiúscula) e limpa ao fechar o modal.
// O servidor valida tudo de novo: esta parte só avisa mais cedo.
// Camada MVC: View (roda no navegador).
(function () {
  const MINIMO = 2;
  const normalizar = (t) => (t || '').replace(/\s+/g, ' ').trim();
  const chave = (t) =>
    normalizar(t)
      .normalize('NFD')
      .replace(/[\u0300-\u036f]/g, '')
      .toLowerCase();

  document.querySelectorAll('[data-campo-setor]').forEach((raiz) => {
    const caixa = raiz.querySelector('[data-setor-novo]');
    if (!caixa) return; // supervisor: só escolhe entre os setores existentes
    const entrada = caixa.querySelector('input[type="text"]');
    const seletor = raiz.querySelector('[data-setor-select]');
    const marcador = raiz.querySelector('[data-setor-outro]');
    let existentes = [];
    try {
      existentes = JSON.parse(raiz.dataset.setoresExistentes || '[]').map(chave);
    } catch (_) {
      /* sem lista */
    }

    const outroEscolhido = () => (seletor ? seletor.value === '__outro__' : !!marcador?.checked);

    function conferir() {
      const texto = normalizar(entrada.value);
      let mensagem = '';
      if (!texto) mensagem = 'Digite o nome do novo setor.';
      else if (texto.length < MINIMO) mensagem = `O nome do setor precisa de pelo menos ${MINIMO} caracteres.`;
      else if (existentes.includes(chave(texto))) mensagem = 'Já existe um setor com este nome.';
      entrada.setCustomValidity(mensagem);
    }

    function sincronizar(focar) {
      const ativo = outroEscolhido();
      caixa.hidden = !ativo;
      entrada.disabled = !ativo; // desabilitado: não é validado nem enviado
      entrada.required = ativo;
      if (ativo) {
        conferir();
        if (focar) entrada.focus();
      } else {
        entrada.value = '';
        entrada.setCustomValidity('');
      }
    }

    (seletor || marcador).addEventListener('change', () => sincronizar(true));
    entrada.addEventListener('input', conferir);
    entrada.addEventListener('change', () => {
      entrada.value = normalizar(entrada.value);
      conferir();
    });
    // base.js limpa o formulário ao fechar o modal: o campo volta a ficar escondido
    raiz.closest('form')?.addEventListener('reset', () => setTimeout(() => sincronizar(false)));
    sincronizar(false);
  });
})();
