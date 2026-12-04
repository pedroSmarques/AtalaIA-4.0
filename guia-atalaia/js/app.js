// app.js — menu, XP no topo e troca de telas pelo endereço (#/...).
(function () {
  const G = window.Guia;
  const { icone, esc } = G;
  const conteudo = document.getElementById('conteudo');
  const menu = document.getElementById('menu');
  const ITENS = [['inicio', 'Início', 'inicio'], ['banca', 'Banca', 'banca'], ['busca', 'Busca', 'busca'], ['glossario', 'Glossário', 'livro']];

  G.atualizarXp = () => {
    const n = G.nivel();
    document.getElementById('xpChip').innerHTML =
      `<span class="chip-avatar" aria-hidden="true">${esc(G.iniciais(G.estado().nome))}</span><span><b>${n.xp} XP</b><small>${esc(n.nome)}</small></span>`;
  };

  const rota = () => {
    const [tela = 'inicio', a, b] = location.hash.replace(/^#\/?/, '').split('/');
    return { tela: tela || 'inicio', a, b };
  };

  function desenhar() {
    const r = rota();
    G.pararCaminho();
    G.teclasDaTela = G.reposicionar = null;
    const atual = r.tela === 'fase' ? 'inicio' : r.tela;
    menu.innerHTML = ITENS.map(([id, nome, ic]) =>
      `<a href="#/${id}" ${id === atual ? 'aria-current="page"' : ''}>${icone(ic)}<span>${nome}</span></a>`).join('');
    if (r.tela === 'fase') G.telas.fase(conteudo, Number(r.a), r.b);
    else (G.telas[r.tela] || G.telas.inicio)(conteudo);
    G.atualizarXp();
  }

  /** Atualiza a tela atual sem perder a rolagem (usado ao fechar a janela). */
  G.redesenhar = () => {
    const y = window.scrollY;
    desenhar();
    window.scrollTo(0, y);
  };

  let anterior = rota();
  window.addEventListener('hashchange', () => {
    if (location.hash === '#conteudo') return;
    const nova = rota();
    const mesmaFase = nova.tela === 'fase' && anterior.tela === 'fase' && nova.a === anterior.a;
    anterior = nova;
    G.fecharJanela();
    const y = window.scrollY;
    desenhar();
    if (mesmaFase) {   // troca de aba: mantém a posição e o foco na aba
      window.scrollTo(0, y);
      conteudo.querySelector('.abas [aria-current]')?.focus({ preventScroll: true });
    } else {
      window.scrollTo(0, 0);
      conteudo.querySelector('h1')?.focus({ preventScroll: true });
    }
  });

  document.getElementById('pular').addEventListener('click', e => { e.preventDefault(); conteudo.focus(); });
  document.addEventListener('keydown', e => { if (!document.getElementById('janela').open) G.teclasDaTela?.(e); });
  window.addEventListener('resize', () => G.reposicionar?.());

  desenhar();
})();
