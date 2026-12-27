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
  if (!page) { console.log(JSON.stringify({ ok: false, error: 'no chatgpt page', urls: targets.map(t=>t.url) })); return; }
  const ws = new WebSocket(page.webSocketDebuggerUrl);
  await new Promise((res, rej) => { ws.onopen = res; ws.onerror = rej; });
  let id = 0; const pending = {};
  ws.onmessage = e => { const m = JSON.parse(e.data); if (m.id && pending[m.id]) { pending[m.id](m); delete pending[m.id]; } };
  const call = (method, params) => new Promise(res => { const i = ++id; pending[i] = res; ws.send(JSON.stringify({ id: i, method, params })); });
  const evalJs = async expr => {
    const r = await call('Runtime.evaluate', { expression: expr, returnByValue: true, awaitPromise: true });
    return r.result && r.result.result ? r.result.result.value : undefined;
  };
  for (let i = 0; i < 40; i++) {
    const info = await evalJs(`JSON.stringify({url: location.href, title: document.title, composer: !!document.querySelector('#prompt-textarea'), ready: document.readyState})`);
    const o = JSON.parse(info);
    if (o.composer) { console.log(JSON.stringify({ ok: true, ...o })); ws.close(); return; }
    await sleep(2000);
  }
  const info = await evalJs(`JSON.stringify({url: location.href, title: document.title, composer: !!document.querySelector('#prompt-textarea'), ready: document.readyState, body: document.body ? document.body.innerText.slice(0,300) : ''})`);
  console.log(JSON.stringify({ ok: false, info }));
  ws.close();
}
main().catch(e => { console.log(JSON.stringify({ ok: false, error: String(e) })); });
