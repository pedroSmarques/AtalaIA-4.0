// tecnico.js — detalhes das telas do Técnico de TI que o base.js não cobre.
// Camada MVC: View (roda no navegador).
(function () {
  // Modal de edição de conta: marca os setores da pessoa (base.js preenche só campos simples).
  document.querySelectorAll('[data-setores]').forEach((botao) => {
    botao.addEventListener('click', () => {
      const form = document.getElementById(botao.dataset.editar)?.querySelector('form');
      if (!form) return;
      let ids = [];
      try {
        ids = JSON.parse(botao.dataset.setores || '[]').map(String);
      } catch (_) {
        /* sem setores */
      }
      form.querySelectorAll('input[name="setores"]').forEach((c) => {
        c.checked = ids.includes(c.value);
      });
    });
  });

  // Modal de câmera: a descrição só é obrigatória (e só aparece) em manutenção ou com defeito.
  const status = document.getElementById('editStatus');
  const caixa = document.getElementById('caixaDescricao');
  if (status && caixa) {
    const texto = caixa.querySelector('textarea');
    const ajustar = () => {
      const precisa = status.value === 'manutenção' || status.value === 'defeito';
      caixa.hidden = !precisa;
      texto.required = precisa;
    };
    status.addEventListener('change', ajustar);
    document
      .querySelectorAll('[data-editar="modalEditCam"]')
      .forEach((b) => b.addEventListener('click', () => setTimeout(ajustar)));
    ajustar();
  }

  // Lista de câmeras: online/offline, FPS e último quadro a cada 5 s (mesma fonte dos cartões).
  const linhas = document.querySelectorAll('[data-conexao-camera]');
  const url = document.body.dataset.situacaoCameras;
  if (!linhas.length || !url) return;
  const ROTULO = { online: 'Online', offline: 'Offline', conectando: 'Conectando' };

  function hora(iso) {
    if (!iso) return 'nenhum';
    const d = new Date(iso);
    const seg = Math.round((Date.now() - d.getTime()) / 1000);
    const relogio = d.toLocaleTimeString('pt-BR');
    return seg < 60 ? `${relogio} (agora)` : `${relogio} (há ${Math.round(seg / 60)} min)`;
  }

  async function atualizar() {
    if (document.hidden) return;
    try {
      const r = await fetch(url, { credentials: 'same-origin', cache: 'no-store' });
      if (!r.ok || r.redirected) return;
      const dados = await r.json();
      linhas.forEach((linha) => {
        const s = dados[linha.dataset.conexaoCamera];
        if (!s) return; // câmera sem serviço (inativa, manutenção, defeito): fica como veio do servidor
        const selo = linha.querySelector('[data-conexao]');
        selo.className = 'status ' + s.status;
        selo.textContent = ROTULO[s.status] || s.status;
        linha.querySelector('[data-fps]').textContent = s.status === 'online' ? s.fps.toFixed(1) : '--';
        linha.querySelector('[data-ultimo]').textContent = hora(s.ultimo_quadro);
      });
    } catch (e) {
      /* rede fora: tenta de novo */
    }
  }
  setInterval(atualizar, 5000);
})();
