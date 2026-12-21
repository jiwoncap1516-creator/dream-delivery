#!/usr/bin/env python3
"""드림택배 · 아침 페북 CS 대화 캡처를 CS 보드(fbcs_cs_*)에 안전하게 붙이기 (v27)

매일 아침 8시 페북 스캔(`🌅-아침-8시-페북-입금-확인-보고`)이 만든
**모바일 페북 메신저 대화 캡처 PNG**를, `shops/dream-delivery/cs/{id}` 문서(=앱의 `fbcs_cs_*`)의
`photos` 배열에 `{kind:'cs', src}` 로 **추가**한다 → v27 큰화면 CS 보드 카드에 크게 보인다.

안전 규칙 (스크립트가 스스로 지킨다)
  · **새 문서를 만들지 않는다.** 이미 보드에 있는 `fbcs_cs_*` 문서 중 `csId` 또는 페북 닉네임(`fb`)이
    맞는 **열린(답장 대기·보류·doing)** 문서에만 붙인다. 못 찾으면 건너뛰고 보고만 한다.
  · `cs` · `csDoneAt` · `csHold*` · `note` · `issue` 등 다른 필드는 **하나도 건드리지 않는다.**
    쓰는 필드는 `k` · `d`(레코드 JSON) · `t` · `by` 뿐이고, `d` 안에서도 `photos` 와 `csCap` 만 바뀐다.
  · 같은 캡처를 다시 올리면 중복으로 쌓지 않는다 (`csCap.hash` = 이 도구가 붙인 사진의 sha1 을 기억해
    이전 도구 사진을 빼고 새 사진으로 바꾼다. 사람이 직접 붙인 사진은 그대로 둔다).
  · Firestore 문서 1MB 제한: 캡처를 폭 780px 이하 JPEG(품질 72)로 줄이고, 레코드 JSON 이 68만 자를
    넘으면 품질·폭을 더 낮춰 다시 압축한다.
  · `--shop` 은 반드시 직접 지정: 검사 구역은 `dream-test27`, 운영은 `dream-delivery`.
    `--dry-run` 은 아무것도 쓰지 않고 계획만 출력한다.

매니페스트(JSON) — `render_fb_capture.py` 가 만든 `_items.json` 그대로:
{
  "items": [
    { "fb": "Tanyalut Toei", "csId": "cs_20261216_tanyalut", "file": "01_Tanyalut_Toei.png" },
    { "fb": "Urai Kh", "capture": "data:image/jpeg;base64,..." }
  ]
}
  · `file` 은 매니페스트 폴더(또는 --dir) 기준 · 절대경로도 된다 · `capture` 는 dataURL 직접.

사용:
  # 1) 검사 구역에서 확인 (shops/dream-test27)
  python3 work/dream-delivery-pwa/tools/push_cs_captures.py --manifest downloads/fb_cs_captures_20261222/_items.json --shop dream-test27

  # 2) 미리보기만
  python3 work/dream-delivery-pwa/tools/push_cs_captures.py --manifest ... --shop dream-delivery --dry-run

  # 3) 운영에 붙이기 (아침 8시 스케줄)
  python3 work/dream-delivery-pwa/tools/push_cs_captures.py --manifest downloads/fb_cs_captures_20261222/_items.json --shop dream-delivery
"""
import argparse
import base64
import datetime
import hashlib
import io
import json
import os
import re
import sys
import time
import urllib.error
import urllib.parse
import urllib.request

from PIL import Image

PROJECT = 'dream-karrot-shop'
REFERER = 'https://jiwoncap1516-creator.github.io/'
BROWSER_KEY = 'AIzaSyBCHp7YWGhFD3lV7tHjDM5MMXDvDSv_nP4'   # 공개 브라우저 키 (공개 저장소 index.html 에 있는 값)
SHOPS = ('dream-test27', 'dream-delivery')
BY = 'dd_capture_tool'
MAX_W = 780
MAX_D = 680000            # 앱 cloud.js 한도 700000 보다 여유
BASE = 'https://firestore.googleapis.com/v1/projects/%s/databases/(default)/documents/shops/%s' % (PROJECT, '%s')


def api_key():
    for env in ('DREAM_SERVER_KEY', 'DREAM_ALT_KEY'):
        v = os.environ.get(env, '').strip()
        if v:
            return v
    doc = os.path.join(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))),
                       'API-KEY-보안-설정-20261215.md')
    if os.path.isfile(doc):
        keys = re.findall(r'AIzaSy[A-Za-z0-9_\-]{20,}', open(doc, encoding='utf-8').read())
        if keys:
            return keys[-1]
    return BROWSER_KEY


def token(key):
    req = urllib.request.Request(
        'https://identitytoolkit.googleapis.com/v1/accounts:signUp?key=' + key,
        data=json.dumps({'returnSecureToken': True}).encode(),
        headers={'Content-Type': 'application/json', 'Referer': REFERER})
    return json.loads(urllib.request.urlopen(req, timeout=25).read())['idToken']


def _req(url, tok, method='GET', body=None):
    hdr = {'Authorization': 'Bearer ' + tok, 'Referer': REFERER}
    data = None
    if body is not None:
        hdr['Content-Type'] = 'application/json'
        data = json.dumps(body).encode()
    req = urllib.request.Request(url, data=data, headers=hdr, method=method)
    with urllib.request.urlopen(req, timeout=40) as f:
        raw = f.read()
        return json.loads(raw) if raw else {}


def list_cs(base, tok):
    out, pgt = [], None
    while True:
        q = '?pageSize=300' + ('&pageToken=' + urllib.parse.quote(pgt) if pgt else '')
        data = _req(base + '/cs' + q, tok)
        out += data.get('documents', [])
        pgt = data.get('nextPageToken')
        if not pgt:
            return out


def parse_doc(d):
    """{doc_id, k, t, d(str), rec(dict)|None}"""
    f = d.get('fields') or {}
    k = (f.get('k') or {}).get('stringValue', '')
    ds = (f.get('d') or {}).get('stringValue', '')
    try:
        tv = int((f.get('t') or {}).get('integerValue') or 0)
    except Exception:
        tv = 0
    rec = None
    try:
        rec = json.loads(ds) if ds else None
    except Exception:
        rec = None
    return {'doc_id': d['name'].split('/')[-1], 'name': d['name'], 'k': k, 't': tv, 'd': ds, 'rec': rec}


def latest_only(docs):
    """같은 CS(id/k) 문서가 둘 이상(옛 배치 문서 + 앱이 쓴 문서)이면 t 가 가장 큰 문서만 남긴다."""
    best = {}
    for x in docs:
        rec = x['rec']
        key = ('id:' + str(rec.get('id'))) if (rec and rec.get('id')) else ('k:' + (x['k'] or x['doc_id']))
        b = best.get(key)
        if (not b) or x['t'] > b['t']:
            best[key] = x
    return list(best.values())


def fv(v):
    if isinstance(v, bool):
        return {'booleanValue': v}
    if isinstance(v, int):
        return {'integerValue': str(v)}
    if isinstance(v, float):
        return {'doubleValue': v}
    if v is None:
        return {'nullValue': None}
    if isinstance(v, str):
        return {'stringValue': v}
    if isinstance(v, list):
        return {'arrayValue': {'values': [fv(x) for x in v]}}
    if isinstance(v, dict):
        return {'mapValue': {'fields': {k: fv(x) for k, x in v.items() if x is not None}}}
    return {'stringValue': str(v)}


def patch_doc(base, doc_id, fields, tok):
    q = '&'.join('updateMask.fieldPaths=' + urllib.parse.quote(k, safe='') for k in fields)
    url = base + '/cs/' + urllib.parse.quote(doc_id, safe='') + '?' + q
    body = {'fields': {k: fv(v) for k, v in fields.items()}}
    _req(url, tok, 'PATCH', body)
    return True


def sha1_str(s):
    return hashlib.sha1(str(s or '').encode('utf-8', 'ignore')).hexdigest()


def compress_to_dataurl(path_or_bytes, max_w=MAX_W, q=72):
    im = Image.open(path_or_bytes)
    if im.mode in ('RGBA', 'LA', 'P'):
        im = im.convert('RGB')
    if im.width > max_w:
        h = int(round(im.height * max_w / im.width))
        im = im.resize((max_w, h), Image.LANCZOS)
    buf = io.BytesIO()
    im.save(buf, 'JPEG', quality=q, optimize=True)
    raw = buf.getvalue()
    return 'data:image/jpeg;base64,' + base64.b64encode(raw).decode(), len(raw), im.size


def is_open(rec):
    if not rec:
        return False
    if rec.get('cs') == 'done':
        return False
    if rec.get('rkind') and rec.get('doneAt'):
        return False
    return True


def match_doc(docs, it):
    """csId 우선 → fb 닉네임(정확, 대소문자 무시). 열린 문서만. 여러 개면 최신 csAt."""
    csid = str(it.get('csId') or '').strip()
    fb = str(it.get('fb') or '').strip().lower()
    cands = []
    for x in docs:
        rec = x['rec']
        if not rec:
            continue
        if csid and str(rec.get('id') or '') == csid:
            return x, 'csId'
        if fb and str(rec.get('fb') or '').strip().lower() == fb:
            cands.append(x)
    if not cands:
        return None, '보드에 없는 손님 (새 문서는 만들지 않음)'
    if len(cands) > 1:
        cands.sort(key=lambda x: str(x['rec'].get('csAt') or ''), reverse=True)
    return cands[0], ('fb' if len(cands) == 1 else 'fb(여러 건 중 최신)')


def build_new_rec(rec, dataurl, fname):
    new = json.loads(json.dumps(rec))
    photos = list(new.get('photos') or [])
    cap = new.get('csCap') if isinstance(new.get('csCap'), dict) else {}
    old_h = str(cap.get('hash') or '')
    h = sha1_str(dataurl)
    # 1) 이 도구가 지난번에 붙인 사진 빼기 (사람이 붙인 사진은 그대로)
    if old_h:
        kept = []
        for p in photos:
            src = p.get('src') if isinstance(p, dict) else p
            if sha1_str(src) == old_h:
                continue
            kept.append(p)
        photos = kept
    # 2) 같은 사진이 이미 있으면 다시 넣지 않는다
    dup = False
    for p in photos:
        src = p.get('src') if isinstance(p, dict) else p
        if sha1_str(src) == h:
            dup = True
    if not dup:
        photos.append({'kind': 'cs', 'src': dataurl})
    new['photos'] = photos
    new['csCap'] = {
        'hash': h, 'at': datetime.datetime.now(datetime.timezone.utc).isoformat(timespec='seconds'),
        'name': fname or '', 'by': BY, 'n': len(photos)
    }
    return new, dup


def main():
    ap = argparse.ArgumentParser(description='아침 페북 CS 대화 캡처를 fbcs_cs_* photos 에 안전하게 붙이기 (드림택배 v27)')
    ap.add_argument('--manifest', required=True)
    ap.add_argument('--dir', default='', help='캡처 파일 폴더 (기본: 매니페스트 폴더)')
    ap.add_argument('--shop', required=True, choices=SHOPS, help='Firestore shops/{shop} — 운영은 dream-delivery')
    ap.add_argument('--dry-run', action='store_true')
    ap.add_argument('--include-done', action='store_true', help='닫힌 문서에도 붙임 (기본은 열린 문서만)')
    ap.add_argument('--report', default='', help='결과 JSON 저장 경로(선택)')
    args = ap.parse_args()

    man_path = os.path.abspath(args.manifest)
    base_dir = os.path.abspath(args.dir) if args.dir else os.path.dirname(man_path)
    man = json.load(open(man_path, encoding='utf-8'))
    items = man.get('items') or []
    if not items:
        raise SystemExit('매니페스트에 items 가 없습니다')

    key = api_key()
    tok = token(key)
    base = BASE % args.shop
    raw_docs = [parse_doc(d) for d in list_cs(base, tok)]
    docs = latest_only(raw_docs)
    print('[%s/cs] 문서 %d개 읽음 · 손님 %d (같은 손님 옛 문서 %d개는 최신 문서만 사용)'
          % (args.shop, len(raw_docs), sum(1 for x in docs if x['rec']), len(raw_docs) - len(docs)))

    okn = skip = failn = 0
    report = []
    for i, it in enumerate(items, 1):
        fb = str(it.get('fb') or '').strip()
        row = {'fb': fb}
        doc, how = match_doc(docs, it)
        if not doc:
            print('· 건너뜀 %-24s — %s' % (fb[:24], how))
            row.update(result='skip', why=how)
            report.append(row)
            skip += 1
            continue
        rec = doc['rec']
        row.update(csId=rec.get('id'), doc=doc['doc_id'], matched=how)
        if not args.include_done and not is_open(rec):
            print('· 건너뜀 %-24s — 닫힌 CS (cs=%s · doneAt=%s)' % (fb[:24], rec.get('cs'), rec.get('doneAt')))
            row.update(result='skip', why='닫힌 CS')
            report.append(row)
            skip += 1
            continue
        cap = it.get('capture')
        fname = ''
        try:
            if cap and str(cap).startswith('data:'):
                raw = base64.b64decode(str(cap).split(',', 1)[1])
                dataurl, raw_n, dim = compress_to_dataurl(io.BytesIO(raw))
                fname = 'manifest'
            else:
                fn = it.get('file')
                if not fn:
                    raise RuntimeError('file 또는 capture 가 없음')
                p = fn if os.path.isabs(fn) else os.path.join(base_dir, fn)
                if not os.path.isfile(p):
                    raise RuntimeError('파일 없음: ' + p)
                fname = os.path.basename(p)
                dataurl, raw_n, dim = compress_to_dataurl(p)
        except Exception as e:
            print('! 실패 %-24s — %s' % (fb[:24], e))
            row.update(result='fail', why=str(e))
            report.append(row)
            failn += 1
            continue

        new, dup = build_new_rec(rec, dataurl, fname)
        # 크기 맞추기 — 레코드 JSON 이 68만 자를 넘으면 품질/폭을 낮춰 다시 압축
        tries = [(MAX_W, 72), (720, 64), (640, 58), (560, 52), (480, 45)]
        ti = 0
        dstr = json.dumps(new, ensure_ascii=False, separators=(',', ':'))
        while len(dstr) > MAX_D and ti < len(tries) - 1 and not (cap and str(cap).startswith('data:')):
            ti += 1
            w2, q2 = tries[ti]
            fn0 = it.get('file')
            p0 = fn0 if os.path.isabs(fn0) else os.path.join(base_dir, fn0)
            dataurl, raw_n, dim = compress_to_dataurl(p0, w2, q2)
            new, dup = build_new_rec(rec, dataurl, fname)
            dstr = json.dumps(new, ensure_ascii=False, separators=(',', ':'))
        if len(dstr) > MAX_D:
            print('! 실패 %-24s — 레코드가 너무 큼 (%d자)' % (fb[:24], len(dstr)))
            row.update(result='fail', why='레코드 크기 %d자 > %d' % (len(dstr), MAX_D))
            report.append(row)
            failn += 1
            continue
        row.update(file=fname, recId=rec.get('id'), dup=dup, photos=len(new['photos']),
                   bytes=len(dstr), jpegKB=round(raw_n / 1024), dim=list(dim))
        if args.dry_run:
            print('[dry] %-24s → cs:%s %s · 사진 %d장(중복 %s) · JPEG %dKB %s · 레코드 %d자'
                  % (fb[:24], rec.get('id'), how, len(new['photos']), '예' if dup else '아니오',
                     round(raw_n / 1024), dim, len(dstr)))
            row['result'] = 'dry'
            report.append(row)
            okn += 1
            continue
        try:
            tnow = int(time.time() * 1000)
            patch_doc(base, doc['doc_id'], {
                'k': doc['k'] or ('fbcs_cs_' + str(rec.get('id'))),
                'd': dstr, 't': tnow, 'by': BY
            }, tok)
            print('✓ 붙임 %-24s → cs:%s %s · 사진 %d장(중복 %s) · JPEG %dKB · 레코드 %d자'
                  % (fb[:24], rec.get('id'), how, len(new['photos']), '예' if dup else '아니오',
                     round(raw_n / 1024), len(dstr)))
            row['result'] = 'ok'
            okn += 1
        except Exception as e:
            print('! 실패 %-24s — 저장 오류: %s' % (fb[:24], e))
            row.update(result='fail', why='저장 오류: %s' % e)
            failn += 1
        report.append(row)

    print('\n%s/cs: 붙임 %d · 건너뜀 %d · 실패 %d%s' % (args.shop, okn, skip, failn, ' (dry-run)' if args.dry_run else ''))
    if args.report:
        json.dump({'shop': args.shop, 'at': datetime.datetime.now().isoformat(timespec='seconds'),
                   'items': report}, open(args.report, 'w', encoding='utf-8'), ensure_ascii=False, indent=2)
    if failn:
        raise SystemExit(1)


if __name__ == '__main__':
    main()
