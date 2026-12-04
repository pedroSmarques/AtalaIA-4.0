// Notificações push: card "Notificações" (Meu perfil) e aviso "Ativar notificações" (gestor e supervisor).
// A permissão do navegador só é pedida quando a pessoa toca em "Ativar" — nunca ao abrir a página.
// Camada MVC: View (roda no navegador).
(function () {
  const corpo = document.body;
  const CHAVE = corpo.dataset.pushChave || '';
  const URL_INSCREVER = corpo.dataset.pushInscrever;
  const URL_CANCELAR = corpo.dataset.pushCancelar;
  if (!URL_INSCREVER) return;

  const ehIos =
    /iphone|ipad|ipod/i.test(navigator.userAgent) ||
    (navigator.platform === 'MacIntel' && navigator.maxTouchPoints > 1);
  const instalado = window.matchMedia('(display-mode: standalone)').matches || navigator.standalone === true;
  const temSuporte = 'serviceWorker' in navigator && 'PushManager' in window && 'Notification' in window;

  function csrf() {
    const m = document.cookie.match(/(?:^|;\s*)csrf_access_token=([^;]+)/);
    return m ? decodeURIComponent(m[1]) : corpo.dataset.csrf || '';
  }

  async function postar(url, dados) {
    const r = await fetch(url, {
      method: 'POST',
      credentials: 'same-origin',
      headers: { 'Content-Type': 'application/json', 'X-CSRF-TOKEN': csrf() },
      body: JSON.stringify(dados),
    });
    // Sessão vencida: o servidor responde com a tela de login em vez de JSON
    if (r.redirected || !(r.headers.get('Content-Type') || '').includes('json')) {
      throw new Error('Sua sessão expirou. Entre de novo e tente outra vez.');
    }
    const json = await r.json();
    if (!r.ok || !json.ok) throw new Error(json.erro || 'Não foi possível salvar.');
    return json;
  }

  function chaveEmBytes(base64) {
    const preenchido = (base64 + '='.repeat((4 - (base64.length % 4)) % 4)).replace(/-/g, '+').replace(/_/g, '/');
    return Uint8Array.from(atob(preenchido), (c) => c.charCodeAt(0));
  }

  async function inscricaoAtual() {
    const registro = await navigator.serviceWorker.ready;
    return registro.pushManager.getSubscription();
  }

  // Estado deste aparelho: sem-https | ios-instalar | sem-suporte | nao-configurado | negado | ativo | inativo
  async function estado() {
    if (!window.isSecureContext) return 'sem-https';
    if (ehIos && !instalado) return 'ios-instalar';
    if (!temSuporte) return 'sem-suporte';
    if (!CHAVE) return 'nao-configurado';
    if (Notification.permission === 'denied') return 'negado';
    if (Notification.permission === 'granted' && (await inscricaoAtual())) return 'ativo';
    return 'inativo';
  }

  async function ativar() {
    const permissao = await Notification.requestPermission(); // aqui, e só aqui, o navegador pergunta
    if (permissao !== 'granted') return permissao === 'denied' ? 'negado' : 'inativo';
    const registro = await navigator.serviceWorker.ready;
    let inscricao = await registro.pushManager.getSubscription();
    if (!inscricao) {
      inscricao = await registro.pushManager.subscribe({
        userVisibleOnly: true,
        applicationServerKey: chaveEmBytes(CHAVE),
      });
    }
    await postar(URL_INSCREVER, inscricao.toJSON());
    return 'ativo';
  }

  async function desativar() {
    const inscricao = await inscricaoAtual();
    if (inscricao) {
      await postar(URL_CANCELAR, { endpoint: inscricao.endpoint });
      await inscricao.unsubscribe();
    }
    return 'inativo';
  }

  const TEXTOS = {
    'ativo': ['Ativas neste aparelho', 'ok'],
    'inativo': ['Desativadas neste aparelho', ''],
    'negado': ['Bloqueadas pelo navegador', 'erro'],
    'nao-configurado': ['Indisponíveis: servidor sem as chaves de notificação', 'erro'],
    'sem-suporte': ['Este navegador não recebe notificações', 'erro'],
    'sem-https': ['Notificações exigem o endereço https', 'erro'],
    'ios-instalar': ['Adicione o app à Tela de Início', 'aviso'],
  };

  function aviso(texto, tipo) {
    if (window.mostrarToast) window.mostrarToast(tipo, texto);
  }

  // ---------- Card no Meu perfil ----------
  function initCard(card) {
    const rotulo = card.querySelector('[data-push-estado]');
    const btnAtivar = card.querySelector('[data-push-ativar]');
    const btnDesativar = card.querySelector('[data-push-desativar]');

    function mostrar(e) {
      const [texto, classe] = TEXTOS[e] || TEXTOS.inativo;
      rotulo.textContent = texto;
      rotulo.className = 'push-estado' + (classe ? ' push-estado-' + classe : '');
      card.querySelectorAll('[data-push-ajuda]').forEach((el) => {
        el.hidden = el.dataset.pushAjuda !== e;
      });
      btnAtivar.hidden = e !== 'inativo';
      btnDesativar.hidden = e !== 'ativo';
    }

    async function executar(botao, acao, sucesso) {
      botao.disabled = true;
      try {
        const e = await acao();
        mostrar(e);
        if (e === 'ativo' || e === 'inativo') aviso(sucesso(e), 'sucesso');
      } catch (erro) {
        aviso(erro.message || 'Não foi possível concluir.', 'erro');
        mostrar(await estado());
      } finally {
        botao.disabled = false;
      }
    }

    btnAtivar.addEventListener('click', () =>
      executar(btnAtivar, ativar, (e) =>
        e === 'ativo' ? 'Notificações ativadas neste aparelho.' : 'Permissão não concedida.'
      )
    );
    btnDesativar.addEventListener('click', () =>
      executar(btnDesativar, desativar, () => 'Notificações desativadas neste aparelho.')
    );
    estado().then(mostrar);
  }

  // ---------- Aviso flutuante (gestor e supervisor) ----------
  function initBanner(banner) {
    const btnAtivar = banner.querySelector('[data-push-ativar]');
    const btnFechar = banner.querySelector('[data-push-fechar]');
    const textoIos = banner.querySelector('[data-push-ios]');
    // No Meu perfil o cartão "Notificações" já tem o botão, e o aviso cobriria ele no celular
    if (document.querySelector('[data-push-card]') || sessionStorage.getItem('pushAvisoFechado')) return;

    estado().then((e) => {
      if (e === 'inativo') {
        banner.hidden = false;
      } else if (e === 'sem-https') {
        banner.querySelector('[data-push-sem-https]').hidden = false;
        btnAtivar.hidden = true;
        banner.hidden = false;
      } else if (e === 'ios-instalar') {
        textoIos.hidden = false;
        btnAtivar.hidden = true;
        banner.hidden = false;
      }
    });
    btnAtivar.addEventListener('click', async () => {
      btnAtivar.disabled = true;
      try {
        const e = await ativar();
        banner.hidden = true;
        aviso(
          e === 'ativo'
            ? 'Notificações ativadas neste aparelho.'
            : 'Sem permissão. Você pode ativar depois em Meu perfil.',
          e === 'ativo' ? 'sucesso' : 'aviso'
        );
      } catch (erro) {
        aviso(erro.message || 'Não foi possível ativar.', 'erro');
      } finally {
        btnAtivar.disabled = false;
      }
    });
    btnFechar.addEventListener('click', () => {
      banner.hidden = true;
      sessionStorage.setItem('pushAvisoFechado', '1');
    });
  }

  // Aparelho já inscrito: reenvia a inscrição uma vez por sessão (o servidor pode tê-la apagado ao expirar)
  async function sincronizar() {
    if (sessionStorage.getItem('pushSincronizado')) return;
    if ((await estado()) !== 'ativo') return;
    try {
      await postar(URL_INSCREVER, (await inscricaoAtual()).toJSON());
      sessionStorage.setItem('pushSincronizado', '1');
    } catch (erro) {
      /* tenta de novo na próxima página */
    }
  }

  document.querySelectorAll('[data-push-card]').forEach(initCard);
  document.querySelectorAll('[data-push-banner]').forEach(initBanner);
  sincronizar();
})();
