// base.js — ferramentas comuns: ícones, textos seguros, dados do mapa e progresso.
(function () {
  const G = window.Guia = {};

  // ---------- ícones (SVG) ----------
  const DESENHOS = {
    inicio: '<path d="M3 11l9-8 9 8"/><path d="M5 10v10h14V10"/>',
    mapa: '<path d="M9 4L3 6v14l6-2 6 2 6-2V4l-6 2z"/><path d="M9 4v14M15 6v14"/>',
    banco: '<ellipse cx="12" cy="5" rx="8" ry="3"/><path d="M4 5v14c0 1.7 3.6 3 8 3s8-1.3 8-3V5"/><path d="M4 12c0 1.7 3.6 3 8 3s8-1.3 8-3"/>',
    chave: '<circle cx="8" cy="15" r="4"/><path d="M11 12l9-9M17 6l3 3M14 9l2 2"/>',
    tela: '<rect x="3" y="4" width="18" height="13" rx="2"/><path d="M8 21h8M12 17v4"/>',
    camera: '<rect x="3" y="7" width="13" height="10" rx="2"/><path d="M16 11l5-3v8l-5-3z"/>',
    sino: '<path d="M6 16V11a6 6 0 0112 0v5l1.5 2h-15z"/><path d="M10 21h4"/>',
    escudo: '<path d="M12 3l7 3v5c0 5-3 8-7 10-4-2-7-5-7-10V6z"/><path d="M9 12l2 2 4-4"/>',
    rota: '<circle cx="6" cy="19" r="2.5"/><circle cx="18" cy="5" r="2.5"/><path d="M8.5 19H16a3.5 3.5 0 000-7H8a3.5 3.5 0 010-7h7.5"/>',
    medalha: '<circle cx="12" cy="15" r="6"/><path d="M8.5 10L6 3h4l2 5 2-5h4l-2.5 7"/><path d="M12 12.5v5"/>',
    banca: '<path d="M4 5h16v11H9l-5 4z"/><path d="M9.5 9a2.5 2.5 0 114 2c-.9.6-1.5 1-1.5 1.8"/><path d="M12 14.4v.1"/>',
    busca: '<circle cx="11" cy="11" r="7"/><path d="M20 20l-4-4"/>',
    livro: '<path d="M5 4h13v16H7a2 2 0 01-2-2z"/><path d="M5 18a2 2 0 012-2h11M9 8h5"/>',
    pasta: '<path d="M3 6a2 2 0 012-2h4l2 3h8a2 2 0 012 2v9a2 2 0 01-2 2H5a2 2 0 01-2-2z"/>',
    arquivo: '<path d="M7 3h7l5 5v13H7z"/><path d="M14 3v5h5"/>',
    seta: '<path d="M9 6l6 6-6 6"/>',
    voltar: '<path d="M15 6l-6 6 6 6"/>',
    fechar: '<path d="M6 6l12 12M18 6L6 18"/>',
    virar: '<path d="M4 12a8 8 0 0113.7-5.6L20 9"/><path d="M20 4v5h-5"/><path d="M20 12a8 8 0 01-13.7 5.6L4 15"/><path d="M4 20v-5h5"/>',
    certo: '<path d="M5 12.5l4.2 4.2L19 7"/>',
    errado: '<path d="M6 6l12 12M18 6L6 18"/>',
    play: '<path d="M7 5l12 7-12 7z"/>',
    pausa: '<path d="M8 5v14M16 5v14"/>',
    dado: '<rect x="4" y="4" width="16" height="16" rx="3"/><path d="M9 9v.1M15 15v.1M15 9v.1M9 15v.1M12 12v.1"/>'
  };
  G.icone = (nome, classe = '') =>
    `<svg class="ic ${classe}" viewBox="0 0 24 24" aria-hidden="true" focusable="false">${DESENHOS[nome] || DESENHOS.arquivo}</svg>`;

  // ---------- texto ----------
  G.esc = t => String(t ?? '').replace(/[&<>"']/g, c => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;' }[c]));
  G.semAcento = t => String(t ?? '').normalize('NFD').replace(/[̀-ͯ]/g, '').toLowerCase();
  G.embaralhar = lista => {
    const l = lista.slice();
    for (let i = l.length - 1; i > 0; i--) {
      const j = Math.floor(Math.random() * (i + 1));
      [l[i], l[j]] = [l[j], l[i]];
    }
    return l;
  };

  /** Trecho de código para a tela: em telas estreitas encurta o alinhamento dos comentários. */
  G.codigo = texto => esc(window.matchMedia('(max-width: 599px)').matches
    ? texto.replace(/(\S) {3,}(#|\/\/|\/\*)/g, '$1  $2') : texto);
  const esc = t => G.esc(t);

  // ---------- mapa x fichas ----------
  G.fichas = window.CONTEUDO || [];
  G.mapa = window.MAPA || [];
  G.fases = window.FASES || [];
  G.ficha = id => G.fichas.find(f => f.id === id);

  const exatos = new Map();
  const prefixos = [];
  G.fichas.forEach(f => f.caminhos.forEach(c => {
    if (c.endsWith('/**')) prefixos.push([c.slice(0, -2), f]);
    else exatos.set(c, f);
  }));
  prefixos.sort((a, b) => b[0].length - a[0].length);

  /** Ficha que explica este caminho, ou null ("a explicar"). */
  G.fichaDe = caminho => {
    if (exatos.has(caminho)) return exatos.get(caminho);
    const achado = prefixos.find(([p]) => caminho.startsWith(p));
    return achado ? achado[1] : null;
  };
  G.semFicha = () => G.mapa.filter(i => !G.fichaDe(i.caminho));

  /** Fichas de uma fase. A fase 8 usa as fichas citadas nos caminhos. */
  G.fichasDaFase = n => {
    if (n !== 8) return G.fichas.filter(f => f.fase === n);
    const ids = [...new Set((window.CAMINHOS || []).flatMap(c => c.passos.map(p => p.ficha)))];
    return ids.map(G.ficha).filter(Boolean);
  };

  // ---------- progresso (localStorage) ----------
  const CHAVE = 'atalaia-guia-v1';
  const vazio = () => ({ nome: '', vistas: [], quiz: {}, caminhos: [], banca: [] });
  let estado = vazio();
  try {
    const salvo = JSON.parse(localStorage.getItem(CHAVE) || 'null');
    if (salvo && typeof salvo === 'object') estado = Object.assign(vazio(), salvo);
  } catch (_) { /* navegador sem armazenamento: o progresso vale só nesta visita */ }
  G.estado = () => estado;
  G.salvar = () => {
    try { localStorage.setItem(CHAVE, JSON.stringify(estado)); } catch (_) { /* segue sem salvar */ }
    G.atualizarXp?.();
  };
  G.reiniciar = () => {
    estado = vazio();
    try { localStorage.removeItem(CHAVE); } catch (_) { /* nada a apagar */ }
    G.atualizarXp?.();
  };

  /** Marca um item uma única vez em uma lista do progresso e dá o aviso de XP. */
  G.marcar = (lista, id, xp) => {
    if (estado[lista].includes(id)) return;
    estado[lista].push(id);
    G.salvar();
    G.avisar(`+${xp} XP`);
  };

  const PONTOS = { vista: 5, acerto: 20, caminho: 30, banca: 5 };
  G.pontos = PONTOS;
  // O XP é sempre recalculado do que foi feito: repetir não soma duas vezes.
  G.xp = () => {
    const acertos = Object.values(estado.quiz).reduce((s, q) => s + (q.certas?.length || 0), 0);
    return estado.vistas.filter(G.ficha).length * PONTOS.vista + acertos * PONTOS.acerto +
      estado.caminhos.length * PONTOS.caminho + estado.banca.length * PONTOS.banca;
  };
  const NIVEIS = [[0, 'Visitante'], [150, 'Aprendiz'], [400, 'Operador'], [750, 'Especialista'], [1100, 'Sentinela']];
  G.nivel = () => {
    const xp = G.xp();
    let i = 0;
    while (i + 1 < NIVEIS.length && xp >= NIVEIS[i + 1][0]) i++;
    const proximo = NIVEIS[i + 1];
    return { numero: i + 1, nome: NIVEIS[i][1], xp, proximo: proximo ? proximo[0] : null, base: NIVEIS[i][0] };
  };

  G.melhorQuiz = n => estado.quiz[n]?.melhor || 0;
  G.temMedalha = n => G.melhorQuiz(n) >= 4;
  G.progressoDaFase = n => {
    const total = (window.QUIZ?.[n] || []).length || 1;
    let estudo;
    if (n === 8) estudo = estado.caminhos.length / ((window.CAMINHOS || []).length || 1);
    else {
      const f = G.fichasDaFase(n);
      estudo = f.length ? f.filter(x => estado.vistas.includes(x.id)).length / f.length : 0;
    }
    return Math.round(100 * (Math.min(1, estudo) + G.melhorQuiz(n) / total) / 2);
  };

  G.iniciais = nome => (nome || '').trim().split(/\s+/).slice(0, 2).map(p => p[0] || '').join('').toUpperCase() || '??';

  const caixa = document.getElementById('avisos');
  /** A caixa de avisos volta para a página antes de a janela trocar de conteúdo. */
  G.guardarAvisos = () => document.body.appendChild(caixa);
  G.avisar = texto => {
    // com a janela aberta, o aviso precisa estar dentro dela para aparecer por cima
    const janela = document.getElementById('janela');
    (janela.open ? janela : document.body).appendChild(caixa);
    const el = document.createElement('div');
    el.className = 'aviso';
    el.textContent = texto;
    caixa.appendChild(el);
    while (caixa.children.length > 1) caixa.firstElementChild.remove();   // um aviso por vez
    setTimeout(() => el.remove(), 2200);
  };

  G.barra = (valor, rotulo) =>
    `<span class="barra" role="progressbar" aria-valuemin="0" aria-valuemax="100" aria-valuenow="${valor}" aria-label="${G.esc(rotulo)}"><span style="width:${valor}%"></span></span>`;
})();
