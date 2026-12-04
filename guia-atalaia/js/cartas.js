// cartas.js — mapa de pastas e a janela com o flashcard.
(function () {
  const G = window.Guia;
  const { esc, icone } = G;

  // ---------- janela ----------
  const janela = document.getElementById('janela');
  let origem = null;   // para devolver o foco ao fechar
  let teclas = null;

  G.abrirJanela = (html, aoTeclar) => {
    if (!janela.open) origem = document.activeElement;
    teclas = aoTeclar || null;
    G.guardarAvisos();
    janela.innerHTML = html;
    if (!janela.open) janela.showModal();
    janela.querySelectorAll('[data-fechar]').forEach(b => b.addEventListener('click', G.fecharJanela));
  };
  G.fecharJanela = () => janela.open && janela.close();
  janela.addEventListener('close', () => {
    G.guardarAvisos();
    janela.innerHTML = '';
    G.redesenhar?.();
    // a tela foi redesenhada: acha de novo o botão que abriu a janela
    const alvo = origem?.isConnected ? origem
      : origem?.dataset?.chave && document.querySelector(`[data-chave="${CSS.escape(origem.dataset.chave)}"]`);
    alvo?.focus({ preventScroll: true });
  });
  janela.addEventListener('click', e => { if (e.target === janela) G.fecharJanela(); });
  janela.addEventListener('keydown', e => teclas?.(e));

  const cabecalho = (rotulo, titulo) => `
    <header class="janela-topo">
      <div>
        <p class="rotulo">${esc(rotulo)}</p>
        <h2 id="janelaTitulo">${esc(titulo)}</h2>
      </div>
      <button type="button" class="btn-icone" data-fechar aria-label="Fechar">${icone('fechar')}</button>
    </header>`;

  const listaCaminhos = ficha => {
    const itens = G.mapa.filter(i => G.fichaDe(i.caminho) === ficha);
    if (!itens.length) return '';
    return `<details class="incluidos"><summary>Itens explicados por esta ficha (${itens.length})</summary>
      <ul>${itens.map(i => `<li><code>${esc(i.caminho)}</code></li>`).join('')}</ul></details>`;
  };

  /** Abre o flashcard de uma ficha. `lista` = fichas para navegar com anterior/próxima. */
  G.abrirFicha = (id, lista) => {
    const ficha = G.ficha(id);
    if (!ficha) return;
    lista = lista && lista.some(f => f.id === id) ? lista : G.fichasDaFase(ficha.fase);
    const i = lista.findIndex(f => f.id === id);
    const t = ficha.trecho;
    const html = `
      ${cabecalho(`Ficha ${i + 1} de ${lista.length} · ${ficha.camada}`, ficha.nome)}
      <div class="janela-corpo">
        <div class="virar" id="virar">
          <div class="virar-miolo">
            <section class="face frente">
              <span class="selo">${esc(ficha.camada)}</span>
              <h3>${esc(ficha.nome)}</h3>
              <p class="pergunta">${esc(ficha.pergunta)}</p>
              <p class="dica">Pense na resposta e vire a carta.</p>
            </section>
            <section class="face verso" inert aria-hidden="true">
              <span class="selo selo-verde">Resposta</span>
              <p class="explica">${esc(ficha.oque)}</p>
              <p class="analogia"><b>Analogia:</b> ${esc(ficha.analogia)}</p>
            </section>
          </div>
        </div>
        <button type="button" class="btn btn-primario btn-largo" id="btnVirar" aria-pressed="false">${icone('virar')}<span>Virar carta</span></button>
        <div class="detalhes" id="detalhes" hidden>
          <dl class="conversa">
            <div><dt>Camada do MVC</dt><dd>${esc(ficha.camada)}</dd></div>
            <div><dt>Entra de onde</dt><dd>${esc(ficha.entra)}</dd></div>
            <div><dt>Sai para onde</dt><dd>${esc(ficha.sai)}</dd></div>
          </dl>
          ${t ? `<figure class="codigo"><figcaption>Trecho real de <code>${esc(t.arquivo)}</code></figcaption><pre tabindex="0"><code>${G.codigo(t.codigo)}</code></pre></figure>` : ''}
          <div class="apagar"><h4>O que acontece se apagar isso</h4><p>${esc(ficha.apagar)}</p></div>
          ${listaCaminhos(ficha)}
        </div>
      </div>
      <footer class="janela-pe">
        <button type="button" class="btn" id="anterior" ${i === 0 ? 'disabled' : ''}>${icone('voltar')}<span>Anterior</span></button>
        <button type="button" class="btn" id="proxima" ${i === lista.length - 1 ? 'disabled' : ''}><span>Próxima</span>${icone('seta')}</button>
      </footer>`;

    const ir = passo => { const alvo = lista[i + passo]; if (alvo) { G.abrirFicha(alvo.id, lista); janela.querySelector('#btnVirar').focus(); } };
    G.abrirJanela(html, e => {
      if (e.target.closest('pre')) return;   // setas rolam o código
      if (e.key === 'ArrowRight') ir(1);
      if (e.key === 'ArrowLeft') ir(-1);
    });

    const carta = janela.querySelector('#virar');
    const botao = janela.querySelector('#btnVirar');
    const virar = () => {
      const virada = carta.classList.toggle('virada');
      botao.setAttribute('aria-pressed', virada);
      const [frente, verso] = carta.querySelectorAll('.face');
      [[frente, virada], [verso, !virada]].forEach(([face, escondida]) => {
        face.inert = escondida;
        face.setAttribute('aria-hidden', escondida);
      });
      if (virada) {
        janela.querySelector('#detalhes').hidden = false;
        G.marcar('vistas', ficha.id, G.pontos.vista);
      }
    };
    botao.addEventListener('click', virar);
    carta.addEventListener('click', virar);
    janela.querySelector('#anterior').addEventListener('click', () => ir(-1));
    janela.querySelector('#proxima').addEventListener('click', () => ir(1));
    janela.scrollTop = 0;
  };

  G.abrirSemFicha = caminho => {
    G.abrirJanela(`
      ${cabecalho('A explicar', caminho)}
      <div class="janela-corpo">
        <p>Este item apareceu no mapa, mas ainda não tem explicação.</p>
        <p>Para explicar, acrescente uma ficha em <code>guia-atalaia/dados/conteudo.js</code> com <code>caminhos: ["${esc(caminho)}"]</code>.</p>
      </div>`);
  };

  // ---------- mapa de pastas ----------
  const CORES = {
    app: '#f87171', docs: '#38bdf8', scripts: '#a3b3bf', src: '#4ade80', static: '#fbbf24', tests: '#2dd4bf',
    visao_computacional: '#a3b3bf', models: '#f87171', views: '#fb923c', controllers: '#fbbf24', migrations: '#f472b6',
    css: '#a78bfa', js: '#fbbf24', img: '#2dd4bf', pwa: '#60a5fa'
  };
  const CORES_ARQUIVO = { py: '#60a5fa', html: '#fb923c', css: '#a78bfa', js: '#fbbf24', md: '#38bdf8', bat: '#fb923c', yaml: '#fbbf24', sql: '#f472b6' };

  const nomeDe = c => c.replace(/\/$/, '').split('/').pop() + (c.endsWith('/') ? '/' : '');
  const paiDe = c => { const p = c.replace(/\/$/, '').split('/'); p.pop(); return p.length ? p.join('/') + '/' : ''; };

  /** Itens do mapa que aparecem na fase (os das fichas, os "a explicar" vizinhos e as pastas acima). */
  function itensDaFase(n) {
    if (n === 1) return G.mapa;   // visão geral: o projeto inteiro
    const fichas = new Set(G.fichasDaFase(n));
    const dentro = new Set(G.mapa.filter(i => fichas.has(G.fichaDe(i.caminho))).map(i => i.caminho));
    const pais = new Set([...dentro].map(paiDe).filter(Boolean));
    G.semFicha().forEach(i => { if (pais.has(paiDe(i.caminho))) dentro.add(i.caminho); });
    [...dentro].forEach(c => { for (let p = paiDe(c); p; p = paiDe(p)) dentro.add(p); });
    return G.mapa.filter(i => dentro.has(i.caminho));
  }

  const abertas = new Set();    // pastas que a pessoa abriu ou fechou à mão
  const fechadas = new Set();

  function linha(item, filhos, nivel, n) {
    const ficha = G.fichaDe(item.caminho);
    const nome = nomeDe(item.caminho);
    const cor = item.pasta ? (CORES[nome.slice(0, -1)] || '#a3b3bf') : (CORES_ARQUIVO[nome.split('.').pop()] || '#9aa6bd');
    const vista = ficha && G.estado().vistas.includes(ficha.id);
    const chave = `${n}:${item.caminho}`;
    const meus = filhos.get(item.caminho) || [];
    const padrao = n === 1 ? false : meus.length <= 14;
    const aberta = abertas.has(chave) || (padrao && !fechadas.has(chave));
    return `<li>
      <div class="no">
        ${item.pasta && meus.length
          ? `<button type="button" class="no-abrir" data-abrir="${esc(chave)}" data-chave="abrir:${esc(chave)}" aria-expanded="${aberta}" aria-label="${aberta ? 'Fechar' : 'Abrir'} pasta ${esc(nome)}">${icone('seta')}</button>`
          : '<span class="no-vao"></span>'}
        <button type="button" class="no-nome${ficha ? '' : ' sem'}" data-caminho="${esc(item.caminho)}" data-chave="${esc(chave)}">
          <span style="color:${cor}">${icone(item.pasta ? 'pasta' : 'arquivo')}</span>
          <span class="no-texto">${esc(nome)}</span>
          ${!ficha ? '<span class="etiqueta">a explicar</span>' : vista ? `<span class="visto" title="Ficha já estudada">${icone('certo')}<span class="so-leitor">estudada</span></span>` : ''}
        </button>
      </div>
      ${item.pasta && meus.length && aberta ? `<ul>${meus.map(f => linha(f, filhos, nivel + 1, n)).join('')}</ul>` : ''}
    </li>`;
  }

  G.desenharMapa = (alvo, n) => {
    const itens = itensDaFase(n);
    const filhos = new Map();
    itens.forEach(i => {
      const p = paiDe(i.caminho);
      if (!filhos.has(p)) filhos.set(p, []);
      filhos.get(p).push(i);
    });
    filhos.forEach(l => l.sort((a, b) => (b.pasta - a.pasta) || a.caminho.localeCompare(b.caminho)));
    const raiz = filhos.get('') || [];
    const pastas = raiz.filter(i => i.pasta);
    const soltos = raiz.filter(i => !i.pasta);
    const bloco = lista => `<ul class="arvore">${lista}</ul>`;
    alvo.innerHTML = `<div class="mapa">
      ${pastas.map(p => `<div class="bloco">${bloco(linha(p, filhos, 0, n))}</div>`).join('')}
      ${soltos.length ? `<div class="bloco"><p class="rotulo">Soltos na raiz do projeto</p>${bloco(soltos.map(a => linha(a, filhos, 0, n)).join(''))}</div>` : ''}
    </div>`;
    alvo.querySelectorAll('[data-abrir]').forEach(b => b.addEventListener('click', () => {
      const chave = b.dataset.abrir;
      const estava = b.getAttribute('aria-expanded') === 'true';
      (estava ? fechadas : abertas).add(chave);
      (estava ? abertas : fechadas).delete(chave);
      G.desenharMapa(alvo, n);
      alvo.querySelector(`[data-chave="${CSS.escape('abrir:' + chave)}"]`)?.focus();
    }));
    alvo.querySelectorAll('[data-caminho]').forEach(b => b.addEventListener('click', () => {
      const ficha = G.fichaDe(b.dataset.caminho);
      if (ficha) G.abrirFicha(ficha.id, n === 8 ? G.fichasDaFase(8) : null);
      else G.abrirSemFicha(b.dataset.caminho);
    }));
  };
})();
