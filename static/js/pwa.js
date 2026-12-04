// Registra o service worker so em https ou localhost: em http na rede local o navegador
// nao oferece service worker, e nada e tentado (sem erro no console).
// Camada MVC: View (roda no navegador).
if (window.isSecureContext && 'serviceWorker' in navigator) {
  window.addEventListener('load', () => {
    navigator.serviceWorker.register('/sw.js', { scope: '/' }).catch(() => {});
  });
}
