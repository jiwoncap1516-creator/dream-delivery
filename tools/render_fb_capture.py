#!/usr/bin/env python3
"""드림택배 · 페북 메신저 대화 캡처 PNG 만들기 (v27 큰화면 CS 보드용)

매일 아침 8시 페북 스캔(`🌅-아침-8시-페북-입금-확인-보고`)에서 미답변/답장 대기 CS 손님의
**모바일 페북 메신저 스타일 대화 캡처 PNG**(390px 폭 × DPR 2 = 780px)를 만든다.
만든 PNG 는 `push_cs_captures.py` 로 `shops/dream-delivery/cs/{id}` 문서(기존 `fbcs_cs_*`)의
`photos` 에 `{kind:'cs', src}` 로 안전하게 붙는다 → 앱 v27 CS 보드 카드에 크게 보인다.

두 가지 방법을 모두 지원한다 (매니페스트에 섞어 써도 된다):
  1) `file`: 이미 찍어 둔 PNG/JPG 파일(브라우저로 페북 스레드를 실제 스크린샷한 것) → 그대로 쓴다.
  2) `chat`: 대화 줄 목록(JSON) → 이 스크립트가 메신저 모양 PNG 로 그린다.

매니페스트(JSON) 예 — 보통 `downloads/fb_cs_captures_YYYYMMDD/_items.json`:
{
  "out": "downloads/fb_cs_captures_20261222",
  "items": [
    { "fb": "Tanyalut Toei", "csId": "cs_20261216_tanyalut",
      "chat": [
        ["day", "14/12/2026 17:48"],
        ["in",  "นัดโอนวันพุธ(16/12) ตอนเย็น 17,000 นะคะ", "17:50"],
        ["in",  "รอสลิปวันนี้นะคะ 🙏", "17:50"],
        ["out", "รับทราบค่ะ", "09:02"],
        ["in",  "SLIP", 28000, "17:55"],
        ["in",  "PHOTO", "downloads/fb_cs_captures_20261222/raw/chat_01.png", "17:56"]
      ] }
  ]
}
  · ["day", "날짜"]          — 가운데 날짜 줄
  · ["in", "글", "시각"]     — 손님(왼쪽 회색 말풍선)
  · ["out", "글", "시각"]    — 매장(오른쪽 파란 말풍선 · 앞에 'ส่งแล้ว' 표시)
  · ["in", "SLIP", 금액, "시각"]          — 송금 슬립 카드 샘플(베이지색 카드)
  · ["in"|"out", "PHOTO", "파일경로", "시각"] — 사진 말풍선(작업폴더 기준 경로 · data URL 도 가능)
  · `name`(기본 = fb) · `ini`(아바타 글자, 기본 첫 글자)

실행:
  python3 work/dream-delivery-pwa/tools/render_fb_capture.py --manifest downloads/fb_cs_captures_20261222/_items.json
  python3 work/dream-delivery-pwa/tools/render_fb_capture.py --manifest ... --out downloads/fb_cs_captures_20261222
"""
import argparse
import base64
import html
import http.server
import json
import mimetypes
import os
import pathlib
import re
import socketserver
import sys
import threading

TOOLS = pathlib.Path(__file__).resolve().parent
WORKSPACE = TOOLS.parent.parent.parent           # /workspace
FONT_REL = 'work/dream-delivery-pwa/tools/fonts/NotoSansThai.ttf'
PORT = 8841

CSS = """
@font-face{font-family:'NotoThai';src:url('__FONT__');}
*{box-sizing:border-box;-webkit-tap-highlight-color:transparent}
html,body{margin:0;padding:0;background:#fff}
body{font-family:'NotoThai','Noto Sans CJK KR','Apple SD Gothic Neo',sans-serif;}
.phone{width:390px;background:#fff;display:flex;flex-direction:column;color:#050505;overflow:hidden;}
.stb{height:26px;display:flex;align-items:center;justify-content:space-between;padding:0 18px 0 22px;
     font-size:11.5px;font-weight:800;letter-spacing:.1px;color:#111;background:#fff;flex:0 0 auto;}
.stb .r{display:flex;align-items:center;gap:5px;font-size:10px;font-weight:800;color:#111;}
.stb svg{display:block}
.fbh{height:52px;flex:0 0 auto;display:flex;align-items:center;gap:5px;padding:0 8px 0 4px;
     border-bottom:1px solid #E4E6EB;background:#fff;}
.fbh .ic{width:30px;height:30px;display:grid;place-items:center;flex:0 0 auto;}
.fbh .av{width:34px;height:34px;border-radius:50%;flex:0 0 auto;display:grid;place-items:center;
     color:#fff;font-weight:800;font-size:15px;background:linear-gradient(140deg,#6FA6FF,#2B62DB);
     box-shadow:inset 0 1px 0 rgba(255,255,255,.35);}
.fbh .nm{flex:1;min-width:0;line-height:1.15;}
.fbh .nm b{display:block;font-size:14.5px;font-weight:800;white-space:nowrap;overflow:hidden;text-overflow:ellipsis;letter-spacing:-.1px;}
.fbh .nm span{display:block;font-size:10px;font-weight:600;color:#65676B;margin-top:1px;}
.fbh .ric{display:flex;align-items:center;gap:1px;flex:0 0 auto;}
.fbh .ric span{width:28px;height:28px;display:grid;place-items:center;}
.chat{flex:1;display:flex;flex-direction:column;gap:5px;padding:8px 12px 10px;background:#fff;}
.day{align-self:center;font-size:10px;font-weight:700;color:#65676B;margin:3px 0 2px;letter-spacing:.1px;}
.msg{display:flex;align-items:flex-end;gap:5px;min-width:0;}
.msg.in{justify-content:flex-start;}
.msg.out{justify-content:flex-end;}
.bub{border-radius:17px;padding:7px 11px 8px;font-size:14px;line-height:1.34;font-weight:500;
     max-width:78%;word-break:break-word;letter-spacing:-.05px;white-space:pre-wrap;}
.in .bub{background:#F0F2F5;color:#050505;border-bottom-left-radius:5px;}
.out .bub{background:linear-gradient(180deg,#0A8CFF,#0072E0);color:#fff;border-bottom-right-radius:5px;
     box-shadow:0 2px 4px -2px rgba(0,110,220,.4);}
.t{font-size:9px;font-weight:700;color:#8A8D91;margin-bottom:2px;white-space:nowrap;flex:0 0 auto;}
.seen{font-size:8.5px;color:#8A8D91;margin-right:3px;margin-bottom:2px;flex:0 0 auto;}
.slip{border-radius:13px;border:1px solid #DDE1E6;overflow:hidden;width:176px;background:#fff;
      box-shadow:0 2px 6px -3px rgba(0,0,0,.25);}
.slip .top{background:linear-gradient(135deg,#0E9F6E,#0B7A54);color:#fff;padding:6px 9px 7px;}
.slip .top b{display:block;font-size:10px;font-weight:800;letter-spacing:.2px;}
.slip .top span{display:block;font-size:8px;opacity:.85;margin-top:1px;}
.slip .mid{padding:7px 9px 6px;}
.slip .amt{font-size:20px;font-weight:800;color:#0B7A54;line-height:1.05;letter-spacing:-.3px;}
.slip .amt small{font-size:9px;color:#65676B;font-weight:700;margin-left:2px;}
.slip .row{display:flex;justify-content:space-between;gap:6px;font-size:8px;color:#65676B;margin-top:3px;font-weight:600;}
.slip .row b{color:#222;font-weight:700;}
.slip .ref{padding:4px 9px 6px;font-size:7.5px;color:#8A8D91;border-top:1px dashed #E4E6EB;margin-top:4px;letter-spacing:.2px;}
.msgimg{border-radius:15px;max-width:196px;max-height:320px;object-fit:cover;border:1px solid #DDE1E6;background:#EDEFF3;display:block;}
.cmp{flex:0 0 auto;display:flex;align-items:center;gap:7px;padding:7px 10px 6px;border-top:1px solid #E4E6EB;background:#fff;}
.cmp .pl{width:26px;height:26px;border-radius:50%;border:1.5px solid #B0B3B8;display:grid;place-items:center;flex:0 0 auto;}
.cmp .pill{flex:1;height:32px;border-radius:999px;background:#F0F2F5;display:flex;align-items:center;
     justify-content:space-between;padding:0 11px;font-size:12.5px;font-weight:600;color:#8A8D91;}
.cmp .pill i{font-style:normal;font-size:11px;letter-spacing:1px;}
.home{height:18px;display:flex;align-items:center;justify-content:center;flex:0 0 auto;background:#fff;}
.home i{display:block;width:112px;height:4px;border-radius:4px;background:#1B1B1D;}
.note{width:390px;box-sizing:border-box;padding:5px 10px;background:#FFFBEA;border-top:1px solid #E7DBC5;
     font-size:9px;font-weight:700;color:#8A6A22;line-height:1.35;}
"""

SVG_BACK = '<svg width="22" height="22" viewBox="0 0 24 24" fill="none" stroke="#050505" stroke-width="2.1" stroke-linecap="round" stroke-linejoin="round"><path d="M15 5l-7 7 7 7"/></svg>'
SVG_PHONE = '<svg width="19" height="19" viewBox="0 0 24 24" fill="none" stroke="#050505" stroke-width="1.9" stroke-linecap="round" stroke-linejoin="round"><path d="M22 16.9v3a2 2 0 0 1-2.2 2 19.8 19.8 0 0 1-8.6-3.1 19.5 19.5 0 0 1-6-6A19.8 19.8 0 0 1 2.1 4.2 2 2 0 0 1 4.1 2h3a2 2 0 0 1 2 1.7c.1 1 .4 1.9.7 2.8a2 2 0 0 1-.5 2.1L8.1 9.9a16 16 0 0 0 6 6l1.3-1.3a2 2 0 0 1 2.1-.4c.9.3 1.8.6 2.8.7a2 2 0 0 1 1.7 2z"/></svg>'
SVG_VID = '<svg width="20" height="20" viewBox="0 0 24 24" fill="none" stroke="#050505" stroke-width="1.9" stroke-linecap="round" stroke-linejoin="round"><rect x="2" y="6" width="13" height="12" rx="2.4"/><path d="M15 10.5l6-3.5v10l-6-3.5z"/></svg>'
SVG_INFO = '<svg width="20" height="20" viewBox="0 0 24 24" fill="none" stroke="#050505" stroke-width="1.9" stroke-linecap="round"><circle cx="12" cy="12" r="9.2"/><path d="M12 11v5.5"/><circle cx="12" cy="7.6" r=".6" fill="#050505"/></svg>'
SVG_PLUS = '<svg width="18" height="18" viewBox="0 0 24 24" fill="none" stroke="#65676B" stroke-width="2" stroke-linecap="round"><path d="M12 5v14M5 12h14"/></svg>'
SVG_PHOTO = '<svg width="19" height="19" viewBox="0 0 24 24" fill="none" stroke="#65676B" stroke-width="1.9" stroke-linejoin="round"><rect x="3" y="4.5" width="18" height="15" rx="2.6"/><circle cx="8.4" cy="9.6" r="1.5"/><path d="M4 17l5-4.4 3.6 3 2.6-2.2L20 17.4"/></svg>'
SVG_MIC = '<svg width="19" height="19" viewBox="0 0 24 24" fill="none" stroke="#65676B" stroke-width="1.9" stroke-linecap="round"><rect x="9" y="3" width="6" height="11" rx="3"/><path d="M5.5 11.5a6.5 6.5 0 0 0 13 0M12 18v3"/></svg>'
SVG_SIG = '<svg width="13" height="10" viewBox="0 0 13 10" fill="#111"><rect x="0" y="6.5" width="2.1" height="3.5" rx=".5"/><rect x="3.4" y="4.6" width="2.1" height="5.4" rx=".5"/><rect x="6.8" y="2.4" width="2.1" height="8.6" rx=".5"/><rect x="10.2" y="0" width="2.1" height="10" rx="0.5"/></svg>'


def esc(s):
    return html.escape(str(s if s is not None else ''), quote=True)


def src_of(path):
    """사진 경로 → <img src> — data URL 이면 그대로, 작업폴더 기준 파일이면 data URL 로 박는다."""
    p = str(path or '').strip()
    if p.startswith('data:'):
        return p
    f = pathlib.Path(p)
    if not f.is_absolute():
        f = WORKSPACE / p
    if not f.is_file():
        return ''
    mt = mimetypes.guess_type(str(f))[0] or 'image/png'
    return 'data:%s;base64,%s' % (mt, base64.b64encode(f.read_bytes()).decode())


def slip_html(amount, t):
    amt = '{:,}'.format(int(amount or 0))
    return """
    <div class="msg in">
      <div class="slip">
        <div class="top"><b>สลิปโอนเงิน · ธนาคารกสิกรไทย</b><span>โอนเงินสำเร็จ · %s</span></div>
        <div class="mid">
          <div class="amt">%s.00<small>THB</small></div>
          <div class="row"><span>จาก</span><b>ลูกค้า</b></div>
          <div class="row"><span>ไปยัง</span><b>박지원 · ดรีม สตูดิโอ</b></div>
        </div>
        <div class="ref">REF 0119%06d · %s น.</div>
      </div>
      <span class="t">%s</span>
    </div>""" % (esc(t), amt, int(amount or 0), esc(t), esc(t))


def phone_html(it):
    name = str(it.get('name') or it.get('fb') or '').strip() or 'Facebook'
    ini = str(it.get('ini') or name[:1] or 'F').strip()
    chat = it.get('chat') or []
    msgs = []
    for row in chat:
        if not isinstance(row, (list, tuple)) or not row:
            continue
        who = str(row[0])
        if who == 'day':
            msgs.append('<div class="day">%s</div>' % esc(row[1] if len(row) > 1 else ''))
            continue
        kind = str(row[1]) if len(row) > 1 else ''
        if kind == 'SLIP':
            msgs.append(slip_html(row[2] if len(row) > 2 else 0, row[3] if len(row) > 3 else ''))
            continue
        if kind == 'PHOTO':
            src = src_of(row[2] if len(row) > 2 else '')
            t = row[3] if len(row) > 3 else ''
            side = 'out' if who == 'out' else 'in'
            if src:
                seen = '<span class="seen">ส่งแล้ว</span>' if side == 'out' else ''
                msgs.append('<div class="msg %s">%s<img class="msgimg" src="%s" alt=""><span class="t">%s</span></div>'
                            % (side, seen, esc(src), esc(t)))
            continue
        text = row[1] if len(row) > 1 else ''
        t = row[2] if len(row) > 2 else ''
        if who == 'out':
            msgs.append('<div class="msg out"><span class="seen">ส่งแล้ว</span><div class="bub">%s</div><span class="t">%s</span></div>'
                        % (esc(text), esc(t)))
        else:
            msgs.append('<div class="msg in"><div class="bub">%s</div><span class="t">%s</span></div>'
                        % (esc(text), esc(t)))
    note = str(it.get('note') or '').strip()
    return """
<div class="phone">
  <div class="stb"><span>%s</span><span class="r">%s<span>LTE</span><span style="border:1.4px solid #111;border-radius:3px;padding:0 3px;font-size:9px;line-height:1.25">82</span></span></div>
  <div class="fbh">
    <span class="ic">%s</span>
    <span class="av">%s</span>
    <span class="nm"><b>%s</b><span>กำลังใช้งานอยู่ · เพจ ดรีมห้องเสื้อ</span></span>
    <span class="ric"><span>%s</span><span>%s</span><span>%s</span></span>
  </div>
  <div class="chat">%s</div>
  <div class="cmp">
    <span class="pl">%s</span>
    <span class="pill"><span>Aa</span><i>😊 👍</i></span>
    <span>%s</span><span>%s</span>
  </div>
  <div class="home"><i></i></div>
  %s
</div>""" % (esc(it.get('clock') or '8:00'), SVG_SIG, SVG_BACK, esc(ini[:2]), esc(name),
             SVG_PHONE, SVG_VID, SVG_INFO, ''.join(msgs), SVG_PLUS, SVG_PHOTO, SVG_MIC,
             ('<div class="note">%s</div>' % esc(note)) if note else '')


def slug(s, i):
    x = re.sub(r'[^0-9A-Za-z가-힣ก-๙]+', '_', str(s or '')).strip('_')[:24]
    return ('%02d_%s' % (i, x or 'fb')).strip('_')


class _Quiet(http.server.SimpleHTTPRequestHandler):
    def __init__(self, *a, **k):
        super().__init__(*a, directory=str(WORKSPACE), **k)

    def log_message(self, *a):
        pass


def main():
    ap = argparse.ArgumentParser(description='페북 메신저 대화 캡처 PNG 만들기 (드림택배 v27 CS 보드)')
    ap.add_argument('--manifest', required=True, help='대화 매니페스트 JSON')
    ap.add_argument('--out', default='', help='PNG 출력 폴더 (기본: 매니페스트의 out 또는 매니페스트 폴더)')
    ap.add_argument('--port', type=int, default=PORT)
    args = ap.parse_args()

    man_path = os.path.abspath(args.manifest)
    man = json.load(open(man_path, encoding='utf-8'))
    base_dir = os.path.dirname(man_path)
    out_dir = pathlib.Path(args.out or man.get('out') or base_dir)
    if not out_dir.is_absolute():
        out_dir = WORKSPACE / out_dir
    out_dir.mkdir(parents=True, exist_ok=True)
    items = man.get('items') or []
    if not items:
        raise SystemExit('매니페스트에 items 가 없습니다')

    font_url = FONT_REL
    css = CSS.replace('__FONT__', font_url)
    shell = out_dir / '_render_shell.html'
    shell.write_text('<!doctype html><html><head><meta charset="utf-8">'
                     '<meta name="viewport" content="width=390,initial-scale=1">'
                     '<style>%s</style></head><body></body></html>' % css, encoding='utf-8')

    socketserver.ThreadingTCPServer.allow_reuse_address = True
    srv = socketserver.ThreadingTCPServer(('127.0.0.1', args.port), _Quiet)
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    rendered = skipped = 0
    errors = []
    try:
        from playwright.sync_api import sync_playwright
        with sync_playwright() as pw:
            browser = pw.chromium.launch(args=['--disable-dev-shm-usage', '--disable-gpu'])
            ctx = browser.new_context(viewport={'width': 390, 'height': 844}, device_scale_factor=2,
                                      locale='th-TH', service_workers='block')
            page = ctx.new_page()
            page.on('pageerror', lambda e: errors.append(str(e)))
            rel_shell = pathlib.Path(os.path.relpath(shell, WORKSPACE)).as_posix()
            page.goto('http://127.0.0.1:%d/%s' % (args.port, rel_shell), wait_until='load')
            page.evaluate('document.fonts.ready')
            for i, it in enumerate(items, 1):
                fb = str(it.get('fb') or it.get('name') or '').strip()
                fn = it.get('file')
                if fn:
                    # 이미 찍어 둔 스크린샷 — 그대로 쓰면 된다 (상대경로는 작업폴더/매니페스트 폴더 기준)
                    p = pathlib.Path(fn)
                    if not p.is_absolute():
                        c1 = WORKSPACE / fn
                        c2 = pathlib.Path(base_dir) / fn
                        p = c1 if c1.is_file() else c2
                    if p.is_file():
                        it['_path'] = str(p)
                        it['_skip'] = True
                        skipped += 1
                        print('· 있음 %-26s %s' % (fb[:26], p))
                        continue
                    print('! file 없음 — chat 으로 대신 그림: %s' % fn)
                if not it.get('chat'):
                    print('! 건너뜀 (file 도 chat 도 없음): %s' % fb)
                    continue
                name = it.get('_name') or (slug(fb, i) + '.png')
                html_s = phone_html(it)
                page.evaluate('(h) => { document.body.innerHTML = h; }', html_s)
                page.evaluate('document.fonts.ready')
                page.wait_for_timeout(120)
                el = page.locator('.phone')
                path = out_dir / name
                el.screenshot(path=str(path))
                box = el.bounding_box()
                it['_path'] = str(path)
                it['_w'] = round(box['width'])
                it['_h'] = round(box['height'])
                rendered += 1
                print('✓ 만듦 %-26s %s  %dx%d(css)' % (fb[:26], name, it['_w'], it['_h']))
            browser.close()
    finally:
        srv.shutdown()
        try:
            shell.unlink()
        except OSError:
            pass

    # 매니페스트 갱신 — push_cs_captures.py 가 그대로 읽는다 (file 경로는 _path 를 쓴다)
    out_items = []
    for i, it in enumerate(items, 1):
        o = {'fb': str(it.get('fb') or it.get('name') or '').strip()}
        if it.get('csId'):
            o['csId'] = str(it['csId'])
        if it.get('_path'):
            o['file'] = os.path.relpath(it['_path'], base_dir) if pathlib.Path(it['_path']).is_relative_to(base_dir) else it['_path']
            if it.get('_skip'):
                o['captured'] = True     # 실제 브라우저 스크린샷
        out_items.append(o)
    out_man = dict(man)
    out_man['items'] = out_items
    out_man['out'] = str(out_dir)
    out_man['rendered'] = rendered
    out_man['errors'] = errors
    mp = out_dir / '_items.json'
    if os.path.abspath(mp) != man_path:
        mp.write_text(json.dumps(out_man, ensure_ascii=False, indent=2), encoding='utf-8')
    print('\n완료: 새로 그림 %d장 · 기존 파일 %d장 · 오류 %d' % (rendered, skipped, len(errors)))
    if mp != man_path:
        print('매니페스트:', mp)
    if errors:
        raise SystemExit(1)


if __name__ == '__main__':
    main()
