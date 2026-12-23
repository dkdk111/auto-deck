/* deck-runtime:v1  슬라이드 제작 방법론 공용 런타임
   덱마다 다시 짜지 않고 빌더가 이 파일을 그대로 넣는다.
   장 계약: #stage 안의 section.slide(1920x1080). data-beats(박자 수), data-dur(들어오는 움직임 초), data-beatdur(박자 움직임 초).
   상태 클래스: active(보이는 장) · in(들어오는 움직임 시작) · done(움직임 끝, 끝 상태) · b1..b6(박자). CSS는 이 클래스에만 건다.
   조작: → PageDown 스페이스 Enter 다음 · ← PageUp Backspace 이전 · Home End · F 전체 화면 · P 발표자 화면.
   움직임 도중 누르면 먼저 끝 상태로 보낸다(다음 장으로 건너뛰지 않음). 폰 터치는 mobile_landscape.js가 같은 키로 보낸다. */
(function () {
  "use strict";
  var stage = document.getElementById("stage");
  var slides = [].slice.call(document.querySelectorAll("section.slide"));
  var META = window.DECK_META || { title: document.title, slides: [] };
  var N = slides.length;
  var cur = -1, beat = 0, animUntil = 0, pwin = null;
  var reduce = window.matchMedia && matchMedia("(prefers-reduced-motion: reduce)").matches;
  var MAX_BEATS = 6;

  function fit() {
    var s = Math.min(innerWidth / 1920, innerHeight / 1080);
    stage.style.transform = "translate(-50%,-50%) scale(" + s + ")";
  }
  addEventListener("resize", fit);
  fit();

  function beatsOf(i) { return parseInt(slides[i].dataset.beats || "1", 10); }
  function secondsAttr(el, name, fallback) { return parseFloat(el.dataset[name] || fallback) * 1000; }
  function setBeat(s, b) {
    s.dataset.beat = b;
    for (var k = 1; k <= MAX_BEATS; k++) s.classList.toggle("b" + k, b >= k);
  }
  function startMedia(s) {
    [].forEach.call(s.querySelectorAll("video"), function (v) {
      var w = v.closest(".vidwrap");
      if (w) w.classList.remove("ended");
      try { v.currentTime = 0; } catch (e) {}
      var p = v.play(); if (p && p.catch) p.catch(function () {});
      v.onended = function () { if (w) w.classList.add("ended"); };
    });
  }
  function stopMedia(s) { [].forEach.call(s.querySelectorAll("video"), function (v) { v.pause(); }); }
  function post(m) { if (pwin && !pwin.closed) pwin.postMessage(m, "*"); }

  function show(i, b, remote) {
    i = Math.max(0, Math.min(N - 1, i));
    var prev = cur >= 0 ? slides[cur] : null;
    if (prev && prev !== slides[i]) { prev.classList.remove("active", "in", "done"); setBeat(prev, 0); stopMedia(prev); }
    cur = i; beat = b || 1;
    var s = slides[i];
    s.classList.add("active"); s.classList.remove("in", "done"); setBeat(s, 0);
    void s.offsetWidth;
    animUntil = performance.now() + (reduce ? 0 : secondsAttr(s, "dur", "1.6"));
    var entered = false;
    var enter = function () {
      if (entered || cur !== i) return;
      entered = true;
      s.classList.add("in"); setBeat(s, beat); if (reduce) s.classList.add("done");
    };
    /* 다음 프레임에 움직임을 시작한다. 창이 가려져 프레임이 멈춰도 타이머가 대신 열어 내용이 숨은 채 남지 않게 한다 */
    requestAnimationFrame(enter);
    setTimeout(enter, 80);
    startMedia(s);
    var bar = document.getElementById("deck-progress");
    if (bar) bar.style.width = ((i + 1) / N * 100) + "%";
    if (history.replaceState) history.replaceState(null, "", "#" + (i + 1));
    if (!remote) post({ t: "go", i: cur, b: beat });
  }
  function next() {
    var s = slides[cur], now = performance.now();
    if (now < animUntil && !s.classList.contains("done")) { s.classList.add("done"); animUntil = 0; return; }
    if (beat < beatsOf(cur)) {
      beat++; setBeat(s, beat); s.classList.remove("done");
      animUntil = now + (reduce ? 0 : secondsAttr(s, "beatdur", "1.2"));
      post({ t: "go", i: cur, b: beat });
      return;
    }
    if (cur < N - 1) show(cur + 1, 1);
  }
  function prev() {
    if (beat > 1) { beat--; setBeat(slides[cur], beat); post({ t: "go", i: cur, b: beat }); return; }
    if (cur > 0) show(cur - 1, beatsOf(cur - 1));
  }
  function toggleFullscreen() {
    if (!document.fullscreenElement) { if (document.documentElement.requestFullscreen) document.documentElement.requestFullscreen().catch(function () {}); }
    else document.exitFullscreen();
  }

  function onKey(e) {
    if (e.target && /INPUT|TEXTAREA/.test(e.target.tagName)) return;
    var k = e.key;
    if (k === "ArrowRight" || k === "PageDown" || k === " " || k === "Enter") { e.preventDefault(); next(); }
    else if (k === "ArrowLeft" || k === "PageUp" || k === "Backspace") { e.preventDefault(); prev(); }
    else if (k === "Home") { e.preventDefault(); show(0, 1); }
    else if (k === "End") { e.preventDefault(); show(N - 1, beatsOf(N - 1)); }
    else if (k === "f" || k === "F") toggleFullscreen();
    else if (k === "p" || k === "P") openPresenter();
  }
  document.addEventListener("keydown", onKey);
  window.addEventListener("message", function (ev) {
    var m = ev.data || {};
    if (m.t === "go") show(m.i, m.b, true);
    else if (m.t === "cmd") { if (m.c === "next") next(); else if (m.c === "prev") prev(); }
  });

  /* 영상: 누르면 멈춤과 재생, .replay는 처음부터 */
  document.addEventListener("click", function (e) {
    var rp = e.target.closest && e.target.closest(".replay");
    if (rp) { var w = rp.closest(".vidwrap"), v = w && w.querySelector("video"); if (v) { w.classList.remove("ended"); v.currentTime = 0; v.play(); } return; }
    var vv = e.target.closest && e.target.closest("video");
    if (vv) { if (vv.paused) vv.play(); else vv.pause(); }
  });

  /* 발표자 화면: 할 말(괄호는 행동 지시 색), 다음 장, 배정 시간, 이 장 경과, 현재 시각, 계획 대비 진행 */
  function openPresenter() {
    var w = window.open("", "deck-presenter", "width=1100,height=760");
    if (!w) return;
    pwin = w;
    var ko = !META.lang || META.lang === "ko";
    var T = ko ? { win: "발표자 화면", alloc: "배정", here: "이 장", prev: "이전", next: "다음", reset: "시간 다시", up: "다음: ", last: "마지막 장", sec: "초" }
      : { win: "Presenter view", alloc: "Planned", here: "This slide", prev: "Previous", next: "Next", reset: "Reset time", up: "Next: ", last: "Last slide", sec: "s" };
    META.T = T;
    var data = JSON.stringify(META).replace(/</g, "\\u003c");
    w.document.open();
    w.document.write('<!doctype html><html lang="' + (META.lang || "ko") + '"><head><meta charset="utf-8"><title>' + T.win + '</title><style>' +
      "body{margin:0;font-family:Pretendard,'Apple SD Gothic Neo','Malgun Gothic',system-ui,sans-serif;background:#14161b;color:#eceef2;padding:28px 36px;box-sizing:border-box;height:100vh;transition:box-shadow .4s}" +
      "body.slow{box-shadow:inset 0 0 0 10px rgba(255,255,255,.28)}body.fast{box-shadow:inset 0 0 0 10px rgba(125,170,253,.35)}" +
      ".top{display:flex;justify-content:space-between;font-size:22px;color:#b4b9c3}.clock{font-variant-numeric:tabular-nums;font-size:34px;color:#eceef2}" +
      "h1{font-size:34px;margin:18px 0 6px}.say{font-size:27px;line-height:1.6;margin-top:16px;max-height:58vh;overflow:auto}.say .act{color:#7daafd}" +
      ".next{font-size:22px;color:#b4b9c3;margin-top:18px}.bar{position:relative;height:10px;background:#2b2f37;margin-top:14px}" +
      ".bar i{position:absolute;top:0;bottom:0;left:0;background:#7daafd}.bar b{position:absolute;top:-6px;width:2px;height:22px;background:#eceef2}" +
      "button{font:600 20px inherit;font-family:inherit;margin-right:8px;padding:8px 16px}</style></head><body>" +
      '<div class="top"><span id="pos"></span><span>' + T.alloc + ' <b id="alloc"></b> · ' + T.here + ' <b id="el"></b></span><span class="clock" id="clock"></span></div>' +
      '<div class="bar"><i id="plan"></i><b id="real"></b></div><h1 id="title"></h1><div class="say" id="say"></div><div class="next" id="next"></div>' +
      '<div style="margin-top:18px"><button id="pv">' + T.prev + '</button><button id="nx">' + T.next + '</button><button id="rs">' + T.reset + '</button></div>' +
      "<script>var M=" + data + ";" + PRESENTER_JS + "<\/script></body></html>");
    w.document.close();
    setTimeout(function () { post({ t: "go", i: cur, b: beat }); }, 300);
  }
  var PRESENTER_JS = [
    "var cur=0,t0=Date.now(),slideT=Date.now();",
    "function cmd(c){if(window.opener)window.opener.postMessage({t:'cmd',c:c},'*');}",
    "function sec(s){var p=String(s||'0:00').split(':');return (+p[0])*60+(+p[1]||0);}",
    "var cum=[],acc=0;M.slides.forEach(function(s){cum.push(acc);acc+=sec(s.time);});var total=acc||1;",
    "function esc(x){return String(x||'').replace(/[&<>]/g,function(c){return {'&':'&amp;','<':'&lt;','>':'&gt;'}[c];});}",
    "function render(){var s=M.slides[cur]||{};document.getElementById('pos').textContent=(cur+1)+' / '+M.slides.length+(s.act?' · '+s.act:'');",
    "document.getElementById('title').textContent=s.title||'';document.getElementById('alloc').textContent=s.time||'';",
    "document.getElementById('say').innerHTML=esc(s.say).replace(/\\(([^)]*)\\)/g,'<span class=\"act\">($1)</span>');",
    "var n=M.slides[cur+1];document.getElementById('next').textContent=n?(M.T.up+n.title):M.T.last;}",
    "function tick(){var now=Date.now(),el=(now-t0)/1000;document.getElementById('clock').textContent=new Date().toTimeString().slice(0,8);",
    "document.getElementById('el').textContent=Math.round((now-slideT)/1000)+M.T.sec;var s=M.slides[cur]||{};",
    "var plan=(cum[cur]||0)+Math.min(sec(s.time),(now-slideT)/1000);document.getElementById('plan').style.width=(plan/total*100)+'%';",
    "document.getElementById('real').style.left=(Math.min(el,total)/total*100)+'%';var d=el-plan;document.body.className=d>30?'slow':(d<-30?'fast':'');}",
    "setInterval(tick,250);render();",
    "window.addEventListener('message',function(e){if(e.data&&e.data.t==='go'){if(e.data.i!==cur){cur=e.data.i;slideT=Date.now();}render();}});",
    "document.getElementById('nx').onclick=function(){cmd('next');};document.getElementById('pv').onclick=function(){cmd('prev');};",
    "document.getElementById('rs').onclick=function(){t0=Date.now();slideT=Date.now();};",
    "document.addEventListener('keydown',function(e){if(['ArrowRight',' ','PageDown','Enter'].indexOf(e.key)>=0){e.preventDefault();cmd('next');}if(['ArrowLeft','PageUp','Backspace'].indexOf(e.key)>=0){e.preventDefault();cmd('prev');}});"
  ].join("\n");

  window.deck = { show: show, next: next, prev: prev, count: N, current: function () { return cur; } };
  var start = parseInt((location.hash || "#1").slice(1), 10);
  show(isNaN(start) ? 0 : start - 1, 1);
})();
