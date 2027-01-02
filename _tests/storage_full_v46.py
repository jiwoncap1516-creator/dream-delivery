"""폰 저장 칸이 꽉 찬 상태에서 드림 택배가 멈추지 않는지 (가짜 서버 · 지어낸 손님). 사용: python3 _tests/storage_full_v46.py [index.html]"""
import sys, json, re, http.server, threading, functools, os
from playwright.sync_api import sync_playwright
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); PAGE = sys.argv[1] if len(sys.argv) > 1 else 'index.html'
class Q(http.server.SimpleHTTPRequestHandler):
    def log_message(s, *a): pass
S = http.server.ThreadingHTTPServer(('127.0.0.1', 0), functools.partial(Q, directory=ROOT)); threading.Thread(target=S.serve_forever, daemon=True).start(); B = 'http://localhost:%d/' % S.server_port
DB = {}
def doc(k, v, t): return {'k': k, 'd': json.dumps(v, ensure_ascii=False), 't': t, 'by': 'srv'}
def seed():
    DB.clear(); DB['config/main'] = {'pinHash': 'h1', 'ownerPinHash': 'h2'}
    for i in range(60): DB['items/t%d' % i] = doc('fbcs_item_t%d' % i, {'id': 't%d' % i, 'name': '손님%d' % i, 'memo': 'ก' * 600}, 1000 + i)
    for d in range(1, 29): DB['daylog/2026-12-%02d' % d] = doc('fbcs_daylog_2026-12-%02d' % d, {'date': '2026-12-%02d' % d, 'savedAt': '', 'items': [{'id': 'a%d' % j, 'name': '지난%d' % j, 'x': 'z' * 300} for j in range(20)], 'cases': 20, 'boxes': 20, 'amount': 0}, 900)
    DB['kv/fbcs_new_ids'] = {'k': 'fbcs_new_ids', 'v': json.dumps(['t%d' % i for i in range(60)]), 't': 1000, 'by': 'srv'}
MOD = {'app': "export const initializeApp=()=>({}),getApps=()=>[],getApp=()=>({});", 'auth': "export const getAuth=()=>({currentUser:{uid:'t'}}),signInAnonymously=async()=>({user:{}});",
'firestore': """const L=window.__L=window.__L||{};const snap=(id,x)=>({id,exists:()=>!!x,data:()=>x});
export const getFirestore=()=>({}),doc=(d,...a)=>a.slice(2).join('/'),collection=(d,...a)=>a.slice(2).join('/'),deleteField=()=>null,increment=n=>n,serverTimestamp=()=>0,query=x=>x,where=()=>0,orderBy=()=>0,limit=()=>0;
export const getDoc=async p=>snap(p.split('/').pop(),await __rd(p)),getDocs=async c=>{const a=(await __ls(c)).map(x=>snap(x[0],x[1]));return {docs:a,size:a.length,empty:!a.length,forEach:f=>a.forEach(f)}};
const fire=async()=>{for(const k in L)for(const f of L[k])f()};window.__fire=fire;
export const setDoc=async(p,d)=>{await __wr(p,JSON.stringify(d));fire()},deleteDoc=async p=>{await __wr(p,'');fire()},updateDoc=setDoc;
export const onSnapshot=(p,a,b)=>{const f=typeof a==='function'?a:b;const g=async()=>{if(p.split('/').length%2===0){f(await getDoc(p))}else f(await getDocs(p))};(L[p]=L[p]||[]).push(g);g();return()=>{}};export const writeBatch=()=>({set(){},commit:async()=>{}}),runTransaction=async()=>{};"""}
def rt(r):
    m = re.search(r'firebase-(\w+)\.js', r.request.url); r.fulfill(body=MOD[m.group(1)], content_type='text/javascript', headers={'Access-Control-Allow-Origin': '*'})
def wr(s, p, d):
    if d: DB[p] = json.loads(d)
    else: DB.pop(p, None)
bad = []
def ok(n, c, x=''):
    print('OK ' if c else 'XX ', n, x); (None if c else bad.append(n))
FILL = "(keep)=>{let s='x'.repeat(200000),i=0;localStorage.setItem('dkpw_items_v1','당근자료');for(;;){try{localStorage.setItem('other_'+i,s);i++}catch(e){if(s.length<50)break;s=s.slice(0,s.length>>1);i++}}if(keep)localStorage.removeItem('other_0')}"
with sync_playwright() as p:
    b = p.chromium.launch(executable_path='/usr/bin/google-chrome', args=['--no-sandbox'])
    c = b.new_context(viewport={'width': 390, 'height': 844}); seed(); er = []
    c.expose_binding('__rd', lambda s, p: DB.get(p)); c.expose_binding('__ls', lambda s, x: [[k.split('/', 1)[1], v] for k, v in DB.items() if k.startswith(x + '/')]); c.expose_binding('__wr', wr); c.route(re.compile('gstatic.com/firebasejs'), rt)
    def open_(w=3500):
        g = c.new_page(); g.on('pageerror', lambda e: er.append(str(e)[:160])); g.goto(B + PAGE); g.wait_for_timeout(w); return g
    z = c.new_page(); z.goto(B + 'manifest.webmanifest'); z.evaluate("localStorage.setItem('dd_pin_ok','h1');localStorage.setItem('dd_role','staff');localStorage.setItem('fbcs_item_t5',JSON.stringify({id:'t5',name:'옛이름'}))"); z.evaluate(FILL, False); z.close()
    warn = "!!(document.getElementById('ddStoreWarn')||{classList:{contains:()=>false}}).classList.contains('on')"; rd = "k=>{const v=localStorage.getItem(k);return v?JSON.parse(v):null}"
    g = open_(); v = g.evaluate(rd, 'fbcs_item_t5') or {}
    ok('꽉 찬 폰에서 경고가 안 뜬다', not g.evaluate(warn)); ok('옛 이름이 새 이름으로 바뀐다', v.get('name') == '손님5', v.get('name'))
    n = g.evaluate("()=>{let a=0;for(let i=0;i<60;i++)if(localStorage.getItem('fbcs_item_t'+i))a++;for(let d=1;d<29;d++)if(localStorage.getItem('fbcs_daylog_2026-12-'+String(d).padStart(2,'0')))a++;return a}"); ok('손님 60 · 지난 날짜 28 모두 읽힌다', n == 88, n)
    if 'DDStore' in g.content() and g.evaluate("!!(window.DDStore&&DDStore.spilled)"):
        print('   넘침 칸', g.evaluate('DDStore.spilled()'))
        g.evaluate("lsSet('fbcs_item_t7',JSON.stringify({id:'t7',name:'고친이름'}))"); g.wait_for_timeout(700); ok('고친 내용이 서버로 간다', '고친이름' in DB['items/t7']['d']); ok('화면 쪽에서도 바로 읽힌다', g.evaluate(rd, 'fbcs_item_t7')['name'] == '고친이름')
        g.evaluate("lsRemove('fbcs_item_t8')"); g.wait_for_timeout(500); ok('지우면 정말 없어진다', g.evaluate(rd, 'fbcs_item_t8') is None and 'items/t8' not in DB)
        ok('다른 앱 자료는 그대로', g.evaluate("localStorage.getItem('dkpw_items_v1')") == '당근자료')
        g2 = open_(); ok('두 번째 창에서도 읽힌다', (g2.evaluate(rd, 'fbcs_item_t7') or {}).get('name') == '고친이름'); g2.evaluate("lsSet('fbcs_item_t9',JSON.stringify({id:'t9',name:'둘째창'}))"); g.wait_for_timeout(900); ok('첫 창에도 바뀐 내용이 온다', (g.evaluate(rd, 'fbcs_item_t9') or {}).get('name') == '둘째창'); c0 = g.evaluate("()=>{window.__n=0;const s=Storage.prototype.setItem;Storage.prototype.setItem=function(k,v){window.__n++;return s.call(this,k,v)};return 1}"); g.wait_for_timeout(3000); n = g.evaluate('__n'); ok('창 둘이 끝없이 주고받지 않는다', n < 40, '3초에 저장 %d번' % n); g2.close(); g.close()
        # 인터넷이 없어도 넘긴 것이 남아 있는지
        c.unroute(re.compile('gstatic.com/firebasejs')); c.route(re.compile('gstatic.com/firebasejs'), lambda r: r.abort()); g = open_(2500)
        ok('인터넷 없이 다시 열어도 남아 있다', (g.evaluate(rd, 'fbcs_item_t7') or {}).get('name') == '고친이름' and g.evaluate(rd, 'fbcs_item_t8') is None); g.close()
        c.unroute(re.compile('gstatic.com/firebasejs')); c.route(re.compile('gstatic.com/firebasejs'), rt)
        # 자리가 생기면 원래 칸으로
        z = c.new_page(); z.goto(B + 'manifest.webmanifest'); z.evaluate("Object.keys(localStorage).filter(k=>k.startsWith('other_')).forEach(k=>localStorage.removeItem(k))"); z.close()
        g = open_(5500); s = g.evaluate('DDStore.spilled()'); ok('자리가 나면 평소처럼 쓴다', (g.evaluate(rd, 'fbcs_item_t7') or {}).get('name') == '고친이름' and not g.evaluate(warn), s)
        # 80% 넘으면 지난 기록을 넘겨 자리를 만든다
        g.evaluate("()=>{for(let i=0;i<41;i++)localStorage.setItem('other_'+i,'x'.repeat(100000))}"); g.evaluate('DDStore._tidy()'); g.wait_for_timeout(900)
        nat = g.evaluate("()=>{const f=document.createElement('iframe');document.body.append(f);const r=f.contentWindow.localStorage;let n=0;for(let d=1;d<29;d++)if(r.getItem('fbcs_daylog_2026-12-'+String(d).padStart(2,'0'))!==null)n++;f.remove();return n}"); ok('80% 넘으면 지난 날짜를 넘긴다', nat < 28, '원래 칸에 남은 날짜 %d' % nat); ok('넘긴 날짜도 읽힌다', len(g.evaluate(rd, 'fbcs_daylog_2026-12-03')['items']) == 20)
    ok('화면 오류 없음', not er, er[:3]); b.close()
print('실패', len(bad)); sys.exit(1 if bad else 0)
