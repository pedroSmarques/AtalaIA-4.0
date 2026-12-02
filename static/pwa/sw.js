/*
 * Service worker basico do ATALAIA 4.0.
 *
 * Por enquanto so deixa o sistema instalavel e mostra um aviso quando o
 * celular fica sem internet. Nao guarda telas nem dados: as paginas mostram
 * informacoes de seguranca e precisam estar sempre atualizadas.
 *
 * (Notificacoes push serao adicionadas abaixo, nos eventos "push" e
 * "notificationclick".)
 */
const VERSAO = 'atalaia-sw-1';

self.addEventListener('install', () => self.skipWaiting());

self.addEventListener('activate', (evento) => {
  evento.waitUntil(
    caches.keys()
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
  evento.respondWith(
    fetch(pedido).catch(() => new Response(PAGINA_SEM_CONEXAO, {
      status: 503,
      headers: { 'Content-Type': 'text/html; charset=utf-8' },
    }))
  );
});
