// cameras.js — status online/offline e FPS medido dos cartões de câmera (a cada 5 s).
// Camada MVC: View (roda no navegador).
(function () {
  const cartoes = () => document.querySelectorAll('.cam-card[data-camera]');
  if (!cartoes().length) return;
  const URL_SITUACAO = document.body.dataset.situacaoCameras;
  const TEXTO = { online: 'Online', offline: 'Offline', conectando: 'Conectando' };

  function aplicar(cartao, s) {
    const status = s ? s.status : 'offline';
    const selo = cartao.querySelector('[data-conexao]');
    if (selo) {
      selo.classList.remove('online', 'offline', 'conectando');
      selo.classList.add(status);
      selo.querySelector('[data-conexao-texto]').textContent = TEXTO[status] || status;
    }
    const fps = cartao.querySelector('[data-fps]');
    if (fps) fps.textContent = s && status === 'online' ? s.fps.toFixed(1) : '--';
    const msg = cartao.querySelector('[data-mensagem]');
    if (msg) {
      const texto = !s
        ? 'Serviço de câmeras desligado.'
        : status === 'offline'
          ? s.mensagem
          : s.modelo
            ? ''
            : 'Modelo YOLO não carregado: só o vídeo.';
      msg.textContent = texto || '';
      msg.hidden = !texto;
    }
  }

  async function atualizar() {
    if (document.hidden) return;
    try {
      const r = await fetch(URL_SITUACAO, { credentials: 'same-origin', cache: 'no-store' });
      if (!r.ok || r.redirected) return;
      const dados = await r.json();
      cartoes().forEach((c) => aplicar(c, dados[c.dataset.camera]));
    } catch (e) {
      /* rede fora: tenta de novo no próximo ciclo */
    }
  }

  // Se o vídeo cair (servidor reiniciou), tenta abrir de novo
  document.addEventListener(
    'error',
    (e) => {
      const img = e.target;
      if (!(img instanceof HTMLImageElement) || !img.classList.contains('cam-video')) return;
      setTimeout(() => {
        img.src = img.src.split('?')[0] + '?t=' + Date.now();
      }, 5000);
    },
    true
  );

  atualizar();
  setInterval(atualizar, 5000);
})();
