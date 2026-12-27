const http = require('http');
function getTargets() {
  return new Promise((res, rej) => {
    http.get('http://127.0.0.1:9222/json', r => {
      let d = ''; r.on('data', c => d += c); r.on('end', () => res(JSON.parse(d)));
    }).on('error', rej);
  });
}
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
  const me = await evalJs(`(async () => { try { const r = await fetch('/backend-api/me', { credentials: 'include' }); const t = await r.text(); return JSON.stringify({ status: r.status, body: t.slice(0, 300) }); } catch (e) { return JSON.stringify({ err: String(e) }); } })()`);
  const sess = await evalJs(`(async () => { try { const r = await fetch('/api/auth/session', { credentials: 'include' }); const t = await r.text(); return JSON.stringify({ status: r.status, body: t.slice(0, 300) }); } catch (e) { return JSON.stringify({ err: String(e) }); } })()`);
  console.log(JSON.stringify({ me: JSON.parse(me), session: JSON.parse(sess) }));
  ws.close();
}
main().catch(e => { console.log(JSON.stringify({ ok: false, error: String(e) })); });
