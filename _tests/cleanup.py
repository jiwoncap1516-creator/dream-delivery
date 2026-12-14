#!/usr/bin/env python3
"""검증(e2e) 중에 만든 테스트 고객을 Firestore 에서 지운다.

· items/{id} 문서 삭제 (id 가 m_ 로 시작하는 테스트 고객만)
· kv/fbcs_new_ids 에서 그 id 제거 (진짜 고객은 그대로)
"""
import json
import os
import subprocess
import time
import urllib.parse

BASE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
PROJ = 'dream-karrot-shop'
KEY = 'AIzaSyBCHp7YWGhFD3lV7tHjDM5MMXDvDSv_nP4'
DOCS = ('https://firestore.googleapis.com/v1/projects/%s/databases/(default)/documents/'
        'shops/dream-delivery' % PROJ)


def token():
    r = subprocess.run(['curl', '-s', '-X', 'POST',
                        'https://identitytoolkit.googleapis.com/v1/accounts:signUp?key=' + KEY,
                        '-H', 'Content-Type: application/json',
                        '-d', '{"returnSecureToken":true}'], capture_output=True, text=True)
    return json.loads(r.stdout)['idToken']


def curl(args):
    p = subprocess.run(['curl', '-s', '-o', '/tmp/dd_c.json', '-w', '%{http_code}'] + args,
                       capture_output=True, text=True)
    return p.stdout, open('/tmp/dd_c.json', encoding='utf-8').read()


def main():
    tok = token()
    ids_file = os.path.join(BASE, '_tests', 'test_ids.json')
    test_ids = json.load(open(ids_file))['test_ids'] if os.path.exists(ids_file) else []

    # 혹시 남아 있을 수 있는 m_ 테스트 고객도 함께 (목록 API 로 훑어서)
    code, body = curl(['-H', 'Authorization: Bearer ' + tok, '%s/items?pageSize=300' % DOCS])
    docs = json.loads(body).get('documents', []) if code == '200' else []
    ids = set(test_ids)
    for d in docs:
        did = d['name'].rsplit('/', 1)[-1]
        if did.startswith('m_'):
            ids.add(did)

    print('지울 테스트 고객:', len(ids))
    for i in sorted(ids):
        c, b = curl(['-X', 'DELETE', '-H', 'Authorization: Bearer ' + tok,
                     '%s/items/%s' % (DOCS, urllib.parse.quote(i, safe=''))])
        print('  delete', i, c)

    # fbcs_new_ids 에서 제거
    k = 'fbcs_new_ids'
    code, body = curl(['-H', 'Authorization: Bearer ' + tok,
                       '%s/kv/%s' % (DOCS, urllib.parse.quote(k, safe=""))])
    if code == '200':
        doc = json.loads(body)
        raw = doc.get('fields', {}).get('v', {}).get('stringValue', '[]')
        arr = [x for x in json.loads(raw) if x not in ids]
        now = int(time.time() * 1000)
        payload = json.dumps({'fields': {
            'k': {'stringValue': k},
            'v': {'stringValue': json.dumps(arr)},
            't': {'integerValue': str(now)},
            'by': {'stringValue': 'cleanup'},
        }})
        c, b = curl(['-X', 'PATCH',
                     '%s/kv/%s?updateMask.fieldPaths=k&updateMask.fieldPaths=v'
                     '&updateMask.fieldPaths=t&updateMask.fieldPaths=by'
                     % (DOCS, urllib.parse.quote(k, safe='')),
                     '-H', 'Authorization: Bearer ' + tok,
                     '-H', 'Content-Type: application/json', '-d', payload])
        print('fbcs_new_ids →', c, '남은 id', len(arr))

    print('정리 완료')


if __name__ == '__main__':
    main()
