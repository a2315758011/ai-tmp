const http = require('http');
const fs = require('fs');
function getTargets() {
  return new Promise((res, rej) => {
    http.get('http://127.0.0.1:9222/json', r => {
      let d = ''; r.on('data', c => d += c); r.on('end', () => res(JSON.parse(d)));
    }).on('error', rej);
  });
}
const sleep = ms => new Promise(r => setTimeout(r, ms));
const STATUS = 'D:/AIzy/temp/zhiwei-dispatch-status.json';
const OUT = 'D:/AIzy/temp/zhiwei-episodes.md';
function setStatus(o) { try { fs.writeFileSync(STATUS, JSON.stringify(o)); } catch (e) {} }

async function main() {
  const targets = await getTargets();
  const page = targets.find(t => t.type === 'page' && t.url.includes('chatgpt'));
  if (!page) { setStatus({ error: 'no chatgpt page' }); return; }
  const ws = new WebSocket(page.webSocketDebuggerUrl);
  await new Promise((res, rej) => { ws.onopen = res; ws.onerror = rej; });
  let id = 0; const pending = {};
  ws.onmessage = e => { const m = JSON.parse(e.data); if (m.id && pending[m.id]) { pending[m.id](m); delete pending[m.id]; } };
  const call = (method, params) => new Promise(res => { const i = ++id; pending[i] = res; ws.send(JSON.stringify({ id: i, method, params })); });
  const evalJs = async expr => {
    const r = await call('Runtime.evaluate', { expression: expr, returnByValue: true, awaitPromise: true });
    return r.result && r.result.result ? r.result.result.value : undefined;
  };

  const taskText = fs.readFileSync('D:/AIzy/temp/zhiwei-task.txt', 'utf8').replace(/^\uFEFF/, '');
  setStatus({ started: new Date().toISOString(), rounds: [] });

  let conversationId = null, parentId = null;
  const ROUNDS = 8;
  for (let round = 1; round <= ROUNDS; round++) {
    const prompt = round === 1 ? taskText : '继续。';
    const payload = {
      action: 'next',
      messages: [{
        id: crypto.randomUUID(),
        author: { role: 'user' },
        content: { content_type: 'text', parts: [prompt] },
        metadata: {}
      }],
      model: 'gpt-5-6',
      parent_message_id: parentId,
      conversation_mode: { kind: 'primary_assistant' },
      force_paragen: false,
      force_rate_limit: false
    };
    if (conversationId) payload.conversation_id = conversationId;

    const expr = `(async () => {
      try {
        const s = await fetch('/api/auth/session', { credentials: 'include' }).then(r => r.json());
        const token = s.accessToken;
        const r = await fetch('/backend-api/conversation', {
          method: 'POST',
          credentials: 'include',
          headers: { 'Content-Type': 'application/json', 'Authorization': 'Bearer ' + token },
          body: JSON.stringify(${JSON.stringify(payload)})
        });
        if (!r.ok || !r.body) { const t = await r.text(); return JSON.stringify({ err: r.status, body: t.slice(0, 300) }); }
        const reader = r.body.getReader();
        const dec = new TextDecoder();
        let buf = '', convId = null, msgId = null, text = '', endTurn = false;
        while (true) {
          const { done, value } = await reader.read();
          if (done) break;
          buf += dec.decode(value, { stream: true });
          const lines = buf.split('\\n');
          buf = lines.pop();
          for (const line of lines) {
            const m = line.match(/^data: (.*)$/);
            if (!m) continue;
            if (m[1] === '[DONE]') continue;
            let v; try { v = JSON.parse(m[1]); } catch (e) { continue; }
            if (v.conversation_id) convId = v.conversation_id;
            const msg = v.message;
            if (msg && msg.author && msg.author.role === 'assistant' && msg.content && msg.content.parts) {
              const t = msg.content.parts.filter(p => typeof p === 'string').join('');
              if (t.trim()) { text = t; msgId = msg.id; endTurn = msg.end_turn === true; }
            }
          }
        }
        return JSON.stringify({ convId, msgId, len: text.length, text });
      } catch (e) { return JSON.stringify({ err: String(e) }); }
    })()`;
    const raw = await evalJs(expr);
    let res;
    try { res = JSON.parse(raw); } catch (e) { res = { err: 'parse', raw: String(raw).slice(0, 200) }; }
    if (res.err || !res.text) {
      setStatus({ error: 'round ' + round + ' failed', detail: res });
      return;
    }
    conversationId = res.convId; parentId = res.msgId;
    let prev = '';
    try { prev = fs.readFileSync(OUT, 'utf8'); } catch (e) {}
    fs.writeFileSync(OUT, prev + '\n\n===== 第' + round + '轮回复（累计第' + (round + 2) + '集进度） =====\n\n' + res.text);
    setStatus({ lastRound: round, conversationId, lastLen: res.text.length, totalChars: (prev.length + res.text.length), updatedAt: new Date().toISOString() });
    await sleep(15000);
  }
  setStatus({ done: true, conversationId, finishedAt: new Date().toISOString() });
}
main().catch(e => { setStatus({ error: String(e) }); });
