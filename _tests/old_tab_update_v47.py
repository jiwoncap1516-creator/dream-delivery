"""옛 화면(v45)을 뒤에 켜 둔 채 새 버전이 올라오면 저절로 바뀌는지"""
import http.server,threading,functools,os,shutil,subprocess,time
from playwright.sync_api import sync_playwright
R='/tmp/updsite'; shutil.rmtree(R,ignore_errors=True); os.makedirs(R)
subprocess.run('git -C /home/claude/dream-delivery archive 2e10609 | tar x -C '+R,shell=True,check=True)
class Q(http.server.SimpleHTTPRequestHandler):
    def log_message(s,*a): pass
S=http.server.ThreadingHTTPServer(('127.0.0.1',0),functools.partial(Q,directory=R));threading.Thread(target=S.serve_forever,daemon=True).start();B='http://localhost:%d/'%S.server_port
V="document.documentElement.dataset.appVersion"
with sync_playwright() as p:
    b=p.chromium.launch(executable_path='/usr/bin/google-chrome',headless=False,args=['--no-sandbox','--disable-sync','--no-first-run','--disable-background-networking','--host-resolver-rules=MAP * 127.0.0.1:9, EXCLUDE localhost']);c=b.new_context();er=[]
    a=c.new_page();a.goto(B,wait_until='commit');a.wait_for_timeout(2500);a.reload(wait_until='commit');a.wait_for_timeout(1500);print('옛 탭1',a.evaluate(V))
    a2=c.new_page();a2.goto(B,wait_until='commit');a2.wait_for_timeout(1500);print('옛 탭2',a2.evaluate(V))
    a.on('framenavigated',lambda f:print('  탭1 다시 열림'));a2.on('framenavigated',lambda f:print('  탭2 다시 열림'))
    for f in ['index.html','sw.js']: shutil.copy('/home/claude/dream-delivery/'+f,R)
    n=c.new_page();n.on('pageerror',lambda e:er.append(str(e)[:150]));n.goto(B,wait_until='commit');n.wait_for_timeout(6000)
    for k,x in [('새로 연 탭',n),('옛 탭1',a),('옛 탭2',a2)]:
        x.bring_to_front();time.sleep(1.2);print(k,x.url,x.evaluate(V))
    # 다음 버전: 글자 쓰는 중이면 기다린다
    t=open(R+'/sw.js').read().replace("dream-delivery-v47'","dream-delivery-v48'");open(R+'/sw.js','w').write(t);h=open(R+'/index.html',encoding='utf-8').read().replace('data-app-version="v47"','data-app-version="v48"');open(R+'/index.html','w',encoding='utf-8').write(h)
    n.bring_to_front();n.evaluate("()=>{const i=document.createElement('input');i.type='text';i.id='tt';document.body.append(i);i.style.cssText='position:fixed;top:0;z-index:99999'}");n.locator('#tt').fill('쓰는 중',force=True)
    n.evaluate("navigator.serviceWorker.getRegistration().then(r=>r.update())");n.wait_for_timeout(4000);print('쓰는 중인 탭은 그대로',n.evaluate(V))
    n.locator('#tt').fill('',force=True);n.evaluate("document.dispatchEvent(new Event('visibilitychange'))");n.wait_for_timeout(2500);print('다 쓴 뒤 다녀오면',n.evaluate(V),'오류',er)
    b.close()
