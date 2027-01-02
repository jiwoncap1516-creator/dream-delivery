/* Dream Delivery — 서비스 워커
   앱 껍데기(index.html · manifest · 아이콘)를 캐시해 인터넷이 없어도 열린다.
   · 화면 이동(navigation): 네트워크 우선 → 실패하면 캐시(index.html)
   · 그 밖의 정적 파일: 캐시 우선 → 없으면 네트워크(받으면 캐시에 저장)
   데이터는 기기(localStorage)에도 먼저 저장되고, 공용 저장소(Firebase Firestore)는
   바깥 오리진이라 이 워커가 건드리지 않는다. Firebase SDK(www.gstatic.com)만 따로 캐시한다. */
const CACHE = 'dream-delivery-v48'; /* v48: 받는분 이름 앞의 "이름:" 같은 말 빼기 · 설정 창 글자 겹침 · */ /* v47: 켜 둔 옛 화면도 새 버전으로 · 저장소 연결 다시 하기 · */ /* v46: 폰 저장 칸이 꽉 차도 큰 저장소로 넘겨 저장 */   /* v45: 아침포장 카드 🔍 옆 📋 페북 아이디 원탭 복사 버튼(clipboard+execCommand 폴백 · 토스트 · stopPropagation) (v44: 🔍 검색 카드 도장·하단 스샷(입금/CS 썸네일→v42zoom) · 밝은 민트/스카이 헤더·컬러 SVG 아이콘·틱톡(블랙+핑크)/페이스북(블루) 배지 · 한·태 공지 팝업(하루 1회 dd_v44_notice_YYYY-MM-DD) (v43: DDStore.migrate()가 다른 앱(dkpw_*·dkonly_* 등) localStorage 키는 건드리지 않음 — dream-karrot 사진 깨짐 사고 재발 방지 (v42: 아침포장 카드 도장 워터마크(한·태·영 자동 전환) · 정렬(입금완료·발송→킵→입금완료→바트/입금주장 확인→미확인) · 맨 밑 슬림 1줄(상태 알약 + 입금/CS 캡처 1장=썸네일 1개 개별 확대) (v41: 📅 날짜줄 + 🔍 검색줄 상단 슬림 고정(sticky) · 검색 결과 최근 구매일 최신순 → 이름 앞부분(startsWith) → 이름순 정렬 · 검색 카드 최근 구매일 칩 · 검색 결과가 고정줄에 가리지 않게 자동으로 아래로 (v40: 📦 아침포장 제목 ↔ ☰ 메뉴 사이 🔍 고객 검색 · 손님 카드 이름 옆 🔍 · 검색 카드 = 틱톡→페이스북 같은 큰 제목 · 날짜별 구매기록 한 줄(총 N개 XXX원 · 📷사진 갯수 · 누르면 사진 펼침) · 외 N건 없음 · 택배비 문구 없음 (읽기 전용 · Firestore 쓰기 0) */
/* (v39: 주소 2차 검수 오타 보정 버그 수정 — '서울시'→'서산시' · '영통구'→'영도구' 오보정 방지) */
/* (v38: 열 때마다(새로고침·홈 화면 실행) 직원 3버튼 허브(1 아침포장 · 2 CS · 3 택배입력)로 시작 · 사장 모드는 상단 🔒 자물쇠(3535)로) */
/* (v37-icon: 홈 화면 아이콘 교체(앰버 박스+딥그린 테이프) · v37: 체크 동그라미 위 `포장 완료` 라벨 · 틱톡 아이디 맨 위 / 페이스북 <고객명> 아래 배지 · 이름·아이디·#상품번호·가격 19px 통일) */
/* (v36: 우측 상단 작은 🔒 잠금 버튼(사장 3535 · 직원 1515 1탭 전환) · ✕ 닫기 → 크고 진한 ☰ 메뉴 버튼) */
/* (v34: 🗄️ 저장공간 분리(사진 IndexedDB · localStorage 가벼운 텍스트만 · 저장 실패 경고) · ⏸️ [보류] 1탭 즉시 + 선택 한 줄 메모 + 되돌리기 · 사장(3535) 3축(택배포장·사장주소확인·CS 확인) 오늘 건만 + 모든 탭 날짜 표기·날짜별 정리 · 아침 포장 날짜별 분리 · 익일 자동 정리 표기(오배송·오입금만 남김) · 직원(1515) 화면 그대로 */
const ASSETS = [
  './',
  './index.html',
  './manifest.webmanifest',
  './icon-180.png?v=icon1',
  './icon-192.png?v=icon1',
  './icon-512.png?v=icon1',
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
  e.waitUntil((async () => {
    const old = (await caches.keys()).filter((k) => k !== CACHE && k.indexOf('dream-delivery-v') === 0);
    await Promise.all(old.map((k) => caches.delete(k)));
    await self.clients.claim();
    /* v47 — 46 까지의 옛 화면에는 스스로 새로 여는 코드가 없다. 그때만 한 번 대신 다시 열어 준다(기다리지 않는다) */
    if (old.some((k) => +k.slice(16) < 47)) (await self.clients.matchAll({ type: 'window' })).forEach((c) => { c.navigate(c.url).catch(() => {}); });
  })());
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
      fetch(req.url, { cache: 'no-cache', credentials: 'same-origin', redirect: 'manual' })   /* 늘 서버에 새 것이 있는지 묻는다 */
        .then((res) => {
          if (res.type === 'opaqueredirect') return res;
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
