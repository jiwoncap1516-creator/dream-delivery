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

  /* CJ 송장 이름 규칙 (지원님이 정한 것 — 2026-12-21 지시로 원본 그대로)
     · 직원이 올린 이름(영어 · 태국어 · 한국어)을 그대로 쓴다 — 줄이거나 음역하지 않는다
       (Wannakangsai Punsiri → Wannakangsai Punsiri · สุวิตรา เฮืองฮุง → สุวิตรา เฮืองฮุง · 박민지 → 박민지)
     · 이름이 한 글자일 때만 뒤에 '님'        (오 → 오님 · A → A님)
     · 이름이 비면 페북 아이디 · 둘 다 비면 '고객님'
     아침 출고 스캔(work/morning-dispatch/build_dispatch.py `cj_name`)도 같은 규칙이다 —
     _tests/cj_name_unit.py 가 두 곳을 같은 표로 검사한다. */
  function cjName(c) {
    var n = String((c && c.name) || '').replace(/\s+/g, ' ').trim();
    if (!n) n = String((c && c.fb) || '').replace(/\s+/g, ' ').trim();
    if (!n) return '고객님';
    return Array.from(n).length < 2 ? n + '님' : n;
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

  /* list 를 주면 그 건만으로 엑셀을 만든다 (🚚 발송 요청에서 체크한 N건 — v21)
     opts.share=true  → v24: 파일을 만든 뒤 navigator.share({ files, title })로 바로 공유.
                         미지원(데스크톱 등)이면 파일 다운로드 + 토스트 안내로 안전 폴백.
     opts.noArchive=true → 주소 보관함에서 이미 지난 건을 다시 뽑는 경우 등 —
                         archiveShipped(오늘 보관함으로 이동·승인 해제)를 건너뛴다. */
  var XLSX_MIME = 'application/vnd.openxmlformats-officedocument.spreadsheetml.sheet';

  function cjBuildFiles(list) {
    var missing = list.filter(function (c) { return !c.zip || !c.address; }).length;
    /* 도로명 확인된 일반 건 / 도로명없음(지번만) 건을 나눠서 엑셀을 따로 낸다 */
    var noRoad = list.filter(function (c) { return isNoRoad(c.address); });
    var normal = list.filter(function (c) { return !isNoRoad(c.address); });
    var ymd = stampYmd(), hm = stampHm();
    var files = [];
    try {
      if (normal.length) {
        files.push({
          name: 'THAICJ' + ymd + '_' + hm + '.xlsx',
          blob: xlsxBlob([{ name: 'Sheet1', rows: cjRowsFrom(normal), widths: CJ_WIDTHS }])
        });
      }
      if (noRoad.length) {
        files.push({
          name: 'THAICJ_도로명없음_' + ymd + '_' + hm + '.xlsx',
          blob: xlsxBlob([{ name: 'Sheet1', rows: cjRowsFrom(noRoad), widths: CJ_WIDTHS }])
        });
      }
    } catch (e) { return null; }
    return { files: files, missing: missing, noRoadN: noRoad.length };
  }
  function cjDownloadAll(files) {
    files.forEach(function (f, i) {
      if (i === 0) downloadBlob(f.blob, f.name);
      else setTimeout(function () { downloadBlob(f.blob, f.name); }, 700 * i);
    });
  }
  /* 실제 공유 — navigator.share({ files: [File…], title }) · 미지원/거절 시 'fallback' */
  function cjShareFiles(files) {
    var shareList = [];
    var ok = !!(navigator.share && typeof File !== 'undefined');
    if (ok) {
      try {
        shareList = files.map(function (f) {
          return new File([f.blob], f.name, { type: XLSX_MIME });
        });
        if (navigator.canShare && !navigator.canShare({ files: shareList })) ok = false;
      } catch (e) { ok = false; }
    }
    if (!ok) return Promise.resolve('fallback');
    var title = files.length === 1 ? files[0].name : files.map(function (f) { return f.name; }).join(' + ');
    try {
      return navigator.share({ files: shareList, title: title }).then(
        function () { return 'shared'; },
        function (err) {
          if (err && (err.name === 'AbortError' || err.code === 20)) return 'abort';
          return 'fallback';
        }
      );
    } catch (e) { return Promise.resolve('fallback'); }
  }

  function exportCj(onlyList, opts) {
    opts = opts || {};
    var rec = (!(onlyList && onlyList.length) && viewDate) ? getDaylog(viewDate) : null;
    var list = rec ? rec.items : ((onlyList && onlyList.length) ? onlyList : shipList());
    if (!list || !list.length) {
      toast(rec ? t('arch_empty') : t('ship_empty'));
      return;
    }

    /* 기존 방식 그대로 — 파일 내려받기 (직원 · 선택 송장 · 기타 호출) */
    if (!opts.share) {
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
      return;
    }

    /* v24 — 사장님(3535) 화면: 엑셀 생성 + 바로 공유 (공유 창 없으면 파일 다운로드 폴백) */
    var built = cjBuildFiles(list);
    if (!built || !built.files.length) {
      toast('엑셀을 만들지 못했어요 — 다시 눌러 주세요');
      return;
    }
    var head = '📄 ' + list.length + '건 · ' + built.files.map(function (f) { return f.name; }).join(' + ') +
      (built.missing ? ' · 주소 빈 칸 ' + built.missing + '건' : '') +
      (built.noRoadN ? ' · 도로명없음 ' + built.noRoadN + '건 별도 분리' : '');
    cjShareFiles(built.files).then(function (res) {
      if (res === 'abort') {
        toast(L3('공유를 취소했어요', 'ยกเลิกการแชร์แล้ว', 'Share cancelled'));
        return;
      }
      if (res === 'fallback') cjDownloadAll(built.files);
      var tail = '';
      if (!rec && !opts.noArchive) {
        var saved = archiveShipped(list);
        if (saved) {
          viewDate = null;
          renderAll();
          tail += ' → ' + movedMsg(saved, todayStr());
        }
      }
      tail += res === 'shared'
        ? ' · ' + L3('📤 공유 창에서 보냈어요', '📤 แชร์ผ่านหน้าต่างแชร์แล้ว', '📤 Shared via the share sheet')
        : ' · ' + L3('📥 공유 창이 없어 파일로 저장했어요 — 카톡에 첨부해 보내세요',
          '📥 ไม่มีหน้าต่างแชร์ — บันทึกเป็นไฟล์แล้ว แนบส่งในแชทได้เลย',
          '📥 No share sheet — saved the file; attach it in a chat');
      toast(head + tail);
    }, function () {
      cjDownloadAll(built.files);
      toast(head);
    });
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
  /* v23 — 사진만 보던 것을 **사진 + 사진 밑 글(raw)** 전부 함께 읽는다. 글만 있는 건도 분석한다. */
  var OA_SYS = '너는 한국 택배 송장에 들어갈 주소를 읽는 도우미다. 고객이 올린 사진(주소 캡처·메모·송장 라벨)과 사진 밑 글을 모두 함께 읽고, 아래 값을 JSON으로만 답한다.\n' +
    '키: name(받는분 이름), phone(휴대폰 번호, 010-0000-0000 형식), zip(5자리 우편번호), address(도로명주소와 동·층·호 등 상세주소를 한 줄로), memo(배송 메모: 공동현관 비밀번호·문 앞·경비실 등)\n' +
    '규칙: 사진과 글 중 한쪽에만 있는 값도 반드시 반영한다. 둘이 다르면 도로명주소·우편번호가 붙은 쪽을 쓰고, 애매하면 사진을 우선한다. 사진·글에 없는 값은 빈 문자열로 둔다. 추측해서 만들지 않는다. 태국어 이름은 그대로 적는다. 주소는 줄바꿈 없이 한 줄로 잇는다. 우편번호는 주소로 확실할 때만 적는다.' +
    ' 고객이 지번 뒤에 층수를 띄어쓰기 없이 붙여 쓰는 경우가 있다(예: 272-24 층 401 호 → 실제는 272-2 + 4층 401호, 272-22층 201호 → 272-2 + 2층 201호). 번지와 층수가 붙었는지 확인해 address에는 지번과 층·호를 띄어 구분해 적고, 확실하지 않으면 원문에 보이는 그대로 적는다. 지번을 지어내지 않는다. memo 에는 공동현관 비밀번호·문 앞 등 배송에 필요한 숫자와 문구를 그대로 적는다.';
  var OA_MAX_IMG = 3;           /* 사진이 여러 장이면 앞의 3장까지 함께 읽는다 */
  var OA_TEXT_MAX = 1500;       /* 아주 긴 글은 앞부분만 (토큰·비용 제한) */
  var AI_BADGE = '🤖 AI 1차 판독 완료 (피클 최종 검수 전 꼭 확인해 주세요)';

  function oaKey() { try { return localStorage.getItem(OA_KEY) || window.__ddSharedAiKey || ''; } catch (e) { return window.__ddSharedAiKey || ''; } }

  /* 키를 기다린다 (v23) — 공용 키(window.__ddSharedAiKey)는 로그인 뒤에 비동기로 오고,
     한 번 실패하면 다시 안 오므로 cloud.js 의 window.__ddEnsureAiKey() 로 재시도한다.
     클라우드 자체가 안 되는 기기(window.__ddAiKeyOffline)에서는 바로 빈 값으로 끝낸다. */
  function oaWaitKey(timeoutMs) {
    var k = oaKey();
    if (k) return Promise.resolve(k);
    if (window.__ddAiKeyOffline) return Promise.resolve('');
    var wait = (typeof timeoutMs === 'number' && timeoutMs > 0) ? timeoutMs : 8000;
    return new Promise(function (resolve) {
      var t0 = Date.now(), done = false, iv = 0, to = 0, lastAsk = 0;
      function fin(v) { if (done) return; done = true; clearInterval(iv); clearTimeout(to); resolve(v || ''); }
      function ask() {
        if (done) return;
        var kk = oaKey();
        if (kk) { fin(kk); return; }
        if (window.__ddAiKeyOffline) { fin(''); return; }
        var now = Date.now();
        if (now - lastAsk > 2000 && typeof window.__ddEnsureAiKey === 'function') {
          lastAsk = now;
          try {
            var p = window.__ddEnsureAiKey();
            if (p && p.then) p.then(function (kv) { if (kv) fin(kv); }, function () {});
          } catch (e) {}
        }
      }
      ask();
      iv = setInterval(ask, 250);
      to = setTimeout(function () { fin(oaKey() || ''); }, wait);
    });
  }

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

  /* 사장 확인 카드의 고객 — 카드를 주면 그 카드의 고객(2026-12-15: 큰 보드는 카드가 여러 장) */
  function cardCustomer(cardEl) {
    var idEl = cardEl
      ? cardEl.querySelector('.t-id')
      : document.querySelector('#addrCard .ticket .t-id');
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

  function oaPhone(raw) {
    var d = String(raw || '').replace(/[^0-9]/g, '');
    if (d.indexOf('82') === 0 && d.length >= 10) d = '0' + d.slice(2);
    if (d.length === 11 && d.charAt(0) === '0') return d.slice(0, 3) + '-' + d.slice(3, 7) + '-' + d.slice(7);
    if (d.length === 10 && d.charAt(0) === '0') return d.slice(0, 3) + '-' + d.slice(3, 6) + '-' + d.slice(6);
    return String(raw || '').trim();
  }
  function oaOneLine(v) { return String(v || '').replace(/\s+/g, ' ').trim(); }

  /* GPT 결과를 고객 문서에 채운다.
     · 요청사항(msg)은 기본 '외국인사진필수'를 지우지 않고, 공동현관 비번 같은 메모를 앞에 붙인다
       (실제 송장 메모 관례: '공동현관 3260* 외국인사진필수 4169'). */
  function aiFill(cur, data, meta) {
    var name = oaOneLine(data.name), phone = oaPhone(data.phone);
    var zip = String(data.zip || '').replace(/[^0-9]/g, '').slice(0, 5);
    var addr = oaOneLine(data.address);
    var memo = oaOneLine(data.memo || data.msg);
    var msgNext = String(cur.msg || '').trim();
    if (memo) {
      if (msgNext.indexOf('외국인사진필수') >= 0 && memo.indexOf('외국인사진필수') < 0) msgNext = memo + ' ' + msgNext;
      else if (!msgNext) msgNext = memo;
      else if (msgNext.indexOf(memo) < 0) msgNext = msgNext + ' ' + memo;
    }
    var patch = {
      name: name || cur.name || '',
      phone: phone || cur.phone || '',
      zip: zip || cur.zip || '',
      address: addr || cur.address || '',
      msg: msgNext || cur.msg || '',
      aiRead: {
        at: nowISO(), model: OA_MODEL, src: (meta && meta.src) || '',
        result: { name: name, phone: phone, zip: zip, address: addr, memo: memo }
      }
    };
    /* 주소가 바뀌면 앞서 (GPT 전 주소로) 계산해 둔 2차 배지는 비운다 — drAutoRead 가 GPT 뒤에 다시 계산 */
    if (addr && addr !== String(cur.address || '').trim()) patch.ai2 = null;
    save(cur.id, patch);      /* 앱의 저장 경로 그대로 — 카드가 새 값으로 다시 그려진다 */
  }

  /* 한 고객을 gpt-4o-mini 로 읽는다 — 버튼/자동 모두 이 함수를 쓴다 (v23)
     · 사진(주소 사진 앞 3장)과 사진 밑 글(raw)을 함께 보낸다. 사진만 / 글만 / 둘 다 모두 실행.
     · 공용 키가 아직 안 왔으면 oaWaitKey 로 잠깐 기다린다.
     · 결과는 aiFill 로 고객 문서에 aiRead 로 남긴다. 실패는 그대로 던진다 (연결 오류는 한 번 더 시도). */
  function oaReadCustomer(cur, opts) {
    opts = opts || {};
    return oaWaitKey(opts.waitMs).then(function (key) {
      if (!key) throw new Error('no-key');
      var photos = [];
      try { photos = photoList(cur).filter(function (pi) { return pi.kind === 'addr'; }); } catch (e) { photos = []; }
      var txt = String(cur.raw || '').trim() || String(cur.issue || '').trim();
      if (txt.length > OA_TEXT_MAX) txt = txt.slice(0, OA_TEXT_MAX);
      if (!photos.length && !txt) throw new Error('no-input');
      var pick = photos.slice(0, OA_MAX_IMG);
      return Promise.all(pick.map(function (p) {
        return toDataUrl(p.src).then(function (u) { return u; }, function () { return null; });
      })).then(function (urls) {
        urls = urls.filter(function (u) { return !!u; });
        if (!urls.length && !txt) throw new Error('no-input');
        var kind = urls.length ? (txt ? 'both' : 'photo') : 'text';
        var say = '아래 ' + (urls.length
          ? ('사진' + (urls.length > 1 ? ' ' + urls.length + '장' : '') + (txt ? '과 사진 밑 글' : ''))
          : '글') + '에서 받는분 정보를 읽어 JSON으로만 답해 주세요.';
        if (txt) say += '\n\n[사진 밑 글 / 고객이 올린 글]\n' + txt;
        var content = [{ type: 'text', text: say }];
        urls.forEach(function (u) { content.push({ type: 'image_url', image_url: { url: u, detail: 'high' } }); });
        var body = {
          model: OA_MODEL,
          temperature: 0,
          max_tokens: 500,
          response_format: { type: 'json_object' },
          messages: [
            { role: 'system', content: OA_SYS },
            { role: 'user', content: content }
          ]
        };
        function call(n) {
          return fetch('https://api.openai.com/v1/chat/completions', {
            method: 'POST',
            headers: { 'Content-Type': 'application/json', Authorization: 'Bearer ' + key },
            body: JSON.stringify(body)
          }).then(function (r) {
            return r.text().then(function (t) {
              if (!r.ok) {
                var reason = '';
                try { reason = (JSON.parse(t).error || {}).message || ''; } catch (e) {}
                throw new Error('(' + r.status + ') ' + (reason || 'OpenAI 응답 오류'));
              }
              var j = JSON.parse(t);
              var c = (((j.choices || [])[0] || {}).message || {}).content || '{}';
              var data = null;
              try { data = JSON.parse(c); } catch (e) {
                var mm = /\{[\s\S]*\}/.exec(c);
                data = mm ? JSON.parse(mm[0]) : {};
              }
              return data || {};
            });
          }, function (e) {
            if (n > 0) return new Promise(function (res) { setTimeout(res, 900); }).then(function () { return call(n - 1); });
            throw e;
          });
        }
        return call(1).then(function (data) {
          aiFill(cur, data, { src: kind });
          return data;
        });
      });
    });
  }

  /* 직원 화면이 부르는 자동 분석 통로 — 키가 있을 때만 동작한다 */
  window.DD_AI = {
    enabled: function () { try { return !!oaKey(); } catch (e) { return false; } },
    waitKey: function (ms) { return oaWaitKey(ms); },
    read: function (id, opts) {
      var list = all();
      for (var i = 0; i < list.length; i++) {
        if (list[i].id === id) return oaReadCustomer(list[i], opts);
      }
      return Promise.reject(new Error('no-customer'));
    }
  };

  function aiRun(btn) {
    var cur = cardCustomer(btn && btn.closest ? btn.closest('.ticket') : null);
    if (!cur) return;
    if (!oaKey()) {
      toast(t('ai_no_key'));
      openSettings();
      var m = $('ddOaMsg');
      if (m) { m.className = 'ddmsg bad'; m.textContent = t('ai_no_key'); }
      return;
    }
    var has = [];
    try { has = photoList(cur).filter(function (pi) { return pi.kind === 'addr'; }); } catch (e) { has = []; }
    var hasTxt = !!String(cur.raw || '').trim();
    if (!has.length && !hasTxt) { toast('이 고객에는 주소 사진이나 글이 없어요'); return; }

    var old = btn ? btn.textContent : '';
    if (btn) { btn.disabled = true; btn.textContent = '🤖 사진 읽는 중…'; }
    oaReadCustomer(cur).then(function () {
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

  /* 카드가 그려질 때마다 🤖 버튼·배지를 카드마다 끼워 넣는다
     (2026-12-15: 사장 확인이 1명씩 페이저 → 커다란 비교 보드(카드 여러 장)로 바뀌어서,
      첫 카드만이 아니라 보드의 모든 카드에 붙인다) */
  var __ddRenderAddr = renderAddr;
  renderAddr = function () {
    __ddRenderAddr();
    var cards = document.querySelectorAll('#addrCard .ticket');
    Array.prototype.forEach.call(cards, function (card) {
      if (card.querySelector('.aibar')) return;
      var cur = cardCustomer(card);
      if (!cur) return;
      var bar = E('div', 'aibar');
      var btn = E('button', 'btn ai-btn', cur.aiRead ? t('ai_btn_again') : t('ai_btn'));
      btn.type = 'button';
      btn.addEventListener('click', function () { aiRun(btn); });
      bar.appendChild(btn);
      var hasAddrPhoto = false, hasRawTxt = !!String(cur.raw || '').trim();
      try { hasAddrPhoto = photoList(cur).some(function (pi) { return pi.kind === 'addr'; }); } catch (e) {}
      if (!hasAddrPhoto && !hasRawTxt) bar.appendChild(E('span', 'aibar-sub', t('ai_no_photo')));
      else if (!oaKey()) bar.appendChild(E('span', 'aibar-sub', t('ai_no_key')));
      var host = card.querySelector('.bcov') || card;
      host.appendChild(bar);
      if (cur.aiRead) {
        var badge = E('div', 'aibadge', AI_BADGE);
        if (cur.aiRead.at) {
          var d = new Date(cur.aiRead.at);
          badge.appendChild(E('span', 'aibadge-t', ' · ' + pad2(d.getMonth() + 1) + '/' + pad2(d.getDate()) + ' ' + pad2(d.getHours()) + ':' + pad2(d.getMinutes())));
        }
        host.appendChild(badge);
      }
    });
  };

  /* ── 5. 화면 연결 ─────────────────────────────────────── */
  function wire() {
    /* ① CJ 송장 엑셀 */
    var cjBtn = $('cjXlsxBtn');
    if (cjBtn) cjBtn.addEventListener('click', function (e) { e.preventDefault(); exportCj(); });
    /* ④ 주소 검증 */
    var av = $('addrVerifyBtn');
    if (av) av.addEventListener('click', function (e) { e.preventDefault(); verifyAddr(); });

    /* ❷-b 🖼️+📝 하나로 합친 입력 박스 — 사진을 끌어다 놀아도 주소 사진으로 (#14023) */
    var bp = $('bigPaste');
    if (bp) {
      ['dragenter', 'dragover'].forEach(function (k) {
        bp.addEventListener(k, function (ev) {
          if (!ev.dataTransfer) return;
          ev.preventDefault();
          bp.classList.add('over');
        });
      });
      ['dragleave', 'dragend', 'drop'].forEach(function (k) {
        bp.addEventListener(k, function () { bp.classList.remove('over'); });
      });
      bp.addEventListener('drop', function (ev) {
        var dt = ev.dataTransfer;
        if (!dt) return;
        var files = imageFilesFrom(dt);
        if (files.length) { ev.preventDefault(); addFiles(files, 'addr'); }
      });
    }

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

  /* ═══════════════════════════════════════════════════════════════════════
     🔀 큰 모드 탭 2개 + 🤖 AI 테스트 탭 (2026-12-15 지원님 지시 #13812 · #13815)
     ───────────────────────────────────────────────────────────────────────
     · 맨 위 큰 탭:  🏢 실제 작업(#mode-work)  /  🤖 AI 테스트(#mode-ai)
       실제 작업 안에 지금까지의 작은 탭(사장 확인·직원 등록·송장·입금·CS·날짜별 보관함)이
       그대로 들어 있고, AI 테스트는 완전히 따로 그린다(화면이 섞이지 않음).
     · AI 테스트는 **읽기 전용**이다. 직원 보드 자료(items·hidden·daylog)는 하나도 고치지 않고,
       아침 출고 스캔 결과(Firestore shops/dream-delivery/ai_dispatch/latest)와 견주기만 한다.
     · 고객 이름·전화·주소는 GitHub(공개)에 넣지 않는다 — Firestore 문서에서 그때그때 읽는다.
     ═══════════════════════════════════════════════════════════════════════ */
  var AI_COLL = 'ai_dispatch';
  var AI = { data: null, at: 0, loading: false, err: '', tried: 0 };

  var AIT = {
    ko: {
      title: '아침 AI 출고 스캔',
      reload: '🔄 새로고침',
      sub: '장부 {date} 기준 · {from}~{to} · 스캔 {gen}',
      loading: '🤖 AI 스캔 결과를 불러오는 중…',
      empty: '아직 AI 스캔 결과가 없어요. 아침 출고 스캔을 한 번 돌리면 여기에 나타납니다.',
      fail: 'AI 스캔 결과를 불러오지 못했어요. ☁️ 연결을 확인하고 🔄 새로고침을 눌러 주세요.',
      locked: '🔒 매장 비밀번호를 먼저 풀어 주세요 — AI 스캔은 잠금 뒤에서만 보여요.',
      staff: '🏢 직원 수동 작업', staffsub: '지금 이 보드',
      ai: '🤖 AI 아침 스캔', aisub: '자동 스캔 결과',
      s_active: '보드 고객', s_wait: '사장 확인 대기', s_ready: '송장 대상', s_hold: '보류(합배송)',
      s_paid: '입금 완료', s_unpaid: '입금 미확인', s_cs: 'CS 진행', s_arch: '보관함(지난 송장)',
      a_ship: '출고 가능', a_noroad: '도로명없음', a_noaddr: '주소 대기', a_unpaid: '미입금', a_cs: 'CS 확인', a_csopen: 'CS 미해결',
      g_same: '양쪽 일치', g_aionly: 'AI에만', g_staffonly: '보드에만', g_diff: '주소·금액 차이',
      t_aionly: '🔴 AI에는 있는데 보드에 없는 출고 대상',
      t_aionly_sub: 'AI 아침 스캔이 출고하라고 찾은 사람인데 직원 보드에는 없어요 — 보드에 올릴지 확인하세요.',
      t_staffonly: '🟠 보드에 있는데 AI 스캔에는 없는 고객',
      t_staffonly_sub: '보드에만 있거나 AI 스캔 범위(최근 14일 장부) 밖인 사람이에요.',
      t_diff: '🔎 주소·금액 차이',
      t_diff_sub: '같은 고객인데 보드와 AI의 주소·우편번호·전화·금액이 달라요.',
      t_ship: '📦 AI 출고 가능', t_ship_sub: 'AI가 입금·주소를 확인한 사람이에요. 보드 상태와 나란히 봐요.',
      t_noaddr: '📍 입금 O · 주소 미입력', t_noaddr_sub: '입금은 됐는데 주소가 없어 출고를 못 해요.',
      t_unpaid: '⏳ 미입금', t_unpaid_sub: '아직 입금 확인이 안 된 주문이에요 — 출고 제외.',
      t_cs: '💬 CS 확인', t_cs_sub: '아침에 확인할 메신저·입금·주소 건이에요.',
      b_noroad: '🖐 도로명없음', b_board: '보드 활성', b_hidden: '보관함에 있음', b_daylog: '마감 기록 있음', b_none: '보드에 없음',
      b_ai: 'AI만', b_paid: '입금 확인', b_wait: '미확인',
      none: '없음', cnt: '{n}명', cntitems: '{n}건',
      addr_ai: 'AI 주소', addr_board: '보드 주소', amt_ai: 'AI 금액', amt_board: '보드 금액',
      zip: '우편', phone: '전화',
      foot: '<b>자료</b> AI: Firestore `shops/dream-delivery/ai_dispatch/latest` (아침 출고 스캔 · {gen}) · 직원: 이 기기의 Dream Delivery 보드(items·보관함·날짜별 마감). 이 탭은 읽기만 하고 보드 자료는 바꾸지 않아요.',
      items: '벌', won: '원',
      /* ── 4단계 (작업순서 ①CS → ②입금 → ③송장 → ④사장확인) ── */
      si_cs: '💬 CS 확인', si_pay: '💰 입금', si_ship: '📦 송장 대상', si_owner: '👀 사장 확인',
      sc_cs: '사기·이체 전 의심 · 입금 말만 있음 · 주소 문의',
      sc_pay: '입금 확인 · 킵 대기 · 미입금 목록',
      sc_ship: '합배송·보류 · 🖐 도로명없음 {n} · 보드 보류 {h}',
      sc_owner: '장부 미등록·불일치 수동 확인 (예: Chayada Bow)',
      u_items: '건', u_ppl: '명',
      pay_ok: '💵 입금 확인된 주문', pay_ok_note: '출고 가능 · 주소 대기 포함',
      b_noaddr: '주소 미입력', b_keep: '킵 대기', b_unpaid2: '미입금', b_hold: '합배송·보류', b_wait_owner: '사장 확인 대기',
      hold_note: '보드에서 합배송·보류로 묶어 둥 건', wait_note: '아직 사장 승인 전',
      note_miss: '⚠️ 이 중 {n}명은 직원 보드에 없어요 — 보드에 올릴지 확인하세요',
      note_staffonly: '보드에는 있는데 AI 스캔에는 없는 고객 {n}명은 상세에서 확인',
      more: '📦 AI 스캔 상세 / 비교 데이터 보기',
      more_sub: '직원 보드와의 비교 수치 · 전체 목록 · 원문 데이터',
      more_json: '🗂 원문 스캔 데이터 (JSON)',
      more_n: '{n}건 더 — 상세에서 보기',
      m_compare: '🤖 AI 스캔 vs 🏢 직원 보드 (비교 수치)',
      a_paid: '입금 확인 품목',
      src: '자료', src_staff: '직원: 이 기기 Dream Delivery 보드(items · 보관함 · 날짜별 마감)',
      src_ro: '. 읽기 전용 — 보드 자료를 바꾸지 않아요.'
    },
    th: {
      title: 'AI สแกนส่งของตอนเช้า',
      reload: '🔄 โหลดใหม่',
      sub: 'ยอดขาย {date} · {from}~{to} · สแกน {gen}',
      loading: '🤖 กำลังโหลดผลสแกน AI…',
      empty: 'ยังไม่มีผลสแกน AI — พอรันสแกนตอนเช้าครั้งหนึ่งจะขึ้นที่นี่',
      fail: 'โหลดผลสแกน AI ไม่ได้ — ตรวจการเชื่อมต่อ ☁️ แล้วกด 🔄 โหลดใหม่',
      locked: '🔒 ใส่รหัสผ่านร้านก่อน — ผลสแกน AI อยู่หลังรหัส',
      staff: '🏢 งานพนักงาน', staffsub: 'บอร์ดนี้ตอนนี้',
      ai: '🤖 AI สแกนเช้า', aisub: 'ผลสแกนอัตโนมัติ',
      s_active: 'ลูกค้าในบอร์ด', s_wait: 'รอเจ้าของตรวจ', s_ready: 'รอใบปะหน้า', s_hold: 'พักรวมส่ง',
      s_paid: 'โอนแล้ว', s_unpaid: 'ยังไม่โอน', s_cs: 'CS กำลังทำ', s_arch: 'คลัง (ใบเก่า)',
      a_ship: 'ส่งได้', a_noroad: 'ไม่มีชื่อถนน', a_noaddr: 'รอที่อยู่', a_unpaid: 'ยังไม่โอน', a_cs: 'ตรวจ CS', a_csopen: 'CS ค้าง',
      g_same: 'ตรงกัน', g_aionly: 'AI เท่านั้น', g_staffonly: 'บอร์ดเท่านั้น', g_diff: 'ที่อยู่/ยอดต่าง',
      t_aionly: '🔴 AI มี แต่บอร์ดไม่มี (ต้องส่ง)',
      t_aionly_sub: 'AI สแกนเจอว่าต้องส่ง แต่ไม่มีในบอร์ดพนักงาน — ตรวจว่าต้องเพิ่มในบอร์ดไหม',
      t_staffonly: '🟠 บอร์ดมี แต่ AI สแกนไม่มี',
      t_staffonly_sub: 'มีแค่ในบอร์ด หรืออยู่นอกช่วง 14 วันของ AI',
      t_diff: '🔎 ที่อยู่/ยอดต่างกัน',
      t_diff_sub: 'คนเดียวกัน แต่ที่อยู่ รหัสไปรษณีย์ เบอร์ หรือยอดไม่ตรงกัน',
      t_ship: '📦 AI ส่งได้', t_ship_sub: 'AI ตรวจการโอนและที่อยู่แล้ว — เทียบกับบอร์ด',
      t_noaddr: '📍 โอนแล้ว · ยังไม่มีที่อยู่', t_noaddr_sub: 'โอนแล้วแต่ไม่มีที่อยู่ จึงส่งไม่ได้',
      t_unpaid: '⏳ ยังไม่โอน', t_unpaid_sub: 'ยังไม่ยืนยันการโอน — ไม่รวมส่ง',
      t_cs: '💬 ตรวจ CS', t_cs_sub: 'แชท/โอน/ที่อยู่ ที่ต้องตรวจตอนเช้า',
      b_noroad: '🖐 ไม่มีชื่อถนน', b_board: 'อยู่ในบอร์ด', b_hidden: 'อยู่ในคลัง', b_daylog: 'มีในคลังวัน', b_none: 'ไม่มีในบอร์ด',
      b_ai: 'AI เท่านั้น', b_paid: 'โอนแล้ว', b_wait: 'ยังไม่ชัด',
      none: 'ไม่มี', cnt: '{n} คน', cntitems: '{n} รายการ',
      addr_ai: 'ที่อยู่ AI', addr_board: 'ที่อยู่บอร์ด', amt_ai: 'ยอด AI', amt_board: 'ยอดบอร์ด',
      zip: 'ไปรษณีย์', phone: 'เบอร์',
      foot: '<b>ข้อมูล</b> AI: Firestore `shops/dream-delivery/ai_dispatch/latest` ({gen}) · พนักงาน: บอร์ด Dream Delivery ในเครื่องนี้ (items·คลัง·ปิดวัน). แท็บนี้อ่านเท่านั้น ไม่แก้ข้อมูลบอร์ด',
      items: 'ตัว', won: 'วอน',
      si_cs: '💬 ตรวจ CS', si_pay: '💰 โอนเงิน', si_ship: '📦 ใบปะหน้า', si_owner: '👀 เจ้าของตรวจ',
      sc_cs: 'สงสัยโกง/สลิปปลอม · บอกว่าจะโอน · ถามที่อยู่',
      sc_pay: 'โอนแล้ว · รอฝาก · รายการยังไม่โอน',
      sc_ship: 'รวมส่ง·พัก · 🖐 ไม่มีชื่อถนน {n} · พักในบอร์ด {h}',
      sc_owner: 'ไม่มีในบอร์ด/ไม่ตรงกัน ต้องตรวจเอง (เช่น Chayada Bow)',
      u_items: ' รายการ', u_ppl: ' คน',
      pay_ok: '💵 ออเดอร์ที่โอนแล้ว', pay_ok_note: 'ส่งได้ · รวมรอที่อยู่',
      b_noaddr: 'ยังไม่มีที่อยู่', b_keep: 'รอฝาก', b_unpaid2: 'ยังไม่โอน', b_hold: 'รวมส่ง·พัก', b_wait_owner: 'รอเจ้าของตรวจ',
      hold_note: 'บอร์ดรวมส่ง/พักไว้ก่อน', wait_note: 'ยังไม่อนุมัติ',
      note_miss: '⚠️ {n} คนในนี้ยังไม่มีในบอร์ดพนักงาน — ตรวจว่าต้องเพิ่มไหม',
      note_staffonly: 'มีในบอร์ดแต่ไม่มีใน AI {n} คน — ดูในส่วนรายละเอียด',
      more: '📦 ดูรายละเอียดสแกน AI / ข้อมูลเทียบ',
      more_sub: 'ตัวเลขเทียบกับบอร์ด · รายการทั้งหมด · ข้อมูลต้นฉบับ',
      more_json: '🗂 ข้อมูลสแกนต้นฉบับ (JSON)',
      more_n: 'อีก {n} รายการ — ดูในรายละเอียด',
      m_compare: '🤖 AI สแกน vs 🏢 บอร์ดพนักงาน (ตัวเลขเทียบ)',
      a_paid: 'รายการที่โอนแล้ว',
      src: 'ข้อมูล', src_staff: 'พนักงาน: บอร์ด Dream Delivery ในเครื่องนี้',
      src_ro: ' อ่านเท่านั้น — ไม่แก้ข้อมูลบอร์ด'
    },
    en: {
      title: 'Morning AI dispatch scan',
      reload: '🔄 Reload',
      sub: 'Ledger {date} · {from}~{to} · scanned {gen}',
      loading: '🤖 Loading the AI scan…',
      empty: 'No AI scan yet — it appears here after the morning scan runs.',
      fail: 'Could not load the AI scan. Check ☁️ connection and press 🔄 reload.',
      locked: '🔒 Unlock with the shop passcode first — the AI scan sits behind the lock.',
      staff: '🏢 Staff work', staffsub: 'This board now',
      ai: '🤖 Morning AI scan', aisub: 'Automatic scan result',
      s_active: 'Board customers', s_wait: 'Waiting for owner', s_ready: 'Ready for labels', s_hold: 'Held (combined)',
      s_paid: 'Paid', s_unpaid: 'Unpaid', s_cs: 'CS in progress', s_arch: 'Archive (past labels)',
      a_ship: 'Ready to ship', a_noroad: 'No road name', a_noaddr: 'Waiting address', a_unpaid: 'Unpaid', a_cs: 'CS items', a_csopen: 'CS open',
      g_same: 'Matched', g_aionly: 'AI only', g_staffonly: 'Board only', g_diff: 'Address/amount diff',
      t_aionly: '🔴 In AI scan but not on the board (to ship)',
      t_aionly_sub: 'The AI scan found these to ship, but the staff board does not have them — decide whether to add them.',
      t_staffonly: '🟠 On the board but not in the AI scan',
      t_staffonly_sub: 'Board-only customers, or outside the AI scan window (last 14 days).',
      t_diff: '🔎 Address / amount differences',
      t_diff_sub: 'Same customer, but address, zip, phone or amount differ.',
      t_ship: '📦 AI ready to ship', t_ship_sub: 'AI confirmed payment and address — compare with the board.',
      t_noaddr: '📍 Paid · no address', t_noaddr_sub: 'Paid but no address, so it cannot ship.',
      t_unpaid: '⏳ Unpaid', t_unpaid_sub: 'No payment confirmed yet — excluded from shipping.',
      t_cs: '💬 CS to check', t_cs_sub: 'Messages, payments and addresses to check this morning.',
      b_noroad: '🖐 No road name', b_board: 'On board', b_hidden: 'In archive', b_daylog: 'In day archive', b_none: 'Not on board',
      b_ai: 'AI only', b_paid: 'payment OK', b_wait: 'not set',
      none: 'none', cnt: '{n}', cntitems: '{n} items',
      addr_ai: 'AI address', addr_board: 'Board address', amt_ai: 'AI amount', amt_board: 'Board amount',
      zip: 'zip', phone: 'phone',
      foot: '<b>Sources</b> AI: Firestore `shops/dream-delivery/ai_dispatch/latest` ({gen}) · staff: this device\'s Dream Delivery board (items · archive · day log). This tab only reads — board data is never changed.',
      items: ' pcs', won: ' KRW',
      si_cs: '💬 CS check', si_pay: '💰 Payment', si_ship: '📦 Ship queue', si_owner: '👀 Owner check',
      sc_cs: 'Fraud/slip doubts · payment promised · address questions',
      sc_pay: 'Paid · keep waiting · unpaid list',
      sc_ship: 'Combined/hold · 🖐 no road name {n} · board holds {h}',
      sc_owner: 'Not in ledger / mismatch — check by hand (e.g. Chayada Bow)',
      u_items: ' items', u_ppl: '',
      pay_ok: '💵 Orders paid', pay_ok_note: 'ready to ship · incl. waiting address',
      b_noaddr: 'no address', b_keep: 'keep waiting', b_unpaid2: 'unpaid', b_hold: 'combined/hold', b_wait_owner: 'waiting owner',
      hold_note: 'held on the board to ship together', wait_note: 'not approved yet',
      note_miss: '⚠️ {n} of these are not on the staff board — decide whether to add them',
      note_staffonly: '{n} customers are on the board but not in the AI scan — see details',
      more: '📦 AI scan detail / comparison data',
      more_sub: 'Comparison numbers · full lists · raw data',
      more_json: '🗂 Raw scan data (JSON)',
      more_n: '+{n} more — see details',
      m_compare: '🤖 AI scan vs 🏢 staff board (comparison)',
      a_paid: 'paid items',
      src: 'Sources', src_staff: "staff: this device's Dream Delivery board",
      src_ro: '. Read-only — board data is never changed.'
    }
  };
  function aiS(k, vars) {
    var d = AIT[LANG] || AIT.ko;
    var s = (d[k] !== undefined) ? d[k] : (AIT.ko[k] !== undefined ? AIT.ko[k] : k);
    if (vars) Object.keys(vars).forEach(function (n) { s = s.split('{' + n + '}').join(vars[n]); });
    return s;
  }

  /* ── 이름·전화·주소 맞추기 (표기 차이 흡수) ────────────── */
  function aiNorm(s) {
    return String(s || '').toLowerCase()
      .replace(/[\s\-_.·()[\]{}'"`~!@#$%^&*+=|\\/:;,?<>]/g, '');
  }
  function aiDigits(s) { return String(s || '').replace(/[^0-9]/g, ''); }
  /* 스캔 자료의 카테고리 글자(한국어)를 화면 언어로 (데이터는 그대로 둔다) */
  var CAT_T = {
    th: {
      '수동 출고(장부에 주문 없음)': 'ส่งเอง (ไม่มีในบัญชี)', '장부 불일치': 'บัญชีไม่ตรงกัน',
      '입금 확인': 'ตรวจการโอน', '입금 예정': 'จะโอน', '발송 보류': 'พักส่ง', '붑음 발송': 'รวมส่ง',
      '보류': 'พัก', '스레드 없음': 'ไม่พบแชท', '주소만(장부에 주문 없음)': 'มีแต่ที่อยู่',
      '사기 의심': 'สงสัยโกง', '주소 확인': 'ตรวจที่อยู่', '주소': 'ที่อยู่', '합배송': 'รวมส่ง',
      '입금·주소 확인': 'ตรวจโอน/ที่อยู่', 'แจ้งโอน': 'จะโอน'
    },
    en: {
      '수동 출고(장부에 주문 없음)': 'manual (not in ledger)', '장부 불일치': 'ledger mismatch',
      '입금 확인': 'payment check', '입금 예정': 'payment promised', '발송 보류': 'ship hold', '붑음 발송': 'combined ship',
      '보류': 'keep', '스레드 없음': 'no chat thread', '주소만(장부에 주문 없음)': 'address only',
      '사기 의심': 'fraud doubt', '주소 확인': 'address check', '주소': 'address', '합배송': 'combined ship',
      '입금·주소 확인': 'payment/address OK'
    }
  };
  function catS(c) {
    var m = CAT_T[LANG];
    return (m && m[String(c || '')]) || c || '';
  }
  function aiAddrNorm(s) {
    return String(s || '').toLowerCase()
      .replace(/\([^)]*\)/g, '')
      .replace(/[\s\-_,.·]/g, '');
  }
  function aiWon(n) {
    if (n === null || n === undefined || n === '' || isNaN(Number(n))) return aiS('none');
    return Number(n).toLocaleString('ko-KR') + aiS('won');
  }

  /* 이 기기 보드의 고객들 — 활성 / 보관함 / 날짜별 마감 기록까지 모아 색인 */
  function aiBoardIndex() {
    var rows = [];
    var byKey = {}, byPhone = {};
    function add(c, where, day) {
      if (!c) return;
      var rec = { c: c, where: where, day: day || '' };
      rows.push(rec);
      var keys = [aiNorm(c.fb), aiNorm(c.name)];
      keys.forEach(function (k) {
        if (k && k.length >= 2 && !byKey[k]) byKey[k] = rec;
      });
      var ph = aiDigits(c.phone);
      if (ph.length >= 9 && !byPhone[ph]) byPhone[ph] = rec;
    }
    try { all().forEach(function (c) { add(c, 'active'); }); } catch (e) {}
    try {
      var hid = hiddenList();
      hid.forEach(function (id) { var v = load(id); if (v && v.id) add(v, 'hidden'); });
    } catch (e) {}
    try {
      (daylogIndex() || []).forEach(function (d) {
        var rec = getDaylog(d);
        if (!rec) return;
        (rec.items || []).forEach(function (it) {
          if (!it) return;
          var dup = it.phone ? byPhone[aiDigits(it.phone)] : null;
          if (dup && (dup.where === 'active' || dup.where === 'hidden')) return;
          add(it, 'daylog', d);
        });
      });
    } catch (e) {}
    return { rows: rows, byKey: byKey, byPhone: byPhone };
  }

  function aiFind(idx, x) {
    if (!idx || !x) return null;
    var ph = aiDigits(x.phone);
    if (ph.length >= 9 && idx.byPhone[ph]) return idx.byPhone[ph];
    var keys = [aiNorm(x.fb), aiNorm(x.name), aiNorm(x.cj_name)];
    for (var i = 0; i < keys.length; i++) {
      var k = keys[i];
      if (k && k.length >= 2 && idx.byKey[k]) return idx.byKey[k];
    }
    return null;
  }

  /* AI 스캔 = 보드에 있는지(활성·보관함·마감) + 주소·금액 차이 */
  function aiCompare() {
    var d = AI.data || {};
    var idx = aiBoardIndex();
    var ship = d.ship || [], noAddr = d.no_addr || [], unpaid = d.unpaid || [], cs = d.cs || [];
    var seen = {};          /* AI 쪽에서 이미 본 보드 id */
    var shipRows = [], diffs = [], aiOnly = [], same = 0;
    function check(x, kind, label) {
      var hit = aiFind(idx, x);
      var row = { x: x, kind: kind, hit: hit, st: hit ? hit.where : 'none', diff: [] };
      if (hit) {
        seen[hit.c.id] = 1;
        var bc = hit.c;
        var aAddr = aiAddrNorm(x.address), bAddr = aiAddrNorm(bc.address);
        if (aAddr && bAddr && aAddr !== bAddr) {
          row.diff.push(aiS('addr_board') + ': ' + (bc.address || '') + ' ≠ AI: ' + (x.address || ''));
        }
        var az = String(x.zip || '').trim(), bz = String(bc.zip || '').trim();
        if (az && bz && az !== bz) row.diff.push(aiS('zip') + ' ' + bz + ' ≠ ' + az);
        var ap = aiDigits(x.phone), bp = aiDigits(bc.phone);
        if (ap.length >= 9 && bp.length >= 9 && ap !== bp) row.diff.push(aiS('phone') + ' ' + (bc.phone || '') + ' ≠ ' + (x.phone || ''));
        var am = Number(x.amount), bm = Number(bc.amount);
        if (isFinite(am) && am > 0 && isFinite(bm) && bm > 0 && am !== bm) {
          row.diff.push(aiS('amt_board') + ' ' + aiWon(bm) + ' ≠ AI ' + aiWon(am));
        }
        if (row.diff.length) diffs.push(row);
      }
      if (kind === 'ship') {
        if (hit) same++; else aiOnly.push(row);
        shipRows.push(row);
      }
      return row;
    }
    ship.forEach(function (x) { check(x, 'ship', x.cj_name || x.fb); });
    noAddr.forEach(function (x) { check(x, 'noaddr', x.fb); });
    unpaid.forEach(function (x) { check(x, 'unpaid', x.fb); });
    cs.forEach(function (x) { check({ fb: x.fb, name: x.name, phone: '' }, 'cs', x.fb || x.name); });
    var active = [];
    try { active = all(); } catch (e) { active = []; }
    var staffOnly = active.filter(function (c) { return !seen[c.id]; });
    return {
      idx: idx, shipRows: shipRows, diffs: diffs, aiOnly: aiOnly,
      staffOnly: staffOnly, same: same, noAddr: noAddr, unpaid: unpaid, cs: cs, ship: ship
    };
  }

  /* ── 그리기 ──────────────────────────────── */
  function aiBadge(text, cls) { return E('span', 'aibdg ' + (cls || 'gray'), text); }
  function aiRowEl(who, sub, right, addr, tags, diff) {
    var row = E('div', 'airow' + (diff && diff.length ? ' miss' : ''));
    var w = E('div', 'w');
    w.appendChild(document.createTextNode(who || '-'));
    if (sub) w.appendChild(E('span', 'fb', ' · ' + sub));
    row.appendChild(w);
    row.appendChild(E('div', 'v', right || ''));
    if (addr) row.appendChild(E('div', 'ad', addr));
    if (tags && tags.length) {
      var t = E('div', 'tags');
      tags.forEach(function (b) { if (b) t.appendChild(b); });
      row.appendChild(t);
    }
    if (diff && diff.length) {
      var dd = E('div', 'diff');
      diff.forEach(function (line, i) {
        if (i) dd.appendChild(document.createElement('br'));
        dd.appendChild(E('b', null, '≠ '));
        dd.appendChild(document.createTextNode(line));
      });
      row.appendChild(dd);
    }
    return row;
  }
  function aiSec(title, sub, cnt, cls, rows, open, unit) {
    var box = E('details', 'aisec');
    if (open !== false) box.open = true;
    var h = E('summary', 'aisec-h ' + (cls || ''));
    h.appendChild(document.createTextNode(title));
    if (cnt !== null && cnt !== undefined) h.appendChild(E('span', 'cnt', aiS(unit || 'cnt', { n: cnt })));
    if (sub) h.appendChild(E('span', 'sub', sub));
    box.appendChild(h);
    if (!rows.length) {
      box.appendChild(E('div', 'aisec-b', aiS('none')));
      return box;
    }
    var body = E('div', 'aisec-b');
    rows.forEach(function (r) { body.appendChild(r); });
    box.appendChild(body);
    return box;
  }

  /* 4단계 카드의 한 줄 (이름 · 금액 · 배지 · 짧은 메모) */
  function aiSR(who, sub, right, badges, note) {
    var row = E('div', 'aisr');
    var w = E('div', 'w');
    w.appendChild(document.createTextNode(who || '-'));
    if (sub) w.appendChild(E('span', 'sub', ' · ' + sub));
    row.appendChild(w);
    row.appendChild(E('div', 'v', right || ''));
    if ((badges && badges.length) || note) {
      var line = E('div', 'n2');
      (badges || []).forEach(function (b) { if (b) line.appendChild(b); });
      if (note) {
        if (line.childNodes.length) line.appendChild(document.createTextNode(' '));
        line.appendChild(document.createTextNode(note));
      }
      row.appendChild(line);
    }
    return row;
  }

  /* 단계 카드 ①~④ */
  function aiStage(num, cls, title, sub, count, unit, rows, moreText, noteText) {
    var box = E('details', 'aistage ' + cls);
    box.open = true;
    var h = E('summary', 'aist-h');
    h.appendChild(E('span', 'aist-n', String(num)));
    var tt = E('span', 'aist-t');
    tt.appendChild(document.createTextNode(title));
    if (sub) tt.appendChild(E('span', 'aist-s', sub));
    h.appendChild(tt);
    var c = E('span', 'aist-c', String(count));
    if (unit) c.appendChild(E('small', null, unit));
    h.appendChild(c);
    box.appendChild(h);
    if (noteText) box.appendChild(E('div', 'aist-note', noteText));
    var body = E('div', 'aist-b');
    if (!rows || !rows.length) body.appendChild(E('div', 'aisec-b', aiS('none')));
    else rows.forEach(function (r) { body.appendChild(r); });
    box.appendChild(body);
    if (moreText) box.appendChild(E('div', 'aist-more', moreText));
    return box;
  }

  function paintAi() {
    if (MODE !== 'ai') return;
    var stages = $('aiStages'), moreBox = $('aiMore'), msg = $('aiMsg'), foot = $('aiFoot');
    if (!stages) return;
    stages.textContent = '';
    if (moreBox) moreBox.textContent = '';

    /* 머리 · 상태 */
    var d = AI.data || {};
    var gen = '';
    if (d.generatedAt) {
      var gd = new Date(d.generatedAt);
      if (!isNaN(gd.getTime())) {
        gen = pad2(gd.getMonth() + 1) + '/' + pad2(gd.getDate()) + ' ' + pad2(gd.getHours()) + ':' + pad2(gd.getMinutes());
      }
    }
    if ($('aiTitle')) $('aiTitle').textContent = aiS('title');
    if ($('aiReload')) $('aiReload').textContent = aiS('reload');
    if ($('aiSub')) {
      $('aiSub').textContent = d.stamp ? aiS('sub', {
        date: d.date || '-', from: (d.window || {}).from || '-', to: (d.window || {}).to || '-', gen: gen || '-'
      }) : '-';
    }
    if (msg) {
      msg.className = 'aip-msg';
      if (AI.loading) msg.textContent = aiS('loading');
      else if (AI.err === 'locked') { msg.classList.add('bad'); msg.textContent = aiS('locked'); }
      else if (AI.err === 'empty') msg.textContent = aiS('empty');
      else if (AI.err === 'fail') { msg.classList.add('bad'); msg.textContent = aiS('fail'); }
      else msg.textContent = '';
    }
    if (!AI.data) return;

    /* 🤖 v29 — 큰 화면 CS 검토 보드 (cs_review) 먼저 */
    try { rvRender(d.cs_review); } catch (e) {}

    var t = d.totals || {};
    var cmp = aiCompare();
    var ship = d.ship || [], noAddr = d.no_addr || [], unpaid = d.unpaid || [],
      csAll = d.cs || [], keep = d.keep_wait || [];

    /* 이 기기 보드 숫자 */
    var list = [], holdList = [], waitList = [], paidN = 0, archN = 0, csBoardN = 0;
    try {
      list = all();
      holdList = list.filter(function (c) { return !!c.hold; });
      waitList = list.filter(function (c) { return !c.approved && !c.hold; });
      paidN = list.filter(function (c) { return c.paid === true; }).length;
      csBoardN = csRecords().filter(function (c) { return c.cs !== 'done'; }).length;
      (daylogIndex() || []).forEach(function (dd) {
        var r = getDaylog(dd);
        if (r) archN += (r.items || []).length;
      });
    } catch (e) {}

    var stBy = {};
    cmp.shipRows.forEach(function (r) { stBy[aiNorm(r.x.fb)] = r.st; });
    function boardBadge(fb) {
      var st = stBy[aiNorm(fb)] || 'none';
      if (st === 'active') return aiBadge(aiS('b_board'), 'ok');
      if (st === 'hidden') return aiBadge(aiS('b_hidden'), 'gray');
      if (st === 'daylog') return aiBadge(aiS('b_daylog'), 'gray');
      return aiBadge(aiS('b_none'), 'no');
    }

    /* ── ① 💬 CS 확인 ─────────────────────────── */
    var csOpen = csAll.filter(function (x) { return x.status !== '확인 완료' && x.type !== 'scam_rule'; });
    csOpen.sort(function (a, b) {
      return (/사기|의심/.test(a.category || '') ? 0 : 1) - (/사기|의심/.test(b.category || '') ? 0 : 1);
    });
    var s1 = [];
    noAddr.forEach(function (x) {
      s1.push(aiSR(x.fb, x.nick, aiWon(x.amount),
        [aiBadge(aiS('b_noaddr'), 'road'), aiBadge(aiS('b_paid'), 'ok')],
        (x.nos || []).join(', ') + ' (' + (x.count || 0) + aiS('items') + ')'));
    });
    csOpen.slice(0, 5).forEach(function (x) {
      s1.push(aiSR(x.name || x.fb, x.at, null,
        [aiBadge(catS(x.category) || aiS('si_cs'), /사기|의심/.test(x.category || '') ? 'no' : 'road')],
        (x.text || x.detail || '').slice(0, 90)));
    });
    var s1all = csOpen.length + noAddr.length;
    stages.appendChild(aiStage(1, 'c1', aiS('si_cs'), aiS('sc_cs'), s1all, aiS('u_items'), s1,
      s1all > s1.length ? aiS('more_n', { n: s1all - s1.length }) : ''));

    /* ── ② 💰 입금 ────────────────────────────── */
    var s2 = [];
    var paidShow = ship.length + noAddr.length;
    if (paidShow) {
      s2.push(aiSR(aiS('pay_ok'), null, String(paidShow) + aiS('u_ppl'),
        [aiBadge(aiS('b_paid'), 'ok')], aiS('pay_ok_note')));
    }
    if (keep.length) {
      keep.slice(0, 3).forEach(function (x) {
        s2.push(aiSR(x.fb, x.tt || x.nick, aiWon(x.amount), [aiBadge(aiS('b_keep'), 'road')],
          (x.nos || []).join(', ') + ' (' + (x.count || 0) + aiS('items') + ')'));
      });
    }
    unpaid.slice(0, 4).forEach(function (x) {
      s2.push(aiSR(x.fb, x.tt || x.nick, aiWon(x.amount), [aiBadge(aiS('b_unpaid2'), 'no')],
        (x.nos || []).join(', ') + ' (' + (x.count || 0) + aiS('items') + ')'));
    });
    stages.appendChild(aiStage(2, 'c2', aiS('si_pay'), aiS('sc_pay', { n: unpaid.length }), unpaid.length + keep.length,
      aiS('u_ppl'), s2, unpaid.length > 4 ? aiS('more_n', { n: unpaid.length - 4 }) : ''));

    /* ── ③ 📦 송장 대상 (합배송 · 보류 · 도로명없음) ───── */
    var s3 = [];
    var noRoadN = 0, boardMiss = 0;
    ship.forEach(function (x) {
      if (x.noroad) noRoadN++;
      if ((stBy[aiNorm(x.fb)] || 'none') === 'none') boardMiss++;
      var bd = [boardBadge(x.fb)];
      if (x.noroad) bd.push(aiBadge(aiS('b_noroad'), 'road'));
      if (x.paid_confirmed) bd.push(aiBadge(aiS('b_paid'), 'ok'));
      s3.push(aiSR(cjName(x), x.fb, aiWon(x.expected_paid || x.amount), bd,
        (x.nos || []).join(', ') + ' (' + (x.count || 0) + aiS('items') + ')'));
    });
    holdList.slice(0, 3).forEach(function (c) {
      s3.push(aiSR(cjName(c), c.fb, aiWon(c.amount), [aiBadge(aiS('b_hold'), 'road')], aiS('hold_note')));
    });
    stages.appendChild(aiStage(3, 'c3', aiS('si_ship'), aiS('sc_ship', { n: noRoadN, h: holdList.length }),
      ship.length + holdList.length, aiS('u_ppl'), s3, '',
      boardMiss ? aiS('note_miss', { n: boardMiss }) : ''));

    /* ── ④ 👀 사장 확인 ────────────────────────── */
    var manualCs = csAll.filter(function (x) { return /수동|불일치|주문 없음|주소만/.test((x.category || '') + ' ' + (x.detail || '')); });
    var s4 = [];
    manualCs.slice(0, 4).forEach(function (x) {
      s4.push(aiSR(x.name || x.fb, x.at, null, [aiBadge(catS(x.category) || aiS('si_owner'), 'ai')],
        (x.detail || x.text || '').slice(0, 90)));
    });
    waitList.slice(0, 3).forEach(function (c) {
      s4.push(aiSR(cjName(c), c.fb, aiWon(c.amount), [aiBadge(aiS('b_wait_owner'), 'gray')], aiS('wait_note')));
    });
    if (cmp.diffs.length) {
      s4.push(aiSR(cmp.diffs[0].x.cj_name || cmp.diffs[0].x.fb, cmp.diffs[0].x.fb, null,
        [aiBadge(aiS('g_diff'), 'no')], cmp.diffs[0].diff[0] || ''));
    }
    var s4all = manualCs.length + waitList.length + (cmp.diffs.length ? 1 : 0);
    stages.appendChild(aiStage(4, 'c4', aiS('si_owner'), aiS('sc_owner'), s4all, aiS('u_items'), s4,
      s4all > s4.length ? aiS('more_n', { n: s4all - s4.length }) : '',
      cmp.staffOnly.length ? aiS('note_staffonly', { n: cmp.staffOnly.length }) : ''));

    /* ── 📦 AI 스캔 상세 / 비교 데이터 (접이식 하나로) ───────── */
    if (moreBox) {
      var acc = E('details', 'aimore');
      var ah = E('summary', null);
      ah.appendChild(document.createTextNode(aiS('more')));
      ah.appendChild(E('span', 'sub', aiS('more_sub')));
      acc.appendChild(ah);
      var body = E('div', 'body');

      /* 비교 수치 */
      body.appendChild(E('div', 'aimh', aiS('m_compare')));
      var grid = E('div', 'aibn');
      function col(cls, title, sub2, rows2) {
        var c = E('div', 'aibn-col ' + cls);
        var h = E('div', 'aibn-h', title);
        h.appendChild(E('span', 'who', sub2));
        c.appendChild(h);
        var rs = E('div', 'aibn-rows');
        rows2.forEach(function (r) {
          var row = E('div', 'aibn-row' + (r.dim ? ' dim' : ''));
          row.appendChild(E('span', null, r.k));
          row.appendChild(E('span', 'n', String(r.n)));
          rs.appendChild(row);
        });
        c.appendChild(rs);
        return c;
      }
      grid.appendChild(col('staff', aiS('staff'), aiS('staffsub'), [
        { k: aiS('s_cs'), n: csBoardN },
        { k: aiS('s_paid'), n: paidN },
        { k: aiS('s_ready'), n: list.filter(function (c) { return !!c.approved && !c.hold; }).length },
        { k: aiS('s_hold'), n: holdList.length },
        { k: aiS('s_wait'), n: waitList.length },
        { k: aiS('s_active'), n: list.length, dim: true },
        { k: aiS('s_arch'), n: archN, dim: true }
      ]));
      grid.appendChild(col('ai', aiS('ai'), aiS('aisub'), [
        { k: aiS('a_cs'), n: csAll.length },
        { k: aiS('a_paid'), n: (t.paid_items || 0) },
        { k: aiS('a_ship'), n: ship.length },
        { k: aiS('a_noroad'), n: noRoadN },
        { k: aiS('a_noaddr'), n: noAddr.length },
        { k: aiS('a_unpaid'), n: unpaid.length },
        { k: aiS('a_csopen'), n: t.cs_open || csOpen.length, dim: true }
      ]));
      var gap = E('div', 'aibn-gap');
      function g(cls, k, n) {
        var s = E('span', 'g ' + cls);
        s.appendChild(document.createTextNode(k + ' '));
        s.appendChild(E('b', null, String(n)));
        return s;
      }
      gap.appendChild(g('same', aiS('g_same'), cmp.same));
      gap.appendChild(g('aionly', aiS('g_aionly'), cmp.aiOnly.length));
      gap.appendChild(g('staffonly', aiS('g_staffonly'), cmp.staffOnly.length));
      gap.appendChild(g('aionly', aiS('g_diff'), cmp.diffs.length));
      grid.appendChild(gap);
      body.appendChild(grid);

      /* 전체 목록 */
      body.appendChild(aiSec(aiS('t_aionly'), aiS('t_aionly_sub'), cmp.aiOnly.length, 'red',
        cmp.aiOnly.map(function (r) {
          return aiRowEl(r.x.cj_name || r.x.fb, r.x.fb, aiWon(r.x.expected_paid || r.x.amount),
            (r.x.item_label || '') + (r.x.address ? ' · ' + r.x.address : ''),
            [aiBadge(aiS('b_none'), 'no'), r.x.noroad ? aiBadge(aiS('b_noroad'), 'road') : null], r.diff);
        }), false));
      body.appendChild(aiSec(aiS('t_staffonly'), aiS('t_staffonly_sub'), cmp.staffOnly.length, 'amber',
        cmp.staffOnly.slice(0, 40).map(function (c) {
          var tags = [];
          if (c.approved && !c.hold) tags.push(aiBadge(aiS('s_ready'), 'ok'));
          else if (c.hold) tags.push(aiBadge(aiS('s_hold'), 'road'));
          else tags.push(aiBadge(aiS('s_wait'), 'gray'));
          if (c.paid === true) tags.push(aiBadge(aiS('b_paid'), 'ok'));
          else if (c.paid === false) tags.push(aiBadge(aiS('s_unpaid'), 'no'));
          return aiRowEl(cjName(c), c.fb, aiWon(c.amount), c.address || '', tags, null);
        }), false));
      body.appendChild(aiSec(aiS('t_diff'), aiS('t_diff_sub'), cmp.diffs.length, 'ai',
        cmp.diffs.map(function (r) {
          var bc = r.hit.c;
          return aiRowEl(r.x.cj_name || r.x.fb, r.x.fb, aiWon(r.x.expected_paid || r.x.amount),
            (bc.address || '') + ' / AI ' + (r.x.address || ''),
            [aiBadge(r.st === 'active' ? aiS('b_board') : (r.st === 'hidden' ? aiS('b_hidden') : aiS('b_daylog')), r.st === 'active' ? 'ok' : 'gray')], r.diff);
        }), false));
      body.appendChild(aiSec(aiS('t_ship'), aiS('t_ship_sub'), ship.length, 'green',
        ship.map(function (x) {
          var tags = [boardBadge(x.fb)];
          if (x.noroad) tags.push(aiBadge(aiS('b_noroad'), 'road'));
          if (x.paid_confirmed) tags.push(aiBadge(aiS('b_paid'), 'ok'));
          return aiRowEl(cjName(x), x.fb, aiWon(x.expected_paid || x.amount),
            (x.item_label || '') + (x.zip ? ' · ' + x.zip : '') + (x.address ? ' · ' + x.address : ''), tags, null);
        }), false));
      body.appendChild(aiSec(aiS('t_noaddr'), aiS('t_noaddr_sub'), noAddr.length, 'amber',
        noAddr.map(function (x) {
          return aiRowEl(x.fb, x.nick, aiWon(x.amount),
            (x.nos || []).join(', ') + ' (' + (x.count || 0) + aiS('items') + ')', [aiBadge(aiS('b_none'), 'no')], null);
        }), false));
      body.appendChild(aiSec(aiS('t_unpaid'), aiS('t_unpaid_sub'), unpaid.length, 'amber',
        unpaid.map(function (x) {
          return aiRowEl(x.fb, x.tt || x.nick, aiWon(x.amount),
            (x.nos || []).join(', ') + ' (' + (x.count || 0) + aiS('items') + ')', null, null);
        }), false));
      body.appendChild(aiSec(aiS('t_cs'), aiS('t_cs_sub'), csAll.length, 'red',
        csAll.map(function (x) {
          var el = E('div', 'aics');
          el.appendChild(E('b', null, (x.name || x.fb || '-') + (x.at ? ' · ' + x.at : '')));
          if (x.category) el.appendChild(E('span', 'cat', ' · ' + catS(x.category)));
          if (x.status) el.appendChild(E('span', 'bad', ' · ' + x.status));
          var txt = (x.detail || x.text || '');
          if (txt) {
            el.appendChild(document.createElement('br'));
            el.appendChild(document.createTextNode(txt.length > 320 ? txt.slice(0, 320) + '…' : txt));
          }
          return el;
        }), false, 'cntitems'));

      /* 원문 (기술 데이터) */
      var jd = E('details', 'aimore');
      var jh = E('summary', null);
      jh.appendChild(document.createTextNode(aiS('more_json')));
      jd.appendChild(jh);
      var jbody = E('div', 'body');
      try {
        jbody.appendChild(E('pre', 'aipre', JSON.stringify(AI.data, null, 1)));
      } catch (e) {
        jbody.appendChild(E('div', 'aisec-b', 'JSON 표시 실패'));
      }
      jd.appendChild(jbody);
      body.appendChild(jd);

      acc.appendChild(body);
      moreBox.appendChild(acc);
    }

    /* 출처 */
    if (foot) {
      foot.innerHTML = '';
      foot.appendChild(E('b', null, aiS('src')));
      foot.appendChild(document.createTextNode(' AI: Firestore '));
      foot.appendChild(E('code', null, 'shops/dream-delivery/ai_dispatch/latest'));
      foot.appendChild(document.createTextNode((gen ? ' (' + gen + ')' : '') + ' · ' + aiS('src_staff') + aiS('src_ro')));
    }
  }

  /* ── 불러오기 ────────────────────────────── */
  function aiLoad(force) {
    if (AI.loading) return;
    if (AI.data && !force) { paintAi(); return; }
    AI.loading = true;
    AI.tried = Date.now();
    AI.err = '';
    if (force) AI.retry = 0;
    paintAi();
    var retryLater = function () {
      if ((AI.retry || 0) >= 2) return;
      AI.retry = (AI.retry || 0) + 1;
      setTimeout(function () { if (MODE === 'ai' && !AI.data) aiLoad(false); }, 1800 * AI.retry);
    };
    var read = (window.DDCloud && window.DDCloud.readDoc) ? window.DDCloud.readDoc(AI_COLL, 'latest') : Promise.resolve(null);
    read.then(function (doc) {
      AI.loading = false;
      if (!doc) {
        AI.err = (window.DDCloud && window.DDCloud.state && window.DDCloud.state() === 'locked') ? 'locked' : 'fail';
        paintAi();
        retryLater();
        return;
      }
      var raw = doc.json || '';
      if (!raw) { AI.err = 'empty'; paintAi(); retryLater(); return; }
      try {
        AI.data = (typeof raw === 'string') ? JSON.parse(raw) : raw;
        AI.at = Date.now();
        AI.err = '';
        /* v34 — AI 테스트 탭 날짜 표기용 (role.js 가 선택 날짜와 비교한다) */
        window.__ddAiDate = String((AI.data && AI.data.date) || '');
        if (typeof window.__ddAiDayRefresh === 'function') { try { window.__ddAiDayRefresh(); } catch (e0) {} }
      } catch (e) {
        AI.err = 'fail';
        AI.data = null;
      }
      paintAi();
    }).catch(function () {
      AI.loading = false;
      AI.err = 'fail';
      paintAi();
      retryLater();
    });
  }

  /* ── 모드 전환 ───────────────────────────── */
  var MODE = 'work';
  function paintActionbar() {
    var ab = $('actionbar');
    if (!ab) return;
    ab.hidden = (MODE !== 'work') || (tab !== 'ship') || !!viewDate;
  }
  function setMode(m, noScroll) {
    MODE = (m === 'ai') ? 'ai' : 'work';
    var w = $('mode-work'), a = $('mode-ai');
    if (w) w.hidden = (MODE !== 'work');
    if (a) a.hidden = (MODE !== 'ai');
    var nav = $('modeTabs');
    if (nav) {
      Array.prototype.forEach.call(nav.children, function (b) {
        var on = b.getAttribute('data-mode') === MODE;
        b.classList.toggle('active', on);
        b.setAttribute('aria-selected', on ? 'true' : 'false');
      });
    }
    paintActionbar();
    if (MODE === 'ai') aiLoad(false);
    if (!noScroll) window.scrollTo(0, 0);
  }
  var __ddSetTab = setTab;
  setTab = function (t) {
    __ddSetTab(t);
    paintActionbar();
    if (MODE === 'ai') setMode('work', true);
  };
  var __ddRenderAllAi = renderAll;
  renderAll = function () {
    __ddRenderAllAi();
    if (MODE === 'ai') {
      paintAi();
      /* 연결이 늦게 붙었거나 잠금을 막 풀었을 때 — 놓친 불러오기를 한 번 더 */
      if (!AI.data && !AI.loading && (Date.now() - (AI.tried || 0) > 2500)) aiLoad(false);
    }
  };

  (function wireMode() {
    var nav = $('modeTabs');
    if (nav) nav.addEventListener('click', function (ev) {
      var b = ev.target.closest('button[data-mode]');
      if (b) setMode(b.getAttribute('data-mode'));
    });
    var rl = $('aiReload');
    if (rl) rl.addEventListener('click', function () { AI.data = null; aiLoad(true); });
  })();

  /* ?tab=owner|add|ship|pay|cs 로 바로 열기 (PC 바로가기·북마크용) */
  (function () {
    try {
      var sp = new URLSearchParams(location.search);
      var q = sp.get('tab');
      if (q && ['main', 'owner', 'add', 'ship', 'pay', 'cs', 'arch'].indexOf(q) >= 0) setTab(q);
      var md = sp.get('mode');
      if (md === 'ai') setMode('ai', true);
    } catch (e) {}
  })();

  /* ═════════════════════════════════════════════════════════════════
     🤖 v29 — AI 테스트 큰 화면: CS 학습·검토 보드 (cs_review)
     · 자료: shops/dream-delivery/ai_dispatch/latest 의 json.cs_review
     · 모든 건을 두 갈래로: 🤖 AI가 직접 대답할 건 / 🚨 사장님 메모(직접 확인)
     · 실제 발송 없음 — 복사 · 페북 열기(새 창) · 검토완료 표시(이 기기만)
     ═════════════════════════════════════════════════════════════════ */
  var RV = { filter: 'all', done: {} };
  try { RV.done = JSON.parse(localStorage.getItem('dd_ai_review_v1') || '{}') || {}; } catch (e) { RV.done = {}; }
  function rvSaveDone() { try { localStorage.setItem('dd_ai_review_v1', JSON.stringify(RV.done)); } catch (e) {} }
  function rvT(o) {
    if (!o) return '';
    if (typeof o === 'string') return o;
    return L3(o.ko || '', o.th || o.ko || '', o.en || o.ko || '');
  }
  function rvDays(it) {
    if (it && it.since) {
      try {
        var p = String(it.since).split('-');
        var d = new Date(Number(p[0]), Number(p[1]) - 1, Number(p[2]));
        var now = new Date();
        var t0 = new Date(now.getFullYear(), now.getMonth(), now.getDate());
        var n = Math.round((t0 - d) / 86400000);
        if (!isNaN(n) && n >= 0) return n;
      } catch (e) {}
    }
    return (it && it.days) || 0;
  }
  function rvChipLabel(k) {
    if (k === 'all') return L3('전체', 'ทั้งหมด', 'All');
    if (k === 'ai') return L3('🤖 AI가 직접 대답할 건', '🤖 AI ตอบเองได้', '🤖 AI can answer');
    if (k === 'owner') return L3('🚨 사장님 메모(직접 확인)', '🚨 บันทึกถึงเจ้าของ', '🚨 Owner memo');
    if (k === 'missed') return L3('👀 직원 놓침(후속 확인 누락)', '👀 พนักงานพลาด (ไม่ติดตาม)', '👀 Staff missed (no follow-up)');
    if (k === 'claim') return L3('🚨 배송사고·사기·클레임', '🚨 ปัญหาจัดส่ง·โกง·เคลม', '🚨 Delivery/fraud/claim');
    if (k === 'done') return L3('✅ 검토완료', '✅ ตรวจแล้ว', '✅ Reviewed');
    return k;
  }
  function rvFlags(it) { return (it && it.flags) || []; }
  function rvMatch(it, f) {
    if (f === 'all') return true;
    if (f === 'ai') return it.branch === 'ai';
    if (f === 'owner') return it.branch === 'owner';
    if (f === 'missed') return rvFlags(it).indexOf('missed') >= 0;
    if (f === 'claim') return !!it.claim || rvFlags(it).indexOf('claim') >= 0;
    if (f === 'done') return !!RV.done[it.id];
    return true;
  }
  function rvFind(id) {
    var items = (AI.data && AI.data.cs_review && AI.data.cs_review.items) || [];
    for (var i = 0; i < items.length; i++) if (items[i].id === id) return items[i];
    return null;
  }
  function rvRender(rev) {
    var host = $('aiCsRev');
    if (!host) return;
    if (!rev || !rev.items || !rev.items.length) { host.hidden = true; host.textContent = ''; return; }
    host.hidden = false;
    host.textContent = '';
    var items = rev.items;
    var counts = { all: items.length, ai: 0, owner: 0, missed: 0, claim: 0, done: 0 };
    items.forEach(function (it) {
      if (it.branch === 'ai') counts.ai++; else if (it.branch === 'owner') counts.owner++;
      if (rvFlags(it).indexOf('missed') >= 0) counts.missed++;
      if (it.claim || rvFlags(it).indexOf('claim') >= 0) counts.claim++;
      if (RV.done[it.id]) counts.done++;
    });

    /* 머리 */
    var head = E('div', 'csrev-head');
    head.appendChild(E('div', 'csrev-eyebrow', '🤖 AI CS REVIEW BOARD'));
    head.appendChild(E('div', 'csrev-title', L3('AI CS 학습·검토 보드', 'บอร์ดตรวจงาน CS ของ AI', 'AI CS review board')));
    head.appendChild(E('div', 'csrev-sub', L3(
      '페북 메신저를 직접 읽고 정리한 결과 · 실제 발송 없음(복사·검토용) · ' + (rev.at ? String(rev.at).slice(0, 16).replace('T', ' ') : ''),
      'อ่านข้อความ Messenger มาแล้วจัดให้ · ไม่มีการส่งจริง (ใช้คัดลอก/ตรวจ)',
      'Read from Messenger · no real sending (copy/review only)')));
    host.appendChild(head);

    /* 요약 칩 */
    var chips = E('div', 'csrev-chips');
    ['all', 'ai', 'owner', 'missed', 'claim', 'done'].forEach(function (k) {
      var b = E('button', 'rvchip' + (k === 'ai' ? ' ai' : (k === 'owner' || k === 'claim' ? ' owner' : '')) + (RV.filter === k ? ' on' : ''));
      b.type = 'button';
      b.setAttribute('data-rv', 'chip');
      b.setAttribute('data-f', k);
      b.appendChild(document.createTextNode(rvChipLabel(k) + ' '));
      b.appendChild(E('b', null, String(counts[k])));
      chips.appendChild(b);
    });
    host.appendChild(chips);

    /* 카드 목록 — 큰 카드 */
    var list = E('div', 'rvlist');
    var shown = 0;
    items.forEach(function (it) {
      if (!rvMatch(it, RV.filter)) return;
      shown++;
      var isOwner = it.branch === 'owner';
      var card = E('article', 'rvcard' + (isOwner ? ' owner' : ' ai') + (RV.done[it.id] ? ' isdone' : ''));

      var top = E('div', 'rv-top');
      var bb = E('span', 'rvbadge ' + (isOwner ? 'owner' : 'ai'), rvT(it.branchLabel) || (isOwner ? L3('🚨 사장님 메모(직접 확인)', '', '') : L3('🤖 AI가 직접 대답할 건', '', '')));
      top.appendChild(bb);
      if (it.typeLabel) top.appendChild(E('span', 'rvbadge type', rvT(it.typeLabel)));
      if (it.flagLabel) top.appendChild(E('span', 'rvbadge claim', rvT(it.flagLabel)));
      if (RV.done[it.id]) top.appendChild(E('span', 'rvbadge done', L3('✅ 검토완료', '✅ ตรวจแล้ว', '✅ Reviewed')));
      top.appendChild(E('span', 'rv-dn', 'D+' + rvDays(it)));
      card.appendChild(top);

      card.appendChild(E('div', 'rv-name', it.fb || ''));
      var ttl = rvT(it.title);
      if (ttl) card.appendChild(E('div', 'rv-title', ttl));
      var sum = rvT(it.summary);
      if (sum) card.appendChild(E('div', 'rv-sum', sum));

      /* 대화 캡처 — 누르면 확대 */
      if (it.capture) {
        var cw = E('div', 'rv-capwrap');
        var img = E('img', 'rv-cap');
        img.src = it.capture;
        img.alt = (it.fb || '') + ' ' + L3('대화 캡처', 'ภาพแชท', 'chat capture');
        img.setAttribute('data-rv', 'zoom');
        img.setAttribute('data-id', it.id);
        cw.appendChild(img);
        cw.appendChild(E('div', 'rv-caphint', L3('🔍 눌러서 크게 보기', '🔍 แตะเพื่อดูขนาดใหญ่', '🔍 Tap to enlarge')));
        card.appendChild(cw);
      }

      /* 마지막 고객 메시지 */
      if (it.lastIn) {
        var last = E('div', 'rv-last');
        last.appendChild(E('div', 'rv-lab', L3('마지막 고객 메시지', 'ข้อความล่าสุดของลูกค้า', 'Last customer message') + (it.lastInAt ? ' · ' + it.lastInAt : '')));
        last.appendChild(E('div', 'rv-th', it.lastIn));
        var ko = L3(it.lastInKo || '', it.lastInKo || '', it.lastInEn || it.lastInKo || '');
        if (ko) last.appendChild(E('div', 'rv-ko', '뜻 · ' + ko));
        card.appendChild(last);
      }

      /* AI 추천 답변 — 태국어 크게 + 한국어 뜻 */
      if (it.reply) {
        var rp = E('div', 'rv-reply');
        rp.appendChild(E('div', 'rv-lab', isOwner
          ? L3('🤖 AI 초안 답변 (태국어) — 사장님 확인 후 사용', '🤖 ร่างคำตอบ (ไทย) — ให้เจ้าของตรวจก่อน', '🤖 AI draft reply (Thai) — owner check first')
          : L3('🤖 AI 추천 답변 (태국어)', '🤖 คำตอบที่ AI แนะนำ (ไทย)', '🤖 AI suggested reply (Thai)')));
        rp.appendChild(E('div', 'rv-thbig', it.reply.th || ''));
        rp.appendChild(E('div', 'rv-lab', L3('🇰🇷 한국어 뜻', '🇰🇷 ความหมายภาษาเกาหลี', '🇰🇷 Korean meaning')));
        rp.appendChild(E('div', 'rv-kobig', it.reply.ko || ''));
        var en = it.reply.en || '';
        if (en && LANG === 'en') rp.appendChild(E('div', 'rv-kobig', en));
        card.appendChild(rp);
      }

      /* 버튼 — 복사 · 페북 열기 · 검토완료 */
      var btns = E('div', 'rv-btns');
      if (it.reply && it.reply.th) {
        var bc = E('button', 'rvbtn primary', L3('📋 답변 복사', '📋 คัดลอกคำตอบ', '📋 Copy reply'));
        bc.type = 'button'; bc.setAttribute('data-rv', 'copy'); bc.setAttribute('data-id', it.id);
        btns.appendChild(bc);
      }
      var bo = E('button', 'rvbtn', L3('💬 페북 열기', '💬 เปิด Facebook', '💬 Open Facebook'));
      bo.type = 'button'; bo.setAttribute('data-rv', 'openfb'); bo.setAttribute('data-id', it.id);
      btns.appendChild(bo);
      var bd = E('button', 'rvbtn' + (RV.done[it.id] ? ' ok' : ''), RV.done[it.id]
        ? L3('↩️ 검토완료 취소', '↩️ ยกเลิกว่าตรวจแล้ว', '↩️ Undo reviewed')
        : L3('✅ 검토완료', '✅ ตรวจแล้ว', '✅ Mark reviewed'));
      bd.type = 'button'; bd.setAttribute('data-rv', 'done'); bd.setAttribute('data-id', it.id);
      btns.appendChild(bd);
      card.appendChild(btns);

      /* 사장님 메모 */
      if (it.memo) {
        var mm = E('div', 'rv-memo');
        mm.appendChild(E('div', 'rv-lab', L3('📝 사장님 확인 메모', '📝 บันทึกถึงเจ้าของ', '📝 Owner memo')));
        mm.appendChild(E('div', 'rv-kobig', rvT(it.memo)));
        if (it.points && it.points.length) {
          var ul = E('ul');
          it.points.forEach(function (p) { ul.appendChild(E('li', null, p)); });
          mm.appendChild(ul);
        }
        card.appendChild(mm);
      }
      list.appendChild(card);
    });
    host.appendChild(list);
    if (!shown) host.appendChild(E('div', 'rv-foot', L3('이 칩에 해당하는 건이 없어요.', 'ไม่มีการสนทนาที่ตรงกับตัวกรองนี้', 'Nothing matches this filter.')));
    host.appendChild(E('div', 'rv-foot', L3(
      '자료: Firestore `shops/dream-delivery/ai_dispatch/latest` · cs_review · 읽기 전용(검토완료 표시는 이 기기에만 저장) · 실제 메시지 발송 없음',
      'ข้อมูล: Firestore `shops/dream-delivery/ai_dispatch/latest` · cs_review · อ่านเท่านั้น (สถานะตรวจเก็บในเครื่องนี้) · ไม่มีการส่งข้อความจริง',
      'Source: Firestore `shops/dream-delivery/ai_dispatch/latest` · cs_review · read-only (review state saved on this device) · no real message is sent')));
  }

  (function wireRv() {
    var host = $('aiCsRev');
    if (!host) return;
    host.addEventListener('click', function (ev) {
      var el = ev.target.closest ? ev.target.closest('[data-rv]') : null;
      if (!el) return;
      var act = el.getAttribute('data-rv');
      var id = el.getAttribute('data-id');
      if (act === 'chip') {
        RV.filter = el.getAttribute('data-f') || 'all';
        rvRender(AI.data && AI.data.cs_review);
        return;
      }
      var it = rvFind(id);
      if (!it) return;
      if (act === 'zoom') {
        openZoom(it.capture, (it.fb || '') + ' · ' + rvT(it.title));
      } else if (act === 'copy') {
        var txt = (it.reply && it.reply.th) || '';
        var cp = window.__ddCopyText || function (t) {
          try { if (navigator.clipboard && navigator.clipboard.writeText) return navigator.clipboard.writeText(t).then(function () { return true; }, function () { return false; }); } catch (e) {}
          return Promise.resolve(false);
        };
        cp(txt).then(function (ok) {
          toast(ok ? L3('📋 태국어 답변을 복사했어요', '📋 คัดลอกคำตอบภาษาไทยแล้ว', '📋 Thai reply copied') : L3('복사가 막혔어요 — 길게 눌러 복사해 주세요', 'คัดลอกไม่ได้ — แตะค้างเพื่อคัดลอก', 'Copy blocked — long-press to copy'));
        });
      } else if (act === 'openfb') {
        var url = window.__ddFbUrl ? window.__ddFbUrl({ threadId: it.threadId }) : ('https://business.facebook.com/latest/inbox/all?asset_id=314307355090791' + (it.threadId ? '&selected_item_id=' + encodeURIComponent(it.threadId) : ''));
        if (window.__ddOpenUrl) window.__ddOpenUrl(url);
        else { try { window.open(url, '_blank', 'noopener'); } catch (e) {} }
      } else if (act === 'done') {
        if (RV.done[it.id]) delete RV.done[it.id]; else RV.done[it.id] = 1;
        rvSaveDone();
        rvRender(AI.data && AI.data.cs_review);
      }
    });
  })();

  wire();
