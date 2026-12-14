#!/usr/bin/env python3
"""피클 미니앱 `Dream Delivery · จัดส่ง & CS (FB)` 의 저장값을
Firebase Firestore `shops/dream-delivery/**` 로 그대로 옮긴다 (읽기 전용 이관).

원본: tool-results 안의 mini-app state get 결과(63개 값) + 큰 값 3개(별도 파일)
결과: items/{id} · cs/{id} · daylog/{YYYY-MM-DD} · kv/{key}
"""
import json
import os
import subprocess
import sys
import time
import urllib.parse
from hashlib import sha256

BASE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.environ.get('WORKSPACE_ROOT', '/workspace')
ENVELOPE = os.path.join(
    ROOT, 'tool-results', 'mini-app-1797237581379-fac6c702dbe64624b94c35acb3bc9ddd.txt')

PROJ = 'dream-karrot-shop'
KEY = 'AIzaSyBCHp7YWGhFD3lV7tHjDM5MMXDvDSv_nP4'
DOCS = 'https://firestore.googleapis.com/v1/projects/%s/databases/(default)/documents/shops/dream-delivery' % PROJ


def values():
    env = json.load(open(ENVELOPE, encoding='utf-8'))
    vals = env['data']['values']
    out = {}
    for k, v in vals.items():
        if isinstance(v, str) and v.startswith('{"omitted"'):
            path = json.loads(v)['saved_to']
            out[k] = open(os.path.join(ROOT, path), encoding='utf-8').read()
        else:
            out[k] = v
    return out


def token():
    r = subprocess.run(['curl', '-s', '-X', 'POST',
                        'https://identitytoolkit.googleapis.com/v1/accounts:signUp?key=' + KEY,
                        '-H', 'Content-Type: application/json',
                        '-d', '{"returnSecureToken":true}'],
                       capture_output=True, text=True)
    return json.loads(r.stdout)['idToken']


def enc(s):
    return urllib.parse.quote(s, safe="-_.!~*'()")


def field(v):
    if isinstance(v, bool):
        return {'booleanValue': v}
    if isinstance(v, int):
        return {'integerValue': str(v)}
    if v is None:
        return {'nullValue': None}
    return {'stringValue': str(v)}


def put(tok, coll, doc_id, fields):
    body = json.dumps({'fields': {k: field(v) for k, v in fields.items()}})
    mask = '&'.join('updateMask.fieldPaths=' + urllib.parse.quote(k) for k in fields)
    url = '%s/%s/%s?%s' % (DOCS, coll, urllib.parse.quote(doc_id, safe=''), mask)
    p = subprocess.run(['curl', '-s', '-o', '/tmp/dd_w.json', '-w', '%{http_code}', '-X', 'PATCH', url,
                        '-H', 'Authorization: Bearer ' + tok, '-H', 'Content-Type: application/json',
                        '-d', body], capture_output=True, text=True)
    return p.stdout


def main():
    vals = values()
    print('원본 값 %d개' % len(vals))
    tok = token()
    now = int(time.time() * 1000)

    stats = {}
    fails = []
    for k in sorted(vals):
        raw = vals[k]
        if not isinstance(raw, str):
            raw = json.dumps(raw, ensure_ascii=False)
        if k.startswith('fbcs_item_'):
            code = put(tok, 'items', enc(k[len('fbcs_item_'):]),
                       {'k': k, 'd': raw, 't': now, 'by': 'migrate'})
            coll = 'items'
        elif k.startswith('fbcs_cs_') and k != 'fbcs_cs_ids':
            code = put(tok, 'cs', enc(k[len('fbcs_cs_'):]),
                       {'k': k, 'd': raw, 't': now, 'by': 'migrate'})
            coll = 'cs'
        elif k.startswith('fbcs_daylog_') and k != 'fbcs_daylog_index':
            code = put(tok, 'daylog', enc(k[len('fbcs_daylog_'):]),
                       {'k': k, 'd': raw, 't': now, 'by': 'migrate'})
            coll = 'daylog'
        else:
            code = put(tok, 'kv', enc(k), {'k': k, 'v': raw, 't': now, 'by': 'migrate'})
            coll = 'kv'
        stats[coll] = stats.get(coll, 0) + 1
        if code != '200':
            fails.append((k, code, open('/tmp/dd_w.json').read()[:200]))

    # 매장 비밀번호 (초기 1214)
    pin_hash = sha256(b'ddpw:1214').hexdigest()
    code = put(tok, 'config', 'main', {'pinHash': pin_hash, 'createdAt': now,
                                       'note': 'Dream Delivery 매장 비밀번호 (초기 1214)'})
    if code != '200':
        fails.append(('config/main', code, open('/tmp/dd_w.json').read()[:200]))

    print('이관:', stats)
    if fails:
        print('실패:', len(fails))
        for f in fails[:10]:
            print('  ', f)
        sys.exit(1)
    print('완료 — 실패 0')


if __name__ == '__main__':
    main()
