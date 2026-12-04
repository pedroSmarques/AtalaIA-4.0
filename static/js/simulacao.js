// simulacao.js — modal "Simular incidente": envia sem recarregar, para o toast do incidente aparecer.
// Camada MVC: View (roda no navegador).
(function () {
  const form = document.getElementById('formSimular');
  if (!form) return;
  const epi = document.getElementById('simEpi');
  const gravidade = document.getElementById('simGravidade');
  const botao = form.querySelector('[type=submit]');

  // a gravidade acompanha a regra de EPI; a pessoa pode trocar depois
  epi.addEventListener('change', () => {
    gravidade.value = epi.selectedOptions[0].dataset.gravidade;
  });

  form.addEventListener('submit', async (e) => {
    e.preventDefault();
    botao.disabled = true;
    botao.classList.add('carregando');
    try {
      // o token CSRF do cookie vale mesmo se a sessão foi renovada com a página aberta
      const cookie = document.cookie.match(/(?:^|;\s*)csrf_access_token=([^;]+)/);
      if (cookie) form.elements.csrf_token.value = decodeURIComponent(cookie[1]);
      const r = await fetch(form.action, { method: 'POST', body: new FormData(form), credentials: 'same-origin' });
      if (r.redirected) {
        window.location.href = r.url;
        return;
      } // sessão expirou
      const d = await r.json().catch(() => ({}));
      if (!r.ok) {
        window.mostrarToast(r.status === 429 ? 'aviso' : 'erro', d.mensagem || 'Não foi possível simular.');
        return;
      }
      form.querySelector('[data-modal-close]').click();
      // gestor: o toast é o mesmo do incidente real; o técnico não vê incidentes, só a confirmação
      if (window.verificarNovidades) window.verificarNovidades();
      else window.mostrarToast('sucesso', d.mensagem);
    } catch (erro) {
      window.mostrarToast('erro', 'Sem conexão com o servidor. Tente novamente.');
    } finally {
      botao.disabled = false;
      botao.classList.remove('carregando');
    }
  });
})();
