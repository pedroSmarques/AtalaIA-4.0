// telas.js — início, fases (mapa, cartas, quiz), modo banca, busca e glossário.
(function () {
  const G = window.Guia;
  const { esc, icone, barra, semAcento } = G;
  const T = G.telas = {};

  // ---------- início ----------
  T.inicio = alvo => {
    const e = G.estado();
    const n = G.nivel();
    const geral = Math.round(G.fases.reduce((s, f) => s + G.progressoDaFase(f.n), 0) / G.fases.length);
    const medalhas = G.fases.filter(f => G.temMedalha(f.n)).length;
    const doNivel = n.proximo ? Math.round(100 * (n.xp - n.base) / (n.proximo - n.base)) : 100;
    alvo.innerHTML = `
      <section class="painel heroi">
        <div class="avatar" id="avatar" aria-hidden="true">${esc(G.iniciais(e.nome))}</div>
        <div class="heroi-texto">
          <p class="rotulo">Centro de inteligência operacional</p>
          <h1 tabindex="-1">Conheça o ATALAIA, pasta por pasta</h1>
          <label class="campo" for="nome">Seu nome
            <input id="nome" type="text" maxlength="40" autocomplete="off" placeholder="Como quer ser chamado" value="${esc(e.nome)}">
          </label>
        </div>
        <div class="numeros">
          <div><span class="numero">${n.xp}</span><span class="legenda">XP · nível ${n.numero}: ${esc(n.nome)}</span>${barra(doNivel, 'Progresso no nível')}
            <span class="legenda">${n.proximo ? `faltam ${n.proximo - n.xp} XP para o próximo nível` : 'nível máximo'}</span></div>
          <div><span class="numero">${geral}%</span><span class="legenda">do guia concluído</span>${barra(geral, 'Progresso geral')}</div>
          <div><span class="numero">${medalhas}/${G.fases.length}</span><span class="legenda">medalhas</span></div>
        </div>
      </section>

      <h2 class="titulo-secao">Fases</h2>
      <ol class="fases">
        ${G.fases.map(f => {
          const p = G.progressoDaFase(f.n);
          const m = G.temMedalha(f.n);
          return `<li><a class="fase-cartao${m ? ' concluida' : ''}" href="#/fase/${f.n}">
            <span class="fase-n">${String(f.n).padStart(2, '0')}</span>
            <span class="fase-icone">${icone(f.icone)}</span>
            <strong>${esc(f.titulo)}</strong>
            <span class="fase-resumo">${esc(f.resumo)}</span>
            <span class="fase-pe">${barra(p, `Progresso da fase ${f.n}`)}<span>${p}%</span></span>
            <span class="medalha${m ? ' ganha' : ''}">${icone('medalha')}<span>${m ? esc(f.medalha) : 'Medalha: 4 de 5 no quiz'}</span></span>
          </a></li>`;
        }).join('')}
      </ol>

      <section class="painel atalhos">
        <a class="btn btn-primario" href="#/banca">${icone('banca')}<span>Treinar para a banca</span></a>
        <a class="btn" href="#/busca">${icone('busca')}<span>Buscar um arquivo</span></a>
        <button type="button" class="btn btn-perigo" id="reiniciar">${icone('virar')}<span>Reiniciar progresso</span></button>
      </section>`;

    alvo.querySelector('#nome').addEventListener('input', ev => {
      G.estado().nome = ev.target.value;
      alvo.querySelector('#avatar').textContent = G.iniciais(ev.target.value);
      G.salvar();
    });
    alvo.querySelector('#reiniciar').addEventListener('click', () => {
      G.abrirJanela(`
        <header class="janela-topo"><div><p class="rotulo">Confirmação</p><h2 id="janelaTitulo">Reiniciar o progresso?</h2></div></header>
        <div class="janela-corpo"><p>Nome, XP, medalhas e fichas estudadas serão apagados deste navegador.</p></div>
        <footer class="janela-pe">
          <button type="button" class="btn" data-fechar autofocus><span>Cancelar</span></button>
          <button type="button" class="btn btn-perigo" id="confirmar"><span>Apagar tudo</span></button>
        </footer>`);
      document.getElementById('confirmar').addEventListener('click', () => { G.reiniciar(); G.fecharJanela(); });
    });
  };

  // ---------- fase ----------
  const DIAGRAMA = [
    ['v-login', 'Navegador', 'a pessoa clica'],
    ['pasta-app', 'Controller', 'rotas em app/'],
    ['pasta-dao', 'DAO', 'src/dao'],
    ['pasta-models', 'Model', 'src/models'],
    ['migrations', 'Banco', 'MySQL']
  ];
  function diagramaMvc() {
    const caixa = ([id, titulo, sub], extra = '') =>
      `<button type="button" class="mvc-caixa ${extra}" data-ficha="${id}" data-chave="mvc:${id}"><strong>${titulo}</strong><span>${sub}</span></button>`;
    return `<section class="painel">
      <h2 class="titulo-secao">O caminho no MVC</h2>
      <p class="suave">O pedido vai do navegador até o banco e volta. A resposta vira tela na View. Toque em uma caixa.</p>
      <div class="mvc">${DIAGRAMA.map(d => caixa(d)).join(`<span class="mvc-seta">${icone('seta')}</span>`)}</div>
      <div class="mvc-volta">${caixa(['pasta-views', 'View', 'o Controller entrega os dados e a View monta a tela'], 'mvc-view')}</div>
    </section>`;
  }

  function abaMapa(alvo, n) {
    const semFicha = G.semFicha().length;
    alvo.innerHTML = `${n === 1 ? diagramaMvc() : ''}
      <p class="suave">${n === 1 ? 'Projeto inteiro. Use a seta para abrir uma pasta e o nome para ver a ficha.' : 'Pastas e arquivos desta fase. Toque no nome para ver a ficha.'}
      ${n === 1 && semFicha ? ` <b>${semFicha} item(ns) a explicar.</b>` : ''}</p>
      <div id="arvore"></div>`;
    alvo.querySelectorAll('[data-ficha]').forEach(b => b.addEventListener('click', () => G.abrirFicha(b.dataset.ficha)));
    G.desenharMapa(alvo.querySelector('#arvore'), n);
  }

  function abaCartas(alvo, n) {
    const lista = G.fichasDaFase(n);
    const vistas = G.estado().vistas;
    alvo.innerHTML = `<p class="suave">${lista.filter(f => vistas.includes(f.id)).length} de ${lista.length} cartas estudadas. Cada carta nova vale ${G.pontos.vista} XP.</p>
      <ul class="cartas">${lista.map(f => `<li><button type="button" class="mini${vistas.includes(f.id) ? ' vista' : ''}" data-ficha="${f.id}" data-chave="carta:${f.id}">
        <span class="selo">${esc(f.camada)}</span><strong>${esc(f.nome)}</strong><span class="mini-pergunta">${esc(f.pergunta)}</span>
        ${vistas.includes(f.id) ? `<span class="visto">${icone('certo')}<span>estudada</span></span>` : ''}
      </button></li>`).join('')}</ul>`;
    alvo.querySelectorAll('[data-ficha]').forEach(b => b.addEventListener('click', () => G.abrirFicha(b.dataset.ficha, lista)));
  }

  // ---------- quiz ----------
  const rodadas = {};   // rodada em andamento por fase (não se perde ao trocar de aba)
  const novaRodada = n => ({
    i: 0, acertos: 0, escolha: null,
    ordem: window.QUIZ[n].map(q => G.embaralhar(q.opcoes.map((texto, k) => ({ texto, certa: k === 0 }))))
  });

  function abaQuiz(alvo, n) {
    const perguntas = window.QUIZ[n] || [];
    const r = rodadas[n] || (rodadas[n] = novaRodada(n));
    const fase = G.fases.find(f => f.n === n);

    if (r.i >= perguntas.length) {
      const m = G.temMedalha(n);
      alvo.innerHTML = `<section class="painel resultado">
        <span class="medalha grande${m ? ' ganha' : ''}">${icone('medalha')}</span>
        <h2 tabindex="-1" id="foco">Você acertou ${r.acertos} de ${perguntas.length}</h2>
        <p>${r.acertos >= 4 ? `Medalha conquistada: <b>${esc(fase.medalha)}</b>.` : m ? `Você já tem a medalha <b>${esc(fase.medalha)}</b>.` : 'Acerte pelo menos 4 para ganhar a medalha. Revise as cartas e tente de novo.'}</p>
        <div class="atalhos">
          <button type="button" class="btn" id="refazer">${icone('virar')}<span>Refazer quiz</span></button>
          <a class="btn btn-primario" href="${n < G.fases.length ? `#/fase/${n + 1}` : '#/banca'}"><span>${n < G.fases.length ? 'Próxima fase' : 'Ir para a banca'}</span>${icone('seta')}</a>
        </div></section>`;
      alvo.querySelector('#refazer').addEventListener('click', () => { rodadas[n] = novaRodada(n); abaQuiz(alvo, n); alvo.querySelector('#foco')?.focus(); });
      return;
    }

    const q = perguntas[r.i];
    const opcoes = r.ordem[r.i];
    const respondida = r.escolha !== null;
    const acertou = respondida && opcoes[r.escolha].certa;
    alvo.innerHTML = `<section class="painel quiz">
      <p class="rotulo">Pergunta ${r.i + 1} de ${perguntas.length}</p>
      ${barra(Math.round(100 * r.i / perguntas.length), 'Andamento do quiz')}
      <h2 tabindex="-1" id="foco">${esc(q.p)}</h2>
      <ul class="opcoes">${opcoes.map((o, k) => {
        const estado = !respondida ? '' : o.certa ? 'certa' : k === r.escolha ? 'errada' : 'apagada';
        return `<li><button type="button" class="opcao ${estado}" data-k="${k}" ${respondida ? 'disabled' : ''}>
          <span>${esc(o.texto)}</span>${estado === 'certa' ? `${icone('certo')}<span class="so-leitor">resposta certa</span>` : estado === 'errada' ? `${icone('errado')}<span class="so-leitor">sua resposta, errada</span>` : ''}</button></li>`;
      }).join('')}</ul>
      ${respondida ? `<div class="explicacao ${acertou ? 'ok' : 'nao'}" role="status"><b>${acertou ? 'Certo!' : 'Quase.'}</b> ${esc(q.porque)}</div>
        <button type="button" class="btn btn-primario btn-largo" id="seguir"><span>${r.i + 1 < perguntas.length ? 'Próxima pergunta' : 'Ver resultado'}</span>${icone('seta')}</button>` : ''}
    </section>`;

    alvo.querySelectorAll('.opcao').forEach(b => b.addEventListener('click', () => {
      r.escolha = Number(b.dataset.k);
      if (opcoes[r.escolha].certa) {
        r.acertos++;
        const e = G.estado();
        const reg = e.quiz[n] || (e.quiz[n] = { melhor: 0, certas: [] });
        if (!reg.certas.includes(r.i)) { reg.certas.push(r.i); G.avisar(`+${G.pontos.acerto} XP`); }
        G.salvar();
      }
      abaQuiz(alvo, n);
      alvo.querySelector('#seguir').focus();
    }));
    alvo.querySelector('#seguir')?.addEventListener('click', () => {
      r.i++;
      r.escolha = null;
      if (r.i >= perguntas.length) {
        const e = G.estado();
        const reg = e.quiz[n] || (e.quiz[n] = { melhor: 0, certas: [] });
        const antes = G.temMedalha(n);
        reg.melhor = Math.max(reg.melhor, r.acertos);
        G.salvar();
        if (!antes && G.temMedalha(n)) G.avisar(`Medalha: ${fase.medalha}`);
      }
      abaQuiz(alvo, n);
      alvo.querySelector('#foco')?.focus();
    });
  }

  T.fase = (alvo, n, aba) => {
    const fase = G.fases.find(f => f.n === n);
    if (!fase) { location.hash = '#/inicio'; return; }
    const abas = [...(n === 8 ? [['caminhos', 'Caminhos', 'rota']] : []), ['mapa', 'Mapa', 'mapa'], ['cartas', 'Cartas', 'virar'], ['quiz', 'Quiz', 'medalha']];
    if (!abas.some(a => a[0] === aba)) aba = abas[0][0];
    alvo.innerHTML = `
      <div class="fase-topo">
        <a class="btn-icone" href="#/inicio" aria-label="Voltar ao início">${icone('voltar')}</a>
        <div>
          <p class="rotulo">Fase ${n} de ${G.fases.length}</p>
          <h1 tabindex="-1">${esc(fase.titulo)}</h1>
          <p class="suave">${esc(fase.resumo)}</p>
        </div>
      </div>
      <nav class="abas" aria-label="Partes da fase">
        ${abas.map(([id, nome, ic]) => `<a href="#/fase/${n}/${id}" data-chave="aba:${id}" ${id === aba ? 'aria-current="page"' : ''}>${icone(ic)}<span>${nome}</span></a>`).join('')}
      </nav>
      <div id="aba"></div>`;
    const caixa = alvo.querySelector('#aba');
    ({ mapa: abaMapa, cartas: abaCartas, quiz: abaQuiz, caminhos: G.abaCaminhos })[aba](caixa, n);
  };

  // ---------- modo banca ----------
  let sorteada = null;
  let mostrarResposta = false;
  const abertasBanca = new Set();

  T.banca = alvo => {
    const lista = window.BANCA;
    if (sorteada === null) sorteada = Math.floor(Math.random() * lista.length);
    const q = lista[sorteada];
    const temas = [...new Set(lista.map(x => x.tema))];
    alvo.innerHTML = `
      <div class="fase-topo"><a class="btn-icone" href="#/inicio" aria-label="Voltar ao início">${icone('voltar')}</a>
        <div><p class="rotulo">Modo banca</p><h1 tabindex="-1">E se o professor perguntar?</h1>
        <p class="suave">Responda em voz alta e só depois veja a resposta modelo. ${G.estado().banca.length} de ${lista.length} estudadas.</p></div></div>
      <section class="painel treino">
        <span class="selo">${esc(q.tema)}</span>
        <h2>${esc(q.p)}</h2>
        ${mostrarResposta ? `<p class="resposta" role="status">${esc(q.r)}</p>` : ''}
        <div class="atalhos">
          ${mostrarResposta ? '' : `<button type="button" class="btn btn-primario" id="revelar" data-chave="revelar"><span>Ver resposta modelo</span></button>`}
          <button type="button" class="btn" id="sortear" data-chave="sortear">${icone('dado')}<span>Sortear outra</span></button>
        </div>
      </section>
      ${temas.map(t => `<h2 class="titulo-secao">${esc(t)}</h2>
        ${lista.map((x, k) => x.tema !== t ? '' : `<details class="questao" data-k="${k}" ${abertasBanca.has(k) ? 'open' : ''}>
          <summary><span>${esc(x.p)}</span>${G.estado().banca.includes(x.p) ? `<span class="visto">${icone('certo')}<span class="so-leitor">estudada</span></span>` : ''}</summary>
          <p>${esc(x.r)}</p></details>`).join('')}`).join('')}`;
    alvo.querySelector('#revelar')?.addEventListener('click', () => {
      mostrarResposta = true;
      G.marcar('banca', q.p, G.pontos.banca);
      T.banca(alvo);
      alvo.querySelector('#sortear').focus();
    });
    alvo.querySelector('#sortear').addEventListener('click', () => {
      let novo = sorteada;
      while (lista.length > 1 && novo === sorteada) novo = Math.floor(Math.random() * lista.length);
      sorteada = novo;
      mostrarResposta = false;
      T.banca(alvo);
      alvo.querySelector('#revelar').focus();
    });
    alvo.querySelectorAll('details.questao').forEach(d => d.addEventListener('toggle', () => {
      const k = Number(d.dataset.k);
      if (d.open) { abertasBanca.add(k); G.marcar('banca', lista[k].p, G.pontos.banca); }
      else abertasBanca.delete(k);
    }));
  };

  // ---------- busca ----------
  let termoBusca = '';
  T.busca = alvo => {
    alvo.innerHTML = `
      <div class="fase-topo"><a class="btn-icone" href="#/inicio" aria-label="Voltar ao início">${icone('voltar')}</a>
        <div><p class="rotulo">Busca</p><h1 tabindex="-1">Encontre um arquivo</h1></div></div>
      <label class="campo" for="termo">Nome do arquivo, pasta ou assunto
        <input id="termo" type="search" autocomplete="off" placeholder="ex.: push, login, incidente.py" value="${esc(termoBusca)}"></label>
      <p class="suave" id="contagem" role="status"></p>
      <ul class="resultados" id="resultados"></ul>`;
    const campo = alvo.querySelector('#termo');
    const filtrar = () => {
      termoBusca = campo.value;
      const t = semAcento(termoBusca.trim());
      const itens = G.mapa.map(i => {
        const f = G.fichaDe(i.caminho);
        const nome = semAcento(i.caminho);
        const texto = f ? semAcento(`${f.nome} ${f.pergunta} ${f.oque} ${f.camada}`) : '';
        const peso = !t ? (i.pasta ? 0 : 1) : nome.includes(t) ? 2 : texto.includes(t) ? 1 : 0;
        return { i, f, peso };
      }).filter(x => x.peso > 0).sort((a, b) => b.peso - a.peso || a.i.caminho.localeCompare(b.i.caminho));
      const mostrados = itens.slice(0, 60);
      alvo.querySelector('#contagem').textContent = itens.length
        ? `${itens.length} resultado(s)${itens.length > mostrados.length ? `, mostrando ${mostrados.length}. Digite mais para filtrar.` : ''}`
        : 'Nada encontrado.';
      alvo.querySelector('#resultados').innerHTML = mostrados.map(({ i, f }) => `<li>
        <button type="button" data-caminho="${esc(i.caminho)}" data-chave="busca:${esc(i.caminho)}">
          ${icone(i.pasta ? 'pasta' : 'arquivo')}
          <span class="res-texto"><code>${esc(i.caminho)}</code><span>${f ? `Fase ${f.fase} · ${esc(f.nome)}` : 'a explicar'}</span></span>
        </button></li>`).join('');
      alvo.querySelectorAll('[data-caminho]').forEach(b => b.addEventListener('click', () => {
        const f = G.fichaDe(b.dataset.caminho);
        if (f) G.abrirFicha(f.id); else G.abrirSemFicha(b.dataset.caminho);
      }));
    };
    campo.addEventListener('input', filtrar);
    filtrar();
  };

  // ---------- glossário ----------
  T.glossario = alvo => {
    const termos = window.GLOSSARIO.slice().sort((a, b) => a.t.localeCompare(b.t, 'pt-BR'));
    alvo.innerHTML = `
      <div class="fase-topo"><a class="btn-icone" href="#/inicio" aria-label="Voltar ao início">${icone('voltar')}</a>
        <div><p class="rotulo">Glossário</p><h1 tabindex="-1">Palavras difíceis, em português claro</h1></div></div>
      <label class="campo" for="filtro">Procurar termo<input id="filtro" type="search" autocomplete="off" placeholder="ex.: JWT"></label>
      <p class="suave" id="contagem" role="status"></p>
      <dl class="glossario" id="lista"></dl>`;
    const campo = alvo.querySelector('#filtro');
    const filtrar = () => {
      const t = semAcento(campo.value.trim());
      const achados = termos.filter(x => !t || semAcento(`${x.t} ${x.d}`).includes(t));
      alvo.querySelector('#contagem').textContent = `${achados.length} termo(s)`;
      alvo.querySelector('#lista').innerHTML = achados.map(x => `<div><dt>${esc(x.t)}</dt><dd>${esc(x.d)}</dd></div>`).join('');
    };
    campo.addEventListener('input', filtrar);
    filtrar();
  };
})();
