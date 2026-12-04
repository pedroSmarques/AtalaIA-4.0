// requisicao.js — fase 8: acompanha um pedido passo a passo, destacando cada arquivo.
(function () {
  const G = window.Guia;
  const { esc, icone, barra } = G;

  let atual = 0;     // caminho escolhido
  let passo = 0;
  let relogio = null;

  G.pararCaminho = () => { clearInterval(relogio); relogio = null; };

  G.abaCaminhos = alvo => {
    const caminhos = window.CAMINHOS;
    alvo.innerHTML = `
      <div class="escolha" role="group" aria-label="Escolha um caminho">
        ${caminhos.map((c, k) => `<button type="button" data-c="${k}" aria-pressed="${k === atual}">
          <strong>${esc(c.titulo)}</strong><span>${esc(c.resumo)}</span>
          <span class="visto" data-feito="${k}" ${G.estado().caminhos.includes(c.id) ? '' : 'hidden'}>${icone('certo')}<span>percorrido</span></span></button>`).join('')}
      </div>
      <div class="viagem">
        <section class="painel passo" aria-live="polite">
          <div id="detalhe"></div>
          <div class="controles">
            <button type="button" class="btn" id="voltar">${icone('voltar')}<span>Voltar</span></button>
            <button type="button" class="btn" id="auto" aria-pressed="false"></button>
            <button type="button" class="btn btn-primario" id="avancar"><span>Avançar</span>${icone('seta')}</button>
          </div>
        </section>
        <div class="trilha-caixa"><ol class="trilha" id="trilha"></ol><span class="pacote" id="pacote" aria-hidden="true"></span></div>
      </div>`;

    const trilha = alvo.querySelector('#trilha');
    const botaoAuto = alvo.querySelector('#auto');
    const rotuloAuto = () => {
      botaoAuto.innerHTML = relogio ? `${icone('pausa')}<span>Pausar</span>` : `${icone('play')}<span>Reproduzir</span>`;
      botaoAuto.setAttribute('aria-pressed', !!relogio);
    };

    const montarTrilha = () => {
      trilha.innerHTML = caminhos[atual].passos.map((p, k) => `<li><button type="button" data-p="${k}">
        <span class="bola">${k + 1}</span><span class="trilha-texto"><strong>${esc(p.titulo)}</strong><code>${esc(p.arquivo)}</code></span></button></li>`).join('');
      trilha.querySelectorAll('[data-p]').forEach(b => b.addEventListener('click', () => { G.pararCaminho(); ir(Number(b.dataset.p)); }));
    };

    const posicionarPacote = () => {
      const bola = trilha.querySelectorAll('.bola')[passo];
      const pacote = alvo.querySelector('#pacote');
      if (!bola || !pacote) return;
      const base = pacote.parentElement.getBoundingClientRect();
      const r = bola.getBoundingClientRect();
      pacote.style.transform = `translate(${r.left - base.left}px, ${r.top - base.top}px)`;
    };

    function ir(novo) {
      const c = caminhos[atual];
      passo = Math.max(0, Math.min(c.passos.length - 1, novo));
      const p = c.passos[passo];
      const ficha = G.ficha(p.ficha);
      const t = ficha?.trecho?.arquivo === p.arquivo ? ficha.trecho : null;
      const fim = passo === c.passos.length - 1;
      alvo.querySelector('#detalhe').innerHTML = `
        <p class="rotulo">Passo ${passo + 1} de ${c.passos.length}</p>
        ${barra(Math.round(100 * (passo + 1) / c.passos.length), 'Andamento do caminho')}
        <h2>${esc(p.titulo)}</h2>
        <p class="arquivo-atual">${icone('arquivo')}<code>${esc(p.arquivo)}</code></p>
        <p>${esc(p.texto)}</p>
        ${t ? `<figure class="codigo"><pre tabindex="0"><code>${G.codigo(t.codigo)}</code></pre></figure>` : ''}
        ${ficha ? `<button type="button" class="btn" id="verFicha" data-chave="verFicha">${icone('virar')}<span>Abrir a ficha</span></button>` : ''}
        ${fim ? '<p class="fim">Fim do caminho. Escolha outro ou faça o quiz.</p>' : ''}`;
      alvo.querySelector('#verFicha')?.addEventListener('click', () => { G.pararCaminho(); rotuloAuto(); G.abrirFicha(p.ficha, G.fichasDaFase(8)); });
      trilha.querySelectorAll('li').forEach((li, k) => {
        li.className = k === passo ? 'agora' : k < passo ? 'feito' : '';
        const b = li.firstElementChild;
        if (k === passo) b.setAttribute('aria-current', 'step'); else b.removeAttribute('aria-current');
      });
      alvo.querySelector('#voltar').disabled = passo === 0;
      alvo.querySelector('#avancar').disabled = fim;
      posicionarPacote();
      if (fim) {
        G.pararCaminho();
        G.marcar('caminhos', c.id, G.pontos.caminho);
        alvo.querySelector(`[data-feito="${atual}"]`).hidden = false;
      }
      rotuloAuto();
    }

    alvo.querySelectorAll('[data-c]').forEach(b => b.addEventListener('click', () => {
      G.pararCaminho();
      atual = Number(b.dataset.c);
      passo = 0;
      alvo.querySelectorAll('[data-c]').forEach(x => x.setAttribute('aria-pressed', x === b));
      montarTrilha();
      ir(0);
    }));
    alvo.querySelector('#voltar').addEventListener('click', () => { G.pararCaminho(); ir(passo - 1); });
    alvo.querySelector('#avancar').addEventListener('click', () => { G.pararCaminho(); ir(passo + 1); });
    botaoAuto.addEventListener('click', () => {
      if (relogio) { G.pararCaminho(); rotuloAuto(); return; }
      if (passo === caminhos[atual].passos.length - 1) ir(0);
      relogio = setInterval(() => { if (!document.getElementById('janela').open) ir(passo + 1); }, 4000);
      rotuloAuto();
    });

    G.teclasDaTela = e => {
      if (e.target.closest('input, pre')) return;
      if (e.key === 'ArrowRight') { G.pararCaminho(); ir(passo + 1); }
      if (e.key === 'ArrowLeft') { G.pararCaminho(); ir(passo - 1); }
    };
    G.reposicionar = posicionarPacote;

    montarTrilha();
    ir(passo);
    requestAnimationFrame(posicionarPacote);
    document.fonts?.ready.then(posicionarPacote);
  };
})();
