#!/usr/bin/env python3
"""🔄 반송·교환·오배송·수거(CS 안) 시안 HTML 생성 — 운영 파일(index.html)은 건드리지 않는다.

    python3 _tests/return_preview/make_preview.py

base.css 를 함께 쓰는 임시 프리뷰 HTML 4개를 이 폴더에 만든다.
  1) preview_main.html   — 직원 첫 화면(3칸 그대로 + CS 배지)
  2) preview_owner.html  — 사장님 · 💬 CS 큰 팝업
  3) preview_staff.html  — 직원(태국어) · 💬 CS 큰 팝업
  4) preview_owner_help.html — 사장님 팝업 + 하단 도움말 펼침
"""
import os

HERE = os.path.dirname(os.path.abspath(__file__))

HEAD = """<!DOCTYPE html>
<html lang="{lang}">
<head>
<meta charset="UTF-8" />
<meta name="viewport" content="width=device-width, initial-scale=1.0, viewport-fit=cover" />
<title>{title}</title>
<link rel="preconnect" href="https://fonts.googleapis.com" />
<link rel="preconnect" href="https://fonts.gstatic.com" crossorigin />
<link rel="stylesheet" href="https://cdn.jsdelivr.net/gh/orioncactus/pretendard@v1.3.9/dist/web/variable/pretendardvariable-dynamic-subset.min.css" />
<link rel="stylesheet" href="https://fonts.googleapis.com/css2?family=Jua&family=Noto+Sans+Thai:wght@500;600;700&display=swap" />
<link rel="stylesheet" href="base.css" />
</head>
<body class="{bodycls} lang-{lang}">
"""


def header(lang, owner):
    t = dict(
        ko=dict(title="드림 택배", role="사장님" if owner else "직원용", today="오늘 12/16 (수)",
                cloud="실시간 공유 중", lock="🔒" if not owner else "⚙️"),
        th=dict(title="드림 택배", role="เจ้าของ" if owner else "พนักงาน", today="วันนี้ 16/12 (พฤ)",
                cloud="แชร์สด", lock="🔒" if not owner else "⚙️"),
    )[lang]
    return f"""
<header class="hd">
  <div class="logo">📦</div>
  <div class="hd-t">
    <h1>{t['title']}</h1>
    <div class="hd-s"><span class="role{' own' if owner else ''}">{t['role']}</span>
      <span>{t['today']}</span></div>
  </div>
  <div class="hd-r">
    <div class="seg"><b class="{'on' if lang=='ko' else ''}">한국어</b><b class="{'on' if lang=='th' else ''}">ไทย</b><b>EN</b></div>
    <button class="lk">{t['lock']}</button>
  </div>
</header>
<div class="cloudbar"><span class="dot"></span>☁️ {t['cloud']}</div>
"""


def owner_top(lang):
    t = dict(
        ko=dict(w="🏢 실제 작업", ws="사장 확인 · 송장", a="🤖 AI 테스트", as_="직원 보드와 비교",
                c1=("11", "사장 확인 대기"), c2=("0", "송장 대상"), c3=("9", "입금 미확인")),
        th=dict(w="🏢 งานจริง", ws="เจ้าของตรวจ · ใบปะหน้า", a="🤖 ทดสอบ AI", as_="เทียบบอร์ดพนักงาน",
                c1=("11", "รอเจ้าของตรวจ"), c2=("0", "รอออกใบปะหน้า"), c3=("9", "ยังไม่เช็คโอน")),
    )[lang]
    return f"""
<div class="modes">
  <div class="mode on"><b>{t['w']}</b><span>{t['ws']}</span></div>
  <div class="mode"><b>{t['a']}</b><span>{t['as_']}</span></div>
</div>
<div class="chips">
  <span class="chip hot"><b>{t['c1'][0]}</b>{t['c1'][1]}</span>
  <span class="chip"><b>{t['c2'][0]}</b>{t['c2'][1]}</span>
  <span class="chip warn"><b>{t['c3'][0]}</b>{t['c3'][1]}</span>
</div>
"""


def tiles(lang, owner):
    t = dict(
        ko=dict(cs="CS 확인", keep="킵 요청", ship="발송 요청", flag="중요 4",
                hint_s="답장 안 한 손님은 모두 💬 CS 확인에 모여 있어요",
                hint_o="보드를 누르면 손님이 열려요 · 답장은 피클에게 시킬 수 있어요"),
        th=dict(cs="ตรวจ CS", keep="ฝากเก็บ", ship="ขอส่ง", flag="สำคัญ 4",
                hint_s="ลูกค้าที่ยังไม่ตอบ รวมอยู่ใน 💬 ตรวจ CS",
                hint_o="แตะบอร์ดเพื่อเปิดรายชื่อ · ให้พิกเคิลช่วยตอบได้"),
    )[lang]
    return f"""
<nav class="tiles">
  <div class="tile"><span class="tic">💬</span><span class="tn">9</span><span class="tl">{t['cs']}</span>
    <span class="flag"><span class="dt"></span>{t['flag']}</span></div>
  <div class="tile"><span class="tic">📦</span><span class="tn">2</span><span class="tl">{t['keep']}</span></div>
  <div class="tile"><span class="tic">🚚</span><span class="tn">11</span><span class="tl">{t['ship']}</span></div>
</nav>
<p class="hint">{t['hint_o'] if owner else t['hint_s']}</p>
"""


def info_box(lang):
    t = dict(
        ko=dict(h="✍️ 택배 정보 넣기", one="한 명씩", fb="페이스북 아이디",
                paste="주소 사진 · 글 붙여넣기", paste_s="눌러서 사진 고르기 · 길게 눌러 붙여넣기",
                slip="＋ 입금 캡처 (선택)", add="보드에 추가"),
        th=dict(h="✍️ กรอกข้อมูลจัดส่ง", one="ทีละคน", fb="ชื่อ Facebook",
                paste="แนบรูปที่อยู่ · ข้อความ", paste_s="แตะเพื่อเลือกรูป · กดค้างเพื่อวาง",
                slip="＋ สลิปโอน (ไม่บังคับ)", add="เพิ่มเข้าบอร์ด"),
    )[lang]
    return f"""
<div class="box">
  <div class="box-h">{t['h']}<span>{t['one']}</span></div>
  <div class="fld">👤 {t['fb']}</div>
  <div class="paste"><span class="pic">📷</span><b>{t['paste']}</b><i>{t['paste_s']}</i></div>
  <div class="ghost">{t['slip']}</div>
  <div class="add">{t['add']}</div>
</div>
"""


def bar(lang, owner):
    t = dict(
        ko=(("📄 CJ 송장 접수", "🌙 오늘 마감") if owner else ("✅ 오늘 송장 등록 완료", "📥 CJ 송장 엑셀")),
        th=(("📄 รับใบปะหน้า CJ", "🌙 ปิดยอดวันนี้") if owner else ("✅ ลงใบปะหน้าวันนี้เสร็จ", "📥 Excel ใบปะหน้า CJ")),
    )[lang]
    return f'<div class="bar"><button class="primary">{t[0]}</button><button class="second">{t[1]}</button></div>'


# ───────────────────────── 팝업 ─────────────────────────
def sheet_head(lang):
    t = dict(
        ko=dict(title="🚨 반송 · 교환 · 오배송 · 수거",
                sub="💬 CS 확인 안 · <b>6건</b> · 오늘도 그대로",
                keep='<b>해결됨</b> 누르기 전까지 <b>매일</b> 그대로 남아요 · 경과일 <b>D+</b> 표시',
                all_=("6", "전체"), hot=("4", "중요"), old_=("2", "12/14부터")),
        th=dict(title="🚨 ตีกลับ · เปลี่ยน · ส่งผิด · รับคืน",
                sub="อยู่ใน 💬 ตรวจ CS · <b>6 รายการ</b>",
                keep='กด <b>แก้เสร็จแล้ว</b> ถึงจะหาย · ค้างไว้ <b>ทุกวัน</b> · แสดง <b>D+</b>',
                all_=("6", "ทั้งหมด"), hot=("4", "สำคัญ"), old_=("2", "ค้างตั้งแต่ 14/12")),
    )[lang]

    return f"""
<div class="sh-h">
  <div class="sh-top">
    <div class="sh-t">
      <span class="sh-title">{t['title']}</span>
      <span class="sh-sub">{t['sub']}</span>
    </div>
    <button class="sh-x">✕</button>
  </div>
  <div class="sh-keep"><span>{t['keep']}</span></div>
  <div class="sh-counts">
    <span class="cnt"><b>{t['all_'][0]}</b>{t['all_'][1]}</span>
    <span class="cnt hot"><span class="dt"></span><b>{t['hot'][0]}</b>{t['hot'][1]}</span>
    <span class="cnt"><b>{t['old_'][0]}</b>{t['old_'][1]}</span>
  </div>
</div>
"""


FILTERS = {
    "ko": [("🔄", "반송", "2", True), ("🔁", "교환", "1", False),
           ("⚠️", "오배송", "1", True), ("🚚", "수거·배송확인", "2", True)],
    "th": [("🔄", "ตีกลับ", "2", True), ("🔁", "เปลี่ยนสินค้า", "1", False),
           ("⚠️", "ส่งผิด", "1", True), ("🚚", "รับคืน·เช็คส่ง", "2", True)],
}
SUBS = {"ko": ["주소오타·부재 → 재발송", "사이즈·색 교환", "다른 집·분실", "기사 미수거·지연"],
        "th": ["ที่อยู่ผิด → ส่งใหม่", "เปลี่ยนไซซ์/สี", "ส่งผิดบ้าน/หาย", "คนขับไม่มารับ"]}


def filters(lang, sel=3):
    out = []
    for i, (ic, label, n, urgent) in enumerate(FILTERS[lang]):
        cls = "ft" + (" on" if i == sel else "")
        out.append(f'<div class="{cls}"><div class="ftr"><span class="fi">{ic}</span>'
                   f'<span class="fl">{label}</span><span class="fn">{n}</span></div>'
                   f'<span class="fs">{SUBS[lang][i]}</span></div>')
    return '<div class="filters">' + "".join(out) + "</div>"


def road(lang, open_=False):
    if lang == "ko":
        if not open_:
            return ('<div class="road-open">＋ 새로 등록 · 사진 · 메모'
                    '<em>유형은 위에서 고른 걸로</em></div>')
        return """
<div class="road">
  <div class="road-row">
    <div class="rshot">📷<i>사진</i></div>
    <div class="rf"><label>＋ 새로 등록 · 페북 이름<i>🚚 수거·배송확인</i></label><span>예) Kanchana S.</span></div>
  </div>
  <div class="road-row">
    <div class="rmemo">메모 1줄 — 3번 박스 · 12/14 수거요청</div>
    <button class="radd">등록</button>
  </div>
</div>
"""
    else:
        if not open_:
            return ('<div class="road-open">＋ ลงรายการใหม่ · รูป · โน้ต'
                    '<em>ใช้ประเภทที่เลือกไว้</em></div>')
        return """
<div class="road">
  <div class="road-row">
    <div class="rshot">📷<i>รูป</i></div>
    <div class="rf"><label>＋ ลงรายการใหม่ · ชื่อ Facebook<i>🚚 รับคืน·เช็คส่ง</i></label><span>เช่น Kanchana S.</span></div>
  </div>
  <div class="road-row">
    <div class="rmemo">โน้ต 1 บรรทัด — กล่อง 3 · ขอรับคืน 14/12</div>
    <button class="radd">ลง</button>
  </div>
</div>
"""


CARDS_KO = [
    dict(hot=True, type_="🚚 수거·배송확인", dplus="D+2", name="Kanchana S.", st="수거대기",
         meta="12/14 수거요청 · 3번 박스 · 기사님이 안 오셨어요",
         steps=[("수거요청", "on"), ("수거완료", ""), ("재발송", "dim")],
         claim="💰 택배사 클레임: CJ 1588-1255 로 수거 재독촉 (D+2 부터)",
         note="해결됨 누르기 전까지 매일 이 자리에 남아요"),
    dict(hot=True, type_="🔄 반송", dplus="D+5", name="Natthanan P.", st="재확인중",
         meta="12/11 반송도착 · 주소 오타 · 새 주소 확인 필요",
         steps=[("반송도착", ""), ("재확인중", "on"), ("재발송 대기", ""), ("완료", "dim")],
         claim="", note=""),
    dict(hot=False, type_="🔁 교환", dplus="D+1", name="Pischu M.", st="교환접수",
         meta="어제 교환 요청 · 사이즈 M → L · 받은 상품 사진 있음",
         steps=[("교환접수", "on"), ("상품도착", ""), ("재발송", "dim")],
         claim="", note=""),
]
CARDS_TH = [
    dict(hot=True, type_="🚚 รับคืน·เช็คส่ง", dplus="D+2", name="Kanchana S.", st="รอรับคืน",
         meta="14/12 ขอรับคืน · กล่อง 3 · คนขับไม่มารับ",
         steps=[("ขอรับคืน", "on"), ("รับคืนแล้ว", ""), ("ส่งใหม่", "dim")],
         claim="", note="ต้องกด ✅ แก้เสร็จ ถึงจะหายจากบอร์ด"),
    dict(hot=True, type_="🔄 ตีกลับ", dplus="D+5", name="Natthanan P.", st="ตรวจใหม่",
         meta="11/12 ตีกลับถึงร้าน · ที่อยู่ผิด · ต้องขอที่อยู่ใหม่",
         steps=[("ตีกลับถึง", ""), ("ตรวจใหม่", "on"), ("รอส่งใหม่", ""), ("เสร็จ", "dim")],
         claim="", note=""),
]


def card(lang, c, owner, note_on=True):
    L = dict(
        ko=dict(flag="중요", fb="💬 페북 채팅", ship="📦 재발송 송장 넣기", done="✅ 해결됨",
                more="+1", day="일째"),
        th=dict(flag="สำคัญ", fb="💬 เปิดแชท Facebook", ship="", done="✅ แก้เสร็จแล้ว",
                more="+1", day="วัน"),
    )[lang]
    stages = []
    seen_on = False
    for name, cls in c["steps"]:
        if cls == "on":
            stages.append((name, "on")); seen_on = True
        elif seen_on:
            stages.append((name, "next")); seen_on = False
        else:
            stages.append((name, cls if cls == "dim" else ""))
    steps = "".join(f'<i class="{cls}">{name}</i>' for name, cls in stages)
    tcls = "type g" if "교환" in c["type_"] or "เปลี่ยน" in c["type_"] else "type"
    acts = f'<button class="b-fb">{L["fb"]}</button>'
    if owner:
        acts += f'<button class="b-ship">{L["ship"]}</button>'
    acts = f'<div class="c-acts">{acts}</div>' if owner else \
        f'<div class="c-acts" style="grid-template-columns:1fr">{acts}</div>'
    claim = f'<div class="claim">{c["claim"]}</div>' if c["claim"] else ""
    note = f'<div class="c-note">{c["note"]}</div>' if (c["note"] and note_on) else ""
    return f"""
<article class="card{' hot' if c['hot'] else ''}">
  <div class="c-top">{'<span class="flag"><span class="fdot"></span>' + L['flag'] + '</span>' if c['hot'] else ''}
    <span class="{tcls}">{c['type_']}</span>
    <span class="dplus">{c['dplus']}<small>{L['day']}</small></span></div>
  <div class="c-name">{c['name']}</div>
  <div class="c-meta">{c['meta']}</div>
  <div class="c-shots"><span class="ph">📦</span><span class="ph b">🧾</span><span class="more">{L['more']}</span></div>
  <div class="steps">{steps}</div>
  {claim}
  {acts}
  <button class="b-done">{L['done']}</button>
  {note}
</article>
"""


def sec(lang, hot=True, n=None):
    if lang == "ko":
        return ('<div class="sec"><b><span class="dt"></span>중요 · 먼저 처리</b><i>4건</i>'
                '<span class="r">매일 위에 고정</span></div>' if hot else
                '<div class="sec"><b>보통</b><i style="color:#7C6F5C">2건</i>'
                '<span class="r">해결되면 사라져요</span></div>')
    return ('<div class="sec"><b><span class="dt"></span>สำคัญ · ทำก่อน</b><i>4 รายการ</i>'
            '<span class="r">ขึ้นบนทุกวัน</span></div>' if hot else
            '<div class="sec"><b>ทั่วไป</b><i style="color:#7C6F5C">2 รายการ</i>'
            '<span class="r">แก้เสร็จแล้วหาย</span></div>')


HELP = {
    "ko": dict(
        h="문제 해결법 · CJ 반품/배송 조회 보기",
        items=[
            ("📦", "CJ 배송 · 반품 조회",
             "송장번호를 복사해 CJ대한통운 조회에서 바로 확인해요.",
             "trace.cjlogistics.com ↗", ""),
            ("🔄", "반송 처리",
             "새 주소를 고객에게 다시 확인 → 받는분·연락처 고친 뒤 재발송 송장을 넣어요.",
             "📦 재발송 송장 넣기", ""),
            ("🚚", "기사 미수거",
             "수거요청 D+2 가 넘으면 CJ 고객센터 1588-1255 로 수거 재독촉 전화를 넣어요.",
             "☎️ 1588-1255", "warn"),
            ("⚠️", "오배송 · 교환",
             "고객 사진을 먼저 확보 → 회수 접수 → 재발송 또는 택배사 보상(클레임)으로 마감해요.",
             "💰 클레임 메모에 남기기", "warn"),
        ]),
    "th": dict(
        h="วิธีแก้ปัญหา · เช็คพัสดุ CJ ตีกลับ",
        items=[
            ("📦", "เช็คพัสดุ CJ",
             "คัดลอกเลขพัสดุ แล้วเปิดเช็คที่เว็บ CJ ได้เลย",
             "trace.cjlogistics.com ↗", ""),
            ("🔄", "งานตีกลับ",
             "ถามที่อยู่ใหม่กับลูกค้า → แก้ชื่อ/เบอร์ แล้วออกใบปะหน้าส่งใหม่",
             "📦 ออกใบปะหน้าส่งใหม่", ""),
            ("🚚", "คนขับไม่มารับ",
             "ถ้าขอรับคืนเกิน D+2 ให้โทรตาม CJ 1588-1255",
             "☎️ 1588-1255", "warn"),
            ("⚠️", "ส่งผิด · เปลี่ยนสินค้า",
             "ขอรูปจากลูกค้าก่อน → รับคืน → ส่งใหม่ หรือเคลมกับขนส่ง",
             "💰 จดเคลมขนส่ง", "warn"),
        ]),
}


def help_block(lang, open_=False):
    h = HELP[lang]
    items = "".join(
        f'<div class="hi"><span class="hn">{ic}</span><div class="hc"><b>{t}</b><p>{p}</p>'
        f'<span class="mini {w}">{m}</span></div></div>'
        for ic, t, p, m, w in h["items"])
    return f"""
<div class="help{' open' if open_ else ''}">
  <button class="help-h">📖 {h['h']}<span class="ar">▾</span></button>
  <div class="help-b">{items}</div>
</div>
"""


def page(name, body, lang="ko", owner=False, extra_css=""):
    bodycls = "th" if lang == "th" else ""
    html = HEAD.format(lang=lang, title=name, bodycls=bodycls)
    if extra_css:
        html += "<style>" + extra_css + "</style>"
    html += '<div class="wrap">' + body + "</div>"
    html += "\n</body>\n</html>\n"
    p = os.path.join(HERE, name + ".html")
    with open(p, "w", encoding="utf-8") as f:
        f.write(html)
    print("wrote", p)


def main():
    # 1) 직원 첫 화면 — 3칸 그대로 + CS 배지
    body = header("ko", owner=False) + tiles("ko", owner=False) + info_box("ko") + bar("ko", owner=False)
    page("preview_main", body, "ko")

    # 2) 사장님 · CS 큰 팝업
    sheet = ('<div class="scrim"><section class="sheet">' + sheet_head("ko") + '<div class="sh-b">' +
             filters("ko", 3) + road("ko", open_=False) + sec("ko", True) +
             card("ko", CARDS_KO[0], True) + card("ko", CARDS_KO[1], True) +
             sec("ko", False) + cards_tail_ko() + "</div>" + help_block("ko") + "</section></div>")
    page("preview_owner", header("ko", True) + owner_top("ko") + tiles("ko", True) + info_box("ko") +
         bar("ko", True) + sheet, "ko")

    # 3) 직원 태국어 · CS 큰 팝업
    sheet_th = ('<div class="scrim"><section class="sheet">' + sheet_head("th") + '<div class="sh-b">' +
                filters("th", 3) + road("th", open_=True) + sec("th", True) +
                card("th", CARDS_TH[0], False, note_on=False) + card("th", CARDS_TH[1], False, note_on=False) +
                "</div>" + help_block("th") + "</section></div>")
    page("preview_staff", header("th", False) + tiles("th", False) + info_box("th") +
         bar("th", False) + sheet_th, "th")

    # 4) 사장님 팝업 + 하단 도움말 펼침
    sheet2 = ('<div class="scrim"><section class="sheet">' + sheet_head("ko") + '<div class="sh-b">' +
              filters("ko", 2) + road("ko", open_=False) + sec("ko", True) +
              card("ko", CARDS_KO[0], True) + "</div>" + help_block("ko", open_=True) +
              "</section></div>")
    page("preview_owner_help", header("ko", True) + owner_top("ko") + tiles("ko", True) + info_box("ko") +
         bar("ko", True) + sheet2, "ko")

    # 5) 보너스: 팝업 전체 길이(스크롤 없이 한 장에)
    full = ('<div class="scrim"><section class="sheet">' + sheet_head("ko") + '<div class="sh-b">' +
            filters("ko", 3) + road("ko", open_=True) + sec("ko", True) +
            card("ko", CARDS_KO[0], True) + card("ko", CARDS_KO[1], True) +
            sec("ko", False) + card("ko", CARDS_KO[2], True) + "</div>" + help_block("ko") +
            "</section></div>")
    full_css = ("html,body{overflow-x:hidden;padding:0;background:#FFFDF9}"
                ".scrim{position:static;display:block;background:none;backdrop-filter:none;height:auto;padding:0}"
                ".sheet{height:auto;margin:0 auto;width:390px;max-width:390px;border-radius:0;box-shadow:none}"
                ".sh-b{overflow:visible}"
                ".bar{display:none}.wrap{display:block;padding:0;max-width:none}.wrap>.hd,.wrap>.cloudbar,.wrap>.modes,.wrap>.chips,"
                ".wrap>.tiles,.wrap>.hint,.wrap>.box{display:none}")
    page("preview_owner_full", full, "ko", extra_css=full_css)


def cards_tail_ko():
    return card("ko", CARDS_KO[2], True)


if __name__ == "__main__":
    main()
