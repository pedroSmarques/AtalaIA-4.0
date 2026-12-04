// camera_detalhe.js — painel de detalhe da câmera (clicar no cartão).
// Mostra identificação, relógio, vídeo ao vivo e o painel de EPI (lido a cada 2 s).
// Fecha com X, Esc ou clicando fora; ao fechar, para o vídeo e as leituras.
// Camada MVC: View (roda no navegador).
(function () {
  const INTERVALO_MS = 2000;
  const NS = 'http://www.w3.org/2000/svg';

  // Ícones (sempre junto do texto: o estado nunca depende só da cor)
  const ICONES = {
    detectado: '<circle cx="12" cy="12" r="9"/><path d="M8 12.5l2.7 2.7L16 9.5"/>',
    ausente: '<circle cx="12" cy="12" r="9"/><path d="M9 9l6 6M15 9l-6 6"/>',
    sem_pessoa:
      '<circle cx="12" cy="8" r="3.2"/><path d="M5.5 20c.6-3.6 3.2-5.5 6.5-5.5s5.9 1.9 6.5 5.5"/><path d="M4 4l16 16"/>',
    sem_leitura: '<circle cx="12" cy="12" r="9"/><path d="M8 12h8"/>',
  };
  const TEXTO_ESTADO = {
    detectado: 'Detectado',
    ausente: 'Ausente',
    sem_pessoa: 'Sem pessoa no quadro',
    sem_leitura: 'Sem leitura',
    analisando: 'Analisando…',
  };
  const TEXTO_STATUS = {
    online: 'Online',
    offline: 'Offline',
    conectando: 'Conectando',
    ativa: 'Ativa',
    inativa: 'Inativa',
    'manutenção': 'Em manutenção',
  };
  const EPIS_PADRAO = ['Capacete', 'Óculos'];

  let overlay = null;
  let el = {};
  let atual = null; // { cartao, controle, timer, relogio, origem, ... }
  const ultimaImagem = new Map(); // id da câmera -> { url, horario } (última imagem ao vivo vista)

  function criar(tag, classe, texto) {
    const n = document.createElement(tag);
    if (classe) n.className = classe;
    if (texto !== undefined) n.textContent = texto;
    return n;
  }
  function svg(corpo) {
    const s = document.createElementNS(NS, 'svg');
    s.setAttribute('viewBox', '0 0 24 24');
    s.setAttribute('aria-hidden', 'true');
    s.innerHTML = corpo; // só ícones fixos deste arquivo
    return s;
  }
  function montar() {
    overlay = criar('div', 'modal-overlay');
    overlay.setAttribute('role', 'dialog');
    overlay.setAttribute('aria-modal', 'true');
    overlay.setAttribute('aria-labelledby', 'camDetTitulo');
    overlay.setAttribute('aria-hidden', 'true');
    overlay.innerHTML = `
      <div class="modal cam-detalhe">
        <header class="modal-topo">
          <div class="modal-icone" aria-hidden="true"><svg viewBox="0 0 24 24"><rect x="3" y="7" width="13" height="10" rx="2"/><path d="M16 11l5-3v8l-5-3z"/></svg></div>
          <div class="modal-cabecalho-texto">
            <h2 class="modal-titulo" id="camDetTitulo"></h2>
            <p class="modal-sub" id="camDetSub"></p>
          </div>
          <button type="button" class="modal-fechar" aria-label="Fechar">
            <svg viewBox="0 0 24 24" aria-hidden="true"><path d="M6 6l12 12M18 6L6 18"/></svg>
          </button>
        </header>
        <div class="modal-corpo cam-det-corpo">
          <dl class="cam-det-ident">
            <div class="cam-det-par"><dt>ID</dt><dd id="camDetId"></dd></div>
            <div class="cam-det-par"><dt>Código</dt><dd id="camDetCodigo"></dd></div>
            <div class="cam-det-par"><dt>Setor</dt><dd id="camDetSetor"></dd></div>
            <div class="cam-det-par"><dt>Status</dt><dd><b class="cam-det-status" id="camDetStatus" role="status"></b></dd></div>
            <div class="cam-det-par"><dt>FPS</dt><dd id="camDetFps"></dd></div>
            <div class="cam-det-par cam-det-relogio"><dt>Data e hora</dt><dd><time id="camDetRelogio"></time></dd></div>
          </dl>
          <div class="cam-det-area">
            <div class="cam-det-video">
              <img class="cam-det-img" id="camDetImg" alt="" decoding="async" hidden>
              <img class="cam-det-img" id="camDetUltima" alt="Última imagem conhecida da câmera" hidden>
              <img class="cam-det-img cam-det-diag-img" id="camDetDiagImg" alt="Último quadro analisado, com as caixas e os nomes das classes" hidden>
              <p class="cam-det-aviso" id="camDetAviso" hidden></p>
            </div>
            <section class="cam-det-epi" aria-labelledby="camDetEpiTitulo">
              <h3 class="cam-det-epi-titulo" id="camDetEpiTitulo">Equipamentos (EPI)</h3>
              <ul class="cam-det-epi-lista" id="camDetEpis"></ul>
              <p class="cam-det-epi-nota" id="camDetNota"></p>
              <div class="cam-det-diag" id="camDetDiag" hidden>
                <label class="cam-det-diag-chave"><input type="checkbox" id="camDetDiagLigar"> Modo diagnóstico</label>
                <ul class="cam-det-diag-lista" id="camDetDiagLista" hidden></ul>
              </div>
            </section>
          </div>
        </div>
      </div>`;
    document.body.append(overlay);
    ['Id', 'Codigo', 'Setor', 'Status', 'Fps', 'Relogio', 'Img', 'Ultima', 'Aviso', 'Epis', 'Nota', 'Titulo', 'Sub']
      .concat(['Diag', 'DiagLigar', 'DiagImg', 'DiagLista'])
      .forEach((k) => {
        el[k.toLowerCase()] = overlay.querySelector('#camDet' + k);
      });
    el.diagligar.addEventListener('change', () => {
      mostrarDiagnostico();
      if (el.diagligar.checked) atualizar();
    });
    el.fechar = overlay.querySelector('.modal-fechar');

    el.fechar.addEventListener('click', fechar);
    overlay.addEventListener('mousedown', (e) => {
      if (e.target === overlay) fechar();
    });
    document.addEventListener('keydown', teclado);
  }

  function teclado(e) {
    if (!atual) return;
    if (e.key === 'Escape') {
      e.preventDefault();
      e.stopPropagation();
      fechar();
      return;
    }
    if (e.key !== 'Tab') return;
    const lista = [...overlay.querySelectorAll('button:not([disabled]), a[href]')];
    if (!lista.length) return;
    const primeiro = lista[0],
      ultimo = lista[lista.length - 1];
    if (e.shiftKey && document.activeElement === primeiro) {
      e.preventDefault();
      ultimo.focus();
    } else if (!e.shiftKey && document.activeElement === ultimo) {
      e.preventDefault();
      primeiro.focus();
    }
  }

  // ---------- relógio ----------
  function tickRelogio() {
    const agora = new Date();
    el.relogio.dateTime = agora.toISOString();
    el.relogio.textContent = agora.toLocaleDateString('pt-BR') + ' ' + agora.toLocaleTimeString('pt-BR');
  }

  // ---------- estado visual ----------
  function definirStatus(chave) {
    el.status.className = 'cam-det-status ' + chave;
    el.status.textContent = TEXTO_STATUS[chave] || chave;
  }

  function hora(iso) {
    if (!iso) return '';
    const d = new Date(iso);
    return isNaN(d) ? '' : d.toLocaleDateString('pt-BR') + ' ' + d.toLocaleTimeString('pt-BR');
  }

  function desenharEpis(lista, horario, semDados) {
    const itens =
      lista && lista.length ? lista : EPIS_PADRAO.map((nome) => ({ nome, estado: 'sem_leitura', confianca: null }));
    el.epis.replaceChildren(
      ...itens.map((item) => {
        const estado = semDados ? 'sem_leitura' : item.estado;
        const li = criar('li', 'cam-det-epi-item ' + estado);
        li.append(svg(ICONES[estado] || ICONES.sem_leitura));
        const texto = criar('div', 'cam-det-epi-texto');
        texto.append(criar('b', 'cam-det-epi-nome', item.nome));
        texto.append(criar('span', 'cam-det-epi-estado', TEXTO_ESTADO[estado] || estado));
        texto.append(criar('span', 'cam-det-epi-classe', 'Classe: ' + ((!semDados && item.classe) || '—')));
        li.append(texto);
        const lado = criar('div', 'cam-det-epi-lado');
        lado.append(
          criar(
            'span',
            'cam-det-epi-conf',
            !semDados && item.confianca != null && estado !== 'sem_pessoa' ? item.confianca + '%' : '—'
          )
        );
        li.append(lado);
        return li;
      })
    );
    el.nota.textContent = horario ? 'Última leitura: ' + hora(horario) : 'Nenhuma leitura registrada ainda.';
  }

  function mostrarVideo(sim) {
    const { img, ultima } = el;
    if (sim) {
      el.aviso.hidden = true;
      ultima.hidden = true;
      if (!img.getAttribute('src')) img.src = atual.cartao.dataset.video + '?t=' + Date.now();
      img.hidden = false;
    } else {
      img.hidden = true;
      img.removeAttribute('src'); // fecha a conexão do vídeo enquanto a câmera está fora
    }
  }

  function mostrarOffline(mensagem, horario) {
    mostrarVideo(false);
    const guardada = ultimaImagem.get(atual.id);
    if (guardada) {
      el.ultima.src = guardada.url;
      el.ultima.hidden = false;
      el.aviso.textContent = (mensagem ? mensagem + ' ' : '') + 'Última imagem: ' + hora(guardada.horario) + '.';
    } else {
      el.ultima.hidden = true;
      el.ultima.removeAttribute('src');
      el.aviso.textContent = (mensagem || 'Sem imagem.') + ' Nenhuma imagem anterior nesta sessão.';
    }
    el.aviso.hidden = false;
  }

  function guardarImagem(horario) {
    const img = el.img;
    if (img.hidden || !img.naturalWidth) return;
    try {
      const c = document.createElement('canvas');
      const escala = Math.min(1, 640 / img.naturalWidth);
      c.width = Math.round(img.naturalWidth * escala);
      c.height = Math.round(img.naturalHeight * escala);
      c.getContext('2d').drawImage(img, 0, 0, c.width, c.height);
      ultimaImagem.set(atual.id, { url: c.toDataURL('image/jpeg', 0.7), horario: horario || new Date().toISOString() });
    } catch (e) {
      /* imagem indisponível: segue sem guardar */
    }
  }

  // ---------- modo diagnóstico (só nas telas que marcam data-modo-diagnostico: as do técnico) ----------
  function mostrarDiagnostico(sim = el.diagligar.checked) {
    el.diagimg.hidden = el.diaglista.hidden = !sim;
    if (!sim) {
      el.diagimg.removeAttribute('src');
      el.diaglista.replaceChildren();
    }
  }

  async function atualizarDiagnostico(sessao) {
    if (el.diag.hidden || !el.diagligar.checked) return;
    const base = sessao.cartao.dataset.detalhe.replace(/detalhe$/, 'diagnostico');
    const r = await fetch(base, { credentials: 'same-origin', cache: 'no-store', signal: sessao.controle.signal });
    if (atual !== sessao) return;
    if (!r.ok || r.redirected) {
      mostrarDiagnostico(false);
      return;
    }
    const d = await r.json();
    if (atual !== sessao || !el.diagligar.checked) return;
    mostrarDiagnostico(true);
    el.diagimg.src = base + '.jpg?t=' + Date.now();
    el.diaglista.replaceChildren(
      ...(d.deteccoes.length
        ? d.deteccoes.map((x) =>
            criar(
              'li',
              x.aceita ? 'aceita' : 'recusada',
              `${x.classe} (id ${x.id}) ${x.confianca}% · ${x.aceita ? 'aceita' : 'recusada: ' + x.motivo}`
            )
          )
        : [criar('li', '', 'Nenhuma detecção no último quadro.')])
    );
  }

  // ---------- leitura periódica ----------
  async function atualizar() {
    const sessao = atual;
    if (!sessao || document.hidden) return;
    try {
      const r = await fetch(sessao.cartao.dataset.detalhe, {
        credentials: 'same-origin',
        cache: 'no-store',
        signal: sessao.controle.signal,
      });
      if (atual !== sessao) return;
      if (!r.ok || r.redirected) {
        if (r.status === 404) semServico('Câmera desativada no servidor.');
        return;
      }
      const d = await r.json();
      if (atual !== sessao) return;
      aplicar(d);
      if (d.status === 'online') await atualizarDiagnostico(sessao);
      else mostrarDiagnostico(false);
    } catch (e) {
      /* cancelado ao fechar ou rede fora: tenta de novo no próximo ciclo */
    }
  }

  function aplicar(d) {
    const online = d.status === 'online';
    definirStatus(d.status);
    el.fps.textContent = (online ? d.fps.toFixed(1) : '--') + ' / ' + atual.cartao.dataset.fpsConfig + ' FPS';
    if (online) {
      mostrarVideo(true);
      guardarImagem(d.horario);
      desenharEpis(d.epis, d.horario, !d.modelo);
      if (!d.modelo) el.nota.textContent = 'Modelo YOLO não carregado: só o vídeo.';
    } else {
      mostrarOffline(d.status === 'conectando' ? 'Conectando à câmera...' : d.mensagem || 'Câmera offline.', d.horario);
      desenharEpis(d.epis, d.horario, false);
    }
  }

  function semServico(mensagem) {
    definirStatus('offline');
    el.fps.textContent = '--';
    mostrarOffline(mensagem);
    desenharEpis(null, null, true);
  }

  // ---------- abrir / fechar ----------
  function abrir(cartao) {
    if (!overlay) montar();
    if (atual) return;
    const ativa = cartao.dataset.estado === 'ativa' && cartao.dataset.detalhe;
    atual = { cartao, id: cartao.dataset.id, controle: new AbortController(), origem: document.activeElement };

    el.titulo.textContent = cartao.dataset.codigo;
    el.sub.textContent = cartao.dataset.setor;
    el.id.textContent = '#' + cartao.dataset.id;
    el.codigo.textContent = cartao.dataset.codigo;
    el.setor.textContent = cartao.dataset.setor;
    el.fps.textContent = '--';
    el.img.alt = 'Vídeo ao vivo da câmera ' + cartao.dataset.codigo;
    el.img.hidden = true;
    el.img.removeAttribute('src');
    el.ultima.hidden = true;
    el.aviso.hidden = true;
    desenharEpis(null, null, true);
    el.diag.hidden = !(ativa && document.querySelector('[data-modo-diagnostico]'));
    el.diagligar.checked = false;
    mostrarDiagnostico(false);
    el.nota.textContent = 'Carregando...';
    tickRelogio();
    atual.relogio = setInterval(tickRelogio, 1000);

    overlay.classList.add('aberto');
    overlay.setAttribute('aria-hidden', 'false');
    document.documentElement.classList.add('modal-aberto');
    el.fechar.focus({ preventScroll: true });

    if (ativa) {
      definirStatus('conectando');
      mostrarVideo(true);
      atual.timer = setInterval(atualizar, INTERVALO_MS);
      atualizar();
    } else {
      const estado = cartao.dataset.estado;
      definirStatus(estado);
      mostrarOffline(estado === 'manutenção' ? 'Câmera em manutenção.' : 'Câmera inativa.');
      el.nota.textContent = 'Sem leituras: a câmera não está em operação.';
    }
  }

  function fechar() {
    if (!atual) return;
    const sessao = atual;
    atual = null;
    clearInterval(sessao.timer);
    clearInterval(sessao.relogio);
    sessao.controle.abort(); // cancela a leitura em andamento
    el.img.removeAttribute('src'); // fecha o vídeo no servidor
    mostrarDiagnostico(false);
    overlay.classList.remove('aberto');
    overlay.setAttribute('aria-hidden', 'true');
    document.documentElement.classList.remove('modal-aberto');
    sessao.origem?.focus?.({ preventScroll: true });
  }

  // ---------- cliques nos cartões (delegação: sobrevive a quando a área é recarregada) ----------
  document.addEventListener('click', (e) => {
    const cartao = e.target.closest('.cam-clicavel');
    if (cartao) abrir(cartao);
  });
  document.addEventListener('keydown', (e) => {
    if (atual || (e.key !== 'Enter' && e.key !== ' ')) return;
    const cartao = e.target.closest?.('.cam-clicavel');
    if (cartao && e.target === cartao) {
      e.preventDefault();
      abrir(cartao);
    }
  });
  window.addEventListener('pagehide', fechar);
})();
