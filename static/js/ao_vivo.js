// ao_vivo.js — a cada 5 s pergunta ao servidor se há incidente novo.
// Incidente novo -> toast. Qualquer mudança -> recarrega as áreas marcadas com data-ao-vivo
// (cards de números e listas do dashboard e da central de alertas), sem recarregar a página.
// Camada MVC: View (roda no navegador).
(function () {
  const URL_NOVIDADES = document.body.dataset.novidades;
  if (!URL_NOVIDADES) return;
  let ultimoId = null;
  let assinatura = null;
  let verificando = false;

  function modalAberto() {
    return document.querySelector('.modal-overlay.aberto, .avatar-opcoes.aberto, .notif-painel.aberto');
  }

  async function atualizarAreas() {
    const areas = document.querySelectorAll('[data-ao-vivo]');
    if (!areas.length || modalAberto()) return;
    const r = await fetch(location.href, { credentials: 'same-origin', cache: 'no-store' });
    if (!r.ok || r.redirected) return;
    const doc = new DOMParser().parseFromString(await r.text(), 'text/html');
    areas.forEach((area) => {
      const nova = doc.querySelector(`[data-ao-vivo="${area.dataset.aoVivo}"]`);
      if (nova) area.replaceWith(nova);
    });
    // Mantém o filtro escolhido nas listas (os botões ficam fora da área trocada)
    const filtro = document.querySelector('.filtros .filtro.ativo');
    if (filtro) filtro.click();
  }

  async function verificar() {
    if (document.hidden || verificando) return;
    verificando = true;
    try {
      const url = URL_NOVIDADES + (ultimoId !== null ? '?depois=' + ultimoId : '');
      const r = await fetch(url, { credentials: 'same-origin', cache: 'no-store' });
      if (!r.ok || r.redirected) return;
      const d = await r.json();
      if (ultimoId !== null && window.mostrarToast) {
        d.novos.forEach((n) =>
          window.mostrarToast(
            'aviso',
            `Novo incidente #A-${n.id}: ${n.tipo} em ${n.camera} (${Math.round(n.confianca * 100)}%)`
          )
        );
      }
      const mudou = assinatura !== null && d.assinatura !== assinatura;
      ultimoId = d.ultimo_id;
      assinatura = d.assinatura;
      if (mudou) await atualizarAreas();
    } catch (e) {
      /* rede fora: tenta de novo no próximo ciclo */
    } finally {
      verificando = false;
    }
  }

  window.verificarNovidades = verificar;
  verificar();
  setInterval(verificar, 5000);
})();
