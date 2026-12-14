/* ═══════════════════════════════════════════════════════════════════════════
   Dream Delivery · PC·외부 웹앱용 덧붙임 (앱 본체 IIFE 안쪽에서 실행)
   ───────────────────────────────────────────────────────────────────────────
   ①  📄 CJ 송장 엑셀 — 승인된 고객을 32열 로이스 양식 .xlsx 로 바로 내려받기
        (예전 피클 앱의 `prompt:` 버튼 자리. 이제 PC 브라우저에서 즉시 파일이 나온다)
        파일이 나오면 그 송장은 나간 것으로 보고 **오늘 날짜 보관함으로 자동 이동**한다.
        (보관함에 저장 → fbcs_cj_backup 백업 → approved=false · 주소·사진·메모·CS·보류는 그대로)
   ②  📥 고객 명단 엑셀·CSV 업로드 — 파일이나 시트 복사본을 붙여넣어 한꺼번에 추가
   ③  ⚙️ 설정 — 연결 상태 · 앱 설치 · 매장 비밀번호 변경
   ④  🔍 주소 검증 — 지금 고객 주소를 복사하고 도로명주소(주소정보누리집)를 연다
   ═══════════════════════════════════════════════════════════════════════════ */

  /* ── 0. 클라우드 쪽에서 쓰는 연결점 ─────────────────── */
  window.DD_REFRESH = function () { renderAll(); refreshManage(); };
  window.DD_TOAST = function (msg) { try { toast(msg); } catch (e) {} };

  /* 언어를 바꾸면 상단 연결 줄 글자도 같이 바뀌게 */
  var __ddSetLang = setLang;
  setLang = function (l) {
    __ddSetLang(l);
    if (window.DDCloud && window.DDCloud.paint) window.DDCloud.paint();
  };

  /* ── 1. 엑셀(.xlsx) — 바깥 라이브러리 없이 앱 안에서 만든다 ───────── */
  var CRC_T = null;
  function crc32(u8) {
    if (!CRC_T) {
      CRC_T = new Uint32Array(256);
      for (var i = 0; i < 256; i++) {
        var c = i;
        for (var k = 0; k < 8; k++) c = (c & 1) ? (0xEDB88320 ^ (c >>> 1)) : (c >>> 1);
        CRC_T[i] = c >>> 0;
      }
    }
    var cr = 0xFFFFFFFF;
    for (var j = 0; j < u8.length; j++) cr = CRC_T[(cr ^ u8[j]) & 0xFF] ^ (cr >>> 8);
    return (cr ^ 0xFFFFFFFF) >>> 0;
  }
  function utf8(s) { return new TextEncoder().encode(s); }

  function zipStore(files) {
    var parts = [];
    var central = [];
    var offset = 0;
    var now = new Date();
    var dosTime = ((now.getHours() << 11) | (now.getMinutes() << 5) | (now.getSeconds() >> 1)) & 0xFFFF;
    var dosDate = (((now.getFullYear() - 1980) << 9) | ((now.getMonth() + 1) << 5) | now.getDate()) & 0xFFFF;
    files.forEach(function (f) {
      var name = utf8(f.name);
      var data = f.data;
      var crc = crc32(data);
      var head = new Uint8Array(30 + name.length);
      var dv = new DataView(head.buffer);
      dv.setUint32(0, 0x04034b50, true);
      dv.setUint16(4, 20, true);
      dv.setUint16(6, 0x0800, true);
      dv.setUint16(8, 0, true);
      dv.setUint16(10, dosTime, true);
      dv.setUint16(12, dosDate, true);
      dv.setUint32(14, crc, true);
      dv.setUint32(18, data.length, true);
      dv.setUint32(22, data.length, true);
      dv.setUint16(26, name.length, true);
      dv.setUint16(28, 0, true);
      head.set(name, 30);
      parts.push(head, data);
      var cen = new Uint8Array(46 + name.length);
      var cv = new DataView(cen.buffer);
      cv.setUint32(0, 0x02014b50, true);
      cv.setUint16(4, 20, true);
      cv.setUint16(6, 20, true);
      cv.setUint16(8, 0x0800, true);
      cv.setUint16(10, 0, true);
      cv.setUint16(12, dosTime, true);
      cv.setUint16(14, dosDate, true);
      cv.setUint32(16, crc, true);
      cv.setUint32(20, data.length, true);
      cv.setUint32(24, data.length, true);
      cv.setUint16(28, name.length, true);
      cv.setUint16(30, 0, true);
      cv.setUint16(32, 0, true);
      cv.setUint16(34, 0, true);
      cv.setUint16(36, 0, true);
      cv.setUint32(38, 0, true);
      cv.setUint32(42, offset, true);
      cen.set(name, 46);
      central.push(cen);
      offset += head.length + data.length;
    });
    var cdSize = central.reduce(function (s, c) { return s + c.length; }, 0);
    var eocd = new Uint8Array(22);
    var ev = new DataView(eocd.buffer);
    ev.setUint32(0, 0x06054b50, true);
    ev.setUint16(8, files.length, true);
    ev.setUint16(10, files.length, true);
    ev.setUint32(12, cdSize, true);
    ev.setUint32(16, offset, true);
    return parts.concat(central, [eocd]);
  }

  function xmlEsc(s) {
    return String(s == null ? '' : s)
      .replace(/[\u0000-\u0008\u000B\u000C\u000E-\u001F]/g, '')
      .replace(/&/g, '&amp;').replace(/</g, '&lt;').replace(/>/g, '&gt;')
      .replace(/"/g, '&quot;');
  }
  function colName(n) {
    var s = '';
    while (n > 0) { var m = (n - 1) % 26; s = String.fromCharCode(65 + m) + s; n = Math.floor((n - 1) / 26); }
    return s;
  }
  function sheetXml(rows, widths) {
    var out = ['<?xml version="1.0" encoding="UTF-8" standalone="yes"?>',
      '<worksheet xmlns="http://schemas.openxmlformats.org/spreadsheetml/2006/main">'];
    if (widths && widths.length) {
      out.push('<cols>');
      widths.forEach(function (w, i) {
        out.push('<col min="' + (i + 1) + '" max="' + (i + 1) + '" width="' + Number(w || 10) + '" customWidth="1"/>');
      });
      out.push('</cols>');
    }
    out.push('<sheetData>');
    (rows || []).forEach(function (row, ri) {
      out.push('<row r="' + (ri + 1) + '">');
      (row || []).forEach(function (v, ci) {
        var ref = colName(ci + 1) + (ri + 1);
        if (v == null || v === '') return;
        if (typeof v === 'number' && isFinite(v)) out.push('<c r="' + ref + '"><v>' + v + '</v></c>');
        else out.push('<c r="' + ref + '" t="inlineStr"><is><t xml:space="preserve">' + xmlEsc(v) + '</t></is></c>');
      });
      out.push('</row>');
    });
    out.push('</sheetData></worksheet>');
    return out.join('');
  }
  function xlsxBlob(sheets) {
    var names = [];
    var files = [];
    var ct = ['<?xml version="1.0" encoding="UTF-8" standalone="yes"?>',
      '<Types xmlns="http://schemas.openxmlformats.org/package/2006/content-types">',
      '<Default Extension="rels" ContentType="application/vnd.openxmlformats-package.relationships+xml"/>',
      '<Default Extension="xml" ContentType="application/xml"/>',
      '<Override PartName="/xl/workbook.xml" ContentType="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet.main+xml"/>',
      '<Override PartName="/xl/styles.xml" ContentType="application/vnd.openxmlformats-officedocument.spreadsheetml.styles+xml"/>'];
    var wbSheets = [];
    var wbRels = ['<?xml version="1.0" encoding="UTF-8" standalone="yes"?>',
      '<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships">'];
    sheets.forEach(function (sh, i) {
      var nm = String(sh.name || 'Sheet').replace(/[\[\]\*\/\\\?:]/g, ' ').trim().slice(0, 31) || ('Sheet' + (i + 1));
      names.push(nm);
      var sn = 'sheet' + (i + 1);
      ct.push('<Override PartName="/xl/worksheets/' + sn + '.xml" ContentType="application/vnd.openxmlformats-officedocument.spreadsheetml.worksheet+xml"/>');
      wbSheets.push('<sheet name="' + xmlEsc(nm) + '" sheetId="' + (i + 1) + '" r:id="rId' + (i + 1) + '"/>');
      wbRels.push('<Relationship Id="rId' + (i + 1) + '" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/worksheet" Target="worksheets/' + sn + '.xml"/>');
      files.push({ name: 'xl/worksheets/' + sn + '.xml', data: utf8(sheetXml(sh.rows, sh.widths)) });
    });
    ct.push('</Types>');
    wbRels.push('<Relationship Id="rId' + (sheets.length + 1) + '" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/styles" Target="styles.xml"/>');
    wbRels.push('</Relationships>');
    var wb = ['<?xml version="1.0" encoding="UTF-8" standalone="yes"?>',
      '<workbook xmlns="http://schemas.openxmlformats.org/spreadsheetml/2006/main" xmlns:r="http://schemas.openxmlformats.org/officeDocument/2006/relationships">',
      '<sheets>' + wbSheets.join('') + '</sheets></workbook>'];
    var styles = ['<?xml version="1.0" encoding="UTF-8" standalone="yes"?>',
      '<styleSheet xmlns="http://schemas.openxmlformats.org/spreadsheetml/2006/main">',
      '<fonts count="1"><font><sz val="11"/><name val="Malgun Gothic"/></font></fonts>',
      '<fills count="2"><fill><patternFill patternType="none"/></fill><fill><patternFill patternType="gray125"/></fill></fills>',
      '<borders count="1"><border><left/><right/><top/><bottom/><diagonal/></border></borders>',
      '<cellStyleXfs count="1"><xf numFmtId="0" fontId="0" fillId="0" borderId="0"/></cellStyleXfs>',
      '<cellXfs count="1"><xf numFmtId="0" fontId="0" fillId="0" borderId="0" xfId="0"/></cellXfs>',
      '<cellStyles count="1"><cellStyle name="Normal" xfId="0" builtinId="0"/></cellStyles></styleSheet>'];
    var rels = ['<?xml version="1.0" encoding="UTF-8" standalone="yes"?>',
      '<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships">',
      '<Relationship Id="rId1" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/officeDocument" Target="xl/workbook.xml"/>',
      '</Relationships>'];
    var all = [
      { name: '[Content_Types].xml', data: utf8(ct.join('')) },
      { name: '_rels/.rels', data: utf8(rels.join('')) },
      { name: 'xl/workbook.xml', data: utf8(wb.join('')) },
      { name: 'xl/_rels/workbook.xml.rels', data: utf8(wbRels.join('')) },
      { name: 'xl/styles.xml', data: utf8(styles.join('')) }
    ].concat(files);
    return new Blob(zipStore(all), { type: 'application/vnd.openxmlformats-officedocument.spreadsheetml.sheet' });
  }
  function downloadBlob(blob, filename) {
    var url = URL.createObjectURL(blob);
    var a = document.createElement('a');
    a.href = url;
    a.download = filename;
    a.rel = 'noopener';
    a.style.display = 'none';
    document.body.appendChild(a);
    a.click();
    setTimeout(function () {
      try { document.body.removeChild(a); URL.revokeObjectURL(url); } catch (e) {}
    }, 4000);
  }
  function saveXlsx(filename, sheets) {
    try {
      downloadBlob(xlsxBlob(sheets), filename);
      return true;
    } catch (e) {
      toast('엑셀을 만들지 못했어요 — 다시 눌러 주세요');
      return false;
    }
  }
  function stampYmd() {
    var d = new Date();
    return String(d.getFullYear()) + pad2(d.getMonth() + 1) + pad2(d.getDate());
  }
  function stampHm() {
    var d = new Date();
    return pad2(d.getHours()) + pad2(d.getMinutes());
  }

  /* ── 2. CJ 로이스 32열 송장 ───────────────────────────── */
  var CJ_HEAD = ['고객주문번호', '사용안함', '사용안함', '사용안함', '사용안함', '사용안함', '사용안함', '사용안함',
    '품목명', '사용안함', '사용안함', '사용안함', '사용안함', '사용안함', '사용안함', '사용안함', '사용안함', '사용안함',
    '주문자성명', '사용안함', '사용안함',
    '받는분성명', '받는분전화번호', '받는분우편번호', '받는분주소(전체, 분할)', '배송메세지1',
    '사용안함', '사용안함', '사용안함', '사용안함', '사용안함', '사용안함'];
  var CJ_WIDTHS = [13, 8, 8, 8, 8, 8, 8, 8, 8, 8, 8, 8, 8, 8, 8, 8, 8, 8, 16, 8, 8, 18, 15, 11, 52, 30, 8, 8, 8, 8, 8, 8];

  /* CJ 송장 이름 규칙 (지원님이 정한 것)
     · 이름이 한 글자면 뒤에 '님'을 붙여 두 글자로  (넨 → 넨님)
     · 이름이 태국어면 페이스북 영문 앞이름으로 줄임  (ลูบี่ → Noyna)
     · 이름이 비었으면 페이스북 이름, 그것도 없으면 '고객님' */
  var THAI_RE = /[\u0E00-\u0E7F]/;
  function cjName(c) {
    var n = String((c && c.name) || '').trim();
    var fb = String((c && c.fb) || '').trim();
    /* 이름이 페이스북 전체 이름을 그대로 복사한 경우(실제 이름이 없을 때)
       → CJ 에는 영문 앞이름만 (예: 'Somboon Karuram' → 'Somboon') */
    if (n && fb && n.replace(/\s+/g, ' ').toLowerCase() === fb.replace(/\s+/g, ' ').toLowerCase()) {
      var first = n.split(' ')[0];
      if (first.length >= 2 && !THAI_RE.test(first)) n = first;
    }
    if (!n || THAI_RE.test(n)) {
      var latin = '';
      if (fb) {
        var words = fb.split(/\s+/);
        for (var i = 0; i < words.length; i++) {
          var w = words[i].replace(/[^A-Za-z'.-]/g, '');
          if (w.length >= 2) { latin = w; break; }
        }
      }
      if (latin) return latin;
      if (!n && fb) n = fb;
    }
    n = n.replace(/\s+/g, ' ').trim();
    if (!n) return '고객님';
    if (n.length < 2) return n + '님';
    return n;
  }

  /* ── 도로명없음(지번만 있는 주소) 판별 ─────────────────────────
     CJ 로이스는 도로명주소만 자동 매칭한다. 지번만 있는 주소(농막·컨테이너 등)는
     자동접수가 안 되므로 '도로명없음'으로 따로 모아 별도 엑셀로 접수한다.
     · 도로명 = '~로 / ~길 / ~대로' 뒤에 건물번호 (예: 중앙로 1568 · 매정길 328-1)
     · 지번만 = '~동 272-24 401호' 처럼 로/길 없이 번지로만 된 주소 */
  var ROAD_RE = /[가-힣0-9]+(?:대로|로|길)\s*\d/;
  var NO_ROAD_MSG = '농막 지번으로 꼭 부탁드려요';
  function isNoRoad(addr) {
    var a = String(addr || '').replace(/\s+/g, ' ').trim();
    if (!a) return false;                 /* 주소가 비었으면 '주소 빈 칸'으로 따로 알린다 */
    return !ROAD_RE.test(a);
  }
  function cjMsgOf(it) {
    var msg = String(it.msg || '').trim();
    if (isNoRoad(it.address) && msg.indexOf(NO_ROAD_MSG) === -1) {
      msg = (msg ? msg + ' ' : '') + NO_ROAD_MSG;
    }
    return msg;
  }

  function cjRowsFrom(list) {
    var rows = [CJ_HEAD.slice()];
    (list || []).forEach(function (it, i) {
      var r = new Array(32);
      r[0] = 'DS-' + String(i + 1).padStart(3, '0');
      r[8] = '의류';
      r[18] = '드림스튜디오빈티지';
      r[21] = cjName(it);
      r[22] = String(it.phone || '010-2269-6064');
      r[23] = String(it.zip || '');
      r[24] = String(it.address || '');
      r[25] = cjMsgOf(it);
      rows.push(r);
    });
    return rows;
  }

  /* 송장 출력 = 그 송장은 나간 것.
     · 지금 작업(오늘) 목록을 출력했을 때만: 오늘 날짜 보관함에 합쳐 저장 →
       fbcs_cj_backup 에 id 백업 → approved=false (활성 송장 목록에서 빠짐)
     · 주소·사진·메모·CS·보류·입금은 건드리지 않는다 (startNewWork 와 같은 규칙)
     · 📅 날짜별 보관함을 열어 그날 송장을 다시 출력할 때는 아무것도 바꾸지 않는다 */
  function archiveShipped(list) {
    var ids = (list || []).map(function (c) { return c.id; }).filter(Boolean);
    if (!ids.length) return 0;
    saveDaylog(true);                       /* 오늘 날짜 기록에 합쳐 저장 (실패해도 계속) */
    try {
      var prev = readJSON(K_CJ_BACKUP, null);
      var keep = [];
      /* 같은 날 여러 번 출력하면 그날 백업을 합쳐 둔다 (다음 날 백업은 새로) */
      if (prev && Array.isArray(prev.ids) && prev.at && dateStr(new Date(prev.at)) === todayStr()) {
        keep = prev.ids.slice();
      }
      ids.forEach(function (id) { if (keep.indexOf(id) === -1) keep.push(id); });
      lsSet(K_CJ_BACKUP, JSON.stringify({ at: new Date().toISOString(), ids: keep }));
    } catch (e) {}
    list.forEach(function (c) {
      var merged = Object.assign({}, seedOf(c.id) || {}, load(c.id), { id: c.id, approved: false });
      try { lsSet(K_ITEM + c.id, JSON.stringify(merged)); } catch (e) {}
    });
    return ids.length;
  }

  function movedMsg(n, d) {
    if (LANG === 'th') return 'ย้ายเข้าใบส่งวันที่ ' + d + ' แล้ว ' + n + ' ราย';
    if (LANG === 'en') return n + ' moved to the ' + d + ' archive';
    return n + '건을 ' + d + ' 보관함으로 옮겼어요';
  }

  function exportCj() {
    var rec = viewDate ? getDaylog(viewDate) : null;
    var list = rec ? rec.items : shipList();
    if (!list || !list.length) {
      toast(rec ? t('arch_empty') : t('ship_empty'));
      return;
    }
    var missing = list.filter(function (c) { return !c.zip || !c.address; }).length;
    /* 도로명 확인된 일반 건 / 도로명없음(지번만) 건을 나눠서 엑셀을 따로 낸다 */
    var noRoad = list.filter(function (c) { return isNoRoad(c.address); });
    var normal = list.filter(function (c) { return !isNoRoad(c.address); });
    var ymd = stampYmd(), hm = stampHm();
    var made = [];
    var file = '';
    if (normal.length) {
      file = 'THAICJ' + ymd + '_' + hm + '.xlsx';
      if (!saveXlsx(file, [{ name: 'Sheet1', rows: cjRowsFrom(normal), widths: CJ_WIDTHS }])) return;
      made.push(file);
    }
    var fileNr = '';
    if (noRoad.length) {
      fileNr = 'THAICJ_도로명없음_' + ymd + '_' + hm + '.xlsx';
      /* 두 번째 파일은 살짝 늦게 내려보낸다 (크롬이 연달아 내려받기를 막을 때가 있어서) */
      var rowsNr = cjRowsFrom(noRoad);
      setTimeout(function () {
        saveXlsx(fileNr, [{ name: 'Sheet1', rows: rowsNr, widths: CJ_WIDTHS }]);
      }, 700);
      made.push(fileNr);
    }
    var msg = '📄 ' + list.length + '건 · ' + made.join(' + ') + (missing ? ' · 주소 빈 칸 ' + missing + '건' : '');
    if (noRoad.length) msg += ' · 도로명없음 ' + noRoad.length + '건 별도 분리';
    if (!rec) {
      var n = archiveShipped(list);
      if (n) {
        viewDate = null;
        renderAll();
        msg += ' → ' + movedMsg(n, todayStr());
      }
    }
    toast(msg);
  }

  /* ── 3. 주소 검증 (도로명주소) ─────────────────────────── */
  function verifyAddr() {
    var list = shipList();
    var cur = list.length ? list[0] : null;
    var txt = cur ? [cur.name, cur.phone, cur.zip, cur.address].filter(Boolean).join(' ') : '';
    var done = function () {
      window.open('https://www.juso.go.kr/svc/search/searchList.do', '_blank', 'noopener');
      toast(txt ? '주소를 복사했어요 — 주소정보누리집에 붙여넣어 검색하세요' : '주소정보누리집을 열었어요');
    };
    if (txt && navigator.clipboard && navigator.clipboard.writeText) {
      navigator.clipboard.writeText(txt).then(done).catch(done);
    } else done();
  }

  /* ── 4. 파일(엑셀·CSV) 읽기 ─────────────────────────────
     xlsx 는 브라우저 기본 압축 해제(DecompressionStream)로 연다 — 바깥 라이브러리 없음. */
  function unzipEntries(buf) {
    var u8 = new Uint8Array(buf);
    var dv = new DataView(buf);
    var eocd = -1;
    for (var i = u8.length - 22; i >= Math.max(0, u8.length - 66000); i--) {
      if (dv.getUint32(i, true) === 0x06054b50) { eocd = i; break; }
    }
    if (eocd < 0) throw new Error('zip 아님');
    var count = dv.getUint16(eocd + 10, true);
    var p = dv.getUint32(eocd + 16, true);
    var out = {};
    for (var n = 0; n < count; n++) {
      if (dv.getUint32(p, true) !== 0x02014b50) break;
      var method = dv.getUint16(p + 10, true);
      var csize = dv.getUint32(p + 20, true);
      var nlen = dv.getUint16(p + 28, true);
      var elen = dv.getUint16(p + 30, true);
      var clen = dv.getUint16(p + 32, true);
      var lho = dv.getUint32(p + 42, true);
      var name = new TextDecoder().decode(u8.subarray(p + 46, p + 46 + nlen));
      var lnameLen = dv.getUint16(lho + 26, true);
      var lextraLen = dv.getUint16(lho + 28, true);
      var ds = lho + 30 + lnameLen + lextraLen;
      out[name] = { method: method, data: u8.subarray(ds, ds + csize) };
      p += 46 + nlen + elen + clen;
    }
    return out;
  }
  function inflateRaw(bytes) {
    if (typeof DecompressionStream === 'undefined') return Promise.reject(new Error('no-inflate'));
    var stream = new Blob([bytes]).stream().pipeThrough(new DecompressionStream('deflate-raw'));
    return new Response(stream).arrayBuffer().then(function (b) { return new Uint8Array(b); });
  }
  function unescXml(s) {
    return String(s || '')
      .replace(/&#(\d+);/g, function (_, d) { return String.fromCharCode(Number(d)); })
      .replace(/&#x([0-9a-fA-F]+);/g, function (_, h) { return String.fromCharCode(parseInt(h, 16)); })
      .replace(/&lt;/g, '<').replace(/&gt;/g, '>').replace(/&quot;/g, '"').replace(/&apos;/g, "'")
      .replace(/&amp;/g, '&');
  }
  function colIdx(ref) {
    var m = /^([A-Z]+)/.exec(String(ref || '').toUpperCase());
    if (!m) return 0;
    var s = m[1], n = 0;
    for (var i = 0; i < s.length; i++) n = n * 26 + (s.charCodeAt(i) - 64);
    return n - 1;
  }
  function parseSheetXml(xml, shared) {
    var rows = [];
    var rRe = /<row[^>]*>([\s\S]*?)<\/row>/g;
    var m;
    while ((m = rRe.exec(xml))) {
      var cells = [];
      var cRe = /<c([^>]*)(?:\/>|>([\s\S]*?)<\/c>)/g;
      var c;
      while ((c = cRe.exec(m[1]))) {
        var attrs = c[1] || '';
        var inner = c[2] || '';
        var refM = /r="([A-Z]+\d+)"/.exec(attrs);
        var idx = refM ? colIdx(refM[1]) : cells.length;
        var isStr = /t="s"/.test(attrs);
        var isInline = /t="(inlineStr|str)"/.test(attrs);
        var val = '';
        if (isInline) {
          var tM = /<t[^>]*>([\s\S]*?)<\/t>/.exec(inner);
          val = tM ? unescXml(tM[1]) : '';
        } else {
          var vM = /<v[^>]*>([\s\S]*?)<\/v>/.exec(inner);
          if (vM) {
            val = unescXml(vM[1]);
            if (isStr) val = shared[Number(val)] || '';
          }
        }
        cells[idx] = val;
      }
      for (var z = 0; z < cells.length; z++) if (cells[z] === undefined) cells[z] = '';
      rows.push(cells);
    }
    return rows;
  }
  function readXlsx(file) {
    return file.arrayBuffer().then(function (buf) {
      var entries = unzipEntries(buf);
      var get = function (name) {
        var e = entries[name];
        if (!e) return Promise.resolve(null);
        if (e.method === 0) return Promise.resolve(e.data);
        return inflateRaw(e.data);
      };
      return Promise.all([get('xl/sharedStrings.xml'), get('xl/worksheets/sheet1.xml')]).then(function (r) {
        var shared = [];
        if (r[0]) {
          var sxml = new TextDecoder().decode(r[0]);
          var sRe = /<si[^>]*>([\s\S]*?)<\/si>/g, sm;
          while ((sm = sRe.exec(sxml))) {
            var tRe = /<t[^>]*>([\s\S]*?)<\/t>/g, tm, txt = '';
            while ((tm = tRe.exec(sm[1]))) txt += unescXml(tm[1]);
            shared.push(txt);
          }
        }
        if (!r[1]) throw new Error('시트 없음');
        return parseSheetXml(new TextDecoder().decode(r[1]), shared);
      });
    });
  }
  function parseDelimited(text) {
    text = String(text || '').replace(/^\uFEFF/, '').replace(/\r\n?/g, '\n');
    var lines = text.split('\n');
    var sample = lines.slice(0, 5).join('\n');
    var counts = { ',': (sample.match(/,/g) || []).length, '\t': (sample.match(/\t/g) || []).length, ';': (sample.match(/;/g) || []).length };
    var delim = ',';
    if (counts['\t'] >= counts[','] && counts['\t'] >= counts[';'] && counts['\t'] > 0) delim = '\t';
    else if (counts[';'] > counts[',']) delim = ';';
    var rows = [];
    var row = [], cell = '', q = false;
    for (var i = 0; i < text.length; i++) {
      var ch = text[i];
      if (q) {
        if (ch === '"') {
          if (text[i + 1] === '"') { cell += '"'; i++; }
          else q = false;
        } else cell += ch;
      } else if (ch === '"') q = true;
      else if (ch === delim) { row.push(cell); cell = ''; }
      else if (ch === '\n') { row.push(cell); rows.push(row); row = []; cell = ''; }
      else cell += ch;
    }
    if (cell !== '' || row.length) { row.push(cell); rows.push(row); }
    return rows;
  }

  /* 머리글 이름으로 열 찾기 */
  var COL_HINTS = [
    { key: 'fb', re: /(페이스북|페북|facebook|\bfb\b|아이디)/i },
    { key: 'name', re: /(받는분|받는 사람|수령인|이름|성명|name|ผู้รับ|ชื่อ)/i },
    { key: 'phone', re: /(전화|휴대폰|핸드폰|연락처|phone|tel|เบอร์)/i },
    { key: 'zip', re: /(우편번호|우편|zip|postal)/i },
    { key: 'address', re: /(주소|address|ที่อยู่)/i },
    { key: 'msg', re: /(메세지|메시지|요청|배송메모|msg|note|หมายเหตุ)/i }
  ];
  function mapHeader(header) {
    var map = {};
    (header || []).forEach(function (h, i) {
      var s = String(h || '').trim();
      if (!s) return;
      for (var k = 0; k < COL_HINTS.length; k++) {
        if (map[COL_HINTS[k].key] !== undefined) continue;
        if (COL_HINTS[k].re.test(s)) { map[COL_HINTS[k].key] = i; return; }
      }
    });
    return map;
  }
  function looksLikeHeader(row) {
    var m = mapHeader(row);
    return (m.name !== undefined) || (m.address !== undefined) || (m.phone !== undefined);
  }

  /* 한 덩어리 글에서 이름·전화·우편번호·주소 뽑기 (직원이 붙여넣는 형태) */
  function parseBlock(text) {
    var out = { name: '', phone: '', zip: '', address: '', msg: '', fb: '' };
    var lines = String(text || '').split(/\n+/).map(function (s) { return s.trim(); }).filter(Boolean);
    var rest = [];
    lines.forEach(function (ln) {
      var pm = /(0\d{1,2})[-\s]?(\d{3,4})[-\s]?(\d{4})/.exec(ln);
      if (pm && !out.phone) { out.phone = pm[1] + '-' + pm[2] + '-' + pm[3]; ln = ln.replace(pm[0], '').trim(); }
      var zm = /(?:^|\s)(\d{5})(?:\s|$)/.exec(ln);
      if (zm && !out.zip && !/(로|길|동|번길)/.test(zm[1] || '')) { out.zip = zm[1]; ln = ln.replace(zm[1], '').trim(); }
      var fm = /^(?:fb|FB|페이스북|페북)\s*[:：]?\s*(.+)$/.exec(ln);
      if (fm) { out.fb = fm[1].trim(); return; }
      if (/(문\s*앞|현관|비번|비밀번호|요청|경비실|택배함)/.test(ln)) { out.msg = out.msg ? out.msg + ' ' + ln : ln; return; }
      if (ln) rest.push(ln);
    });
    if (!out.name && rest.length) out.name = rest.shift();
    if (!out.address && rest.length) {
      out.address = rest.join(' ');
    }
    if (!out.msg) out.msg = '';
    return out;
  }

  /* 시트 행들 → 고객 후보 */
  function rowsToPeople(rows) {
    rows = (rows || []).filter(function (r) {
      return (r || []).some(function (c) { return String(c || '').trim() !== ''; });
    });
    if (!rows.length) return [];
    var map = looksLikeHeader(rows[0]) ? mapHeader(rows[0]) : null;
    var body = map ? rows.slice(1) : rows;
    var out = [];
    body.forEach(function (r) {
      if (map) {
        var p = {
          fb: String(r[map.fb] || '').trim(),
          name: String(r[map.name] || '').trim(),
          phone: String(r[map.phone] || '').trim(),
          zip: String(r[map.zip] || '').trim(),
          address: String(r[map.address] || '').trim(),
          msg: String(r[map.msg] || '').trim()
        };
        if (!p.name && !p.address && !p.fb) return;
        var ph = /(0\d{1,2})[-\s]?(\d{3,4})[-\s]?(\d{4})/.exec(p.phone);
        if (ph) p.phone = ph[1] + '-' + ph[2] + '-' + ph[3];
        p.raw = [p.name, p.phone, p.zip, p.address, p.msg, p.fb ? 'fb ' + p.fb : ''].filter(Boolean).join('\n');
        out.push(p);
      } else {
        var txt = r.filter(function (c) { return String(c || '').trim() !== ''; }).join('\n');
        if (!txt.trim()) return;
        var b = parseBlock(txt);
        b.raw = txt;
        if (!b.name && !b.address) return;
        out.push(b);
      }
    });
    return out;
  }

  var xlPeople = [];
  function xlMessage(msg, cls) {
    var box = $('xlMsg');
    if (!box) return;
    box.className = 'xlmsg' + (cls ? ' ' + cls : '');
    box.textContent = msg || '';
  }
  function xlRenderPreview() {
    var box = $('xlPreview');
    box.textContent = '';
    if (!xlPeople.length) { box.hidden = true; return; }
    box.hidden = false;
    var head = E('div', 'xlp-h', xlPeople.length + '명 — 확인하고 ‘보드에 추가’를 누르세요');
    box.appendChild(head);
    var tb = E('div', 'xlp-list');
    xlPeople.slice(0, 60).forEach(function (p, i) {
      var row = E('div', 'xlp-row');
      row.appendChild(E('span', 'xlp-n', String(i + 1)));
      var who = E('span', 'xlp-who');
      who.appendChild(E('b', null, cjName(p)));
      if (p.fb) who.appendChild(document.createTextNode(' · ' + p.fb));
      row.appendChild(who);
      row.appendChild(E('span', 'xlp-ad', (p.phone ? p.phone + ' · ' : '') + (p.address || '주소 없음')));
      tb.appendChild(row);
    });
    if (xlPeople.length > 60) tb.appendChild(E('div', 'xlp-more', '+' + (xlPeople.length - 60) + '명 더'));
    box.appendChild(tb);
  }
  function xlTakeRows(rows) {
    xlPeople = rowsToPeople(rows);
    if (!xlPeople.length) {
      xlMessage('읽을 수 있는 줄이 없어요. 첫 줄에 페북ID·이름·전화·우편번호·주소 제목이 있는지 확인해 주세요.', 'bad');
      xlRenderPreview();
      return;
    }
    xlMessage('✅ ' + xlPeople.length + '명 읽었어요. 아래에서 확인하고 추가하세요.', 'ok');
    xlRenderPreview();
  }
  function xlAddAll() {
    if (!xlPeople.length) { xlMessage('먼저 파일을 고르거나 붙여넣어 주세요.', 'bad'); return; }
    var ids = readJSON(K_NEWIDS, []);
    if (!Array.isArray(ids)) ids = [];
    var made = [];
    xlPeople.forEach(function (p, i) {
      var id = 'm_' + Date.now() + '_' + i;
      var item = {
        id: id, kind: 'manual', fb: p.fb || '', name: p.name || '',
        phone: p.phone || '010-2269-6064', zip: p.zip || '', address: p.address || '',
        msg: p.msg || '외국인사진필수', raw: p.raw || '',
        amount: null, paid: null, approved: false, hold: false,
        csNeed: false, cs: 'todo', note: '엑셀·CSV 업로드',
        photos: [], addrImgs: [], boxCount: 1
      };
      lsSet(K_ITEM + id, JSON.stringify(item));
      ids.push(id);
      made.push(p);
    });
    lsSet(K_NEWIDS, JSON.stringify(ids));
    /* 추가한 사람을 사장 확인 탭 첫 카드로 */
    addrFilter = 'all';
    renderAll();
    xlPeople = [];
    $('xlPreview').hidden = true;
    $('xlPaste').value = '';
    xlMessage('✅ ' + made.length + '명을 보드에 올렸어요. 👀 사장 확인에서 검수·승인하세요.', 'ok');
    toast(made.length + '명 추가 — 사장 확인에서 검수하세요');
  }

  /* ── 6. 🤖 OpenAI 보조 판독 (선택 · 키는 이 브라우저에만) ──────────
     · 키는 localStorage `dd_openai_key` 에만 저장한다. Firestore 로도, GitHub 로도 가지 않는다.
       (클라우드 계층은 fbcs_ 로 시작하는 키만 올린다 — cloud.js route() 참고)
     · 사진 → gpt-4o-mini Vision → 이름·전화번호·주소·우편번호·메모 를 카드 칸에 채운다.
     · 채운 결과는 고객 레코드에 aiRead 로 남겨, 나중에 피클이 원본 사진 + GPT 판독 + 행안부 API 로
       최종 교차 검증할 수 있게 한다. 1차 판독일 뿐이므로 배지로 '꼭 확인'을 남긴다. */
  var OA_KEY = 'dd_openai_key';
  var OA_MODEL = 'gpt-4o-mini';
  var OA_SYS = '너는 한국 택배 송장에 들어갈 주소를 읽는 도우미다. 사진(주소 캡처·메모·송장 라벨)에서 아래 값을 뽑아 JSON으로만 답한다.\n' +
    '키: name(받는분 이름), phone(휴대폰 번호, 010-0000-0000 형식), zip(5자리 우편번호), address(도로명주소와 상세주소를 한 줄로), memo(배송 메모: 문 앞·현관 비밀번호·경비실 등)\n' +
    '규칙: 사진에 없는 값은 빈 문자열로 둔다. 추측해서 만들지 않는다. 태국어 이름은 그대로 적는다. 주소는 줄바꿈 없이 한 줄로 잇는다.';
  var AI_BADGE = '🤖 AI 1차 판독 완료 (피클 최종 검수 전 꼭 확인해 주세요)';

  function oaKey() { try { return localStorage.getItem(OA_KEY) || window.__ddSharedAiKey || ''; } catch (e) { return window.__ddSharedAiKey || ''; } }

  function oaSaveKey() {
    var el = $('ddOaKey');
    var msg = $('ddOaMsg');
    var v = (el && el.value || '').trim();
    if (!v) {
      msg.className = 'ddmsg bad';
      msg.textContent = '키를 넣어 주세요 (sk- 로 시작)';
      return;
    }
    if (!/^sk-[A-Za-z0-9\-_]{16,}$/.test(v)) {
      msg.className = 'ddmsg bad';
      msg.textContent = 'OpenAI 키 모양이 아니에요 (sk-…). 복사한 값 그대로 넣어 주세요.';
      return;
    }
    try { localStorage.setItem(OA_KEY, v); } catch (e) {}
    el.value = '';
    msg.className = 'ddmsg ok';
    msg.textContent = '✅ 이 브라우저에만 저장했어요 — 다른 기기·서버로 보내지 않습니다';
    paintOaState();
  }
  function oaDeleteKey() {
    try { localStorage.removeItem(OA_KEY); } catch (e) {}
    var msg = $('ddOaMsg');
    if (msg) { msg.className = 'ddmsg'; msg.textContent = '키를 지웠어요'; }
    paintOaState();
  }
  function paintOaState() {
    var st = $('ddOaState');
    var el = $('ddOaKey');
    var local = '';
    try { local = localStorage.getItem(OA_KEY) || ''; } catch (e) {}
    var shared = window.__ddSharedAiKey || '';
    if (st) {
      st.textContent = local ? ('저장됨 · ' + local.slice(0, 6) + '…' + local.slice(-4)) : (shared ? '✅ 매장 공용 AI 키 연결됨' : '아직 없음 (보조 기능은 키가 있을 때만 동작)');
      st.style.color = (local || shared) ? 'var(--green)' : 'var(--sub)';
    }
    if (el) el.value = '';
  }
  window.__ddPaintOaState = paintOaState;
  function oaCheckKey() {
    var msg = $('ddOaMsg');
    var k = oaKey();
    if (!k) { msg.className = 'ddmsg bad'; msg.textContent = '먼저 키를 넣어 주세요'; return; }
    msg.className = 'ddmsg';
    msg.textContent = '키 확인 중…';
    fetch('https://api.openai.com/v1/models', { headers: { Authorization: 'Bearer ' + k } })
      .then(function (r) {
        if (r.ok) {
          msg.className = 'ddmsg ok';
          msg.textContent = '✅ 키가 동작해요';
        } else {
          msg.className = 'ddmsg bad';
          msg.textContent = '⚠️ 키가 거절됐어요 (' + r.status + ') — 새 키를 만들어 다시 넣어 주세요';
        }
      })
      .catch(function () {
        msg.className = 'ddmsg bad';
        msg.textContent = '⚠️ 연결이 막혔어요 — 인터넷을 확인하거나, 키가 맞는지 한 번 더 넣어 보세요';
      });
  }

  /* 지금 사장 확인 카드의 고객 */
  function cardCustomer() {
    var idEl = document.querySelector('#addrCard .ticket .t-id');
    if (!idEl) return null;
    var id = String(idEl.textContent || '').trim();
    var list = all();
    for (var i = 0; i < list.length; i++) if (list[i].id === id) return list[i];
    return null;
  }

  /* 사진 src → OpenAI 가 받는 dataURL (같은 출처 파일은 fetch 해서 base64 로) */
  function toDataUrl(src) {
    if (!src) return Promise.reject(new Error('사진 없음'));
    if (src.indexOf('data:') === 0) return Promise.resolve(src);
    return fetch(src).then(function (r) {
      if (!r.ok) throw new Error('사진을 못 읽었어요');
      return r.blob();
    }).then(function (blob) {
      return new Promise(function (res, rej) {
        var fr = new FileReader();
        fr.onload = function () { res(String(fr.result)); };
        fr.onerror = function () { rej(new Error('사진 변환 실패')); };
        fr.readAsDataURL(blob);
      });
    });
  }

  function aiFill(cur, data) {
    var patch = {
      name: String(data.name || '').trim() || cur.name || '',
      phone: String(data.phone || '').trim() || cur.phone || '',
      zip: String(data.zip || '').trim() || cur.zip || '',
      address: String(data.address || '').trim() || cur.address || '',
      msg: String(data.memo || data.msg || '').trim() || cur.msg || '',
      aiRead: {
        at: nowISO(), model: OA_MODEL,
        result: {
          name: String(data.name || '').trim(), phone: String(data.phone || '').trim(),
          zip: String(data.zip || '').trim(), address: String(data.address || '').trim(),
          memo: String(data.memo || data.msg || '').trim()
        }
      }
    };
    save(cur.id, patch);      /* 앱의 저장 경로 그대로 — 카드가 새 값으로 다시 그려진다 */
  }

  function aiRun(btn) {
    var cur = cardCustomer();
    if (!cur) return;
    var key = oaKey();
    if (!key) {
      toast(t('ai_no_key'));
      openSettings();
      var m = $('ddOaMsg');
      if (m) { m.className = 'ddmsg bad'; m.textContent = t('ai_no_key'); }
      return;
    }
    var photos = [];
    try { photos = photoList(cur).filter(function (pi) { return pi.kind === 'addr'; }); } catch (e) { photos = []; }
    if (!photos.length) { toast('이 고객에는 주소 사진이 없어요'); return; }

    var old = btn ? btn.textContent : '';
    if (btn) { btn.disabled = true; btn.textContent = '🤖 사진 읽는 중…'; }
    toDataUrl(photos[0].src).then(function (dataUrl) {
      var body = {
        model: OA_MODEL,
        temperature: 0,
        max_tokens: 400,
        response_format: { type: 'json_object' },
        messages: [
          { role: 'system', content: OA_SYS },
          { role: 'user', content: [
            { type: 'text', text: '이 사진에서 받는분 정보를 읽어 JSON으로 답해 주세요.' },
            { type: 'image_url', image_url: { url: dataUrl, detail: 'high' } }
          ] }
        ]
      };
      return fetch('https://api.openai.com/v1/chat/completions', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json', Authorization: 'Bearer ' + key },
        body: JSON.stringify(body)
      });
    }).then(function (r) {
      return r.text().then(function (txt) {
        if (!r.ok) {
          var reason = '';
          try { reason = (JSON.parse(txt).error || {}).message || ''; } catch (e) {}
          throw new Error('(' + r.status + ') ' + (reason || 'OpenAI 응답 오류'));
        }
        var j = JSON.parse(txt);
        var content = (((j.choices || [])[0] || {}).message || {}).content || '{}';
        var data = null;
        try { data = JSON.parse(content); } catch (e) {
          var mm = /\{[\s\S]*\}/.exec(content);
          data = mm ? JSON.parse(mm[0]) : {};
        }
        return data || {};
      });
    }).then(function (data) {
      aiFill(cur, data);
      toast('🤖 AI 1차 판독 완료 — 꼭 확인해 주세요');
    }).catch(function (e) {
      var msg = (e && e.message) ? e.message : '';
      if (/Failed to fetch|NetworkError|Load failed/i.test(msg)) {
        /* 네트워크·CORS 로 막힌 경우: 키 문제인지 브라우저 문제인지 알려 준다 */
        toast('🤖 OpenAI 연결이 막혔어요 — ⚙️ 설정에서 키를 확인하고, 계속 안 되면 피클에게 사진을 보내 주세요');
      } else if (/401|Incorrect API key|invalid_api_key/i.test(msg)) {
        toast('🤖 OpenAI 가 키를 거절했어요 — ⚙️ 설정에서 새 키를 넣어 주세요');
      } else if (/429|quota|billing/i.test(msg)) {
        toast('🤖 OpenAI 사용 한도/결제 문제예요 — 키 계정의 결제·한도를 확인해 주세요');
      } else {
        toast('🤖 AI 판독 실패: ' + (msg || '다시 시도해 주세요'));
      }
      if (btn) { btn.disabled = false; btn.textContent = old || '🤖 AI 주소 읽기'; }
    });
  }

  /* 카드가 그려질 때마다 🤖 버튼·배지를 끼워 넣는다 */
  var __ddRenderAddr = renderAddr;
  renderAddr = function () {
    __ddRenderAddr();
    var card = document.querySelector('#addrCard .ticket');
    if (!card) return;
    var cur = cardCustomer();
    if (!cur) return;
    var form = card.querySelector('.addrform');
    var bar = E('div', 'aibar');
    var btn = E('button', 'btn ai-btn', cur.aiRead ? t('ai_btn_again') : t('ai_btn'));
    btn.type = 'button';
    btn.addEventListener('click', function () { aiRun(btn); });
    bar.appendChild(btn);
    var hasAddrPhoto = false;
    try { hasAddrPhoto = photoList(cur).some(function (pi) { return pi.kind === 'addr'; }); } catch (e) {}
    if (!hasAddrPhoto) bar.appendChild(E('span', 'aibar-sub', t('ai_no_photo')));
    else if (!oaKey()) bar.appendChild(E('span', 'aibar-sub', t('ai_no_key')));
    if (form && form.parentNode) form.parentNode.insertBefore(bar, form);
    else card.appendChild(bar);
    if (cur.aiRead) {
      var badge = E('div', 'aibadge', AI_BADGE);
      if (cur.aiRead.at) {
        var d = new Date(cur.aiRead.at);
        badge.appendChild(E('span', 'aibadge-t', ' · ' + pad2(d.getMonth() + 1) + '/' + pad2(d.getDate()) + ' ' + pad2(d.getHours()) + ':' + pad2(d.getMinutes())));
      }
      bar.parentNode.insertBefore(badge, bar.nextSibling);
    }
  };

  /* ── 5. 화면 연결 ─────────────────────────────────────── */
  function wire() {
    /* ① CJ 송장 엑셀 */
    var cjBtn = $('cjXlsxBtn');
    if (cjBtn) cjBtn.addEventListener('click', function (e) { e.preventDefault(); exportCj(); });
    /* ④ 주소 검증 */
    var av = $('addrVerifyBtn');
    if (av) av.addEventListener('click', function (e) { e.preventDefault(); verifyAddr(); });

    /* ② 업로드 */
    var f = $('xlFile');
    if (f) f.addEventListener('change', function () {
      var file = f.files && f.files[0];
      if (!file) return;
      xlMessage('읽는 중… ' + file.name);
      var isXlsx = /\.xlsx$/i.test(file.name);
      var done = function (rows) { xlTakeRows(rows); f.value = ''; };
      var fail = function (err) {
        xlPeople = [];
        xlRenderPreview();
        xlMessage('이 파일은 읽지 못했어요 (' + (err && err.message ? err.message : '형식') + '). 엑셀에서 CSV로 저장해 올리거나, 시트를 복사해 붙여넣어 주세요.', 'bad');
        f.value = '';
      };
      if (isXlsx) {
        readXlsx(file).then(done).catch(fail);
      } else {
        file.text().then(function (txt) { done(parseDelimited(txt)); }).catch(fail);
      }
    });
    var pv = $('xlPreviewBtn');
    if (pv) pv.addEventListener('click', function () {
      var txt = ($('xlPaste') && $('xlPaste').value) || '';
      if (!txt.trim()) { xlMessage('붙여넣은 내용이 없어요.', 'bad'); return; }
      xlTakeRows(parseDelimited(txt));
    });
    var ab = $('xlAddBtn');
    if (ab) ab.addEventListener('click', xlAddAll);

    /* ⑥ OpenAI 보조 기능 키 */
    var oaS = $('ddOaSave');
    if (oaS) oaS.addEventListener('click', oaSaveKey);
    var oaD = $('ddOaDel');
    if (oaD) oaD.addEventListener('click', oaDeleteKey);
    var oaC = $('ddOaCheck');
    if (oaC) oaC.addEventListener('click', oaCheckKey);
    var oaInput = $('ddOaKey');
    if (oaInput) oaInput.addEventListener('keydown', function (e) { if (e.key === 'Enter') oaSaveKey(); });
    paintOaState();

    /* ③ 설정 */
    var gear = $('ddGear');
    if (gear) gear.addEventListener('click', openSettings);
    var inst = $('ddInstall');
    if (inst) inst.addEventListener('click', function () {
      if (window.DDCloud && window.DDCloud.install()) return;
      openSettings();
    });
    var close = $('ddSetClose');
    if (close) close.addEventListener('click', closeSettings);
    var setBox = $('ddSettings');
    if (setBox) setBox.addEventListener('click', function (e) {
      if (e.target === setBox) closeSettings();
    });
    var inst2 = $('ddInstallBtn2');
    if (inst2) inst2.addEventListener('click', function () {
      if (window.DDCloud && window.DDCloud.install()) { toast('설치 창을 열었어요'); return; }
      var box = $('ddInstallHow');
      if (box) box.hidden = !box.hidden;
    });
    var pinSave = $('ddPinSave');
    if (pinSave) pinSave.addEventListener('click', function () {
      var a = ($('ddPin1').value || '').trim();
      var b = ($('ddPin2').value || '').trim();
      var msg = $('ddPinMsg');
      window.DDCloud.changePin(a, b, function (ok, m) {
        if (!ok) { msg.className = 'ddmsg bad'; msg.textContent = m; return; }
        msg.className = 'ddmsg ok';
        msg.textContent = '✅ 매장 비밀번호를 바꿨어요 (다른 기기도 새 번호를 씁니다)';
        $('ddPin1').value = '';
        $('ddPin2').value = '';
      });
    });
  }
  function openSettings() {
    var box = $('ddSettings');
    if (!box) return;
    box.hidden = false;
    box.classList.add('on');
    if (window.DDCloud) window.DDCloud.paint();
    var st = $('ddStandalone');
    if (st) st.textContent = (window.DDCloud && window.DDCloud.isStandalone()) ? '설치된 앱으로 열려 있어요' : '브라우저로 열려 있어요';
    var pmsg = $('ddPinMsg');
    if (pmsg) { pmsg.textContent = ''; pmsg.className = 'ddmsg'; }
    paintOaState();
  }
  function closeSettings() {
    var box = $('ddSettings');
    if (!box) return;
    box.classList.remove('on');
    box.hidden = true;
  }

  /* ?tab=owner|add|ship|pay|cs 로 바로 열기 (PC 바로가기·북마크용) */
  (function () {
    try {
      var q = new URLSearchParams(location.search).get('tab');
      if (q && ['owner', 'add', 'ship', 'pay', 'cs'].indexOf(q) >= 0) setTab(q);
    } catch (e) {}
  })();

  wire();
