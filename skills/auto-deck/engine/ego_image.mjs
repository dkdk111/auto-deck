// ego lite로 ChatGPT 웹 세션 이미지를 작업 목록 단위로 생성하는 실행기.
// 직접 실행하지 않는다. run.sh가 맨 앞에 globalThis.JOB_PATH를 끼워 ego-browser nodejs로 보낸다
// (ego-browser는 스크립트 인자·셸 환경변수를 받지 않는다).
//
// 작업 목록(JSON) 형식:
// {
//   "concurrency": 3,              // 동시에 그릴 장 수(기본 3, 최대 4)
//   "timeoutSec": 300,             // 장당 완성 대기 한도
//   "noTextHeader": true,          // 프롬프트 앞에 NO TEXT 금지문 자동 부착(기본 true)
//   "overwrite": false,            // out이 이미 있으면 건너뜀(기본). true면 다시 그림
//   "items": [
//     { "id": "s01", "prompt": "...", "out": "/절대경로/이름_YYYY-MM-DD.png",
//       "ref": "/절대경로/기준.png",   // 선택: 캐릭터·톤 기준 이미지 첨부
//       "textMode": "none",           // "exact"면 금지문을 붙이지 않음(한글 문구를 따옴표로 지정한 화면 시안 등)
//       "note": true,                 // 같은 폴더에 프롬프트 짝 노트(.md) 작성(기본 true)
//       "meta": { "style": "hand-drawn-fine", "purpose": "3장 개념도" } }
//   ]
// }
// 결과: <작업목록>.result.json (항목별 status·url·크기·md5·대화 주소)
// status: ok | skipped | refused_ip | refused_edit_misread | refused_other | text_reply | attach_failed | send_failed | timeout | login_required | error

const fs = await import("node:fs/promises");
const path = await import("node:path");
const crypto = await import("node:crypto");

const JOB_PATH = globalThis.JOB_PATH;
const job = JSON.parse(await fs.readFile(JOB_PATH, "utf8"));
const CONCURRENCY = Math.min(Math.max(job.concurrency || 3, 1), 4);
const TIMEOUT_MS = (job.timeoutSec || 300) * 1000;
const NO_TEXT = "NO TEXT, NO LETTERS, NO WORDS, NO NUMBERS anywhere in the image. ";
const COMPOSER = "#prompt-textarea, .ProseMirror";
const POLL_MS = 5000;
const today = new Date().toLocaleDateString("sv-SE");

const exists = async (p) => { try { await fs.access(p); return true; } catch { return false; } };
const log = (...a) => console.log(new Date().toLocaleTimeString("sv-SE"), ...a);

function fullPrompt(item) {
  const p = item.prompt.trim();
  if (job.noTextHeader === false || item.textMode === "exact" || /^NO TEXT/i.test(p)) return p;
  return NO_TEXT + p;
}

// 생성 이미지 판정: alt가 "생성된 이미지"/"Generated image"로 시작하고, 사용자 메시지(첨부) 밖이며, 원본 크기.
// 첨부 기준 이미지가 압축 사본으로 크게 잡혀 오판한 사례가 있어 alt 조건을 뺄 수 없다.
const probe = () => {
  const imgs = Array.from(document.querySelectorAll("main img")).filter(im =>
    /^(생성된 이미지|Generated image)/.test(im.alt || "") &&
    im.naturalWidth >= 1000 &&
    !im.closest('[data-message-author-role="user"]'));
  const t = document.querySelector("main")?.innerText || "";
  const tail = t.slice(-300);
  return {
    src: imgs[0]?.src || null, w: imgs[0]?.naturalWidth || 0, h: imgs[0]?.naturalHeight || 0,
    progress: /밑그림|이미지 생성 중|Creating image|\d+%/.test(tail),
    refusedIp: /방지 조치를 위반|third-party content|서드파티 콘텐츠/.test(t),
    refusedEdit: /couldn.t generate|treated this as an edit|source image|생성하면 됩니다/.test(t),
    refusedOther: /정책을 위반|content policy|I can.t help with that|도와드릴 수 없/.test(tail),
    loggedOut: !!document.querySelector("#mobile-composer-prompt") && !document.querySelector("#prompt-textarea, .ProseMirror"),
    streaming: !!document.querySelector('[data-testid="stop-button"]'),
    replyText: (Array.from(document.querySelectorAll('[data-message-author-role="assistant"]')).pop()?.innerText || "").trim().slice(0, 200),
  };
};

const fetchB64 = async (u) => {
  const r = await fetch(u); const b = new Uint8Array(await r.arrayBuffer());
  let x = ""; for (let i = 0; i < b.length; i += 8192) x += String.fromCharCode.apply(null, b.subarray(i, i + 8192));
  return btoa(x);
};

async function send(page, item) {
  await page.goto("https://chatgpt.com/");
  try {
    await page.waitForSelector(COMPOSER, { state: "visible", timeout: 30000 });
  } catch {
    const s = await page.evaluate(probe);
    throw new Error(s.loggedOut ? "LOGIN_REQUIRED" : "COMPOSER_NOT_FOUND");
  }
  // 새 대화 입력창에 이전 초안(예: Images 2.6 홍보 문구 "다음 내용으로 GIF를 만들어줘.")이 되살아나는 일이 있다.
  // 그대로 이어 쓰면 초안과 합쳐져 다른 요청이 된다. 첨부 전에 비운다.
  // 단축키 전체 선택은 이 입력창에서 먹지 않은 기록이 있어 선택 범위 + delete로 지운다
  //.
  await page.evaluate((sel) => {
    const box = document.querySelector(sel);
    if (!box || !box.innerText.trim()) return;
    box.focus();
    const range = document.createRange(); range.selectNodeContents(box);
    const s = window.getSelection(); s.removeAllRanges(); s.addRange(range);
    document.execCommand("delete");
  }, COMPOSER);
  if (item.ref) {
    // 입력창 안 썸네일 수가 늘어야 첨부 성공. 파일 입력이 여러 개라 일반 업로드 입력부터 차례로 시도한다
    //.
    const attached = () => page.evaluate(() => {
      const f = document.querySelector("#prompt-textarea, .ProseMirror")?.closest("form");
      return f ? Array.from(f.querySelectorAll("img")).filter(i => i.naturalWidth > 0).length : 0;
    });
    const before = await attached();
    let ok = false;
    for (const sel of ['input[type="file"][multiple]:not([accept])', 'input[type="file"][accept*="image"][multiple]', 'input[type="file"] >> nth=0']) {
      try { await page.setInputFiles(sel, item.ref); } catch { continue; }
      for (let i = 0; i < 15 && !ok; i++) { await page.waitForTimeout(1000); ok = (await attached()) > before; }
      if (ok) break;
    }
    if (!ok) throw new Error("ATTACH_FAILED");
    await page.waitForTimeout(2000);
  }
  await page.click(COMPOSER, { label: "Focus ChatGPT prompt" });
  await page.keyboard.insertText(fullPrompt(item));
  const typed = await page.evaluate((sel) => (document.querySelector(sel)?.innerText || "").trim(), COMPOSER);
  if (!typed.startsWith(fullPrompt(item).trim().slice(0, 20))) throw new Error("SEND_FAILED: composer has leftover draft");
  // 업로드가 덜 끝나면 Enter가 무시된다. 입력창이 비워질 때까지 다시 누른다
  const left = () => page.evaluate((sel) => (document.querySelector(sel)?.innerText || "").trim().length, COMPOSER);
  for (let i = 0; i < 10; i++) {
    await page.keyboard.press("Enter");
    await page.waitForTimeout(1500);
    if ((await left()) === 0) return;
  }
  throw new Error("SEND_FAILED");
}

async function writeNote(item, r) {
  const dir = path.dirname(item.out), base = path.basename(item.out);
  const notePath = path.join(dir, base.replace(/\.[a-z]+$/i, "") + ".md");
  const meta = item.meta || {};
  const body = [
    "---",
    `created: ${today}`,
    "type: image-prompt-pair",
    "model: Images 2.6 (ChatGPT 웹)",
    "provider: ego lite (ego-image 스킬)",
    meta.style ? `style: ${meta.style}` : null,
    meta.purpose ? `purpose: ${meta.purpose}` : null,
    `size: ${r.w}x${r.h}`,
    item.ref ? `reference: ${path.basename(item.ref)}` : null,
    "---",
    "",
    `# ${base}`,
    "",
    "프롬프트(전송 원문):",
    "",
    "```text",
    fullPrompt(item),
    "```",
    "",
    `![[${base}]]`,
    "",
  ].filter(l => l !== null).join("\n");
  await fs.writeFile(notePath, body);
  return notePath;
}

const results = [];
const task = await taskSpace(job.space || "ego-image " + today);
log("space", task.spaceId, "items", job.items.length, "concurrency", CONCURRENCY);

const queue = [];
for (const item of job.items) {
  if (!job.overwrite && await exists(item.out)) { results.push({ id: item.id, status: "skipped", out: item.out }); continue; }
  queue.push(item);
}

// 첨부(ref)가 있는 장을 먼저 보낸다. 업로드 확인에 15~20초가 걸려 마지막에 두면 전체가 그만큼 늦는다
queue.sort((a, b) => (b.ref ? 1 : 0) - (a.ref ? 1 : 0));
const pages = [];
for (let b = 0; b < queue.length; b += CONCURRENCY) {
  const batch = queue.slice(b, b + CONCURRENCY);
  const live = [];
  for (let i = 0; i < batch.length; i++) {
    if (!pages[i]) pages[i] = i === 0 ? task.page("p1") : await task.newPage();
    const item = batch[i];
    const rec = { id: item.id, out: item.out, t0: Date.now() };
    try {
      await send(pages[i], item);
      rec.sentMs = Date.now() - rec.t0;
      live.push({ item, page: pages[i], rec });
      log("sent", item.id);
    } catch (e) {
      const m = String(e.message);
      rec.status = m.includes("LOGIN_REQUIRED") ? "login_required" : m.includes("ATTACH_FAILED") ? "attach_failed" : m.includes("SEND_FAILED") ? "send_failed" : "error";
      rec.err = String(e.message).slice(0, 160);
      results.push(rec);
      log("send failed", item.id, rec.err);
      if (rec.status === "login_required") break;
    }
  }
  while (live.some(l => !l.rec.status)) {
    await live[0].page.waitForTimeout(POLL_MS);
    for (const l of live.filter(x => !x.rec.status)) {
      const s = await l.page.evaluate(probe);
      if (s.src && !s.progress) {
        try {
          const b64 = await l.page.evaluate(fetchB64, s.src);
          const buf = Buffer.from(b64, "base64");
          await fs.mkdir(path.dirname(l.item.out), { recursive: true });
          await fs.writeFile(l.item.out, buf);
          Object.assign(l.rec, { status: "ok", w: s.w, h: s.h, bytes: buf.length, md5: crypto.createHash("md5").update(buf).digest("hex"), genMs: Date.now() - l.rec.t0 });
          if (l.item.note !== false) l.rec.note = await writeNote(l.item, s);
          log("saved", l.item.id, s.w + "x" + s.h, buf.length);
        } catch (e) { Object.assign(l.rec, { status: "error", err: String(e.message).slice(0, 160) }); }
        l.rec.chatUrl = await l.page.url();
      } else if (s.refusedIp) l.rec.status = "refused_ip";
      else if (s.refusedEdit && !s.src) l.rec.status = "refused_edit_misread";
      else if (s.refusedOther && !s.src) l.rec.status = "refused_other";
      else if (!s.src && !s.progress && !s.streaming && s.replyText && Date.now() - l.rec.t0 - l.rec.sentMs > 20000) {
        l.textStreak = (l.textStreak || 0) + 1;
        if (l.textStreak >= 2) { l.rec.status = "text_reply"; l.rec.reply = s.replyText; }
      }
      else if (Date.now() - l.rec.t0 > TIMEOUT_MS) l.rec.status = "timeout";
      if (l.rec.status && !l.rec.chatUrl) l.rec.chatUrl = await l.page.url();
      if (l.rec.status && l.rec.status !== "ok") log(l.rec.status, l.item.id);
    }
  }
  results.push(...live.map(l => l.rec));
  if (results.some(r => r.status === "login_required")) break;
}

// 같은 파일이 두 번 저장됐는지(첨부 사본 오판 등) md5로 확인
const seen = {};
for (const r of results.filter(r => r.md5)) { if (seen[r.md5]) { r.status = "duplicate_of_" + seen[r.md5]; } else seen[r.md5] = r.id; }

for (let i = 1; i < pages.length; i++) { try { await pages[i].close(); } catch {} }
const summary = results.reduce((a, r) => (a[r.status] = (a[r.status] || 0) + 1, a), {});
await fs.writeFile(JOB_PATH.replace(/\.json$/, "") + ".result.json", JSON.stringify({ date: today, spaceId: task.spaceId, summary, results }, null, 2));
log("summary", JSON.stringify(summary));
// setInputFiles 뒤 프로세스가 종료되지 않고 남는 일이 있어 명시적으로 끝낸다
process.exit(0);
