/* deck-touch:v1  덱 폰 가로 대응 (덱 파이프라인 공용 모듈)
   정본: engine/mobile_landscape.js. 각 덱 빌더가 런타임 스크립트 뒤에 그대로 끼운다.
   전제: 1920x1080 무대를 resize 때 화면에 맞추고, 화살표 키로 넘기는 덱. 덱 런타임은 고치지 않는다.
   하는 일(터치 화면에서만):
     1. 넘기기: 화면 왼쪽 30% 누르기 = 이전, 나머지 누르기 = 다음, 좌우로 밀기 = 다음/이전
        (덱의 keydown 처리에 ArrowRight/ArrowLeft를 보내서 박자·장면 잇기·발표자 화면 동기화를 그대로 쓴다)
     2. 세로로 들고 있으면 "가로로 돌려 주세요" 안내(그냥 세로로 보기 가능)
     3. 무대가 화면 밖으로 넘쳐 페이지 폭이 넓어지는 것을 막고(이게 없으면 폰에서 무대가 커져 잘린다),
        회전·주소창 변화 뒤 화면 맞춤을 다시 계산(iOS는 회전 직후 크기가 늦게 바뀐다)
     4. 노치 화면에서 무대가 화면 전체 폭 기준으로 가운데 오도록 viewport-fit=cover
     5. 첫 넘기기에서 전체 화면 시도(안드로이드, 아이패드. 아이폰 사파리는 지원 안 함)
     6. 더블탭 확대, 길게 눌러 선택, 당겨서 새로고침 막기. 두 손가락 확대는 그대로 두고 확대 중엔 넘기지 않는다
   데스크톱(마우스)에서는 viewport 메타 한 줄 말고 아무것도 바꾸지 않는다. */
(function () {
  "use strict";
  if (window.__deckTouch) return;
  window.__deckTouch = 1;

  var vm = document.querySelector('meta[name="viewport"]');
  if (!vm) { vm = document.createElement("meta"); vm.name = "viewport"; vm.content = "width=device-width,initial-scale=1"; document.head.appendChild(vm); }
  if (!/viewport-fit/.test(vm.content)) vm.content += ",viewport-fit=cover";

  var mq = function (q) { return window.matchMedia && matchMedia(q).matches; };
  var touch = mq("(pointer: coarse)") || (navigator.maxTouchPoints > 0 && mq("(hover: none)"));
  if (!touch) return;

  var root = document.documentElement;
  root.classList.add("deck-touch");

  var css = document.createElement("style");
  css.textContent = [
    "html.deck-touch,html.deck-touch body{touch-action:manipulation;overscroll-behavior:none;-webkit-tap-highlight-color:transparent;-webkit-user-select:none;user-select:none;-webkit-touch-callout:none}",
    /* 1920px 무대의 원래 상자가 화면 밖으로 넘치면 모바일 브라우저가 페이지 폭을 넓혀 맞춤 계산이 틀어진다. body를 화면에 고정해 넘침을 자른다 */
    "html.deck-touch{overflow:hidden;height:100%}",
    "html.deck-touch body{position:fixed;inset:0;width:100%;height:100%;overflow:hidden;margin:0}",
    "#deck-rotate{position:fixed;inset:0;z-index:2147483000;display:none;flex-direction:column;align-items:center;justify-content:center;gap:26px;padding:24px;background:#0b0c0f;color:#eceef2;font:600 19px/1.55 Pretendard,'Apple SD Gothic Neo','Malgun Gothic',system-ui,sans-serif;text-align:center;word-break:keep-all}",
    "@media (orientation:portrait){html.deck-touch:not(.deck-portrait-ok) #deck-rotate{display:flex}}",
    "#deck-rotate .ph{width:42px;height:74px;border:3px solid currentColor;border-radius:9px;position:relative;animation:deckRot 2.6s cubic-bezier(.65,0,.35,1) infinite}",
    "#deck-rotate .ph:after{content:'';position:absolute;left:50%;bottom:6px;width:12px;height:3px;margin-left:-6px;border-radius:2px;background:currentColor}",
    "@keyframes deckRot{0%,22%{transform:rotate(0)}52%,82%{transform:rotate(-90deg)}100%{transform:rotate(0)}}",
    "#deck-rotate small{display:block;font-weight:400;font-size:15px;color:#9aa0ab;margin-top:6px}",
    "#deck-rotate button{font:600 15px/1 inherit;font-family:inherit;color:#c9cdd5;background:transparent;border:1px solid #3a3f49;border-radius:999px;padding:11px 18px}",
    "#deck-hint{position:fixed;left:50%;bottom:max(14px,env(safe-area-inset-bottom));z-index:2147482999;transform:translateX(-50%);padding:9px 16px;border-radius:999px;background:rgba(11,12,15,.78);color:#eceef2;font:500 13px/1.3 Pretendard,'Apple SD Gothic Neo',system-ui,sans-serif;white-space:nowrap;pointer-events:none;opacity:0;transition:opacity .5s}",
    "#deck-hint.on{opacity:1}",
    "@media (prefers-reduced-motion:reduce){#deck-rotate .ph{animation:none;transform:rotate(-90deg)}#deck-hint{transition:none}}"
  ].join("\n");
  document.head.appendChild(css);

  var rot = document.createElement("div");
  rot.id = "deck-rotate";
  rot.innerHTML = '<div class="ph" aria-hidden="true"></div>' +
    '<div>휴대폰을 가로로 돌려 주세요<small>가로 화면에 맞춰 만든 발표예요</small></div>' +
    '<button type="button">세로로 그냥 보기</button>';
  rot.querySelector("button").addEventListener("click", function () { root.classList.add("deck-portrait-ok"); refit(); });
  document.body.appendChild(rot);

  var hint = document.createElement("div");
  hint.id = "deck-hint";
  hint.textContent = "오른쪽을 누르거나 밀면 다음 장, 왼쪽을 누르면 이전 장";
  document.body.appendChild(hint);

  function landscape() { return innerWidth > innerHeight; }

  /* 화면 맞춤 다시 계산: 덱의 resize 처리를 부른다 */
  var tm = [];
  function refit() {
    tm.forEach(clearTimeout); tm = [];
    [0, 120, 350, 700].forEach(function (d) { tm.push(setTimeout(function () { window.dispatchEvent(new Event("resize")); }, d)); });
  }
  window.addEventListener("orientationchange", refit);
  if (window.visualViewport) visualViewport.addEventListener("resize", function () { if (visualViewport.scale < 1.02) refit(); });
  document.addEventListener("fullscreenchange", refit);
  document.addEventListener("webkitfullscreenchange", refit);

  /* 첫 안내: 가로일 때 한 번만 */
  var hinted = false;
  try { hinted = localStorage.getItem("deckTouchHint") === "1"; } catch (e) {}
  function showHint() {
    if (hinted || !landscape()) return;
    hinted = true;
    try { localStorage.setItem("deckTouchHint", "1"); } catch (e) {}
    hint.classList.add("on");
    setTimeout(function () { hint.classList.remove("on"); }, 3200);
  }
  setTimeout(showHint, 900);
  window.addEventListener("orientationchange", function () { setTimeout(showHint, 800); });

  /* 넘기기 */
  function send(key) {
    document.dispatchEvent(new KeyboardEvent("keydown", { key: key, code: key, bubbles: true, cancelable: true }));
  }
  var fsTried = false;
  function tryFullscreen() {
    if (fsTried || !landscape()) return;
    fsTried = true;
    var el = root, req = el.requestFullscreen || el.webkitRequestFullscreen;
    if (!req || document.fullscreenElement || document.webkitFullscreenElement) return;
    try {
      var p = req.call(el);
      var lock = function () { try { if (screen.orientation && screen.orientation.lock) screen.orientation.lock("landscape").catch(function () {}); } catch (e) {} };
      if (p && p.then) p.then(lock, function () {}); else lock();
    } catch (e) {}
  }
  function go(dir) {
    hint.classList.remove("on");
    tryFullscreen();
    send(dir > 0 ? "ArrowRight" : "ArrowLeft");
  }

  var INTERACTIVE = "a,button,input,select,textarea,label,video,audio,.replay,.vidwrap,[data-timer],[data-no-swipe],#deck-rotate";
  var sx = 0, sy = 0, st = 0, multi = false, active = false, onUI = false;
  document.addEventListener("touchstart", function (e) {
    if (e.touches.length > 1) { multi = true; return; }
    multi = false; active = true;
    var t = e.touches[0];
    sx = t.clientX; sy = t.clientY; st = Date.now();
    onUI = !!(e.target.closest && e.target.closest(INTERACTIVE));
  }, { passive: true });
  document.addEventListener("touchend", function (e) {
    if (!active) return;
    if (multi) { if (e.touches.length === 0) { multi = false; active = false; } return; }
    active = false;
    if (window.visualViewport && visualViewport.scale > 1.05) return;
    if (getComputedStyle(rot).display !== "none") return;
    var t = e.changedTouches[0];
    var dx = t.clientX - sx, dy = t.clientY - sy, dt = Date.now() - st;
    if (Math.abs(dx) > 40 && Math.abs(dx) > Math.abs(dy) * 1.2 && dt < 900) {
      e.preventDefault();
      go(dx < 0 ? 1 : -1);
      return;
    }
    if (Math.abs(dx) < 14 && Math.abs(dy) < 14 && dt < 600) {
      if (onUI) return;
      e.preventDefault();
      go(t.clientX < innerWidth * 0.3 ? -1 : 1);
    }
  }, { passive: false });
  document.addEventListener("touchcancel", function () { active = false; multi = false; }, { passive: true });

  refit();
})();
