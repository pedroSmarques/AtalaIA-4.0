// avisos_camera.js — gestor e supervisor: toast quando uma câmera do seu setor é marcada
// com defeito pelo técnico ou cai (para de enviar imagens). Pergunta ao servidor a cada 10 s.
// Camada MVC: View (roda no navegador).
(function () {
  const URL_AVISOS = document.body.dataset.avisosCameras;
  if (!URL_AVISOS) return;
  let ultimoId = null;

  async function verificar() {
    if (document.hidden) return;
    try {
      const url = URL_AVISOS + (ultimoId !== null ? '?depois=' + ultimoId : '');
      const r = await fetch(url, { credentials: 'same-origin', cache: 'no-store' });
      if (!r.ok || r.redirected) return;
      const d = await r.json();
      if (ultimoId !== null && window.mostrarToast) {
        d.novos.forEach((a) => window.mostrarToast('erro', `${a.texto} (${a.hora})`)); // texto puro (textContent)
      }
      ultimoId = d.ultimo_id;
    } catch (e) {
      /* rede fora: tenta de novo no próximo ciclo */
    }
  }

  verificar();
  setInterval(verificar, 10000);
})();
