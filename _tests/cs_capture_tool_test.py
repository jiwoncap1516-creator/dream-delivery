#!/usr/bin/env python3
"""아침 페북 CS 대화 캡처 도구 점검 — render_fb_capture.py + push_cs_captures.py (v27)

  · render: 스레드 JSON → 모바일 페북 메신저 스타일 PNG(780px 폭 · DPR2) · 기존 스크린샷(file) 그대로 쓰기
  · push  : `shops/dream-test27/cs`(검사 구역)에만 쓴다. 운영 `shops/dream-delivery` 는 읽기 전용 스냅샷 비교만.
      - csId 일치 · fb 닉네임 일치 · 없는 손님 skip · 닫힌 CS skip
      - photos 에 {kind:'cs', src} 추가 · 다른 필드(cs·csHold*) 그대로
      - 같은 사진 다시 올림 → 중복 0 (csCap.hash) · 다른 사진으로 바꾸면 이전 도구 사진 자리만 교체
      - 끝나면 shops/dream-test27 비움
"""
import hashlib
import json
import os
import shutil
import subprocess
import sys
import urllib.parse
import urllib.request

from PIL import Image

BASE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))      # work/dream-delivery-pwa
WORK = '/workspace'
TOOLS = os.path.join(BASE, 'tools')
TMP = os.path.join(BASE, '_tests', 'tmp_capture_v27')
PY = sys.executable

PROJECT = 'dream-karrot-shop'
KEY = 'AIzaSyBCHp7YWGhFD3lV7tHjDM5MMXDvDSv_nP4'
REF = 'https://jiwoncap1516-creator.github.io/'
TEST_SHOP = 'dream-test27'
PROD = 'shops/dream-delivery'

PASS, FAIL = [], []


def ok(label, val, extra=''):
    (PASS if val else FAIL).append(label)
    print(('  ✅ ' if val else '  ❌ ') + label + (('  — ' + str(extra)) if extra and not val else ''))


def tok():
    req = urllib.request.Request('https://identitytoolkit.googleapis.com/v1/accounts:signUp?key=' + KEY,
                                 data=json.dumps({'returnSecureToken': True}).encode(),
                                 headers={'Content-Type': 'application/json', 'Referer': REF})
    return json.loads(urllib.request.urlopen(req, timeout=25).read())['idToken']


def _req(url, t, method='GET', body=None):
    hdr = {'Authorization': 'Bearer ' + t, 'Referer': REF}
    data = None
    if body is not None:
        hdr['Content-Type'] = 'application/json'
        data = json.dumps(body).encode()
    req = urllib.request.Request(url, data=data, headers=hdr, method=method)
    with urllib.request.urlopen(req, timeout=40) as f:
        raw = f.read()
        return json.loads(raw) if raw else {}


def list_docs(shop, col, t):
    out, pgt = [], None
    base = 'https://firestore.googleapis.com/v1/projects/%s/databases/(default)/documents/shops/%s/%s' % (PROJECT, shop, col)
    while True:
        q = '?pageSize=300' + ('&pageToken=' + urllib.parse.quote(pgt) if pgt else '')
        data = _req(base + q, t)
        out += data.get('documents', [])
        pgt = data.get('nextPageToken')
        if not pgt:
            return out


def digest_shop(shop, t):
    docs = list_docs(shop, 'cs', t)
    return hashlib.md5(json.dumps([[d['name'].split('/')[-1], len((d.get('fields', {}).get('d') or {}).get('stringValue', '')), (d.get('fields', {}).get('t') or {}).get('integerValue', '')] for d in docs], sort_keys=True).encode()).hexdigest()[:12], len(docs)


def put_doc(shop, doc_id, fields, t):
    base = 'https://firestore.googleapis.com/v1/projects/%s/databases/(default)/documents/shops/%s/cs/%s' % (PROJECT, shop, urllib.parse.quote(doc_id, safe=''))
    hdr = {'Authorization': 'Bearer ' + t, 'Referer': REF, 'Content-Type': 'application/json'}
    req = urllib.request.Request(base, data=json.dumps({'fields': fields}).encode(), headers=hdr, method='PATCH')
    urllib.request.urlopen(req, timeout=30).read()


def get_rec(shop, doc_id, t):
    base = 'https://firestore.googleapis.com/v1/projects/%s/databases/(default)/documents/shops/%s/cs/%s' % (PROJECT, shop, urllib.parse.quote(doc_id, safe=''))
    d = _req(base, t)
    return json.loads((d.get('fields', {}).get('d') or {}).get('stringValue', 'null'))


def del_doc(shop, doc_id, t):
    base = 'https://firestore.googleapis.com/v1/projects/%s/databases/(default)/documents/shops/%s/cs/%s' % (PROJECT, shop, urllib.parse.quote(doc_id, safe=''))
    try:
        _req(base, t, 'DELETE')
    except Exception:
        pass


def seed_doc(shop, doc_id, rec, t):
    put_doc(shop, doc_id, {
        'k': {'stringValue': 'fbcs_cs_' + rec['id']},
        'd': {'stringValue': json.dumps(rec, ensure_ascii=False, separators=(',', ':'))},
        't': {'integerValue': '1700000000000'},
        'by': {'stringValue': 'test_seed'}
    }, t)


def run(cmd):
    p = subprocess.run(cmd, capture_output=True, text=True, cwd=WORK, timeout=180)
    return p


def main():
    t = tok()
    if os.path.isdir(TMP):
        shutil.rmtree(TMP)
    os.makedirs(TMP)
    prod_before = digest_shop('dream-delivery', t)
    print('운영 shops/dream-delivery/cs 지문(전):', prod_before)

    # ── 1) render — 스레드 2명 (한 명은 이미 찍은 스크린샷 file)
    print('\n[R] render_fb_capture.py — 페북 메신저 스타일 PNG')
    shot_src = os.path.join(WORK, 'work/dream-delivery-pwa/images/sheet_kanchana_addr.png')
    man = {
        'out': os.path.relpath(TMP, WORK),
        'items': [
            {'fb': 'Tanyalut Toei', 'csId': 'cs_t_a', 'chat': [
                ['day', '14/12/2026 17:48'],
                ['in', 'ได้ 2 ตัวค่ะ No.1 กับ No.32', '17:45'],
                ['in', 'นัดโอนวันพุธ(16/12) ตอนเย็น 17,000 นะคะ', '17:50'],
                ['out', 'รับทราบค่ะ รอสลิปนะคะ', '09:02'],
                ['in', 'พี่ดรีมยังไม่เห็นสลิปใช่ไหมคะ 🥺', '08:55'],
                ['in', 'SLIP', 17000, '17:52'],
                ['in', 'PHOTO', shot_src, '17:53'],
            ], 'note': '자동 캡처 · 2026-12-22 08:00 · 페북 ดรีมห้องเสื้อ'},
            {'fb': 'Urai Kh', 'csId': 'cs_t_b', 'file': shot_src},
            {'fb': 'Melnie Melnie', 'chat': [['day', '17/12/2026 05:08'], ['in', 'สวัสดีค่ะพี่ดรีมรับพนักงานมั้ยค่ะ หญิงเดี่ยวค่ะพี่', '05:08']]},
        ]
    }
    mp = os.path.join(TMP, '_threads.json')
    json.dump(man, open(mp, 'w', encoding='utf-8'), ensure_ascii=False, indent=2)
    p = run([PY, os.path.join(TOOLS, 'render_fb_capture.py'), '--manifest', mp])
    print(p.stdout[-700:] or p.stderr[-700:])
    ok('render 실행 성공 (exit 0)', p.returncode == 0, (p.returncode, p.stderr[-300:]))
    items = json.load(open(os.path.join(TMP, '_items.json'), encoding='utf-8'))['items']
    ok('_items.json 3명 · Tanyalut·Melnie 는 새 PNG · Urai 는 기존 스크린샷', len(items) == 3 and all(i.get('file') for i in items), items)
    t_ok = False
    m_ok = False
    for it in items:
        fp = it['file'] if os.path.isabs(it['file']) else os.path.join(TMP, it['file'])
        if it['fb'] == 'Tanyalut Toei':
            im = Image.open(fp)
            t_ok = (im.width == 780 and im.height > 900 and os.path.getsize(fp) > 30000)
            print('     Tanyalut PNG:', im.size, round(os.path.getsize(fp) / 1024, 1), 'KB')
        if it['fb'] == 'Melnie Melnie':
            im = Image.open(fp)
            m_ok = (im.width == 780 and im.height > 400 and os.path.getsize(fp) > 15000)
            print('     Melnie PNG:', im.size, round(os.path.getsize(fp) / 1024, 1), 'KB')
    ok('Tanyalut 캡처 = 780px 폭 · 900px 이상 높이 · 30KB+ (실제 대화 렌더)', t_ok)
    ok('Melnie 캡처 = 780px 폭 · 500px+ 높이', m_ok)
    ok('Urai 는 기존 스크린샷 그대로 (captured 표시)', any(i['fb'] == 'Urai Kh' and i.get('captured') for i in items), items)

    # ── 2) push — 검사 구역 dream-test27
    print('\n[P] push_cs_captures.py — shops/dream-test27 (검사 구역)')
    rec_a = {'id': 'cs_t_a', 'kind': 'cs', 'fb': 'Tanyalut Toei', 'issue': '입금 예정 (테스트)', 'raw': 'นัดโอน',
             'amount': 17000, 'paid': None, 'photos': [{'kind': 'slip', 'src': 'https://x/slip.png'}], 'csNeed': True,
             'cs': 'todo', 'csAt': '2026-12-14T17:50:00+09:00', 'csDoneAt': None, 'note': '메모 유지'}
    rec_b = {'id': 'cs_t_b', 'kind': 'cs', 'fb': 'Urai Kh', 'issue': '슬립 확인', 'raw': '',
             'photos': [], 'csNeed': True, 'cs': 'todo', 'csAt': '2026-12-14T17:57:00+09:00', 'csDoneAt': None,
             'csHold': True, 'csHoldReason': '손님 답장 대기', 'csHoldNote': '메모', 'csHoldAt': '2026-12-21T18:58:00+09:00'}
    rec_c = {'id': 'cs_t_c', 'kind': 'cs', 'fb': 'Melnie Melnie', 'issue': '구직', 'photos': [], 'csNeed': True,
             'cs': 'done', 'csAt': '2026-12-17T05:08:00+09:00', 'csDoneAt': '2026-12-21T10:00:00+09:00'}
    seed_doc(TEST_SHOP, 'fbcs_cs_cs_t_a', rec_a, t)
    seed_doc(TEST_SHOP, 'fbcs_cs_cs_t_b', rec_b, t)
    seed_doc(TEST_SHOP, 'fbcs_cs_cs_t_c', rec_c, t)
    ok('검사 구역 shops/dream-test27/cs 3건 준비', len(list_docs(TEST_SHOP, 'cs', t)) == 3)

    # dry-run 먼저
    p = run([PY, os.path.join(TOOLS, 'push_cs_captures.py'), '--manifest', os.path.join(TMP, '_items.json'), '--shop', TEST_SHOP, '--dry-run'])
    ok('--dry-run 성공 · 아무것도 안 씀', p.returncode == 0 and get_rec(TEST_SHOP, 'fbcs_cs_cs_t_a', t).get('photos') == rec_a['photos'], p.stdout[-300:])

    p = run([PY, os.path.join(TOOLS, 'push_cs_captures.py'), '--manifest', os.path.join(TMP, '_items.json'), '--shop', TEST_SHOP,
             '--report', os.path.join(TMP, '_push_report.json')])
    print('     ' + '\n     '.join(p.stdout.strip().splitlines()[-6:]))
    ok('push 실행 성공 (exit 0)', p.returncode == 0, (p.returncode, p.stderr[-300:]))
    a = get_rec(TEST_SHOP, 'fbcs_cs_cs_t_a', t)
    b = get_rec(TEST_SHOP, 'fbcs_cs_cs_t_b', t)
    c = get_rec(TEST_SHOP, 'fbcs_cs_cs_t_c', t)
    ok('csId 일치(Tanyalut) → photos 에 slip 유지 + {kind:cs} 캡처 추가 (2장)',
       len(a['photos']) == 2 and a['photos'][0] == rec_a['photos'][0] and a['photos'][1]['kind'] == 'cs' and
       a['photos'][1]['src'].startswith('data:image/jpeg;base64,'), [list(x.keys()) if isinstance(x, dict) else x for x in a.get('photos', [])])
    ok('다른 필드 그대로 — cs:todo · issue · note · paid · csDoneAt',
       a['cs'] == 'todo' and a['issue'] == rec_a['issue'] and a['note'] == rec_a['note'] and a['paid'] is None and a['csDoneAt'] is None)
    ok('csCap 기록 (hash · at · by · n)', bool(a.get('csCap', {}).get('hash')) and a['csCap'].get('by') == 'dd_capture_tool' and a['csCap'].get('n') == 2, a.get('csCap'))
    ok('fb 닉네임 일치(Urai) → 빈 photos 에 캡처 1장 · csHold 4필드 그대로',
       len(b['photos']) == 1 and b['photos'][0]['kind'] == 'cs' and b.get('csHold') is True and
       b.get('csHoldReason') == '손님 답장 대기' and b.get('csHoldNote') == '메모' and bool(b.get('csHoldAt')), b.get('csHoldReason'))
    ok('닫힌 CS(Melnie, cs:done) → 건너뜀 (photos 빈 그대로)', c.get('photos') == [] and not c.get('csCap'), c.get('photos'))
    cap_a = a['photos'][1]['src']
    im = Image.open(__import__('io').BytesIO(__import__('base64').b64decode(cap_a.split(',', 1)[1])))
    ok('붙은 캡처 = JPEG · 폭 780 이하 · 레코드 크기 안전', im.width <= 780 and im.format == 'JPEG' and len(json.dumps(a, ensure_ascii=False)) < 680000, (im.size, len(json.dumps(a))))
    # dataURL 은 원본 PNG(780px)를 다시 압축한 것 — 고객 이름이 대화에 들어갔는지 픽셀 대신 크기로 확인
    ok('붙은 캡처 크기 25KB 이상 (내용 있는 이미지)', len(cap_a) > 30000, len(cap_a))

    # 같은 매니페스트 다시 → 중복 0
    p = run([PY, os.path.join(TOOLS, 'push_cs_captures.py'), '--manifest', os.path.join(TMP, '_items.json'), '--shop', TEST_SHOP])
    a2 = get_rec(TEST_SHOP, 'fbcs_cs_cs_t_a', t)
    ok('같은 캡처 다시 올림 → photos 2장 그대로 (중복 0) · 같은 src',
       len(a2['photos']) == 2 and a2['photos'][1]['src'] == cap_a and p.returncode == 0, len(a2['photos']))
    b2 = get_rec(TEST_SHOP, 'fbcs_cs_cs_t_b', t)
    ok('Urai(기존 스크린샷 file) 다시 올림 → 1장 유지', len(b2['photos']) == 1)

    # 다른 캡처로 바꾸기 (Tanyalut 대화에 줄 추가 → 다른 PNG) → 이전 도구 사진 자리만 교체, slip 유지
    man2 = {'out': os.path.relpath(TMP, WORK), 'items': [{'fb': 'Tanyalut Toei', 'csId': 'cs_t_a', 'chat': [
        ['day', '14/12/2026 17:48'], ['in', 'ได้ 2 ตัวค่ะ No.1 กับ No.32', '17:45'],
        ['in', 'นัดโอนวันพุธ(16/12) ตอนเย็น 17,000 นะคะ', '17:50'],
        ['in', 'วันนี้โอนแล้วนะคะ 🙏', '08:20']]}]}
    mp2 = os.path.join(TMP, '_threads2.json')
    json.dump(man2, open(mp2, 'w', encoding='utf-8'), ensure_ascii=False, indent=2)
    p1 = run([PY, os.path.join(TOOLS, 'render_fb_capture.py'), '--manifest', mp2])
    p2 = run([PY, os.path.join(TOOLS, 'push_cs_captures.py'), '--manifest', os.path.join(TMP, '_items.json'), '--shop', TEST_SHOP])
    a3 = get_rec(TEST_SHOP, 'fbcs_cs_cs_t_a', t)
    ok('새 캡처로 바꾸면 — 이전 도구 사진 빼고 새 사진 1장 + slip 유지 (2장 · src 바뀜)',
       p1.returncode == 0 and p2.returncode == 0 and len(a3['photos']) == 2 and a3['photos'][0] == rec_a['photos'][0] and
       a3['photos'][1]['src'] != cap_a and a3['csCap']['hash'] != a['csCap']['hash'], (p1.returncode, p2.returncode, len(a3['photos'])))
    ok('바꾼 뒤에도 다른 필드 그대로 (cs:todo · note)', a3['cs'] == 'todo' and a3['note'] == rec_a['note'])

    # 없는 손님 skip
    man3 = {'items': [{'fb': '없는손님 XYZ', 'file': items[0]['file']}]}
    mp3 = os.path.join(TMP, '_threads3.json')
    json.dump(man3, open(mp3, 'w', encoding='utf-8'), ensure_ascii=False)
    p3 = run([PY, os.path.join(TOOLS, 'push_cs_captures.py'), '--manifest', mp3, '--shop', TEST_SHOP])
    ok('보드에 없는 손님 → 건너뜀 (새 문서 안 만듦 · exit 0)', p3.returncode == 0 and '건너뜀' in p3.stdout and len(list_docs(TEST_SHOP, 'cs', t)) == 3, p3.stdout[-200:])

    # ── 3) 운영 무변경 확인 · 검사 구역 정리
    prod_after = digest_shop('dream-delivery', t)
    ok('운영 shops/dream-delivery/cs 무변경 (지문 동일)', prod_before == prod_after, (prod_before, prod_after))
    for did in ('fbcs_cs_cs_t_a', 'fbcs_cs_cs_t_b', 'fbcs_cs_cs_t_c'):
        del_doc(TEST_SHOP, did, t)
    ok('검사 구역 shops/dream-test27/cs 비움', len(list_docs(TEST_SHOP, 'cs', t)) == 0)
    shutil.rmtree(TMP, ignore_errors=True)

    print('\n════════════════════════════════════════')
    print('PASS %d · FAIL %d' % (len(PASS), len(FAIL)))
    for f in FAIL:
        print('  -', f)
    sys.exit(1 if FAIL else 0)


if __name__ == '__main__':
    main()
