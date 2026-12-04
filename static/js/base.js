// base.js — funções compartilhadas por todas as páginas da aplicação
// Camada MVC: View (roda no navegador).

// Atualiza o elemento #dataAtual com a data de hoje formatada
function atualizarData() {
  const el = document.getElementById('dataAtual');
  if (!el) return;
  const hoje = new Date();
  const texto = hoje.toLocaleDateString('pt-BR', {
    weekday: 'long',
    day: 'numeric',
    month: 'long',
    year: 'numeric',
  });
  el.textContent = texto.charAt(0).toUpperCase() + texto.slice(1);
}

// Toggle do painel de notificações
function initNotificacoes() {
  const btn = document.getElementById('btnNotif');
  const painel = document.getElementById('notifPainel');
  if (!btn || !painel) return;

  btn.addEventListener('click', (e) => {
    e.stopPropagation();
    const aberto = painel.classList.toggle('aberto');
    btn.setAttribute('aria-expanded', String(aberto));
  });

  document.addEventListener('click', (e) => {
    if (!painel.contains(e.target) && e.target !== btn) {
      painel.classList.remove('aberto');
      btn.setAttribute('aria-expanded', 'false');
    }
  });

  document.addEventListener('keydown', (e) => {
    if (e.key === 'Escape' && painel.classList.contains('aberto')) {
      painel.classList.remove('aberto');
      btn.setAttribute('aria-expanded', 'false');
      btn.focus();
    }
  });
}

// Banner e card de notificações push: static/js/push.js

// Filtros de tabela genéricos (data-filtro / data-status)
function initFiltros() {
  document.querySelectorAll('.filtros').forEach((grupo) => {
    const botoes = grupo.querySelectorAll('.filtro');
    botoes.forEach((btn) => {
      btn.addEventListener('click', () => {
        botoes.forEach((b) => b.classList.remove('ativo'));
        btn.classList.add('ativo');
        const filtro = btn.dataset.filtro;
        document.querySelectorAll('.linha[data-status]').forEach((linha) => {
          const mostrar = filtro === 'todos' || linha.dataset.status === filtro;
          linha.classList.toggle('oculto', !mostrar);
        });
      });
    });
  });
}

// ---------------------------------------------------------------
// Modais: data-modal-open="id" abre, data-modal-close / Esc / clique fora fecham.
// Foco vai para o primeiro campo, fica preso no modal e volta ao botão que abriu.
// ---------------------------------------------------------------
let _modalAberto = null;
let _modalOrigem = null;

function abrirModal(id, origem) {
  const overlay = typeof id === 'string' ? document.getElementById(id) : id;
  if (!overlay) return;
  _modalOrigem = origem || document.activeElement;
  _modalAberto = overlay;
  overlay.classList.add('aberto');
  overlay.setAttribute('aria-hidden', 'false');
  document.documentElement.classList.add('modal-aberto');
  requestAnimationFrame(() => {
    const alvo =
      overlay.querySelector('input:not([type=hidden]):not([type=radio]), select, textarea') ||
      overlay.querySelector('button, a[href]');
    alvo?.focus();
  });
}

function fecharModal(overlay = _modalAberto) {
  if (!overlay) return;
  overlay.classList.remove('aberto');
  overlay.setAttribute('aria-hidden', 'true');
  document.documentElement.classList.remove('modal-aberto');
  // limpa o formulário e os erros para a próxima abertura
  overlay.querySelectorAll('form').forEach(limparFormulario);
  if (_modalAberto === overlay) {
    _modalAberto = null;
    _modalOrigem?.focus?.();
    _modalOrigem = null;
  }
}

function initModais() {
  document.querySelectorAll('[data-modal-open]').forEach((btn) => {
    btn.addEventListener('click', () => abrirModal(btn.dataset.modalOpen, btn));
  });

  document.querySelectorAll('[data-modal-close]').forEach((btn) => {
    btn.addEventListener('click', () => fecharModal(btn.closest('.modal-overlay')));
  });

  // clique fora (no fundo escurecido) fecha
  document.querySelectorAll('.modal-overlay').forEach((overlay) => {
    overlay.addEventListener('mousedown', (e) => {
      if (e.target === overlay) fecharModal(overlay);
    });
  });

  document.addEventListener('keydown', (e) => {
    if (!_modalAberto) return;
    if (e.key === 'Escape') {
      e.preventDefault();
      fecharModal();
      return;
    }
    if (e.key !== 'Tab') return;
    const lista = [
      ..._modalAberto.querySelectorAll(
        'a[href], button:not([disabled]), input:not([type=hidden]):not([disabled]), select:not([disabled]), textarea:not([disabled])'
      ),
    ].filter((el) => el.offsetParent !== null || el.type === 'radio');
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
  });
}

// ---------------------------------------------------------------
// Formulários: validação com mensagem embaixo do campo, máscara de CPF,
// mostrar/ocultar senha e botão "carregando" ao enviar.
// ---------------------------------------------------------------
function mensagemDoCampo(el) {
  const v = el.validity;
  if (v.valueMissing) return el.dataset.msgObrigatorio || 'Preencha este campo.';
  if (v.typeMismatch)
    return el.type === 'email' ? 'Informe um e-mail válido, como nome@empresa.com.' : 'Valor inválido.';
  if (v.tooShort) return `Use pelo menos ${el.minLength} caracteres.`;
  if (v.patternMismatch) return el.dataset.msg || 'Formato inválido.';
  if (v.rangeUnderflow || v.rangeOverflow) return `Informe um valor entre ${el.min} e ${el.max}.`;
  if (v.badInput) return 'Valor inválido.';
  return el.validationMessage || 'Valor inválido.';
}

function mostrarErro(el, texto) {
  const campo = el.closest('.campo') || el.parentElement;
  campo.classList.add('campo-erro');
  let msg = campo.querySelector('.msg-erro');
  if (!msg) {
    msg = document.createElement('p');
    msg.className = 'msg-erro';
    msg.id = `${el.id || el.name}Erro`;
    campo.appendChild(msg);
  }
  msg.textContent = texto || mensagemDoCampo(el);
  el.setAttribute('aria-invalid', 'true');
  const ids = (el.getAttribute('aria-describedby') || '').split(' ').filter((i) => i && i !== msg.id);
  el.setAttribute('aria-describedby', [...ids, msg.id].join(' '));
}

function limparErro(el) {
  const campo = el.closest('.campo') || el.parentElement;
  campo.classList.remove('campo-erro');
  const msg = campo.querySelector('.msg-erro');
  if (msg) {
    const ids = (el.getAttribute('aria-describedby') || '').split(' ').filter((i) => i && i !== msg.id);
    ids.length ? el.setAttribute('aria-describedby', ids.join(' ')) : el.removeAttribute('aria-describedby');
    msg.remove();
  }
  el.removeAttribute('aria-invalid');
}

function limparFormulario(form) {
  form.reset();
  form.querySelectorAll('.campo-erro').forEach((c) => c.classList.remove('campo-erro'));
  form.querySelectorAll('.msg-erro').forEach((m) => m.remove());
  form.querySelectorAll('[aria-invalid]').forEach((el) => el.removeAttribute('aria-invalid'));
  form.querySelectorAll('.input-toggle').forEach((t) => definirSenhaVisivel(t, false));
  form.querySelectorAll('.btn.carregando').forEach((b) => {
    b.classList.remove('carregando');
    b.removeAttribute('aria-busy');
  });
  delete form.dataset.enviando;
}

function aplicarMascaraCpf(el) {
  const d = el.value.replace(/\D/g, '').slice(0, 11);
  let r = d;
  if (d.length > 9) r = `${d.slice(0, 3)}.${d.slice(3, 6)}.${d.slice(6, 9)}-${d.slice(9)}`;
  else if (d.length > 6) r = `${d.slice(0, 3)}.${d.slice(3, 6)}.${d.slice(6)}`;
  else if (d.length > 3) r = `${d.slice(0, 3)}.${d.slice(3)}`;
  el.value = r;
}

function definirSenhaVisivel(botao, visivel) {
  const input = botao.closest('.input-icone')?.querySelector('input');
  if (!input) return;
  input.type = visivel ? 'text' : 'password';
  botao.setAttribute('aria-pressed', String(visivel));
  botao.setAttribute('aria-label', visivel ? 'Ocultar senha' : 'Mostrar senha');
}

function initFormularios() {
  // máscara do CPF (digita só números; o campo formata)
  document.querySelectorAll('input[data-mascara="cpf"]').forEach((el) => {
    el.addEventListener('input', () => aplicarMascaraCpf(el));
  });

  // mostrar/ocultar senha
  document.querySelectorAll('[data-mostrar-senha]').forEach((botao) => {
    botao.addEventListener('click', () => definirSenhaVisivel(botao, botao.getAttribute('aria-pressed') !== 'true'));
  });

  document.querySelectorAll('form[data-validar]').forEach((form) => {
    // some o erro quando a pessoa volta a digitar
    form.addEventListener('input', (e) => {
      if (e.target.matches('input, select, textarea')) limparErro(e.target);
    });
    form.addEventListener('change', (e) => {
      if (e.target.matches('select')) limparErro(e.target);
    });

    form.addEventListener('submit', (e) => {
      if (form.dataset.enviando) {
        e.preventDefault();
        return;
      }
      const invalidos = [...form.elements].filter((el) => el.willValidate && !el.checkValidity());
      form.querySelectorAll('.campo-erro').forEach((c) => c.classList.remove('campo-erro'));
      form.querySelectorAll('.msg-erro').forEach((m) => m.remove());
      if (invalidos.length) {
        e.preventDefault();
        invalidos.forEach((el) => mostrarErro(el));
        invalidos[0].focus();
        return;
      }
      // válido: botão de envio fica "carregando" (o valor do botão ainda é enviado)
      const enviar = e.submitter || form.querySelector('button[type=submit]');
      form.dataset.enviando = '1';
      if (enviar) {
        enviar.classList.add('carregando');
        enviar.setAttribute('aria-busy', 'true');
      }
    });
  });

  // se a página voltar do histórico com o botão preso em "carregando", libera
  window.addEventListener('pageshow', (e) => {
    if (e.persisted)
      document.querySelectorAll('form[data-validar]').forEach((f) => {
        delete f.dataset.enviando;
        f.querySelectorAll('.btn.carregando').forEach((b) => {
          b.classList.remove('carregando');
          b.removeAttribute('aria-busy');
        });
      });
  });
}

// Navegação: painel "Mais" (celular/tablet) e menu do avatar (Sair)
function initNavegacao() {
  const btn = document.getElementById('btnMais');
  const painel = document.getElementById('painelMais');
  const fundo = document.getElementById('maisFundo');
  if (btn && painel && fundo) {
    const principal = document.querySelector('.principal');
    const desktop = window.matchMedia('(min-width: 1024px)');
    const aberto = () => btn.getAttribute('aria-expanded') === 'true';

    // elementos que recebem foco dentro do painel (+ o botão que o controla)
    const focaveis = () => [...painel.querySelectorAll('a[href], button:not([disabled])'), btn];

    function abrir() {
      painel.classList.add('aberto');
      fundo.classList.add('aberto');
      document.documentElement.classList.add('mais-aberto');
      btn.setAttribute('aria-expanded', 'true');
      if (principal) principal.inert = true; // conteúdo de trás fica fora do alcance
      requestAnimationFrame(() => painel.querySelector('a[href], button')?.focus());
    }

    function fechar(devolverFoco = true) {
      if (!aberto()) return;
      painel.classList.remove('aberto');
      fundo.classList.remove('aberto');
      document.documentElement.classList.remove('mais-aberto');
      btn.setAttribute('aria-expanded', 'false');
      if (principal) principal.inert = false;
      if (devolverFoco) btn.focus();
    }

    btn.addEventListener('click', () => (aberto() ? fechar() : abrir()));
    fundo.addEventListener('click', () => fechar());
    // ao navegar (clicar num link do painel ou voltar pelo histórico) o painel fecha
    painel.querySelectorAll('a[href]').forEach((a) => a.addEventListener('click', () => fechar(false)));
    window.addEventListener('pageshow', () => fechar(false));
    desktop.addEventListener('change', (e) => {
      if (e.matches) fechar(false);
    });

    document.addEventListener('keydown', (e) => {
      if (!aberto()) return;
      if (e.key === 'Escape') {
        e.preventDefault();
        fechar();
        return;
      }
      if (e.key !== 'Tab') return;
      // foco preso: Tab circula só entre os itens do painel e o botão que o controla
      e.preventDefault();
      const lista = focaveis();
      const i = lista.indexOf(document.activeElement);
      const prox = e.shiftKey ? (i <= 0 ? lista.length - 1 : i - 1) : (i + 1) % lista.length;
      lista[prox].focus();
    });
  }

  const avatar = document.getElementById('btnAvatar');
  const opcoes = document.getElementById('menuAvatar');
  if (avatar && opcoes) {
    const definirAvatar = (aberto) => {
      opcoes.classList.toggle('aberto', aberto);
      avatar.setAttribute('aria-expanded', String(aberto));
    };
    avatar.addEventListener('click', (e) => {
      e.stopPropagation();
      definirAvatar(avatar.getAttribute('aria-expanded') !== 'true');
    });
    document.addEventListener('click', (e) => {
      if (!opcoes.contains(e.target)) definirAvatar(false);
    });
    document.addEventListener('keydown', (e) => {
      if (e.key === 'Escape' && opcoes.classList.contains('aberto')) {
        definirAvatar(false);
        avatar.focus();
      }
    });
  }
}

// ---------------------------------------------------------------
// Avatares: se a foto não carregar, some e ficam as iniciais.
// ---------------------------------------------------------------
function initAvatares() {
  const terminou = (img) => img.closest('.av')?.classList.remove('skeleton');
  // "error" e "load" de <img> não borbulham: ouvimos na fase de captura
  document.addEventListener(
    'error',
    (e) => {
      if (e.target.matches?.('img.av-img')) {
        terminou(e.target);
        e.target.remove();
      }
    },
    true
  );
  document.addEventListener(
    'load',
    (e) => {
      if (e.target.matches?.('img.av-img')) terminou(e.target);
    },
    true
  );
  document.querySelectorAll('img.av-img').forEach((img) => {
    if (!img.complete) return;
    if (img.naturalWidth === 0) img.remove();
    terminou(img);
  });
}

// ---------------------------------------------------------------
// Detalhes de interface: números que contam, ondulação nos botões e dicas (tooltip).
// Tudo respeita prefers-reduced-motion; o conteúdo final já está no HTML.
// ---------------------------------------------------------------
const reduzMovimento = () => window.matchMedia('(prefers-reduced-motion: reduce)').matches;

// .card-valor com número inteiro (ex.: "12" ou "94%") conta de 0 até o valor ao carregar
function initContadores() {
  if (reduzMovimento()) return;
  document.querySelectorAll('.card-valor').forEach((el) => {
    const m = /^(\d+)(\D*)$/.exec(el.textContent.trim());
    if (!m || Number(m[1]) === 0) return;
    const alvo = Number(m[1]),
      sufixo = m[2];
    const duracao = Math.min(900, 400 + alvo * 12);
    const inicio = performance.now();
    el.setAttribute('aria-label', `${alvo}${sufixo}`); // leitores de tela leem só o valor final
    const passo = (agora) => {
      const t = Math.min(1, (agora - inicio) / duracao);
      const suave = 1 - Math.pow(1 - t, 3); // desacelera no final
      el.textContent = Math.round(alvo * suave) + sufixo;
      if (t < 1) requestAnimationFrame(passo);
    };
    requestAnimationFrame(passo);
  });
}

// ondulação no ponto do toque/clique dos botões
function initOndulacao() {
  document.addEventListener('pointerdown', (e) => {
    const btn = e.target.closest?.('.btn');
    if (!btn || btn.disabled || btn.classList.contains('carregando') || reduzMovimento()) return;
    const r = btn.getBoundingClientRect();
    const d = Math.max(r.width, r.height) * 2;
    const onda = document.createElement('span');
    onda.className = 'ripple';
    onda.style.cssText = `width:${d}px;height:${d}px;left:${e.clientX - r.left - d / 2}px;top:${e.clientY - r.top - d / 2}px`;
    btn.appendChild(onda);
    onda.addEventListener('animationend', () => onda.remove());
    setTimeout(() => onda.remove(), 800);
  });
}

// dicas: um único balão flutuante (não é cortado por tabelas com rolagem).
// Usa o title/aria-label de botões só com ícone; no toque aparece ao focar.
function initTooltips() {
  document.querySelectorAll('.seta, .btn-icone').forEach((el) => {
    const texto = el.getAttribute('title') || el.getAttribute('aria-label');
    if (!texto) return;
    el.dataset.tooltip = texto;
    el.removeAttribute('title'); // evita a dica nativa duplicada
  });
  const balao = document.createElement('div');
  balao.className = 'tooltip';
  balao.setAttribute('role', 'tooltip');
  document.body.appendChild(balao);

  const esconder = () => balao.classList.remove('visivel');
  const mostrar = (el) => {
    balao.textContent = el.dataset.tooltip;
    const r = el.getBoundingClientRect();
    balao.style.left = '0px';
    balao.style.top = '0px';
    const b = balao.getBoundingClientRect();
    let x = r.left + r.width / 2 - b.width / 2;
    x = Math.max(8, Math.min(x, window.innerWidth - b.width - 8));
    let y = r.bottom + 8;
    if (y + b.height > window.innerHeight - 8) y = r.top - b.height - 8; // sem espaço embaixo: sobe
    balao.style.left = `${x}px`;
    balao.style.top = `${y}px`;
    balao.classList.add('visivel');
  };
  const alvo = (e) => e.target.closest?.('[data-tooltip]');
  const comMouse = window.matchMedia('(hover: hover)').matches;
  if (comMouse) {
    document.addEventListener('mouseover', (e) => {
      const el = alvo(e);
      if (el) mostrar(el);
    });
    document.addEventListener('mouseout', (e) => {
      if (alvo(e)) esconder();
    });
  }
  document.addEventListener('focusin', (e) => {
    const el = alvo(e);
    if (el && e.target.matches(':focus-visible')) mostrar(el);
  });
  document.addEventListener('focusout', esconder);
  document.addEventListener('keydown', (e) => {
    if (e.key === 'Escape') esconder();
  });
  window.addEventListener('scroll', esconder, { passive: true, capture: true });
}

// ---------------------------------------------------------------
// Meu perfil: prévia da foto escolhida e aviso imediato de tipo/tamanho.
// (a validação que vale é a do servidor — esta é só para a pessoa não esperar o envio)
// ---------------------------------------------------------------
function initPerfil() {
  const input = document.getElementById('campoFoto');
  if (!input) return;
  const avatar = document.getElementById('perfilAvatar');
  const aviso = document.getElementById('fotoErro');
  const campo = input.closest('.campo');
  const remover = document.getElementById('removerFoto');
  const MAX = 2 * 1024 * 1024;
  const TIPOS = ['image/jpeg', 'image/png', 'image/webp'];
  let urlPrevia = null;

  const mostrarAviso = (texto) => {
    aviso.textContent = texto || '';
    aviso.hidden = !texto;
    campo.classList.toggle('campo-erro', Boolean(texto));
  };

  input.addEventListener('change', () => {
    const arquivo = input.files[0];
    if (urlPrevia) {
      URL.revokeObjectURL(urlPrevia);
      urlPrevia = null;
    }
    mostrarAviso('');
    if (!arquivo) return;
    if (!TIPOS.includes(arquivo.type)) {
      mostrarAviso('Envie uma imagem em JPG, PNG ou WebP.');
      input.value = '';
      return;
    }
    if (arquivo.size > MAX) {
      mostrarAviso('A foto deve ter no máximo 2 MB.');
      input.value = '';
      return;
    }
    urlPrevia = URL.createObjectURL(arquivo);
    avatar.querySelector('.av-img')?.remove();
    const img = document.createElement('img');
    img.className = 'av-img';
    img.alt = '';
    img.src = urlPrevia;
    avatar.querySelector('.av')?.appendChild(img);
    if (remover) remover.checked = false;
  });

  remover?.addEventListener('change', () => {
    if (remover.checked) {
      input.value = '';
      mostrarAviso('');
      avatar.querySelector('.av-img')?.remove();
    }
  });
}

// ---------------------------------------------------------------
// Relatórios em PDF: modal com tipo, período e observações.
// "Baixar PDF" pede o arquivo ao servidor; "Enviar por e-mail" é SIMULADO no servidor
// (valida, gera, registra no log — o envio real é a próxima etapa).
// ---------------------------------------------------------------
function initRelatorios() {
  const form = document.getElementById('formRelatorio');
  if (!form) return;
  const $ = (id) => document.getElementById(id);
  const tipo = $('relTipo'),
    inicio = $('relInicio'),
    fim = $('relFim');
  const obs = $('relObs'),
    contagem = $('relObsContagem'),
    email = $('relEmail');
  const status = $('relStatus'),
    btnBaixar = $('btnRelBaixar'),
    btnEmail = $('btnRelEmail');
  const analise = $('relAnalise'),
    analiseCampo = $('relAnaliseCampo'),
    analiseContagem = $('relAnaliseContagem');
  const provedor = $('relProvedor'),
    btnAnalise = $('btnRelAnalise');
  const campos = { tipo, inicio, fim, observacoes: obs, destinatario: email, analise };
  const rotuloEmail = btnEmail.querySelector('.btn-rotulo').textContent;
  const rotuloAnalise = btnAnalise.querySelector('.btn-rotulo').textContent;

  // o botão que abriu o modal escolhe o tipo
  document.querySelectorAll('[data-relatorio]').forEach((b) =>
    b.addEventListener('click', () => {
      if ([...tipo.options].some((o) => o.value === b.dataset.relatorio)) tipo.value = b.dataset.relatorio;
    })
  );

  const atualizarContagem = () => {
    contagem.textContent = String(obs.value.length);
  };
  obs.addEventListener('input', atualizarContagem);
  form.addEventListener('input', (e) => limparErro(e.target));
  analise.addEventListener('input', () => {
    analiseContagem.textContent = String(analise.value.length);
  });
  // mudou tipo ou período depois de gerar: a análise antiga não vale mais
  [tipo, inicio, fim, $('relSimulacoes')].forEach((el) =>
    el.addEventListener('change', () => {
      if (!analiseCampo.hidden)
        mostrarStatus(
          'Você mudou o tipo, o período ou as simulações. Gere a análise de novo para atualizar os números.',
          'aviso'
        );
    })
  );
  // fechar o modal faz form.reset(): limpa também o aviso de status e a análise
  form.addEventListener('reset', () => {
    mostrarStatus('');
    analiseCampo.hidden = true;
    provedor.value = '';
    setTimeout(() => {
      atualizarContagem();
      analiseContagem.textContent = '0';
    }, 0);
  });

  function mostrarStatus(texto, estado = 'info') {
    status.hidden = !texto;
    status.className = 'rel-status rel-' + estado;
    status.replaceChildren();
    if (!texto) return;
    if (estado === 'info') {
      const girar = document.createElement('span');
      girar.className = 'rel-spinner';
      girar.setAttribute('aria-hidden', 'true');
      status.appendChild(girar);
    }
    status.appendChild(document.createTextNode(texto));
    status.scrollIntoView({ block: 'nearest', behavior: reduzMovimento() ? 'auto' : 'smooth' });
  }

  function validar(comEmail) {
    form.querySelectorAll('.campo-erro').forEach((c) => c.classList.remove('campo-erro'));
    form.querySelectorAll('.msg-erro').forEach((m) => m.remove());
    const erros = [];
    if (!tipo.value) erros.push([tipo, 'Escolha um tipo de relatório.']);
    if (!inicio.value) erros.push([inicio, 'Informe a data inicial.']);
    if (!fim.value) erros.push([fim, 'Informe a data final.']);
    else if (inicio.value && fim.value < inicio.value)
      erros.push([fim, 'A data final deve ser igual ou depois da inicial.']);
    if (comEmail) {
      if (!email.value.trim()) erros.push([email, 'Informe o e-mail do destinatário.']);
      else if (!email.checkValidity()) erros.push([email, 'Informe um e-mail válido, como nome@empresa.com.']);
    }
    erros.forEach(([el, texto]) => mostrarErro(el, texto));
    erros[0]?.[0].focus();
    return erros.length === 0;
  }

  function ocupado(sim) {
    btnBaixar.disabled = sim;
    btnEmail.disabled = sim;
    btnAnalise.disabled = sim;
  }

  async function pedir(url) {
    const resposta = await fetch(url, { method: 'POST', body: new FormData(form), credentials: 'same-origin' });
    if (resposta.redirected && resposta.url.includes('/login')) {
      window.location.href = resposta.url; // sessão expirou
      throw new Error('sessao');
    }
    return resposta;
  }

  async function lerErro(resposta) {
    let corpo = {};
    try {
      corpo = await resposta.json();
    } catch (_) {
      /* resposta sem JSON */
    }
    const mensagem =
      corpo.mensagem ||
      (resposta.status === 403
        ? 'Seu perfil não tem permissão para este relatório.'
        : 'Não foi possível concluir. Tente novamente.');
    if (corpo.campo && campos[corpo.campo] && resposta.status === 400) {
      mostrarErro(campos[corpo.campo], mensagem);
      campos[corpo.campo].focus();
      mostrarStatus('');
    } else {
      mostrarStatus(mensagem, 'erro');
    }
  }

  btnAnalise.addEventListener('click', async () => {
    if (!validar(false)) return;
    ocupado(true);
    btnAnalise.classList.add('carregando');
    btnAnalise.querySelector('.btn-rotulo').textContent = 'Analisando...';
    mostrarStatus('Gerando a análise. Pode levar até 20 segundos...');
    try {
      const resposta = await pedir(form.dataset.urlAnalise);
      if (!resposta.ok) {
        await lerErro(resposta);
        return;
      }
      const corpo = await resposta.json();
      analise.value = corpo.texto; // .value = texto puro, nunca HTML
      provedor.value = corpo.provedor || '';
      analiseContagem.textContent = String(analise.value.length);
      analiseCampo.hidden = false;
      analise.focus();
      if (corpo.usou_ia) mostrarStatus('Análise gerada com IA. Revise o texto antes de baixar o PDF.', 'sucesso');
      else mostrarStatus(corpo.aviso || 'Resumo gerado sem IA.', 'aviso');
    } catch (erro) {
      if (erro.message !== 'sessao') mostrarStatus('Sem conexão com o servidor. Tente novamente.', 'erro');
    } finally {
      btnAnalise.classList.remove('carregando');
      btnAnalise.querySelector('.btn-rotulo').textContent = rotuloAnalise;
      ocupado(false);
    }
  });

  form.addEventListener('submit', async (e) => {
    e.preventDefault();
    if (!validar(false)) return;
    ocupado(true);
    btnBaixar.classList.add('carregando');
    mostrarStatus('Gerando o PDF...');
    try {
      const resposta = await pedir(form.action);
      if (!resposta.ok) {
        await lerErro(resposta);
        return;
      }
      const nome =
        /filename="?([^";]+)"?/.exec(resposta.headers.get('Content-Disposition') || '')?.[1] || 'relatorio-atalaia.pdf';
      const url = URL.createObjectURL(await resposta.blob());
      const a = document.createElement('a');
      a.href = url;
      a.download = nome;
      document.body.appendChild(a);
      a.click();
      a.remove();
      setTimeout(() => URL.revokeObjectURL(url), 10000);
      mostrarStatus(`PDF gerado: ${nome}`, 'sucesso');
      mostrarToast('sucesso', 'Relatório gerado. O download começou.');
    } catch (erro) {
      if (erro.message !== 'sessao') mostrarStatus('Sem conexão com o servidor. Tente novamente.', 'erro');
    } finally {
      btnBaixar.classList.remove('carregando');
      ocupado(false);
    }
  });

  btnEmail.addEventListener('click', async () => {
    if (!validar(true)) return;
    ocupado(true);
    btnEmail.querySelector('.btn-rotulo').textContent = 'Enviando...';
    mostrarStatus('Enviando...');
    try {
      // espera ao menos um instante para a pessoa ver o estado "Enviando..."
      const [resposta] = await Promise.all([pedir(form.dataset.urlEmail), new Promise((r) => setTimeout(r, 900))]);
      if (!resposta.ok) {
        await lerErro(resposta);
        return;
      }
      const corpo = await resposta.json();
      mostrarStatus(corpo.mensagem, 'sucesso');
      mostrarToast('sucesso', corpo.mensagem);
    } catch (erro) {
      if (erro.message !== 'sessao') mostrarStatus('Sem conexão com o servidor. Tente novamente.', 'erro');
    } finally {
      btnEmail.querySelector('.btn-rotulo').textContent = rotuloEmail;
      ocupado(false);
    }
  });
}

// ---------------------------------------------------------------
// Edição em modal: um botão com data-editar="idDoModal", data-acao (URL do POST)
// e data-campos (JSON nome→valor) abre o modal já preenchido.
// ---------------------------------------------------------------
function initEdicao() {
  document.querySelectorAll('[data-editar]').forEach((botao) => {
    botao.addEventListener('click', () => {
      const overlay = document.getElementById(botao.dataset.editar);
      const form = overlay?.querySelector('form');
      if (!form) return;
      form.action = botao.dataset.acao;
      let campos = {};
      try {
        campos = JSON.parse(botao.dataset.campos || '{}');
      } catch (_) {
        /* sem dados */
      }
      Object.entries(campos).forEach(([nome, valor]) => {
        const el = form.elements[nome];
        if (el) el.value = valor; // funciona para input, select, textarea e grupo de rádios
      });
      abrirModal(overlay, botao);
    });
  });
}

atualizarData();
initContadores();
initOndulacao();
initTooltips();
initEdicao();
initRelatorios();
initAvatares();
initPerfil();
initNavegacao();
initNotificacoes();
initFiltros();
initModais();
initFormularios();
