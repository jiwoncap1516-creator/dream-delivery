/* Dream Delivery — 서비스 워커
   앱 껍데기(index.html · manifest · 아이콘)를 캐시해 인터넷이 없어도 열린다.
   · 화면 이동(navigation): 네트워크 우선 → 실패하면 캐시(index.html)
   · 그 밖의 정적 파일: 캐시 우선 → 없으면 네트워크(받으면 캐시에 저장)
   데이터는 기기(localStorage)에도 먼저 저장되고, 공용 저장소(Firebase Firestore)는
   바깥 오리진이라 이 워커가 건드리지 않는다. Firebase SDK(www.gstatic.com)만 따로 캐시한다. */
const CACHE = 'dream-delivery-v32';   /* v32: 📦 아침 포장 🖨️ A4 출력 · 공유(15명씩 묶음 1/N · PNG 저장·공유 · 인쇄) · 탭별 아래 바(아침 포장= A4 1개 · 중간 탭= 숨김 · ✍️ 택배 입력= 오늘 송장 등록 완료 | 🤖 AI 엑셀 만들기) · AI 킵요청(keep)은 주소가 있어도 킵요청 · 구버전 캐시 자동 삭제 */
const ASSETS = [
  './',
  './index.html',
  './manifest.webmanifest',
  './icon-180.png',
  './icon-192.png',
  './icon-512.png',
  './images/sheet_kanchana_addr.png',
  './images/sheet_lastsky_addr.png',
  './images/sheet_natthanan_addr.png',
  './images/sheet_pischu_addr.png',
  './images/sheet_pranaya_addr.png',
  './images/sheet_priyarat_addr.png'
];

self.addEventListener('install', (e) => {
  e.waitUntil(
    caches.open(CACHE)
      .then((c) => c.addAll(ASSETS))
      .catch(() => {})
      .then(() => self.skipWaiting())
  );
});

self.addEventListener('activate', (e) => {
  e.waitUntil(
    caches.keys()
      .then((keys) => Promise.all(keys.filter((k) => k !== CACHE).map((k) => caches.delete(k))))
      .then(() => self.clients.claim())
  );
});

self.addEventListener('fetch', (e) => {
  const req = e.request;
  if (req.method !== 'GET') return;

  let url;
  try { url = new URL(req.url); } catch (err) { return; }

  /* Firebase SDK: 한 번 받으면 캐시에서 (인터넷이 끊겨도 앱이 뜨게) */
  if (url.hostname === 'www.gstatic.com' && url.pathname.indexOf('/firebasejs/') === 0) {
    e.respondWith(
      caches.match(req).then((hit) => hit || fetch(req).then((res) => {
        const copy = res.clone();
        caches.open(CACHE).then((c) => c.put(req, copy)).catch(() => {});
        return res;
      }).catch(() => hit))
    );
    return;
  }

  if (url.origin !== self.location.origin) return;

  if (req.mode === 'navigate') {
    e.respondWith(
      fetch(req)
        .then((res) => {
          const copy = res.clone();
          caches.open(CACHE).then((c) => c.put('./index.html', copy)).catch(() => {});
          return res;
        })
        .catch(() => caches.match('./index.html').then((hit) => hit || caches.match('./')))
    );
    return;
  }

  e.respondWith(
    caches.match(req).then((hit) => hit || fetch(req).then((res) => {
      if (res && res.status === 200 && res.type === 'basic') {
        const copy = res.clone();
        caches.open(CACHE).then((c) => c.put(req, copy)).catch(() => {});
      }
      return res;
    }).catch(() => hit))
  );
});
