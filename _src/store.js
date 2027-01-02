/* ═══════════════════════════════════════════════════════════════════════════
   Dream Delivery · 🗄️ 저장공간 분리 (v34 · 2026-12-24)
   ───────────────────────────────────────────────────────────────────────────
   · 문제: 사진 base64(약 3.9MB)가 고객 문서 JSON 안에 그대로 들어가
     localStorage(같은 github.io 오리진 5MB 한도 공유)를 85%까지 채워 12/19부터 저장이 멈췄다.
   · 해결: 값(JSON 문자열) 안의 사진 data URL(`data:image/...`, 300자 이상)은
     **IndexedDB(`dd_media_v34` / store `photos`)** 로 따로 저장하고,
     localStorage 에는 같은 자리에 `\u0001ddphoto:<경로>` 표시만 남긴 가벼운 JSON 을 둔다.
     · 앱이 readJSON 으로 읽을 때 DDStore.hydrate(k, obj) 가 메모리 캐시(MEM)로 즉시 되돌린다(동기).
     · 이미 localStorage 에 들어 있던 옛 사진은 부팅 때 1회 자동 이관 후 localStorage 에서 지운다.
     · Firestore 로 올라가는 값(o.d)은 원본 그대로다 — cloud.js 가 원본 문자열을 넘긴다.
     · 저장 실패는 절대 삼키지 않는다 — window.__ddStorageFail(cloud.js)이 콘솔 오류 + 상단 경고 띠를 띄운다.
   ───────────────────────────────────────────────────────────────────────────
   API:  DDStore.ready (Promise) · hydrate(k, obj) · put(k, raw) · lightOf(k, raw)
         splitRaw(raw) · forget(k) · stats() · _mem · isReady()
   ═══════════════════════════════════════════════════════════════════════════ */
(function () {
  'use strict';

  var DB_NAME = 'dd_media_v34';
  var STORE = 'photos';
  var TOKEN = '\u0001ddphoto:';      /* 사진이 있던 자리 표시 (원래 문자열로 되돌린다) */
  var MINLEN = 120;                  /* 이보다 긴 data:image 문자열만 사진으로 본다 */

  var MEM = {};                      /* k -> { '경로': dataURL }  동기 캐시 */
  var dbp = null;
  var ready = false;
  var readyResolve = null;
  var READY_P = new Promise(function (res) { readyResolve = res; });
  var STAT = { migrated: 0, migratedBytes: 0, idbFail: 0 };

  /* ── IndexedDB ─────────────────────────────────────────── */
  function idbOpen() {
    if (dbp) return dbp;
    dbp = new Promise(function (res) {
      try {
        if (!window.indexedDB) { res(null); return; }
        var rq = indexedDB.open(DB_NAME, 1);
        rq.onupgradeneeded = function () {
          try { if (!rq.result.objectStoreNames.contains(STORE)) rq.result.createObjectStore(STORE); } catch (e) {}
        };
        rq.onsuccess = function () { rq.result.onclose = function () { dbp = null; }; res(rq.result); };
        rq.onerror = function () { dbp = null; res(null); };       /* v47 — 한 번 실패해도 다음에 다시 연다 */
        rq.onblocked = function () { dbp = null; res(null); };
      } catch (e) { dbp = null; res(null); }
    });
    return dbp;
  }
  /* v47 — 탭이 많은 폰은 저장소 연결이 끊길 수 있다 → 새로 연결해 두 번 더 해 보고, 그래도 안 될 때만 실패 */
  function again(run, reset) {
    var n = 0;
    return (function go() {
      return run().then(function (x) {
        if (x.ok || n >= 2 || !window.indexedDB) return x;
        n++; reset();
        return new Promise(function (res) { setTimeout(res, n * 700); }).then(go);
      });
    })();
  }
  function idbRun(mode, fn) { return again(function () { return idbTry(mode, fn); }, function () { dbp = null; }); }
  function idbTry(mode, fn) {
    return idbOpen().then(function (db) {
      if (!db) return { ok: false, why: 'no-idb' };
      return new Promise(function (res) {
        try {
          var tx = db.transaction(STORE, mode);
          var rq = fn(tx.objectStore(STORE));
          tx.oncomplete = function () { res({ ok: true, val: rq ? rq.result : undefined }); };
          tx.onerror = function () { res({ ok: false, why: 'tx' }); };
          tx.onabort = function () { res({ ok: false, why: 'abort' }); };
        } catch (e) { res({ ok: false, why: 'ex' }); }
      });
    }).catch(function () { return { ok: false, why: 'promise' }; });
  }
  function idbPut(k, photos) {
    var val = { k: k, photos: photos, at: Date.now() };
    return idbRun('readwrite', function (st) { return st.put(val, k); }).then(function (r) {
      if (!r.ok) {
        STAT.idbFail++;
        console.error('[dd] IndexedDB 사진 저장 실패', k, r.why);
        if (typeof window.__ddStorageFail === 'function') window.__ddStorageFail(k, { name: 'IndexedDB', message: r.why });
      }
      return r.ok;
    });
  }
  function idbDel(k) { return idbRun('readwrite', function (st) { return st.delete(k); }); }
  function idbAll() {
    return idbOpen().then(function (db) {
      if (!db) return [];
      return new Promise(function (res) {
        var out = [];
        try {
          var tx = db.transaction(STORE, 'readonly');
          var rq = tx.objectStore(STORE).openCursor();
          rq.onsuccess = function () {
            var c = rq.result;
            if (c) { out.push(c.value); c.continue(); } else res(out);
          };
          rq.onerror = function () { res(out); };
        } catch (e) { res(out); }
      });
    }).catch(function () { return []; });
  }

  /* ── 나누기 / 되돌리기 ─────────────────────────────────── */
  function walkSplit(v, path, photos) {
    if (typeof v === 'string') {
      if (v.length >= MINLEN && v.indexOf('data:image') >= 0) {
        photos[path] = v;
        return TOKEN + path;
      }
      return v;
    }
    if (Array.isArray(v)) {
      for (var i = 0; i < v.length; i++) v[i] = walkSplit(v[i], path ? (path + '.' + i) : String(i), photos);
      return v;
    }
    if (v && typeof v === 'object') {
      for (var kk in v) {
        if (Object.prototype.hasOwnProperty.call(v, kk)) {
          v[kk] = walkSplit(v[kk], path ? (path + '.' + kk) : kk, photos);
        }
      }
      return v;
    }
    return v;
  }
  function splitRaw(raw) {
    if (raw === null || raw === undefined) return { light: raw, photos: null };
    var s = String(raw);
    if (s.indexOf('data:image') < 0) return { light: s, photos: null };   /* 빠른 길 — 사진 없음 */
    var obj;
    try { obj = JSON.parse(s); } catch (e) { return { light: s, photos: null }; }
    var photos = {};
    obj = walkSplit(obj, '', photos);
    if (!Object.keys(photos).length) return { light: s, photos: null };
    return { light: JSON.stringify(obj), photos: photos };
  }
  function walkRestore(v, photos) {
    if (typeof v === 'string') {
      if (v.indexOf(TOKEN) === 0) {
        var p = v.slice(TOKEN.length);
        return (photos && photos[p] !== undefined) ? photos[p] : v;
      }
      return v;
    }
    if (Array.isArray(v)) {
      for (var i = 0; i < v.length; i++) v[i] = walkRestore(v[i], photos);
      return v;
    }
    if (v && typeof v === 'object') {
      for (var kk in v) {
        if (Object.prototype.hasOwnProperty.call(v, kk)) v[kk] = walkRestore(v[kk], photos);
      }
      return v;
    }
    return v;
  }
  /* localStorage 에서 읽은 가벼운 객체에 사진을 되돌려 준다 (MEM 캐시 · 동기) */
  function hydrate(k, obj) {
    var ph = MEM[k];
    if (!ph || !obj || typeof obj !== 'object') return obj;
    return walkRestore(obj, ph);
  }
  /* Firestore 에서 온 원본 문자열과 localStorage 에 있는 가벼운 문자열이 같은지 비교용 */
  function lightOf(k, raw) { return splitRaw(raw).light; }

  /* ── v46 (2027-01-03) 🧺 넘침 칸 — localStorage 가 꽉 차도 저장이 멈추지 않는다 ─────────
     · 같은 github.io 주소의 앱들이 5MB 칸 하나를 나눠 쓴다(당근 사진 약 2.2MB · 정산 약 1.7MB · 택배 약 0.5MB).
       꽉 차면 예전에는 경고만 띄우고 **옛 값이 화면에 남았다.**
     · 이제 자기 키(fbcs_ · dd_ · del_ · ddt_)를 못 쓰면 메모리(SPILL) + IndexedDB(dd_spill_v1)에 둔다.
       읽기 · 쓰기 · 지우기가 모두 이 자리를 거치므로(localStorage 함수 감싸기) 앱 나머지 코드는 그대로다.
     · 진짜 칸에 값이 있으면 그것이 최신이다. 넘긴 키는 IndexedDB 에 적힌 것을 확인한 뒤에만 진짜 칸에서 지운다.
     · 다른 앱 키는 읽지도 쓰지도 지우지도 않는다. 서버(Firestore) 자료도 건드리지 않는다. */
  var SP = {}, SP_GONE = {}, spLoaded = false, spDb = null, spFail = 0;
  var LSP = window.Storage && window.Storage.prototype;
  var nGet = LSP && LSP.getItem, nSet = LSP && LSP.setItem, nDel = LSP && LSP.removeItem;
  var has = function (o, k) { return Object.prototype.hasOwnProperty.call(o, k); };
  function isLs(s) { try { return s === window.localStorage; } catch (e) { return false; } }
  function isQuota(e) { var n = String((e && e.name) || ''), c = e && e.code; return n === 'QuotaExceededError' || n === 'NS_ERROR_DOM_QUOTA_REACHED' || c === 22 || c === 1014 || /quota/i.test(String((e && e.message) || '')); }
  function spOpen() {
    if (spDb) return spDb;
    spDb = new Promise(function (res) {
      try {
        var rq = indexedDB.open('dd_spill_v1', 1);
        rq.onupgradeneeded = function () { rq.result.createObjectStore('kv'); };
        rq.onsuccess = function () { rq.result.onclose = function () { spDb = null; }; res(rq.result); }; rq.onerror = rq.onblocked = function () { spDb = null; res(null); };
      } catch (e) { spDb = null; res(null); }
    });
    return spDb;
  }
  function spRun(mode, fn) { return again(function () { return spTry(mode, fn); }, function () { spDb = null; }); }
  function spTry(mode, fn) {
    return spOpen().then(function (db) {
      if (!db) return { ok: false };
      return new Promise(function (res) {
        try { var tx = db.transaction('kv', mode), rq = fn(tx.objectStore('kv')); tx.oncomplete = function () { res({ ok: true, val: rq && rq.result }); }; tx.onerror = tx.onabort = function () { res({ ok: false }); }; }
        catch (e) { res({ ok: false }); }
      });
    }).catch(function () { return { ok: false }; });
  }
  /* 같은 폰의 다른 창에 바로 알린다 (넘긴 키는 localStorage 가 안 바뀌어 storage 신호가 안 온다) */
  var BC = null; try { BC = new BroadcastChannel('dd_spill_v1'); } catch (e) {}
  function tell(m) { try { if (BC) BC.postMessage(m); } catch (e) {} }
  if (BC) BC.onmessage = function (ev) { var m = ev.data || {}; if (!m.k || !isOwnKey(m.k) || (m.del ? !has(SP, m.k) : SP[m.k] === m.v)) return; if (m.del) delete SP[m.k]; else SP[m.k] = m.v; if (m.k.indexOf('fbcs_') === 0) paintSoon(); };
  /* 장부 내용이 바뀐 때만, 모아서 한 번 다시 그린다 (창끼리 끝없이 주고받지 않게) */
  var paintT = 0; function paintSoon() { if (!paintT) paintT = setTimeout(function () { paintT = 0; refreshAll(); }, 200); }
  function spill(k, v) {
    var same = SP[k] === v; SP[k] = v; delete SP_GONE[k]; if (same && spLoaded) return; tell({ k: k, v: v });
    spRun('readwrite', function (st) { return st.put({ k: k, v: v, at: Date.now() }, k); }).then(function (r) {
      if (r.ok) { if (SP[k] === v) { try { nDel.call(localStorage, k); } catch (e) {} } return; }
      spFail++;                                      /* 큰 저장소도 안 될 때만 경고 */
      if (typeof window.__ddStorageFail === 'function') window.__ddStorageFail(k, { name: 'IndexedDB', message: '큰 저장소' });
    });
  }
  function unspill(k) { if (has(SP, k)) { delete SP[k]; tell({ k: k, del: 1 }); } if (!spLoaded) SP_GONE[k] = 1; spRun('readwrite', function (st) { return st.delete(k); }); }
  if (nGet && nSet && nDel) {
    LSP.getItem = function (k) { k = String(k); if (has(SP, k) && isLs(this)) return SP[k]; return nGet.call(this, k); };
    LSP.setItem = function (k, v) {
      k = String(k); v = String(v);
      if (!isLs(this) || !isOwnKey(k)) return nSet.call(this, k, v);
      try { nSet.call(this, k, v); } catch (e) { if (!isQuota(e)) throw e; spill(k, v); tidySoon(); return; }
      if (has(SP, k) || !spLoaded) unspill(k);
    };
    LSP.removeItem = function (k) { k = String(k); nDel.call(this, k); if (isLs(this) && isOwnKey(k) && (has(SP, k) || !spLoaded)) unspill(k); };
    /* 다른 탭이 넘기거나 지운 키 맞추기 */
    window.addEventListener('storage', function (ev) {
      var k = ev.key; if (!k || !isOwnKey(k)) return;
      if (ev.newValue !== null) { if (has(SP, k)) delete SP[k]; return; }
      if (has(SP, k)) return;
      spRun('readonly', function (st) { return st.get(k); }).then(function (r) { if (r.ok && r.val && nGet.call(localStorage, k) === null && !has(SP, k)) { SP[k] = r.val.v; if (k.indexOf('fbcs_') === 0) paintSoon(); } });
    });
  }
  function spLoad() {
    return spRun('readonly', function (st) { return st.getAll(); }).then(function (r) {
      ((r.ok && r.val) || []).forEach(function (x) {
        if (!x || !x.k || SP_GONE[x.k] || has(SP, x.k)) return;
        if (nGet && nGet.call(localStorage, x.k) !== null) { spRun('readwrite', function (st) { return st.delete(x.k); }); return; }
        SP[x.k] = x.v;
      });
      spLoaded = true; SP_GONE = {};
    });
  }
  /* 칸이 80% 넘게 차면 지난 날짜 기록 · 지난 송장 묶음 · 백업부터 넘겨 다른 앱이 쓸 자리를 만든다 */
  var TIDY_HIGH = 4200000, TIDY_LOW = 3800000, tidyT = 0;
  function lsUsed() { var n = 0; try { for (var i = 0; i < localStorage.length; i++) { var k = localStorage.key(i); n += k.length + (nGet.call(localStorage, k) || '').length; } } catch (e) {} return n; }
  function dayKo() { return new Date(Date.now() + 9 * 36e5).toISOString().slice(0, 10); }
  function tidy() {
    tidyT = 0; if (!nGet || !spLoaded) return 0;
    var used = lsUsed(); if (used < TIDY_HIGH) return 0;
    var list = [], moved = 0;
    for (var i = 0; i < localStorage.length; i++) { var k = localStorage.key(i), m = /^fbcs_daylog_(\d{4}-\d{2}-\d{2})$/.exec(k); if (k === 'fbcs_reset_backup' || k === 'fbcs_cj_archives') list.push(['0', k]); else if (m && m[1] < dayKo()) list.push([m[1], k]); }
    list.sort(function (a, b) { return a[0] < b[0] ? -1 : 1; });
    list.forEach(function (x) { if (used < TIDY_LOW) return; var v = nGet.call(localStorage, x[1]); if (v === null) return; used -= x[1].length + v.length; moved++; spill(x[1], v); });
    return moved;
  }
  function tidySoon() { if (!tidyT) tidyT = setTimeout(tidy, 1500); }

  /* ── 넣기 (localStorage 가벼운 값 + IndexedDB 사진) ─────── */
  function rawSet(k, light) {
    try { localStorage.setItem(k, light); return true; }
    catch (e) {
      if (typeof window.__ddStorageFail === 'function') window.__ddStorageFail(k, e);
      return false;
    }
  }
  function put(k, raw) {
    var sp = splitRaw(raw);
    if (sp.photos) {
      MEM[k] = sp.photos;
      idbPut(k, sp.photos);                        /* 비동기 저장 (실패하면 경고) */
    } else if (raw !== null && raw !== undefined && String(raw).indexOf('data:image') < 0 && MEM[k]) {
      delete MEM[k];                               /* 사진이 빠진 새 값 → 저장돼 있던 사진도 지운다 */
      idbDel(k);
    }
    return rawSet(k, sp.light);
  }
  function forget(k) {
    if (MEM[k]) delete MEM[k];
    idbDel(k);
  }

  /* ── 옛 사진 1회 자동 이관 (localStorage → IndexedDB) ─────
     v43 (2026-12-30) — 🚨 같은 오리진의 **다른 앱 키**는 절대 건드리지 않는다.
     jiwoncap1516-creator.github.io 는 dream-karrot(dkpw_* · dkonly_*) · dream-sales 등과 localStorage 를 공유한다.
     남의 키(예: dream-karrot `dkpw_items_v1` 상품 배열의 thumb/thumb2 dataURL)까지 토큰으로 바꾸면
     그 앱이 토큰을 Firestore 로 올려 모든 기기의 사진이 깨진다(2026-12-30 13:19 실제 사고).
     → Dream Delivery 자기 키(fbcs_ · dd_ · del_ · ddt_)만 이관한다. */
  var OWN_PREFIXES = ['fbcs_', 'dd_', 'del_', 'ddt_'];
  function isOwnKey(k) {
    for (var i = 0; i < OWN_PREFIXES.length; i++) if (k.indexOf(OWN_PREFIXES[i]) === 0) return true;
    return false;
  }
  function migrate() {
    var keys = [];
    try { for (var i = 0; i < localStorage.length; i++) keys.push(localStorage.key(i)); } catch (e) { return; }
    keys.forEach(function (k) {
      if (!k || !isOwnKey(k)) return;                 /* v43 — 다른 앱 키(dkpw_* 등)는 그대로 둔다 */
      var v = null;
      try { v = localStorage.getItem(k); } catch (e) { return; }
      if (!v || v.indexOf('data:image') < 0) return;
      var sp = splitRaw(v);
      if (!sp.photos) return;
      MEM[k] = sp.photos;
      idbPut(k, sp.photos);
      var before = v.length;
      try {
        localStorage.setItem(k, sp.light);
        STAT.migrated++;
        STAT.migratedBytes += Math.max(0, before - sp.light.length);
      } catch (e) {
        if (typeof window.__ddStorageFail === 'function') window.__ddStorageFail(k, e);
      }
    });
  }

  function refreshAll() {
    try { if (typeof window.DD_REFRESH === 'function') window.DD_REFRESH(); } catch (e) {}
    try { if (typeof window.DD_ROLE_REFRESH === 'function') window.DD_ROLE_REFRESH(); } catch (e) {}
  }

  function init() {
    spLoad().catch(function () { spLoaded = true; }).then(idbAll).then(function (rows) {
      rows.forEach(function (r) {
        if (!r || !r.k || !r.photos) return;
        if (MEM[r.k]) return;                      /* 부팅 중 새로 들어온 값 우선 */
        MEM[r.k] = r.photos;
      });
      migrate();
      ready = true;
      try { readyResolve(true); } catch (e) {}
      tidySoon();
      setTimeout(refreshAll, 0);                   /* 사진 없이 먼저 그려졌으면 다시 그린다 */
    }).catch(function () {
      migrate();
      ready = true;
      try { readyResolve(false); } catch (e) {}
      setTimeout(refreshAll, 0);
    });
  }

  /* ── 실측용 ───────────────────────────────────────────── */
  function stats() {
    var lsChars = 0, lsKeys = 0, photoInLs = 0;
    try {
      for (var i = 0; i < localStorage.length; i++) {
        var k = localStorage.key(i);
        var v = localStorage.getItem(k) || '';
        lsChars += k.length + v.length;
        lsKeys++;
        if (v.indexOf('data:image') >= 0) {
          var st = v.replace(/data:image\/[a-z+]+;base64,[A-Za-z0-9+/=]+/g, '');
          photoInLs += (v.length - st.length);
        }
      }
    } catch (e) {}
    var photoKeys = 0, photoCount = 0, photoBytes = 0;
    Object.keys(MEM).forEach(function (k) {
      photoKeys++;
      var m = MEM[k];
      Object.keys(m).forEach(function (p) { photoCount++; photoBytes += String(m[p]).length; });
    });
    return {
      lsChars: lsChars, lsKeys: lsKeys,          /* localStorage 사용량 (문자 수 = 기존 4.47MB 와 같은 잣대) */
      photoInLs: photoInLs,                      /* localStorage 에 아직 남은 사진 문자 수 (0 이면 분리 완료) */
      photoKeys: photoKeys, photoCount: photoCount, photoBytes: photoBytes,
      migrated: STAT.migrated, migratedBytes: STAT.migratedBytes, idbFail: STAT.idbFail,
      ready: ready
    };
  }

  window.DDStore = {
    ready: READY_P,
    isReady: function () { return ready; },
    hydrate: hydrate,
    put: put,
    lightOf: lightOf,
    splitRaw: splitRaw,
    forget: forget,
    stats: stats,
    spilled: function () { var n = 0; Object.keys(SP).forEach(function (k) { n += SP[k].length; }); return { keys: Object.keys(SP).length, chars: n, fail: spFail, loaded: spLoaded }; },
    _tidy: tidy,
    _mem: MEM,
    _migrate: migrate
  };

  if (document.readyState === 'loading') document.addEventListener('DOMContentLoaded', init);
  else init();
})();
