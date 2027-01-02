/* ═══════════════════════════════════════════════════════════════════════════
   Dream Delivery · ☁️ 클라우드 실시간 공유 + 🔒 매장 비밀번호
   ───────────────────────────────────────────────────────────────────────────
   · 저장은 이 기기(localStorage)에 먼저 → 곧바로 Firebase Firestore 로 올린다.
     그래서 인터넷이 끊겨도 화면은 그대로 움직이고, 연결되면 그대로 올라간다.
   · 다른 기기(지원님 폰 · PC 크롬/엣지 · 와이프 · 태국인 직원 아이폰)의 변경은
     onSnapshot 으로 바로 받아 화면에 반영한다.
   · 저장 위치 (dream-karrot-shop 프로젝트 · 무료 Spark · 카드 등록 없음)
       shops/dream-delivery/config/main            매장 비밀번호 해시
       shops/dream-delivery/items/{id}             고객 1명 (fbcs_item_{id})
       shops/dream-delivery/cs/{id}                새로 접수한 CS 1건 (fbcs_cs_{id})
       shops/dream-delivery/daylog/{YYYY-MM-DD}    날짜별 송장 마감 기록
       shops/dream-delivery/kv/{key}               그 밖의 작은 값(목록·백업·보관함)
   · 고객 1명 = 문서 1개라서 두 사람이 서로 다른 고객을 동시에 처리해도 덮어쓰지 않는다.
   · 이 파일은 앱 본체(IIFE) 바깥에서 돌며, 저장 호출만 가로챈다(window.lsSet/lsRemove).
     화면 다시 그리기는 앱이 DD_REFRESH 로 알려 준다.
   ═══════════════════════════════════════════════════════════════════════════ */
(function () {
  'use strict';

  var FB_CONF = {
    apiKey: 'AIzaSyBCHp7YWGhFD3lV7tHjDM5MMXDvDSv_nP4',
    authDomain: 'dream-karrot-shop.firebaseapp.com',
    projectId: 'dream-karrot-shop',
    storageBucket: 'dream-karrot-shop.firebasestorage.app',
    messagingSenderId: '388518468471',
    appId: '1:388518468471:web:f8d5f901ca38d6f3369f72'
  };
  var SHOP = ['shops', 'dream-delivery'];

  /* 목록은 두 기기 입력을 합집합으로 (덮어써서 잃지 않게) 합치는 키 */
  var MERGE = { 'fbcs_new_ids': 1, 'fbcs_daylog_index': 1 };

  var CL = {
    on: false, db: null, fs: null, dev: '', applying: false, state: 'boot',
    q: new Map(), timer: 0, pending: 0, lastAt: 0, booted: false, bootP: null,
    bootResolve: null, cfgRef: null, pinHash: '', ownerHash: '', gone: {},
    seen: { items: null, cs: null, daylog: null }, fails: 0, bigWarned: false
  };

  /* ── 작은 도구 ─────────────────────────────────────────── */
  function lsGet(k) { try { return localStorage.getItem(k); } catch (e) { return null; } }
  /* v34 — 저장 실패를 절대 삼키지 않는다: 콘솔 오류 + 화면 위 경고 띠 + 토스트.
     사진·대용량 원본은 store.js(DDStore)가 IndexedDB 로 빼고 가벼운 값만 여기에 쓴다. */
  function storageFail(k, e) {
    console.error('[dd] localStorage 저장 실패 — 공간이 가득 찼을 수 있어요', k, e && (e.name + ': ' + e.message));
    showStoreWarn(e && (e.message || e.name));
  }
  function showStoreWarn(why) {
    try {
      var el = document.getElementById('ddStoreWarn');
      if (!el) {
        el = document.createElement('div');
        el.id = 'ddStoreWarn';
        el.setAttribute('role', 'alert');
        el.innerHTML = '<b>⚠️</b><span></span><button type="button" aria-label="close">✕</button>';
        el.querySelector('button').addEventListener('click', function () { el.classList.remove('on'); });
        (document.body || document.documentElement).appendChild(el);
      }
      var l = lang();
      var tag = ' (v48 · ' + String(why || '?').slice(0, 40) + ')';
      var msg = (l === 'th' ? 'พื้นที่ในเครื่องเต็ม บันทึกลงเครื่องไม่ได้ ถ้ามีอินเทอร์เน็ต สมุดงานจะบันทึกที่เซิร์ฟเวอร์'
        : (l === 'en' ? 'This device is full and could not save. With internet, the ledger is saved on the server.'
          : '이 폰에는 저장하지 못했어요. 인터넷이 되면 장부는 서버에 저장돼요.')) + tag;
      el.querySelector('span').textContent = msg;
      el.classList.add('on');
      if (typeof window.DD_TOAST === 'function') window.DD_TOAST(msg);
    } catch (e2) {}
  }
  window.__ddStorageFail = storageFail;
  function lsPut(k, v) {
    if (window.DDStore && typeof window.DDStore.put === 'function') {
      try { return window.DDStore.put(k, v); } catch (e) { console.error('[dd] store put', k, e); }
    }
    try { localStorage.setItem(k, v); return true; } catch (e) { storageFail(k, e); return false; }
  }
  function lsDel(k) { try { localStorage.removeItem(k); } catch (e) {} if (window.DDStore && window.DDStore.forget) { try { window.DDStore.forget(k); } catch (e2) {} } }
  /* Firestore 에서 온 원본 문자열(o.d/o.v)과 이 기기의 가벼운 문자열 비교 (사진은 IndexedDB 쪽) */
  function lightOf(k, raw) {
    if (window.DDStore && typeof window.DDStore.lightOf === 'function') {
      try { return window.DDStore.lightOf(k, raw); } catch (e) {}
    }
    return raw;
  }

  function devId() {
    var d = lsGet('dd_dev') || '';
    if (!d) {
      d = 'd' + Date.now().toString(36) + Math.random().toString(36).slice(2, 7);
      lsPut('dd_dev', d);
    }
    return d;
  }
  function hash36(s) {
    var h = 2166136261;
    for (var i = 0; i < s.length; i++) { h ^= s.charCodeAt(i); h = Math.imul(h, 16777619); }
    return (h >>> 0).toString(36);
  }
  function docId(key) {
    var e = encodeURIComponent(key);
    return e.length <= 400 ? e : 'h_' + hash36(key);
  }
  function sha256Hex(s) {
    if (!(window.crypto && crypto.subtle)) return Promise.reject(new Error('no-crypto'));
    return crypto.subtle.digest('SHA-256', new TextEncoder().encode(s)).then(function (b) {
      return Array.prototype.map.call(new Uint8Array(b), function (x) {
        return ('0' + x.toString(16)).slice(-2);
      }).join('');
    });
  }
  function localT(k) { return Number(lsGet('ddt_' + k) || 0) || 0; }
  function setLocalT(k, t) { if (t) lsPut('ddt_' + k, String(t)); }

  /* ── 저장 키 → Firestore 위치 ──────────────────────────── */
  function route(k) {
    if (typeof k !== 'string' || k.indexOf('fbcs_') !== 0) return null;
    if (k.indexOf('fbcs_item_') === 0) return { coll: 'items', id: docId(k.slice(10)) };
    if (k === 'fbcs_cs_ids') return { coll: 'kv', id: docId(k) };
    if (k.indexOf('fbcs_cs_') === 0) return { coll: 'cs', id: docId(k.slice(8)) };
    if (k === 'fbcs_daylog_index') return { coll: 'kv', id: docId(k) };
    if (k.indexOf('fbcs_daylog_') === 0) return { coll: 'daylog', id: docId(k.slice(12)) };
    return { coll: 'kv', id: docId(k) };
  }
  function keyOf(coll, docIdRaw) {
    var id = docIdRaw;
    if (coll === 'items') return 'fbcs_item_' + id;
    if (coll === 'cs') return 'fbcs_cs_' + id;
    if (coll === 'daylog') return 'fbcs_daylog_' + id;
    return id;
  }

  /* ── 상태 줄 ───────────────────────────────────────────── */
  var TXT = {
    ko: { boot: '☁️ 연결 중…', live: '☁️ 실시간 공유 중', save: '☁️ 저장 중…', err: '⚠️ 연결이 끊겼어요', local: '📴 이 기기만 저장', locked: '🔒 잠김 — 비밀번호를 넣어 주세요' },
    th: { boot: '☁️ กำลังเชื่อมต่อ…', live: '☁️ กำลังแชร์แบบเรียลไทม์', save: '☁️ กำลังบันทึก…', err: '⚠️ การเชื่อมต่อขาด', local: '📴 บันทึกในเครื่องนี้เท่านั้น', locked: '🔒 ล็อก — ใส่รหัสผ่าน' },
    en: { boot: '☁️ Connecting…', live: '☁️ Live sharing on', save: '☁️ Saving…', err: '⚠️ Connection lost', local: '📴 This device only', locked: '🔒 Locked — enter the passcode' }
  };
  function lang() {
    var l = '';
    try { l = document.documentElement.getAttribute('data-lang') || ''; } catch (e) {}
    return (l === 'th' || l === 'en') ? l : 'ko';
  }
  function tt(k) { return (TXT[lang()] || TXT.ko)[k] || ''; }
  function hhmm(ms) {
    try {
      var d = new Date(ms);
      return ('0' + d.getHours()).slice(-2) + ':' + ('0' + d.getMinutes()).slice(-2);
    } catch (e) { return ''; }
  }
  function setCloud(st) {
    CL.state = st;
    var dot = document.getElementById('cloudDot');
    var el = document.getElementById('cloudText');
    var sp = document.getElementById('cloudSp');
    var setEl = document.getElementById('ddCloudSetText');
    var col = { boot: '#d9a441', live: '#17683a', save: '#d9a441', err: '#b13a2a', local: '#6f6455', locked: '#6f6455' }[st] || '#6f6455';
    var txt = tt(st);
    if (dot) dot.style.background = col;
    if (el) el.textContent = txt;
    if (sp) {
      if (st === 'save' && CL.pending) sp.textContent = String(CL.pending);
      else if (st === 'live' && CL.lastAt) sp.textContent = hhmm(CL.lastAt);
      else sp.textContent = '';
    }
    if (setEl) setEl.textContent = txt + (st === 'live' && CL.lastAt ? ' · ' + hhmm(CL.lastAt) : '');
  }
  function refresh() {
    if (window.__ddRefreshTimer) return;
    window.__ddRefreshTimer = setTimeout(function () {
      window.__ddRefreshTimer = 0;
      if (typeof window.DD_REFRESH === 'function') {
        try { window.DD_REFRESH(); } catch (e) { console.warn('[dd] refresh', e); }
      }
    }, 120);
  }

  /* ── 올리기 ───────────────────────────────────────────── */
  function enqueue(coll, id, data) {
    CL.q.set(coll + '/' + id, { coll: coll, id: id, data: data });
    setCloud('save');
    scheduleFlush();
  }
  function scheduleFlush() {
    if (CL.timer) return;
    CL.timer = setTimeout(flush, 80);
  }
  function flush() {
    CL.timer = 0;
    if (!CL.db || !CL.fs) return;
    var items = Array.from(CL.q.values());
    CL.q.clear();
    items.forEach(function (it) {
      CL.pending++;
      var ref = CL.fs.doc.apply(null, [CL.db].concat(SHOP, [it.coll, it.id]));
      var p = it.data == null ? CL.fs.deleteDoc(ref) : CL.fs.setDoc(ref, it.data);
      p.then(function () {
        CL.pending--;
        CL.lastAt = Date.now();
        setCloud(CL.pending || CL.q.size ? 'save' : 'live');
      }).catch(function (e) {
        CL.pending--;
        CL.fails++;
        console.warn('[dd] write failed', it.coll, it.id, e && e.message);
        setCloud('err');
      });
    });
  }
  function cloudPush(k, raw) {
    if (!CL.on || CL.applying || !k) return;
    var r = route(k);
    if (!r) return;
    var t = Date.now();
    setLocalT(k, t);
    if (raw == null) {
      CL.gone[k] = t;
      enqueue(r.coll, r.id, null);
      return;
    }
    delete CL.gone[k];
    if (raw.length > 700000) {            /* Firestore 문서 1MB 제한 */
      if (!CL.bigWarned) {
        CL.bigWarned = true;
        if (typeof window.DD_TOAST === 'function') window.DD_TOAST('사진이 너무 커서 이 기기에만 저장했어요');
      }
      return;
    }
    if (r.coll === 'kv') enqueue('kv', r.id, { k: k, v: raw, t: t, by: CL.dev });
    else enqueue(r.coll, r.id, { k: k, d: raw, t: t, by: CL.dev });
  }

  /* 앱 본체가 부르는 저장 함수 (localStorage 먼저 → 클라우드) */
  window.lsSet = function (k, v) {
    lsPut(k, v);
    cloudPush(k, String(v));
  };
  window.lsRemove = function (k) {
    lsDel(k);
    cloudPush(k, null);
  };

  /* ── 받기 ─────────────────────────────────────────────── */
  /* ── v33 — 문서 하나를 앱이 읽는 저장 값({k, d, t, by})으로 맞춘다 ─────────
     · 앱이 쓴 문서:       { k:'fbcs_daylog_2026-12-19', d:'{…JSON…}', t, by }
     · 23:50 자동 마감 문서: { date, savedAt, items[], cases, boxes, amount } — d 문자열이 없다.
       (전에는 `typeof o.d === 'string'` 이 아니라서 이 날짜 daylog 가 새 기기에서 통째로 빠졌다)
     · 어느 쪽이든 localStorage 에는 앱이 기대하는 날짜별 JSON 문자열을 넣는다. */
  function daylogRec(coll, d, o) {
    if (typeof o.d === 'string') {
      return { k: (typeof o.k === 'string' && o.k) ? o.k : keyOf(coll, d.id), t: o.t || 0, o: o };
    }
    if (coll !== 'daylog' || !o || !Array.isArray(o.items)) return null;
    var date = String(o.date || d.id || '');
    if (!/^\d{4}-\d{2}-\d{2}$/.test(date)) return null;
    var savedAt = o.savedAt;
    if (typeof savedAt === 'number' || (typeof savedAt === 'string' && /^\d+$/.test(savedAt))) {
      try { savedAt = new Date(Number(savedAt)).toISOString(); } catch (e) { savedAt = ''; }
    }
    if (typeof savedAt !== 'string') savedAt = '';
    var val = JSON.stringify({
      date: date, savedAt: savedAt, items: o.items,
      cases: (o.cases === undefined ? o.items.length : o.cases),
      boxes: (o.boxes === undefined ? o.items.length : o.boxes),
      amount: (o.amount === undefined ? 0 : o.amount)
    });
    var t = Number(o.t || o.savedAt || 0) || 0;
    return { k: 'fbcs_daylog_' + date, t: t, o: { k: 'fbcs_daylog_' + date, d: val, t: t, by: o.by || '' } };
  }

  function applyDocColl(coll, qs) {
    var now = Date.now();
    var seen = {};
    var changed = false;
    var prev = CL.seen[coll];
    CL.applying = true;
    try {
      /* v27 — 같은 저장 키(k)의 문서가 둘 이상(옛 배치 문서 `fbcs_cs_*` + 앱이 쓴 최신 문서)이면
         t(저장 시각)가 가장 큰 것만 쓴다. 예전엔 문서 id 순서대로 덮어써서, 옛 문서가 나중에 적용되면
         방금 한 보류·확인이 옛 값으로 되돌아갔다 (예: cs_20261216_urai ← done → 옛 fbcs_cs_… todo). */
      var best = {};
      qs.forEach(function (d) {
        var o = d.data() || {};
        var rec = daylogRec(coll, d, o);
        if (!rec) return;
        var b = best[rec.k];
        if (!b || rec.t > b.t) best[rec.k] = rec;
      });
      Object.keys(best).forEach(function (k) {
        var o = best[k].o;
        seen[k] = 1;
        if (CL.gone[k] && now - CL.gone[k] < 120000) return;
        if (o.by === CL.dev && now - (o.t || 0) < 4000) return;   /* 방금 내가 쓴 것 */
        if (lsGet(k) !== lightOf(k, o.d)) {
          lsPut(k, o.d);
          changed = true;
        }
        setLocalT(k, o.t || 0);
      });
      /* 다른 기기에서 지운 CS 는 이 기기에서도 지운다 (고객·마감 기록은 지우지 않음) */
      if (prev && coll === 'cs') {
        Object.keys(prev).forEach(function (k) {
          if (seen[k]) return;
          if (CL.gone[k] && now - CL.gone[k] < 120000) return;
          if (lsGet(k) !== null) { lsDel(k); changed = true; }
        });
      }
      CL.seen[coll] = seen;
    } finally {
      CL.applying = false;
    }
    if (changed) refresh();
  }

  /* kv 문서 id → 저장 키. 앱은 encodeURIComponent(key) 로 문서를 만들고, 스케줄러가 쓴 문서는
     인코딩 없는 id(예: 'fbcs_daylog_index')다. 어느 쪽이든 원래 키로 되돌린다. */
  function kvKeyOf(id) {
    var s = String(id || '');
    if (!s) return '';
    try { return decodeURIComponent(s); } catch (e) { return s; }
  }

  function mergeList(k, v) {
    var rem;
    try { rem = JSON.parse(v); } catch (e) { return false; }
    if (!Array.isArray(rem)) return false;
    var cur;
    try { cur = JSON.parse(lsGet(k) || '[]'); } catch (e) { cur = []; }
    if (!Array.isArray(cur)) cur = [];
    if (k === 'fbcs_daylog_index') rem = rem.filter(function (x) { return /^\d{4}-\d{2}-\d{2}$/.test(String(x)); });
    var out = cur.slice();
    var grew = false, localExtra = false;
    rem.forEach(function (x) { if (out.indexOf(x) < 0) { out.push(x); grew = true; } });
    cur.forEach(function (x) { if (rem.indexOf(x) < 0) localExtra = true; });
    if (k === 'fbcs_daylog_index') out.sort().reverse();
    if (grew) lsPut(k, JSON.stringify(out));
    /* 이 기기에만 있던 항목이 서버 목록에 없으면 합집합을 서버로 되돌려 준다(서버 목록 자가 복구) */
    if (localExtra && out.length) {
      var r = route(k);
      if (r && r.coll === 'kv') {
        var t = Date.now();
        setLocalT(k, t);
        enqueue('kv', r.id, { k: k, v: JSON.stringify(out), t: t, by: CL.dev });
      }
    }
    return grew;
  }

  function applyKvSnap(qs) {
    var now = Date.now();
    var changed = false;
    CL.applying = true;
    try {
      qs.forEach(function (d) {
        var o = d.data() || {};
        if (typeof o.v !== 'string') return;
        /* v33 — 일부 kv 문서(스케줄러가 쓴 fbcs_daylog_index)는 k 필드 없이 문서 id 만 있다.
           예전엔 `typeof o.k !== 'string'` 이라 그냥 건너뛰어, 새 기기에서 날짜 목록이 안 들어왔다. */
        var k = (typeof o.k === 'string' && o.k) ? o.k : kvKeyOf(d.id);
        if (!k) return;
        var t = o.t || 0;
        if (route(k) && route(k).coll !== 'kv') return;
        if (CL.gone[k] && now - CL.gone[k] < 120000) return;
        if (o.by === CL.dev && now - t < 4000) return;
        if (MERGE[k]) {
          if (mergeList(k, o.v)) changed = true;
          return;
        }
        if (t <= localT(k)) return;
        if (lsGet(k) !== lightOf(k, o.v)) { lsPut(k, o.v); changed = true; }
        setLocalT(k, t);
      });
    } finally {
      CL.applying = false;
    }
    if (changed) refresh();
  }

  function startSync() {
    if (!CL.db || !CL.fs) return;
    if (CL.on) return;
    hideGate();
    CL.on = true;
    CL.dev = CL.dev || devId();
    setCloud('boot');
    var fs = CL.fs;
    var base = [CL.db].concat(SHOP);
    var onErr = function (tag) {
      return function (e) { console.warn('[dd] snapshot', tag, e && e.message); setCloud('err'); };
    };
    fs.onSnapshot(fs.collection.apply(null, base.concat(['items'])), function (qs) {
      applyDocColl('items', qs);
      if (CL.state === 'boot') setCloud('live');
    }, onErr('items'));
    fs.onSnapshot(fs.collection.apply(null, base.concat(['cs'])), function (qs) {
      applyDocColl('cs', qs);
    }, onErr('cs'));
    fs.onSnapshot(fs.collection.apply(null, base.concat(['daylog'])), function (qs) {
      applyDocColl('daylog', qs);
    }, onErr('daylog'));
    fs.onSnapshot(fs.collection.apply(null, base.concat(['kv'])), function (qs) {
      applyKvSnap(qs);
    }, onErr('kv'));
    setCloud('live');
  }

  /* ── 첫 연결 ──────────────────────────────────────────── */
  function bootDone() {
    CL.booted = true;
    if (CL.bootResolve) { CL.bootResolve(); CL.bootResolve = null; }
  }

  /* ── 🔑 매장 공용 OpenAI 키 (shops/common/config/openai) ─────────────
     · 직원 폰에는 따로 키를 넣지 않으므로 로그인 뒤 이 문서를 읽어 window.__ddSharedAiKey 에 둔다.
     · 부팅 때 한 번 읽고, 1차 GPT 분석(extra.js)이 키를 기다리거나 실패 뒤 다시 부를 때
       window.__ddEnsureAiKey() 로 같은 함수를 쓴다 (한 번 실패해도 다음 호출에서 재시도).
     · 클라우드 자체가 안 될 때는 cloudBoot 의 catch 가 window.__ddAiKeyOffline = true 로 알린다. */
  var AI_KEY_P = null;
  function loadSharedAiKey() {
    if (window.__ddSharedAiKey) return Promise.resolve(window.__ddSharedAiKey);
    if (!CL.db || !CL.fs) return Promise.resolve('');
    if (AI_KEY_P) return AI_KEY_P;
    AI_KEY_P = CL.fs.getDoc(CL.fs.doc(CL.db, 'shops', 'common', 'config', 'openai')).then(function (d) {
      var k = '';
      try { if (d && d.exists && d.exists()) k = String((d.data() || {}).apiKey || ''); } catch (e) {}
      if (k) {
        window.__ddSharedAiKey = k;
        if (window.__ddPaintOaState) window.__ddPaintOaState();
      }
      AI_KEY_P = null;
      return k;
    }).catch(function () { AI_KEY_P = null; return ''; });
    return AI_KEY_P;
  }
  window.__ddEnsureAiKey = loadSharedAiKey;

  function cloudBoot() {
    setCloud('boot');
    CL.dev = devId();
    CL.bootP = new Promise(function (r) { CL.bootResolve = r; });
    var mods = Promise.all([
      import('https://www.gstatic.com/firebasejs/11.6.1/firebase-app.js'),
      import('https://www.gstatic.com/firebasejs/11.6.1/firebase-auth.js'),
      import('https://www.gstatic.com/firebasejs/11.6.1/firebase-firestore.js')
    ]);
    mods.then(function (m) {
      var appMod = m[0], authMod = m[1], fsMod = m[2];
      var app = (appMod.getApps && appMod.getApps().length) ? appMod.getApp() : appMod.initializeApp(FB_CONF);
      CL.fs = fsMod;
      CL.db = fsMod.getFirestore(app);
      var auth = authMod.getAuth(app);
      var signed = auth.currentUser ? Promise.resolve(auth.currentUser)
        : authMod.signInAnonymously(auth).then(function (c) { return c.user; });
      return signed.then(function () {
        try { loadSharedAiKey(); } catch (e) {}
        CL.cfgRef = fsMod.doc.apply(null, [CL.db].concat(SHOP, ['config', 'main']));
        return fsMod.getDoc(CL.cfgRef);
      }).then(function (snap) {
        var cfg = snap && snap.exists ? snap.data() : null;
        if (!cfg || !cfg.pinHash) {
          return sha256Hex('ddpw:1515').then(function (h) {
            var doc = { pinHash: h, createdAt: Date.now(), note: 'Dream Delivery 매장 비밀번호' };
            return fsMod.setDoc(CL.cfgRef, doc, { merge: true }).catch(function () {}).then(function () { return doc; });
          });
        }
        return cfg;
      }).then(function (cfg) {
        CL.pinHash = (cfg && cfg.pinHash) || '';
        CL.ownerHash = (cfg && cfg.ownerPinHash) || '';
        /* v28 — 운영 config/main 에 ownerPinHash 가 없을 때(사장 비밀번호를 바꾼 적 없음)
           빈 값으로 기기의 사장 해시(dd_pin_owner_local)를 덮어쓰면 사장(3535)이 새로고침마다
           잠금 화면으로 떨어졌다. 서버 값이 있을 때만 덮어쓰고, 없으면 이 기기 해시를 그대로 쓴다. */
        if (CL.pinHash) lsPut('dd_pin_local', CL.pinHash);
        if (CL.ownerHash) lsPut('dd_pin_owner_local', CL.ownerHash);
        var ok = lsGet('dd_pin_ok') || '';
        var own = CL.ownerHash || lsGet('dd_pin_owner_local') || '';
        if (ok && ok !== CL.pinHash && !(own && ok === own)) { lsDel('dd_pin_ok'); ok = ''; }
        bootDone();
        /* v38 (2026-12-25 지원님): 페이지를 열 때(새로고침·홈 화면 실행)는 PIN 이 이미 통과된 기기라도
           이전 역할(dd_role: owner/staff)을 되살리지 않고 항상 직원 3버튼 허브로 시작한다.
           사장 모드(3535)는 열린 화면 우측 상단 🔒 자물쇠로 들어간다. */
        if (ok && (ok === CL.pinHash || (own && ok === own))) { enterRole('staff', { startHub: true }); startSync(); }
        else { gateReady(); showGate(false); setCloud('locked'); }
        watchConfig(fsMod);
      });
    }).catch(function (err) {
      console.warn('[dd] boot failed', err && err.message);
      window.__ddAiKeyOffline = true;      /* 클라우드 없음 → 공용 AI 키도 받을 수 없다 */
      setCloud('local');
      var ok = lsGet('dd_pin_ok') || '';
      bootDone();
      gateReady();
      if (ok) { hideGate(); enterRole('staff', { startHub: true }); }   /* v38 — 열 때마다 직원 3버튼 허브 */
      else showGate(true);
    });
  }

  function watchConfig(fsMod) {
    if (!CL.cfgRef) return;
    fsMod.onSnapshot(CL.cfgRef, function (snap) {
      if (!snap || !snap.exists()) return;
      var o = snap.data() || {};
      if (o.ownerPinHash && o.ownerPinHash !== CL.ownerHash) {
        CL.ownerHash = o.ownerPinHash;      /* 다른 기기에서 사장 비밀번호를 바꿈 */
        lsPut('dd_pin_owner_local', CL.ownerHash);
      }
      var h = o.pinHash;
      if (!h || h === CL.pinHash) return;
      CL.pinHash = h;                      /* 다른 기기에서 비밀번호를 바꿈 */
      lsPut('dd_pin_local', h);
    }, function () {});
  }

  /* ── 🔒 매장 비밀번호 (기기당 1회 · 설정에서 변경) ─────── */
  var pinBuf = '';
  var pinBusy = false;

  function gateReady() {
    var pad = document.getElementById('pinPad');
    if (pad) pad.classList.remove('wait');
  }
  function showGate(offline) {
    var g = document.getElementById('pinGate');
    if (!g) return;
    pinBuf = '';
    pinBusy = false;
    g.hidden = false;
    g.classList.add('on');
    var m = document.getElementById('pinMsg');
    if (m) m.textContent = '';
    var off = document.getElementById('pinOffline');
    if (off) off.hidden = !offline;
    paintPin();
  }
  function hideGate() {
    var g = document.getElementById('pinGate');
    if (!g) return;
    g.classList.remove('on');
    g.hidden = true;
    pinBuf = '';
  }
  function paintPin() {
    var dots = document.querySelectorAll('#pinDots i');
    for (var i = 0; i < dots.length; i++) dots[i].classList.toggle('on', i < pinBuf.length);
  }
  function pinKey(k) {
    if (pinBusy) return;
    if (k === 'del') { pinBuf = pinBuf.slice(0, -1); paintPin(); return; }
    if (k === 'ok') { if (pinBuf.length === 4) checkPin(pinBuf); return; }
    if (!/^\d$/.test(k) || pinBuf.length >= 4) return;
    pinBuf += k;
    paintPin();
    if (pinBuf.length === 4) checkPin(pinBuf);
  }
  function shake() {
    var card = document.querySelector('.pin-card');
    if (!card) return;
    card.classList.add('shake');
    setTimeout(function () { card.classList.remove('shake'); }, 420);
  }
  function checkPin(pin) {
    pinBusy = true;
    var pad = document.getElementById('pinPad');
    if (pad) pad.classList.add('wait');
    var go = function () {
      var staffT = CL.pinHash || lsGet('dd_pin_local') || '';
      var ownerT = CL.ownerHash || lsGet('dd_pin_owner_local') || '';
      /* 화면·기기에 숫자는 적지 않는다 — 기본값은 앱 안에서만 만든다 */
      var pStaff = staffT ? Promise.resolve(staffT)
        : sha256Hex('ddpw:1515').then(function (h) { lsPut('dd_pin_local', h); return h; });
      var pOwner = ownerT ? Promise.resolve(ownerT)
        : sha256Hex('ddpw:3535').then(function (h) { lsPut('dd_pin_owner_local', h); return h; });
      Promise.all([pStaff, pOwner]).then(function (pair) {
        return sha256Hex('ddpw:' + pin).then(function (h) {
          var role = '';
          if (h === pair[0]) role = 'staff';
          else if (h === pair[1]) role = 'owner';
          if (!role) {
            pinBusy = false;
            pinBuf = '';
            paintPin();
            if (pad) pad.classList.remove('wait');
            var m = document.getElementById('pinMsg');
            if (m) m.textContent = lang() === 'th' ? 'รหัสไม่ถูกต้อง' : (lang() === 'en' ? 'Wrong passcode' : '비밀번호가 달라요');
            shake();
            return;
          }
          lsPut('dd_pin_ok', h);
          lsPut('dd_role', role);
          if (role === 'staff') lsPut('dd_pin_local', h); else lsPut('dd_pin_owner_local', h);
          pinBusy = false;
          if (pad) pad.classList.remove('wait');
          hideGate();
          if (CL.db) { if (!CL.on) startSync(); else setCloud('live'); }
          else setCloud('local');
          /* v38 — 직원(1515)으로 들어오면 항상 3버튼 허브부터 · 사장(3535)은 기존 그대로 */
          enterRole(role, role === 'staff' ? { startHub: true } : null);
          refresh();
        });
      }).catch(function () {
        pinBusy = false;
        if (pad) pad.classList.remove('wait');
        var m = document.getElementById('pinMsg');
        if (m) m.textContent = lang() === 'th' ? 'ลองอีกครั้ง' : (lang() === 'en' ? 'Tap again' : '다시 눌러 주세요');
      });
    };
    if (CL.bootP && !CL.booted) CL.bootP.then(go); else go();
  }

  /* 역할 화면 켜기 — role.js 가 window.DD_ROLE_ENTER 로 받는다
     v38 — opts.startHub: 직원 화면을 3버튼 허브(STAB='hub')부터 새로 시작 */
  function enterRole(role, opts) {
    var r = (role === 'owner') ? 'owner' : 'staff';
    lsPut('dd_role', r);
    if (typeof window.DD_ROLE_ENTER === 'function') {
      try { window.DD_ROLE_ENTER(r, opts || null); } catch (e) { console.warn('[dd] role enter', e); }
    }
  }

  /* v31 — 상단 자물쇠: 사장님 → 직원 1탭 전환 (드림 정산과 같은 UX)
     · dd_pin_ok 를 직원 해시로 바꿔 둠 → 새로고침해도 직원(1515)으로 남는다.
     · 사장님(3535)으로 돌아갈 때는 상단 🔑 사장님 → PIN 게이트에서 3535. */
  function lockToStaff() {
    var staffT = CL.pinHash || lsGet('dd_pin_local') || '';
    var p = staffT ? Promise.resolve(staffT)
      : sha256Hex('ddpw:1515').then(function (h) { lsPut('dd_pin_local', h); return h; });
    p.then(function (h) {
      lsPut('dd_pin_ok', h);
      lsPut('dd_role', 'staff');
      enterRole('staff', { startHub: true });
      try { refresh(); } catch (e) {}
    }).catch(function () {});
  }

  /* v31 — 상단 🔑 사장님: PIN 게이트를 다시 열어 사장님(3535)·직원(1515) 중 새 번호로 들어간다 */
  function openGate(subText) {
    showGate(!CL.on && !CL.db);
    var sub = document.getElementById('pinSub');
    if (sub && subText) sub.textContent = subText;
    gateReady();
  }

  function changePin(a, b, role, cb) {
    if (typeof role === 'function') { cb = role; role = 'staff'; }
    var owner = (role === 'owner');
    var fail = function (msg) { if (cb) cb(false, msg); };
    if (!/^\d{4}$/.test(a)) return fail('4자리 숫자로 정해 주세요');
    if (a !== b) return fail('두 번 넣은 비밀번호가 달라요');
    sha256Hex('ddpw:' + a).then(function (h) {
      /* v26 — dd_pin_ok 에는 지금 이 기기를 연 해시가 들어 있다(직원=옛 pinHash, 사장=옛 ownerHash).
         사장 비밀번호를 바꿀 때 옛 조건(dd_pin_ok === CL.pinHash)은 사장 해시와 비교해서 늘 거짓 →
         dd_pin_ok 가 옛 사장 해시로 남아 새로고침하면 잠금 화면으로 떨어졌다. */
      var prevStaff = CL.pinHash || lsGet('dd_pin_local') || '';
      var prevOwner = CL.ownerHash || lsGet('dd_pin_owner_local') || '';
      var okNow = lsGet('dd_pin_ok') || '';
      var roleNow = lsGet('dd_role') || '';
      var done = function () {
        if (owner) {
          CL.ownerHash = h;
          lsPut('dd_pin_owner_local', h);
          if (roleNow === 'owner' && okNow === prevOwner) lsPut('dd_pin_ok', h);
        } else {
          CL.pinHash = h;
          lsPut('dd_pin_local', h);
          if (roleNow !== 'owner' && (!okNow || okNow === prevStaff)) lsPut('dd_pin_ok', h);
        }
        if (cb) cb(true, '');
      };
      if (CL.db && CL.cfgRef && CL.fs) {
        var doc = owner ? { ownerPinHash: h, ownerPinAt: Date.now() } : { pinHash: h, updatedAt: Date.now() };
        CL.fs.setDoc(CL.cfgRef, doc, { merge: true })
          .then(done).catch(function () { done(); });
      } else done();
    }).catch(function () { fail('이 브라우저에서는 비밀번호를 바꿀 수 없어요'); });
  }

  /* ── 📲 설치 (PC 크롬/엣지 주소창 ⊕ · 폰 홈 화면) ──────── */
  var installEvt = null;
  window.addEventListener('beforeinstallprompt', function (e) {
    e.preventDefault();
    installEvt = e;
    var b = document.getElementById('ddInstall');
    if (b) b.hidden = false;
  });
  window.addEventListener('appinstalled', function () {
    installEvt = null;
    var b = document.getElementById('ddInstall');
    if (b) b.hidden = true;
  });
  function install() {
    if (installEvt) {
      installEvt.prompt();
      installEvt.userChoice.then(function () { installEvt = null; }).catch(function () {});
      return true;
    }
    return false;
  }
  function isStandalone() {
    try {
      return (window.matchMedia && window.matchMedia('(display-mode: standalone)').matches) ||
        navigator.standalone === true;
    } catch (e) { return false; }
  }

  /* ── 서비스 워커 (인터넷 없어도 열리게) ───────────────── */
  if ('serviceWorker' in navigator) {
    window.addEventListener('load', function () {
      navigator.serviceWorker.register('./sw.js?v=45').then(function (reg) {
        /* v47 — 켜 둔 화면도 새 버전으로: 다시 볼 때 · 20분마다 새 버전을 찾는다 */
        var at = Date.now();
        function look() { if (Date.now() - at < 60000) return; at = Date.now(); reg.update().catch(function () {}); }
        document.addEventListener('visibilitychange', function () { if (!document.hidden) look(); });
        setInterval(look, 20 * 60000);
      }).catch(function () {});
    });
    /* 새 버전이 깔리면 다시 연다. 글자를 쓰는 중이면 기다렸다가, 다른 화면에 다녀올 때 바꾼다 */
    var had = !!navigator.serviceWorker.controller, want = false;
    var busy = function () { return Array.prototype.some.call(document.querySelectorAll('input,textarea'), function (x) { return x.getClientRects().length && /^(text|search|tel|number|textarea)$/.test(x.type) && x.value !== x.defaultValue; }); };
    var swap = function () { if (want && !busy()) { want = false; location.reload(); } };
    navigator.serviceWorker.addEventListener('controllerchange', function () { if (!had) { had = true; return; } want = true; swap(); });
    document.addEventListener('visibilitychange', swap);
  }

  /* ── 다른 앱 저장소 읽기 (읽기 전용 · v30) ───────────────────
     · 📦 아침 포장 통합 보드가 `드림 정산` 의 당일 고객 분류표를 읽어 온다.
         readShopColl('dream-sales', 'sales' | 'keep' | 'kv')
     · 읽기만 한다(get collection) — 이 경로로는 아무것도 쓰지 않는다.
     · 로그인·설정이 끝날 때까지(CL.booted) 잠깐 기다렸다가(최대 10초),
       오프라인이거나 실패하면 null 을 돌려준다. */
  function readShopColl(shop, coll) {
    var t0 = Date.now();
    var ready = new Promise(function (resolve) {
      (function tick() {
        if (CL.booted && CL.db && CL.fs) { resolve(true); return; }
        if (CL.booted && !CL.db) { resolve(false); return; }
        if (Date.now() - t0 > 10000) { resolve(false); return; }
        setTimeout(tick, 120);
      })();
    });
    return ready.then(function (ok) {
      if (!ok || !CL.db || !CL.fs) return null;
      var ref = CL.fs.collection.apply(null, [CL.db, 'shops', String(shop), String(coll)]);
      return CL.fs.getDocs(ref).then(function (qs) {
        var out = [];
        qs.forEach(function (d) {
          var o = Object.assign({}, d.data() || {});
          o._id = d.id;
          out.push(o);
        });
        return out;
      });
    }).catch(function (e) {
      console.warn('[dd] readShopColl', shop, coll, e && e.message);
      return null;
    });
  }

  /* ── 바깥에 알려 주는 것 ──────────────────────────────── */
  window.DDCloud = {
    /* 검사용(로컬 테스트) — 저장소 동기화 함수를 가짜 스냅샷으로 직접 돌려 본다 */
    _testApply: { kv: applyKvSnap, coll: applyDocColl },
    readShopColl: readShopColl,
    paint: function () { setCloud(CL.state); },
    install: install,
    canInstall: function () { return !!installEvt; },
    isStandalone: isStandalone,
    changePin: changePin,
    lockToStaff: lockToStaff,
    openGate: openGate,
    role: function () { return lsGet('dd_role') || 'staff'; },
    state: function () { return CL.state; },
    ready: function () { return CL.on; },
    /* 🤖 AI 테스트 탭 — shops/dream-delivery/{coll}/{id} 문서 하나를 읽어 온다.
       (아침 출고 스캔 결과가 ai_dispatch/latest 에 있다. 읽기 전용 — 쓰지 않는다.)
       앱이 Firebase 를 막 켜는 중이거나 PIN 앞에서 부를 수 있어서,
       로그인·설정이 끝날 때까지(CL.booted) 잠깐 기다렸다가(최대 10초) 읽는다.
       (db 객체만 있고 익명 로그인이 끝나기 전에 읽으면 permission-denied 가 난다) */
    readDoc: function (coll, id) {
      var t0 = Date.now();
      var ready = new Promise(function (resolve) {
        (function tick() {
          if (CL.booted && CL.db && CL.fs) { resolve(true); return; }
          if (CL.booted && !CL.db) { resolve(false); return; }   /* 오프라인 */
          if (Date.now() - t0 > 10000) { resolve(false); return; }
          setTimeout(tick, 120);
        })();
      });
      return ready.then(function (ok) {
        if (!ok || !CL.db || !CL.fs) return null;
        var ref = CL.fs.doc.apply(null, [CL.db].concat(SHOP, [coll, id]));
        return CL.fs.getDoc(ref).then(function (snap) {
          return (snap && snap.exists && snap.exists()) ? (snap.data() || {}) : null;
        });
      });
    }
  };

  /* ── 잠금 화면 입력 (숫자판 · PC 키보드) ──────────────── */
  function gateOpen() {
    var g = document.getElementById('pinGate');
    return !!(g && !g.hidden && g.classList.contains('on'));
  }
  function wireGate() {
    var pad = document.getElementById('pinPad');
    if (pad) {
      pad.addEventListener('click', function (e) {
        var b = e.target && e.target.closest ? e.target.closest('button[data-k]') : null;
        if (b) pinKey(b.getAttribute('data-k'));
      });
    }
    document.addEventListener('keydown', function (e) {
      if (!gateOpen()) return;
      if (/^[0-9]$/.test(e.key)) { pinKey(e.key); e.preventDefault(); }
      else if (e.key === 'Backspace') { pinKey('del'); e.preventDefault(); }
      else if (e.key === 'Enter') { pinKey('ok'); e.preventDefault(); }
    });
  }

  /* 시작 */
  if (document.readyState === 'loading') {
    document.addEventListener('DOMContentLoaded', function () { wireGate(); cloudBoot(); });
  } else {
    wireGate();
    cloudBoot();
  }
})();
