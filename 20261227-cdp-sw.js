const http = require('http');
function getTargets() {
  return new Promise((res, rej) => {
    http.get('http://127.0.0.1:9222/json', r => {
      let d = ''; r.on('data', c => d += c); r.on('end', () => res(JSON.parse(d)));
    }).on('error', rej);
  });
}
const sleep = ms => new Promise(r => setTimeout(r, ms));
async function main() {
  const targets = await getTargets();
  const page = targets.find(t => t.type === 'page' && t.url.includes('chatgpt'));
  const ws = new WebSocket(page.webSocketDebuggerUrl);
  await new Promise((res, rej) => { ws.onopen = res; ws.onerror = rej; });
  let id = 0; const pending = {};
  ws.onmessage = e => { const m = JSON.parse(e.data); if (m.id && pending[m.id]) { pending[m.id](m); delete pending[m.id]; } };
  const call = (method, params) => new Promise(res => { const i = ++id; pending[i] = res; ws.send(JSON.stringify({ id: i, method, params })); });
  const evalJs = async expr => {
    const r = await call('Runtime.evaluate', { expression: expr, returnByValue: true, awaitPromise: true });
    return r.result && r.result.result ? r.result.result.value : undefined;
  };
  const log = [];
  const sw = await evalJs(`(async () => { const regs = await navigator.serviceWorker.getRegistrations(); for (const r of regs) await r.unregister(); const keys = await caches.keys(); for (const k of keys) await caches.delete(k); return JSON.stringify({ sw: regs.length, caches: keys.length }); })()`);
  log.push('sw-clear:' + sw);
  await evalJs(`location.reload()`);
  let comp = false;
  for (let i = 0; i < 25; i++) {
    await sleep(3000);
    comp = await evalJs(`!!document.querySelector('#prompt-textarea')`);
    if (comp) break;
  }
  const info = await evalJs(`JSON.stringify({composer: !!document.querySelector('#prompt-textarea'), body: document.body.innerText.slice(0,200)})`);
  console.log(JSON.stringify({ ok: JSON.parse(info).composer, log, info: JSON.parse(info) }));
  ws.close();
}
main().catch(e => { console.log(JSON.stringify({ ok: false, error: String(e) })); });
