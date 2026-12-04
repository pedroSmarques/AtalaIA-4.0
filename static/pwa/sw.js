/*
 * Service worker basico do ATALAIA 4.0.
 *
 * Deixa o sistema instalavel, mostra um aviso quando o celular fica sem
 * internet e recebe as notificacoes push. Nao guarda telas nem dados: as
 * paginas mostram informacoes de seguranca e precisam estar sempre atualizadas.
 *
 * Camada MVC: View (roda no navegador).
 */
const VERSAO = 'atalaia-sw-3';
const ICONE = '/static/img/pwa/icone-192.png';

self.addEventListener('install', () => self.skipWaiting());

self.addEventListener('activate', (evento) => {
  evento.waitUntil(
    caches
      .keys()
      .then((nomes) => Promise.all(nomes.filter((n) => n !== VERSAO).map((n) => caches.delete(n))))
      .then(() => self.clients.claim())
  );
});

const PAGINA_SEM_CONEXAO = `<!doctype html><html lang="pt-BR"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1"><title>Sem conexão · ATALAIA</title>
<style>body{margin:0;min-height:100vh;display:flex;align-items:center;justify-content:center;background:#0e1426;color:#e8edf5;font-family:system-ui,sans-serif;text-align:center;padding:24px}
h1{font-size:20px;margin:0 0 8px}p{color:#9aa6bd;font-size:14px;margin:0 0 20px}
button{background:#3bb4d6;color:#0e1426;border:0;border-radius:8px;padding:10px 20px;font-weight:600;font-size:14px}</style></head>
<body><div><h1>Sem conexão</h1><p>Não foi possível falar com o servidor do ATALAIA.<br>Confira a internet e tente de novo.</p>
<button onclick="location.reload()">Tentar de novo</button></div></body></html>`;

self.addEventListener('fetch', (evento) => {
  const pedido = evento.request;
  // So as telas (navegacao) ganham o aviso; imagens, scripts e video seguem direto para a rede
  if (pedido.mode !== 'navigate') return;
  // Rede primeiro, sempre: qualquer resposta do servidor (200, 302, 404, 500, pagina do ngrok)
  // e entregue como veio. A tela "Sem conexao" so aparece se o fetch falhar de verdade.
  evento.respondWith(
    fetch(pedido).catch(
      () =>
        new Response(PAGINA_SEM_CONEXAO, {
          status: 503,
          headers: { 'Content-Type': 'text/html; charset=utf-8' },
        })
    )
  );
});

// ---------- Notificacoes push ----------
// O servidor manda {titulo, corpo, tag, url}. Sem foto e sem nome de pessoa.
self.addEventListener('push', (evento) => {
  let dados = {};
  try {
    dados = evento.data ? evento.data.json() : {};
  } catch (erro) {
    dados = { corpo: evento.data ? evento.data.text() : '' };
  }
  evento.waitUntil(
    self.registration.showNotification(dados.titulo || 'ATALAIA', {
      body: dados.corpo || '',
      icon: ICONE,
      lang: 'pt-BR',
      tag: dados.tag || undefined, // mesma camera: o aviso novo substitui o anterior
      renotify: Boolean(dados.tag), // ...mas ainda vibra/toca de novo
      vibrate: [200, 100, 200],
      data: { url: dados.url || '/' },
    })
  );
});

// Ao tocar: abre o detalhe do incidente. Se a sessao expirou, o servidor
// manda para o login e volta ao incidente depois de entrar.
self.addEventListener('notificationclick', (evento) => {
  evento.notification.close();
  const destino = new URL((evento.notification.data && evento.notification.data.url) || '/', self.location.origin);
  if (destino.origin !== self.location.origin) return; // so abre telas do proprio sistema

  evento.waitUntil(
    (async () => {
      const janelas = await self.clients.matchAll({ type: 'window', includeUncontrolled: true });
      for (const janela of janelas) {
        if (new URL(janela.url).origin !== destino.origin) continue;
        try {
          await janela.focus();
          if ('navigate' in janela) return await janela.navigate(destino.href);
        } catch (erro) {
          /* janela que o service worker nao controla: abre outra */
        }
      }
      return self.clients.openWindow(destino.href);
    })()
  );
});
