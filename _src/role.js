/* ═══════════════════════════════════════════════════════════════════════════
   Dream Delivery · 직원용(1515) · 사장님용(3535) 화면 (2026-12-16 · 지원님 컨펌 #16333)
   ───────────────────────────────────────────────────────────────────────────
   · 이 파일은 앱 본체(IIFE) 안쪽에서 실행됩니다 — 저장·조회 함수(all/save/photoList …)와
     CJ 송장 엑셀(exportCj) · 날짜별 마감(saveDaylog) · 행안부 찾기(jusoOpen)를 그대로 씁니다.
   · 비밀번호로 역할이 갈립니다 (cloud.js):
       1515 → 직원용 : CS 확인 · 킵 요청 · 발송 요청 3보드 + 택배 정보 넣기 + 아래 버튼 2개
       3535 → 사장님용 : 실제 작업(사장 확인 검수 · CS · 입금 · 보관함) / AI 테스트 / 설정
   · 데이터는 새로 만들지 않습니다. 기존 Firestore 고객 문서(fbcs_item_*) 모양 그대로:
       사장 확인 = 아직 사장이 확인하지 않은 건 (!hold && !ownerAt)
       송장 대상 = 사장이 확인한 건 (approved && !hold && ownerAt)
       직원이 '송장 대상'을 누르면 approved=true, ownerAt=null 로 두어 **사장 확인에는 그대로 남습니다**
       (검수는 사장 몫 — 지원님 지시 "내가 사장이고 다른점은 일단 택배 검수 하는거").
       예전 데이터(ownerAt 없이 approved=true)는 사장 확인을 마친 것으로 봅니다.
   ═══════════════════════════════════════════════════════════════════════════ */
(function () {
  'use strict';

  /* ── 글자 (한국어 · ไทย · English) ─────────────────────────── */
  var D = {
    ko: {
      role_staff: '직원', role_owner: '사장님', today: '오늘',
      b_cs: 'CS 확인', b_keep: '킵 요청', b_ship: '발송 요청',
      l_cs: '💬 CS 확인', l_keep: '📦 킵 요청 고객', l_ship: '🚚 발송 요청 고객',
      people: '명', tap_hint: '카드를 누르면 전체 내용',
      k_msg: '💬 고객 메시지', k_ai: '🤖 AI 정리', k_auto: '자동 정리',
      k_sum: '요약', k_pay: '입금', k_addr: '주소', k_hold: '보류', k_read: '판독',
      v_paid: '입금 확인', v_unpaid: '미입금', v_check: '확인 필요', v_none: '없음',
      v_hold: '합배송 보류', v_ready: '송장 바로 접수 가능',
      hint_staff: '답장 안 한 손님은 모두 💬 CS 확인에 모여 있어요',
      hint_owner: '보드를 누르면 손님이 열려요 · 답장은 피클에게 시킬 수 있어요',
      note_cs: '답장을 안 한 손님은 모두 여기로 모았어요',
      reply_t: '📋 추천 답장', reply_th: '태국어', reply_ko: '한국어', reply_edit: '✏️ 수정',
      b_copy: '추천 답장 복사', b_copy_done: '복사됨 ✓', b_fb: '페북 채팅 열기', b_pkl: '피클 답변 시키기',
      pkl_note: '복사했어요 — 피클 채팅에 붙여넣고 보내면 이 답장을 다듬어 줘요.',
      copy_ok: '태국어 답장을 복사했어요', copy_bad: '복사하지 못했어요 — 답장을 길게 눌러 복사해 주세요',
      fb_open: '페북 채팅을 열었어요', fb_none: '이 손님의 대화방 번호가 없어 페이지 인박스로 열어요',
      btn_reply_done: '✅ 답장 완료', btn_keep: '📦 킵 요청',
      btn_unkeep: '✅ 킵 해제', btn_keep_more: '📦 계속 킵',
      btn_ship_ok: '✅ 송장 대상', btn_hold: '📦 보류',
      box_title: '✍️ 택배 정보 넣기', box_one: '한 명씩',
      fb_ph: '페이스북 아이디',
      paste_t: '주소 사진 · 글 붙여넣기', paste_s: '눌러서 사진 고르기 · 길게 눌러 붙여넣기',
      raw_ph: '고객이 준 주소 글을 여기에 붙여넣기 (이름 · 전화 · 주소)',
      slip: '＋ 입금 캡처 (선택)', add: '보드에 추가',
      bar_done: '✅ 오늘 송장 등록 완료', bar_excel: '🤖 AI 엑셀 만들기',
      m_pack: '아침 포장', m_pack_s: '발송 · 킵요청 보드',
      m_work: '🏢 실제 작업', m_work_s: '사장 확인 · 송장', m_ai: '🤖 AI 테스트', m_ai_s: '직원 보드와 비교',
      /* ── v34 (2026-12-24): 사장 3축 · 모든 탭 날짜 표기·날짜별 정리 · [보류] 1탭 + 한 줄 메모 · 익일 정리 ── */
      ax_pack: '택배포장', ax_review: '사장주소확인', ax_cs: 'CS 확인',
      ax_pack_today: '오늘 {n}명', ax_people: '명', ax_review_s: '확인 {n}건', ax_archive_s: '보관 {n}명',
      ax_wrong: '오배송 {n}', ax_pay: '오입금 {n}', ax_cs_none: '중요 CS 없음',
      seg_review: '👀 사장 확인', seg_ship: '🚚 발송 요청', seg_keep: '📦 보류', seg_pay: '💰 입금',
      day_warn: '⚠️ 확인 필요 {n}', day_note: '📅 날짜별 · 이전은 달력·보관함',
      legend_warn: '⚠️ 빨간 경고 = 미입금 · 중복 · 지번 · 주소 불확실',
      day_pack_only_t: '이 날짜 것만 (이월 없음)', day_pack_list_t: '그날 포장 분류표', day_pack_arch_t: '그날 보내기 보관본',
      day_cs_head: '📅 {d} 기준 · 중요 CS만 (오배송 · 오입금)', day_cs_keep: '오배송 · 오입금은 해결될 때까지 매일 남아요',
      day_cs_gen: '일반 CS {n} → 내일 정리', day_cs_gen0: '일반 CS → 내일 정리',
      rev_arch_head: '📅 {d} 보관본 · {n}명', rev_arch_note: '지난 날짜 보관본(읽기 전용) · 오늘 것으로 돌아가려면 [오늘]',
      own_ok_btn: '✅ 확인 처리', own_hold_btn: '⏸ 보류', own_edit_btn: '✏️ 수정', own_del_btn: '🗑️ 삭제', p_side_src: '사진',
      hold1_toast: '⏸ 보류 처리됨 · 되돌리기', hold1_done: '⏸ {n}님 보류 처리됨',
      hold1_memo_ph: '한 줄 메모 (선택) — 비워도 그대로 넘어가요', hold1_undo: '되돌리기',
      hold1_undone: '↩️ 보류를 되돌렸어요', hold1_memo_saved: '📝 메모를 저장했어요', undo_hold_t: '방금 보류한',
      cs_imp_wrong: '오배송', cs_imp_pay: '오입금', cs_imp_legend: '중요 CS만 · 오배송 · 오입금',
      cs_imp_empty_t: '중요 CS(오배송 · 오입금)가 없어요', cs_imp_empty_s: '일반/처리완료 CS는 내일 아침 정리돼요',
      cs_imp_held: '⏸️ 보류중', cs_imp_done_btn: '✅ 확인 완료', cs_imp_hold_btn: '⏸ 보류',
      cs_imp_back: '↩️ 보류 해제', cs_imp_backed: '↩️ 보류를 풀고 다시 올렸어요', cs_imp_done_toast: '✅ {n}님 확인 완료',
      cs_imp_past: '지난 날짜에는 그날 CS 기록이 보관되지 않아요 — 오배송 · 오입금 중요 CS만 남아요',
      nextday_t: '🌙 내일 아침 자동 정리', nextday_keep: '남김', nextday_clear: '화면 비움',
      nextday_rule: '남김: 오배송 · 오입금 | 화면 비움: 일반 송장 · 킵 요청 · 일반/처리완료 CS (보관함에 백업 후)',
      nextday_keepnote: '🏷 킵 요청은 CS로 만들지 않아요 — 분류표의 작은 배지로만 표시',
      p30_undated: '🗂 날짜 없는 이전 AI 태그 {n}건은 보관(미분류)으로 분리 — 이 날짜 화면에 섞지 않았어요',
      p30_day_empty: '{d}에 등록된 포장 건이 없어요',
      p30_prev_left: '📅 이전 날짜 미처리 {n}명 — 📅 달력에서 그 날짜를 고르면 보여요',
      ai_day_head: '📅 {d} 기준', ai_day_none: '📅 {d}에는 AI 테스트 자료가 없어요 · 마지막 AI 자료 {a}',
      ai_day_go: '그 날짜로 이동', ai_day_src: 'AI 테스트 자료 날짜 {a}',
      /* ── v31 (2026-12-23): 상단 🔒 잠금 / 🔑 사장님 1탭 전환 (드림 정산과 같은 UX) ── */
      rb_owner: '🔓 <b>사장님 모드</b> — 택배 최종 확인 · 송장 승인',
      rb_staff: '🔒 <b>직원 모드</b> — 📦 아침 포장 · CS · 발송 요청',
      rb_lock: '🔒 잠금', rb_ownerbtn: '🔑 사장님',
      rb_lock_aria: '직원 모드로 잠그기', rb_owner_aria: '사장님 비밀번호 넣고 사장님 모드로',
      rb_gate_sub: '사장님 비밀번호 4자리',
      rb_to_staff: '🔒 직원 모드로 바꿨어요', rb_to_owner: '🔓 사장님 모드 — 택배 최종 확인(검수) 가능',
      c_review: '사장 확인 대기', c_ship: '송장 대상', c_pay: '입금 미확인',
      sec_review: '👀 사장 확인', sec_right: '원본 ↔ 송장 주소',
      p_src: '📄 고객이 보낸 원본', p_dst: '✅ 송장에 들어갈 주소',      f_name: '받는분', f_addr: '도로명', f_zip: '우편번호', f_phone: '전화', f_msg: '요청사항',
      a_ok: '✅ 확인 — 송장으로 보내기', a_edit: '✏️ 수정', a_hold: '📦 합배송 보류',
      a_del: '🗑️ 삭제', del_arm: '한 번 더 누르면 지워요',
      s_cs: '💬 CS', s_pay: '💰 입금', s_arch: '📂 보관함',
      bar_cj: '📥 엑셀파일생성+공유', bar_close: '🌙 오늘 마감',
      tag_new: '새로 등록', tag_staff: '직원 확인', tag_auto: '자동 변환', tag_ai: 'AI 판독',
      cs_todo: '답장 필요', cs_doing: '처리중', cs_done: '해결',
      e_save: '저장', e_cancel: '취소',
      e_ai: '🤖 AI 주소 읽기', e_ai_again: '🤖 AI 다시 읽기', e_ai_sub: '설정에 OpenAI 키가 있을 때',
      e_juso: '🔍 행안부에서 찾기', e_paste_ph: '(우편번호) 도로명주소 붙여넣기', e_apply: '적용',
      ed_name: '받는분', ed_addr: '도로명 · 상세주소', ed_zip: '우편번호', ed_phone: '전화', ed_msg: '요청사항',
      arch_title: '📂 날짜별 송장 보관함', arch_n: '건', arch_restore: '↩️ 이 날 복구',
      arch_arm: '한 번 더 누르면 복구', arch_empty: '저장된 송장이 없어요',
      empty_cs: '지금 확인할 CS가 없어요', empty_keep: '킵 요청이 없어요', empty_ship: '발송 요청이 없어요',
      empty_pay: '입금 확인할 건이 없어요', lock: '잠금 (비밀번호 다시 넣기)', gear: '설정',
      /* ── v30 (2026-12-23): 📦 아침 포장 통합 보드 ── */
      p30_tab_pack: '아침 포장', p30_tab_cs: 'CS', p30_tab_ship: '발송 요청', p30_tab_input: '택배 입력',
      p30_sum: '아침 포장 <b>{n}</b>명 · 상품 <b>{m}</b>개 · 총 <b class="won">{w}</b>원',
      p30_f_all: '전체', p30_f_done: '🤖 AI 체크완료', p30_f_warn: '⚠️ 확인필요',
      p30_f_ship: '📦 발송요청', p30_f_cs: '💬 CS필요',
      p30_guide: '직원 택배 입력란은 <b>별도 탭 유지</b> · 발송요청 건 택배정보 <b>AI 자동 수집</b>',
      p30_cnt: '<b>총</b> {n}개', p30_won: '원', p30_src_tt: '틱톡', p30_src_fb: '페이스북',
      p30_ai_head: '🤖 AI 큰 체크', p30_ai_sub: '아침 8시 자동 · 눌러서 바꿔요',
      p30_pay_on: '✅ 입금확인', p30_pay_off: '⚠️ 입금확인필요',
      p30_pay_on_s: 'AI 입금완료', p30_pay_off_s: 'AI 입금 확인 필요',
      p30_ship_t: '📦 발송요청', p30_ship_on_s: 'AI 발송요청', p30_ship_off_s: '킵요청 · 발송 보류',
      p30_cs_t: '💬 CS필요', p30_cs_on_s: 'AI 확인 필요', p30_cs_off_s: '없음',
      p30_st_paid: '🤖 AI 입금완료', p30_st_need: '⚠️ 입금확인필요',
      p30_fee: '상품 <b>{a}</b>원 + 택배비 <b>{b}</b>원', p30_fee_free: '상품 <b>{a}</b>원 + 택배비 <b>무료</b>',
      p30_pack: '✅ 포장완료', p30_packed: '✅ 포장완료됨', p30_keep: '📦 킵',
      p30_wm_ship: '발송', p30_wm_keep: '킵요청',
      p30_foot: '아침 8시 <b>AI가 미리 체크</b>해 둔 카드예요 · 직원은 큰 체크를 눌러서 고치고 <b>✅ 포장완료</b> / <b>📦 킵</b>만 누르면 돼요',
      p30_empty: '이 필터에 맞는 고객이 없어요', p30_none: '오늘 포장할 고객이 없어요',
      p30_loading: '드림 정산 고객 분류표를 불러오는 중…',
      p30_err: '드림 정산 고객 분류표를 불러오지 못했어요 — 연결을 확인해 주세요',
      p30_reload: '🔄 다시 불러오기',
      /* ── v32 (2026-12-23): 📦 아침 포장 🖨️ A4 출력 · 공유 ── */
      bar_a4: '🖨️ A4 출력 · 공유',
      a4_title: '아침 포장 목록', a4_bundle: '묶음 {i}/{n}', a4_cap: '묶음 {i}/{n} · {d}',
      a4_today: '오늘 ({d})', a4_printed: '출력 {t}',
      a4_sum: '고객 {n}명 · 상품 {m}건 · 📦 발송 {s} · 📦 킵요청 {k} · ⚠️ 입금확인필요 {u} · 합계 {w}원',
      a4_h_cust: '고객', a4_h_no: '상품번호', a4_h_sum: '합계', a4_h_pay: '입금', a4_h_st: '발송/킵요청',
      a4_paid: '입금확인', a4_unpaid: '미입금', a4_st_ship: '📦 발송', a4_st_keep: '📦 킵요청',
      a4_tot: '합계 ({n}명 · {i}/{p} 묶음)', a4_all: '전체 {n}명 {w}원',
      a4_brand: '드림스튜디오빈티지 · TikTok @dreamstudiovtg20',
      a4_save: '📥 PNG 저장·공유', a4_print: '🖨️ 인쇄 (PC)',
      a4_saved: '📥 A4 묶음 {n}장을 PNG로 저장했어요', a4_printing: '🖨️ 인쇄 화면을 열었어요',
      a4_loading: '아침 포장 목록을 불러오는 중…', a4_empty: '오늘 포장할 고객이 없어요',
      day_n: '일째', back: '← 돌아가기', no_name: '(이름 없음)', no_addr: '주소 없음',
      amount_ph: '금액', photo_n: '장', src_photo: '주소 사진', big_photo: '크게 보기',
      box_n: '박스', q_more: '더 보기',
      /* 🚨 반송 · 교환 · 오배송 · 수거 — 💬 CS 확인 큰 팝업 (2026-12-16 v20) */
      r_title: '🚨 반송 · 교환 · 오배송 · 수거',
      r_sub: '반송·교환·오배송·수거 <b>{n}건</b> · 오늘도 그대로',
      r_keep: '<b>해결됨</b> 누르기 전까지 <b>매일</b> 그대로 남아요 · 경과일 <b>D+</b> 표시',
      r_all: '전체', r_hot: '중요', r_old: '{d}부터', r_reply_wait: '답장 대기',
      r_sec_hot: '중요 · 먼저 처리', r_sec_norm: '보통',
      r_sec_hot_r: '매일 위에 고정', r_sec_norm_r: '해결되면 사라져요',
      r_return: '반송', r_change: '교환', r_wrong: '오배송', r_pickup: '수거·배송확인',
      r_return_s: '주소오타·부재 → 재발송', r_change_s: '사이즈·색 교환',
      r_wrong_s: '다른 집·분실', r_pickup_s: '기사 미수거·지연',
      r_reg_open: '＋ 새로 등록 · 사진 · 메모', r_reg_type: '유형은 위에서 고른 걸로',
      r_reg_fb: '＋ 페북 이름', r_reg_memo: '메모 1줄 — 예: 3번 박스 · 기사님 안 오심',
      r_reg_photo: '사진', r_reg_add: '등록',
      r_fb: '💬 페북 채팅', r_resend: '📦 재발송 송장 넣기', r_resend_done: '📦 재발송 송장 넣음',
      r_done: '✅ 해결됨', r_note: '해결됨 누르기 전까지 매일 이 자리에 남아요',
      r_claim: '택배사 클레임', r_claim_ph: '예: CJ 1588-1255 수거 재독촉',
      r_claim_ok: '클레임 메모를 저장했어요',
      r_day: '일째',
      r_empty: '아직 등록된 반송·교환·오배송·수거 건이 없어요',
      r_empty_f: '이 유형은 지금 없어요',
      r_reg_need: '사진이나 페북 이름, 메모를 넣어 주세요',
      r_reg_ok: '✅ 반송 보드에 등록했어요',
      r_done_ok: '✅ 해결됨으로 옮겼어요',
      r_undo_ok: '↩️ 다시 목록으로 되돌렸어요',
      r_resend_ok: '📦 재발송 송장 대상에 넣었어요 — 👀 사장 확인에서 검수해요',
      r_resend_already: '이미 재발송 송장에 넣은 건이에요',
      r_help: '📖 문제 해결법 · CJ 반품/배송 조회 보기',
      r_help_cj_t: 'CJ 배송 · 반품 조회',
      r_help_cj_p: '송장번호를 복사해 CJ대한통운 조회에서 바로 확인해요.',
      r_help_ret_t: '반송 처리',
      r_help_ret_p: '새 주소를 고객에게 다시 확인 → 받는분·연락처 고친 뒤 재발송 송장을 넣어요.',
      r_help_pick_t: '기사 미수거',
      r_help_pick_p: '수거요청 D+2 가 넘으면 CJ 고객센터 1588-1255 로 수거 재독촉 전화를 넣어요.',
      r_help_wrong_t: '오배송 · 교환',
      r_help_wrong_p: '고객 사진을 먼저 확보 → 회수 접수 → 재발송 또는 택배사 보상(클레임)으로 마감해요.',
      r_help_claim_b: '💰 클레임 메모에 남기기',
      r_done_list: '✅ 해결됨 {n}건', r_undo: '↩️ 되돌리기',
      r_st_return: '반송도착|재확인중|재발송 대기|완료',
      r_st_change: '교환접수|상품도착|재발송',
      r_st_wrong: '오배송확인|회수접수|재발송',
      r_st_pickup: '수거요청|수거완료|재발송',
      /* ── v21 (2026-12-17): 검색 · 📁 주소 보관함 · 💬 CS 통합 탭 · 🚚 선택 송장 · AI 배지 ── */
      q_ph: '페북 닉네임 · 이름 · 전화',
      q_none: '찾는 손님이 없어요',
      arch_btn: '📁 주소 보관함',
      arch_t: '📁 주소 보관함',
      arch_s: '지난 발송 주소를 기억만 해 둬요 · 오늘 목록에는 다시 안 올라와요',
      arch_today: '오늘',
      arch_memo: '기억용',
      arch_empty: '아직 보관한 주소가 없어요',
      /* ── v24 (2026-12-18): 사장님(3535) 전용 — 엑셀생성+공유 · 확인건 보관 · 📂 주소 보관함 · 사장 확인 카드 ── */
      arch_savebtn: '💾 확인건 보관', arch_save_toast: '💾 확인건 {n}건을 {d} 보관함에 보관했어요',
      arch_save_none: '보관할 확인건이 없어요',
      arch_own_t: '📂 주소 보관함',
      arch_orig_ai: '📄 원본 · 🤖 AI 분석', arch_view: '보기 ▾', arch_hide: '접기 ▴',
      arch_orig: '📄 원본', arch_ai: '🤖 AI 분석', arch_ai_done: '완료', arch_no_raw: '원본 글이 없어요',
      arch_pick: '선택', arch_total: '총 {n}건', arch_dn: '{n}건', arch_paren: ' ({n}건)',
      arch_rest_btn: '↩️ 복구', arch_xlsx_btn: '📥 CJ 송장엑셀+공유',
      arch_rest_ok: '↩️ {n}건을 보드로 복구했어요', arch_rest_need: '복구할 건을 먼저 체크해 주세요',
      arch_xlsx_need: '송장으로 만들 건을 먼저 체크해 주세요',
      arch_xlsx: '📥 다시 엑셀생성공유',
      arch_xlsx_note: '이 날 보관한 송장 그대로 엑셀을 다시 만들어 공유해요',
      rev_ok_btn: '✅ 확인 처리',
      /* ── v25 (2026-12-18): 📦 합배송 보류 대신 ↩️ 복구 · 🗑️ 삭제 (사장님 보드 카드 통일) ── */
      a_undo: '↩️ 복구', undo_none: '되돌릴 것이 없어요', undo_ok: '↩️ 되돌렸어요',
      undo_del_ok: '↩️ 다시 보드에 올렸어요', undo_del_t: '방금 지운', undo_del_btn: '↩️ 복구',
      undo_ok_t: '방금 확인 처리한', undo_keep_t: '방금 킵 해제한', undo_pay_t: '방금 입금 확인한',
      undo_off: '이 카드에는 되돌릴 이력이 없어요',
      del_ok_owner: '🗑️ 지웠어요 — 위 ↩️ 복구로 되살릴 수 있어요', del_ok_staff: '🗑️ 지웠어요 — 위 ↩️ 복구로 되살릴 수 있어요',
      cs_t_reply: '답장 대기',
      cs_t_ret: '반송·교환', cs_t_ret_full: '반송·교환·오배송·수거',
      cs_t_all: '전체',
      cs_title: '💬 CS 확인',
      cs_sub: '답장 대기 <b>{a}</b> · 보류 <b class="h">{h}</b> · 반송·교환 <b class="r">{b}</b> · 오늘도 그대로',
      cs_hint: '탭 한 번으로 바꿔요 — 답장·반송·교환·오배송·수거를 한 화면에서 끝내요',
      cs_sec_reply: '답장 대기',
      ship_t: '오늘 저장한 송장',
      ship_sub: 'AI 판독 {a} · 새로 등록 {b}',
      ship_warn: '⚠️ 확인 필요 {n}',
      ship_n: '{n}건',
      sel_all: '전체 선택',
      sel_cnt: '{a}/{b} 선택',
      sel_note: '체크한 {n}건만 송장 엑셀로 나가요',
      xsel: '📥 선택한 {n}건 CJ 송장 엑셀 만들기',
      xsel_none: '송장으로 보낼 손님을 먼저 체크해 주세요',
      xsel_arch: '내려받으면 그 건은 오늘 보관함으로 넘어가요',
      xsel_wait: '사장님/피클 검수 완료된 건만 뽑을 수 있어요',
      xsel_gate: '검수 완료 {m}건만 나가고 검수 전 {n}건은 빠져요',
      xsel_done: '📄 {n}건 CJ 송장 엑셀을 만들었어요',
      own_ok: '✅ 사장 확인',
      own_pkl: '✅ 피클 검수',
      own_wait: '⏳ 검수 전',
      ai_done: '✅ AI 분석 완료',
      chk_done: '✅ 검수 완료',
      w_prov: "⚠️ 시·도 누락 — '{p}'로 채움",
      w_typo: '⚠️ 오타 보정 · {a} → {b}',
      w_dup: '⚠️ 중복 의심 · 기존 {n}와 같은 번호',
      w_dup2: '⚠️ 중복 의심 · 같은 주소',
      w_photo: '⚠️ 사진 흐림 · 주소 불명확',
      w_addr: '⚠️ 주소 불명확 — 사진·글 확인',
      w_need: '확인 필요',
      ai_run: '🤖 AI 1차 분석 중…',
      ai_ok: '🤖 AI 1차 분석 완료 — 카드 배지를 확인해 주세요',
      ai_skip: '키가 없어 AI 분석은 건너뛰고 검사만 했어요'      ,
      /* ── v27 (2026-12-21): 큰화면 CS 확인 보드 — 1명씩 크게 · 대화 캡처 · 보류/확인 ── */
      cs_t_wait: '답장 대기', cs_t_hold: '보류', cs_t_done: '확인완료',
      csx_prev: '이전 손님', csx_next: '다음 손님',
      csx_prog: '<b>{i}</b> / {n}명<span class="sd">·</span><em class="{cls}">{w}</em>',
      csx_unit_wait: '답장 대기 {n}건', csx_unit_hold: '보류 {n}건', csx_unit_done: '확인 완료 {n}건',
      csx_plat: '페북',
      csx_b_wait: '🔴 답장 대기', csx_b_hold: '⏸️ 보류중', csx_b_done: '✅ 확인 완료',
      csx_last: '🕐 {t}', csx_dplus: 'D+{n}',
      csx_cs_lab: '💬 CS 내용',
      csx_hold_lab: '⏸️ 보류 사유', csx_hold_at: '{t} 보류',
      csx_cap_lab: '📷 페북 메신저 대화 캡처', csx_zoom_full: '전체 크게 보기 ⤢',
      csx_zoom_hint: '🔍 눌러서 전체 크게 보기', csx_cap_n: '전체 {n}장', csx_cap_page: '{i} / {n}',
      csx_cap_none_t: '대화 캡처가 아직 없어요', csx_cap_none_s: '페북 채팅을 열어 내용을 확인해요',
      csx_cap_alt: '페북 대화 캡처', csx_zoom_aria: '대화 캡처 전체 크게 보기',
      csx_z_title: '{n} · 페북 대화 캡처',
      csx_b_fb: '💬 페북 채팅 열기', csx_b_copy: '📋 추천 답장 복사',
      csx_btn_hold: '⏸️ 보류', csx_btn_done: '✅ 확인 완료', csx_btn_back: '↩️ 대기로',
      csx_hs_t: '⏸️ 보류로 둘까요?', csx_hs_s: '손님: {n} · 아침에 다시 볼 건은 보류로 모아 둬요',
      csx_hs_c1: '손님 답장 대기', csx_hs_c2: '사장님 확인 후', csx_hs_c3: '입금 확인 후', csx_hs_c4: '내일 다시',
      csx_hs_memo: '보류 사유 한 줄 (선택)', csx_hs_cancel: '취소', csx_hs_ok: '⏸️ 보류하기',
      csx_empty_wait_t: '🎉 답장 대기 CS를 다 처리했어요', csx_empty_wait_s: '보류 탭에서 다시 볼 수 있어요',
      csx_empty_hold_t: '⏸️ 보류한 CS가 없어요', csx_empty_hold_s: '손님 답장을 기다리거나 나중에 볼 건은 ⏸️ 보류로 모아 둬요',
      csx_empty_done_t: '아직 확인 완료한 CS가 없어요', csx_empty_done_s: '✅ 확인 완료를 누른 건이 여기에 쌓여요',
      csx_toast_hold: '⏸️ {n}님을 보류로 옮겼어요', csx_toast_back: '↩️ {n}님을 답장 대기로 되돌렸어요',
      csx_toast_done: '✅ {n}님 확인 완료 · 다음 손님으로', csx_toast_copy: '📋 추천 답장을 복사했어요',
      csx_notice_hold: '⏸️ {n}님을 보류로 옮겼어요 · 다음 손님으로',
      csx_notice_done: '✅ {n}님 확인 완료 · 다음 손님으로 넘어왔어요',
      csx_notice_back: '↩️ {n}님을 답장 대기로 되돌렸어요',
      csx_chip_paid: '입금 확인', csx_chip_unpaid: '미입금', csx_chip_check: '확인 필요',
      csx_chip_slip: '슬립', csx_chip_waitpay: '입금 예정', csx_chip_return: '반송', csx_chip_exchange: '교환',
      csx_chip_refund: '환불', csx_chip_addr: '주소', csx_chip_track: '송장 조회', csx_chip_lost: '미수령',
      csx_chip_stmt: '정산서', csx_chip_job: '구직 문의', csx_chip_price: '가격 문의', csx_chip_waitreply: '답장 필요',
      /* ── v33 (2026-12-23): 상단 📅 날짜 바 · 달력 팝업 · 주소 보관함 날짜별 묶음 ── */
      dd_yday: '어제', dd_today: '오늘',
      dd_datebar_aria: '날짜 바꾸기', dd_cal_aria: '날짜 선택',
      dd_prev_m: '이전 달', dd_next_m: '다음 달', dd_close: '닫기',
      dd_ym: '{y}년 {m}월',
      dd_cal_hint: '날짜 아래 숫자 = 그날 <b>주소 보관 건수</b> · 누르면 그날로 전환',
      dd_other: '다른 날짜', dd_go: '이동',
      dd_past_txt: '보관본을 보고 있어요 · 모든 탭이 이 날짜 기준', dd_to_today: '오늘로 ↩️',
      dd_no_rec: '{d}에는 보관된 기록이 없어요', dd_switched: '📅 {d} 기준으로 바꿨어요',
      dd_past_cs: '지난 날짜 보관본에는 CS 기록이 없어요',
      dd_past_input: '지난 날짜 보관본에서는 택배 입력을 할 수 없어요 — 오늘로 돌아가서 입력해 주세요',
      dd_work_today: '🏢 실제 작업은 오늘 기준이에요',
      dd_note_1150: '밤 <b>11:50</b>에 오늘 주소가 날짜별 보관함으로 옮겨져요',
      dd_days: '일', dd_alln: '{n}건 모두 보기 ▸', dd_less: '접기 ▴', dd_more_days: '지난 날짜 더 보기',
      dd_past_badge: '📦 {d} 보관', dd_boxes: '📦 {n}박스', dd_past_t: '📦 {d} 보관 주소',
      dd_past_empty: '{d}에는 보관된 주소가 없어요',
      a4_st_arch: '📦 보관', a4_none: '—',
      a4_sum_past: '고객 {n}명 · 상품 {m}건 · 합계 {w}원 · 📦 {d} 보관본',
      /* ── v35 (2026-12-24): 날짜별 초단순 · 3축 + 보조 버튼 · 킵 검색 · 발송요청 · 직원 허브 ── */
      v35_cal: '달력',
      v35_aux_keep: '🔖 킵', v35_aux_ship: '🚚 발송요청', v35_aux_arch: '📁 보관함', v35_aux_ai: '🤖 AI',
      v35_th_keep: 'ฝากเก็บ', v35_th_ship: 'ขอส่ง', v35_th_arch: 'คลัง',
      v35_close: '☰ 메뉴',
      hd_lock_aria: '사장·직원 전환 (잠금)',
      v35_search_ph: '페북 · 틱톡 아이디 검색',
      v35_res: '검색 결과', v35_ppl: '{n}명', v35_times: '총 {n}회',
      v35_keep_head: '🔖 킵 검색',
      v35_keep_hint: '페북 · 틱톡 아이디를 넣으면 최근 1달 구매 이력이 보여요',
      v35_keep_foot1: '최근 1달(30일) 이력만 보관 · 자동 삭제',
      v35_keep_foot2: '킵은 여기서 찾을 때만 보여요 · 메인 화면엔 안 떠요',
      v35_none_res: '검색 결과가 없어요',
      v35_loading: '불러오는 중…', v35_ld_err: '불러오지 못했어요 — 연결을 확인해 주세요',
      v35_ship_head: '🚚 발송요청',
      v35_ship_empty: '{d} · 발송요청 없음',
      v35_ship_note: '주소는 여기 안 보여요 · 구매정보만',
      v35_pack_empty: '{d} · 판매 없음 · 포장 0명',
      v35_sum: '포장 <b>{n}명</b> · 상품 <b>{m}개</b> · <span class="won">총 <b>{w}원</b></span>',
      v35_cs_wrong: '오배송', v35_cs_refund: '환불', v35_cs_late: '배송 연착', v35_cs_change: '교환',
      v35_cs_imp: '중요 CS <b>{n}건</b>', v35_rollover: '이월 0',
      v35_cs_note1: '🌅 놓친 중요 CS는 아침 8시 보고에서 따로 알려드려요',
      v35_cs_note2: '일반 CS · 지난 건은 화면에 안 띄우고 보관함에만 저장돼요',
      v35_cs_empty: '중요 CS가 없어요',
      v35_cs_msg: '💬 메시지',
      v35_reg_none: '{d} · 등록 없음',
      v35_ord_no: '주문 #{n}',
      v35_hub_pack: '📦 아침포장', v35_hub_cs: '💬 CS', v35_hub_input: '✍️ 택배입력',
      v35_hub_pack_s: 'แพ็คเช้า · วันนี้ {n} คน', v35_hub_cs_s: 'ตรวจ CS · วันนี้ {n} รายการ', v35_hub_input_s: 'กรอกพัสดุ · วันนี้',
      v35_hub_today: '오늘 {d} · 이 날짜 것만',
      v35_hub_n: '{n}명', v35_hub_cs_n: '{n}건',
      v35_ph_name: '이름', v35_ph_tel: '전화', v35_ph_addr: '주소', v35_ph_pay: '입금', v35_ph_req: '요청',
      v35_src_photo: '사진', v35_ai_done: '완료', v35_ai_wait: '—',
      v35_nophoto: '주소 사진 없음',
      v35_pack_chk_aria: '포장완료 표시',
      /* ── v37 (2026-12-24): 체크 동그라미 위 `포장 완료` 라벨 ── */
      v37_pack_done: '포장 완료',
      /* ── v40 (2026-12-30): 🔍 고객 검색 · 날짜별 구매기록 ── */
      v40_search_ph: '고객 검색',
      v40_search_aria: '고객 검색 — 틱톡 · 페이스북 · 이름 · 전화',
      v40_clear_aria: '검색어 지우기',
      v40_res: '검색 결과 {n}명',
      v40_nohit: '"{q}" — 검색 결과가 없어요',
      v40_nohit2: '틱톡 · 페이스북 이름 · 이름 · 전화번호로 다시 찾아보세요',
      v40_res_close: '✕ 닫기',
      v40_hist: '🧾 구매기록',
      v40_hist_n: '총 {n}건 · {w}원',
      v40_total: '총 {n}개 · {w}원',
      v40_day_sum: '총 {n}개 {w}원',
      v40_item: '{no}번({w})',
      v40_find_aria: '이 손님으로 검색',
      v40_cam_aria: '사진 {n}장 보기',
      /* ── v41 (2026-12-30): 검색 카드 최근 구매일 표시 ── */
      v40_last: '최근 {d}',
      v40_nolast: '구매기록 없음',
      /* ── v42 (2026-12-30): 도장 워터마크 · 하단 1줄(상태 알약 + 개별 스샷 썸네일) ── */
      v42_paid: '입금완료', v42_ship: '발송', v42_keep: '킵',
      v42_baht: '바트 확인', v42_claim: '입금주장 확인',
      v42_payshot: '입금 스샷', v42_csshot: 'CS 스샷',
      v42_bank: '카뱅 확인', v42_zoom_aria: '{t} 크게 보기',
      /* ── v44 (2026-12-31): 한·태 공지 팝업 · 검색 카드 썸네일 안내 ── */
      v44_notice_ok: '확인 / รับทราบ', v44_notice_head: '📢 안내 · แจ้งเตือน',
      v44_zhint: '탭 → 1장씩 확대',
      /* ── v45 (2026-12-31): 🔍 옆 📋 페북 아이디 복사 버튼 ── */
      v45_copy_aria: '페이스북 아이디 복사'
    },
    th: {
      role_staff: 'พนักงาน', role_owner: 'เจ้าของ', today: 'วันนี้',
      b_cs: 'ตรวจ CS', b_keep: 'ฝากเก็บ', b_ship: 'ขอส่ง',
      l_cs: '💬 CS ที่ต้องตรวจ', l_keep: '📦 ลูกค้าฝากเก็บ', l_ship: '🚚 ลูกค้าขอส่ง',
      people: 'คน', tap_hint: 'แตะการ์ดเพื่อดูทั้งหมด',
      k_msg: '💬 ข้อความลูกค้า', k_ai: '🤖 สรุปโดย AI', k_auto: 'สรุปอัตโนมัติ',
      k_sum: 'สรุป', k_pay: 'โอน', k_addr: 'ที่อยู่', k_hold: 'พัก', k_read: 'อ่านรูป',
      v_paid: 'โอนแล้ว', v_unpaid: 'ยังไม่โอน', v_check: 'ต้องตรวจ', v_none: 'ไม่มี',
      v_hold: 'พักรวมส่ง', v_ready: 'ออกใบปะหน้าได้เลย',
      hint_staff: 'ลูกค้าที่ยังไม่ได้ตอบอยู่ในบอร์ด 💬 ตรวจ CS',
      hint_owner: 'แตะบอร์ดเพื่อเปิดรายชื่อ · ให้พิกเคิลช่วยตอบได้',
      note_cs: 'ลูกค้าที่ยังไม่ได้ตอบจะรวมอยู่ที่นี่',
      reply_t: '📋 ข้อความตอบที่แนะนำ', reply_th: 'ภาษาไทย', reply_ko: 'ภาษาเกาหลี', reply_edit: '✏️ แก้ไข',
      b_copy: 'คัดลอกข้อความตอบ', b_copy_done: 'คัดลอกแล้ว ✓', b_fb: 'เปิดแชท Facebook', b_pkl: 'ให้พิกเคิลตอบ',
      pkl_note: 'คัดลอกแล้ว — วางในแชทพิกเคิลแล้วส่ง เพื่อให้พิกเคิลช่วยเกลาข้อความ',
      copy_ok: 'คัดลอกข้อความภาษาไทยแล้ว', copy_bad: 'คัดลอกไม่ได้ — กดค้างที่ข้อความเพื่อคัดลอก',
      fb_open: 'เปิดแชท Facebook แล้ว', fb_none: 'ไม่มีเลขห้องแชทของลูกค้า — เปิดกล่องข้อความเพจ',
      btn_reply_done: '✅ ตอบแล้ว', btn_keep: '📦 ฝากเก็บ',
      btn_unkeep: '✅ เลิกฝากเก็บ', btn_keep_more: '📦 ฝากเก็บต่อ',
      btn_ship_ok: '✅ ตั้งเป็นใบปะหน้า', btn_hold: '📦 พักไว้',
      box_title: '✍️ กรอกข้อมูลพัสดุ', box_one: 'ทีละคน',
      fb_ph: 'ชื่อ Facebook',
      paste_t: 'วางรูปที่อยู่ · ข้อความ', paste_s: 'แตะเพื่อเลือกรูป · กดค้างเพื่อวาง',
      raw_ph: 'วางข้อความที่อยู่จากลูกค้าที่นี่ (ชื่อ · เบอร์ · ที่อยู่)',
      slip: '＋ สลิปโอน (ไม่บังคับ)', add: 'เพิ่มลงบอร์ด',
      bar_done: '✅ ลงใบปะหน้าวันนี้เสร็จ', bar_excel: '🤖 สร้างไฟล์ Excel ด้วย AI',
      m_pack: 'แพ็คเช้า', m_pack_s: 'ส่ง · บอร์ดฝากเก็บ',
      m_work: '🏢 งานจริง', m_work_s: 'เจ้าของตรวจ · ใบปะหน้า', m_ai: '🤖 ทดสอบ AI', m_ai_s: 'เทียบกับบอร์ดพนักงาน',
      /* ── v34: แกนเจ้าของ 3 อย่าง · ระบุวันทุกแท็บ · พัก 1 แตะ + โน้ตบรรทัดเดียว · เคลียร์เช้าวันถัดไป ── */
      ax_pack: 'แพ็คพัสดุ', ax_review: 'เจ้าของตรวจที่อยู่', ax_cs: 'ตรวจ CS',
      ax_pack_today: 'วันนี้ {n} คน', ax_people: ' คน', ax_review_s: 'ตรวจ {n}', ax_archive_s: 'คลัง {n}',
      ax_wrong: 'ส่งผิด {n}', ax_pay: 'โอนผิด {n}', ax_cs_none: 'ไม่มี CS สำคัญ',
      seg_review: '👀 เจ้าของตรวจ', seg_ship: '🚚 ขอส่ง', seg_keep: '📦 พักไว้', seg_pay: '💰 โอน',
      day_warn: '⚠️ ต้องตรวจ {n}', day_note: '📅 ตามวัน · ย้อนหลังดูในปฏิทิน·คลัง',
      legend_warn: '⚠️ สีแดง = ยังไม่โอน · ซ้ำ · ไม่มีถนน · ที่อยู่ไม่ชัด',
      day_pack_only_t: 'เฉพาะวันนี้ (ไม่ยกยอด)', day_pack_list_t: 'ตารางแพ็คของวันนั้น', day_pack_arch_t: 'คลังส่งของวันนั้น',
      day_cs_head: '📅 ณ {d} · เฉพาะ CS สำคัญ (ส่งผิด · โอนผิด)', day_cs_keep: 'ส่งผิด · โอนผิด จะอยู่จนกว่าแก้เสร็จ',
      day_cs_gen: 'CS ทั่วไป {n} → พรุ่งนี้เคลียร์', day_cs_gen0: 'CS ทั่วไป → พรุ่งนี้เคลียร์',
      rev_arch_head: '📅 คลัง {d} · {n} คน', rev_arch_note: 'คลังวันย้อนหลัง (อ่านอย่างเดียว) · กลับวันนี้กด [วันนี้]',
      own_ok_btn: '✅ ยืนยัน', own_hold_btn: '⏸ พัก', own_edit_btn: '✏️ แก้ไข', own_del_btn: '🗑️ ลบ', p_side_src: 'รูป',
      hold1_toast: '⏸ พักแล้ว · ย้อนกลับ', hold1_done: '⏸ พัก {n} แล้ว',
      hold1_memo_ph: 'โน้ตหนึ่งบรรทัด (ไม่บังคับ) — เว้นว่างก็ผ่านได้', hold1_undo: 'ย้อนกลับ',
      hold1_undone: '↩️ ย้อนการพักแล้ว', hold1_memo_saved: '📝 บันทึกโน้ตแล้ว', undo_hold_t: 'เพิ่งพัก',
      cs_imp_wrong: 'ส่งผิด', cs_imp_pay: 'โอนผิด', cs_imp_legend: 'เฉพาะ CS สำคัญ · ส่งผิด · โอนผิด',
      cs_imp_empty_t: 'ไม่มี CS สำคัญ (ส่งผิด · โอนผิด)', cs_imp_empty_s: 'CS ทั่วไป/ที่แก้แล้วจะเคลียร์พรุ่งนี้เช้า',
      cs_imp_held: '⏸️ พักอยู่', cs_imp_done_btn: '✅ ยืนยันเสร็จ', cs_imp_hold_btn: '⏸ พัก',
      cs_imp_back: '↩️ ปลดพัก', cs_imp_backed: '↩️ ปลดพักแล้ว', cs_imp_done_toast: '✅ {n} เสร็จแล้ว',
      cs_imp_past: 'วันย้อนหลังไม่ได้เก็บ CS ของวันนั้น — เหลือเฉพาะ CS สำคัญ (ส่งผิด · โอนผิด)',
      nextday_t: '🌙 พรุ่งนี้เช้าเคลียร์อัตโนมัติ', nextday_keep: 'เก็บไว้', nextday_clear: 'ล้างหน้าจอ',
      nextday_rule: 'เก็บไว้: ส่งผิด · โอนผิด | ล้างหน้าจอ: ใบปะหน้าทั่วไป · ฝากเก็บ · CS ทั่วไป/เสร็จแล้ว (สำรองไว้ในคลังก่อน)',
      nextday_keepnote: '🏷 ฝากเก็บไม่สร้างเป็น CS — แสดงเป็นป้ายเล็กในตารางเท่านั้น',
      p30_undated: '🗂 แท็ก AI เก่าที่ไม่มีวันที่ {n} รายการ แยกไว้ในคลัง(ไม่ระบุวัน) — ไม่ปนกับวันนี้',
      p30_day_empty: '{d} ยังไม่มีรายการแพ็คที่ลงวันนี้',
      p30_prev_left: '📅 งานค้างวันก่อน {n} คน — เลือกวันนั้นใน 📅 ปฏิทินเพื่อดู',
      ai_day_head: '📅 ณ {d}', ai_day_none: '📅 {d} ไม่มีข้อมูลทดสอบ AI · ข้อมูล AI ล่าสุด {a}',
      ai_day_go: 'ไปวันนั้น', ai_day_src: 'ข้อมูลทดสอบ AI วันที่ {a}',
      /* ── v31: ล็อก / เจ้าของ 1 แตะ (เหมือน Dream Sales) ── */
      rb_owner: '🔓 <b>โหมดเจ้าของ</b> — ตรวจรับพัสดุขั้นสุดท้าย · อนุมัติใบปะหน้า',
      rb_staff: '🔒 <b>โหมดพนักงาน</b> — 📦 แพ็คเช้า · CS · ขอส่ง',
      rb_lock: '🔒 ล็อก', rb_ownerbtn: '🔑 เจ้าของ',
      rb_lock_aria: 'ล็อกเป็นโหมดพนักงาน', rb_owner_aria: 'ใส่รหัสเจ้าของเพื่อเข้าโหมดเจ้าของ',
      rb_gate_sub: 'รหัสเจ้าของ 4 หลัก',
      rb_to_staff: '🔒 เปลี่ยนเป็นโหมดพนักงานแล้ว', rb_to_owner: '🔓 โหมดเจ้าของ — ตรวจรับพัสดุขั้นสุดท้ายได้',
      c_review: 'รอเจ้าของตรวจ', c_ship: 'รอออกใบปะหน้า', c_pay: 'ยังไม่ยืนยันโอน',
      sec_review: '👀 เจ้าของตรวจ', sec_right: 'ต้นฉบับ ↔ ที่อยู่ในใบปะหน้า',
      p_src: '📄 ต้นฉบับจากลูกค้า', p_dst: '✅ ที่อยู่สำหรับใบปะหน้า',
      f_name: 'ผู้รับ', f_addr: 'ที่อยู่', f_zip: 'รหัสไปรษณีย์', f_phone: 'โทร', f_msg: 'หมายเหตุ',
      a_ok: '✅ ยืนยัน — ส่งเข้าใบปะหน้า', a_edit: '✏️ แก้ไข', a_hold: '📦 พักรวมส่ง',
      a_del: '🗑️ ลบ', del_arm: 'กดอีกครั้งเพื่อลบ',
      s_cs: '💬 CS', s_pay: '💰 โอน', s_arch: '📂 คลัง',
      bar_cj: '📥 สร้าง+แชร์ไฟล์ Excel', bar_close: '🌙 ปิดวันนี้',
      tag_new: 'เพิ่มใหม่', tag_staff: 'พนักงานยืนยัน', tag_auto: 'แปลงอัตโนมัติ', tag_ai: 'อ่านจากรูป',
      cs_todo: 'ต้องตอบ', cs_doing: 'กำลังทำ', cs_done: 'แก้แล้ว',
      e_save: 'บันทึก', e_cancel: 'ยกเลิก',
      e_ai: '🤖 อ่านที่อยู่ด้วย AI', e_ai_again: '🤖 อ่านด้วย AI อีกครั้ง', e_ai_sub: 'ใช้ได้เมื่อมีคีย์ในตั้งค่า',
      e_juso: '🔍 ค้นที่อยู่ (juso)', e_paste_ph: 'วาง (รหัสไปรษณีย์) ที่อยู่', e_apply: 'ใช้ค่านี้',
      ed_name: 'ผู้รับ', ed_addr: 'ที่อยู่ · รายละเอียด', ed_zip: 'รหัสไปรษณีย์', ed_phone: 'โทร', ed_msg: 'หมายเหตุ',
      arch_title: '📂 คลังใบปะหน้าตามวัน', arch_n: 'รายการ', arch_restore: '↩️ กู้ของวันนี้',
      arch_arm: 'กดอีกครั้งเพื่อกู้', arch_empty: 'ยังไม่มีใบปะหน้าที่บันทึกไว้',
      empty_cs: 'ไม่มี CS ที่ต้องตรวจตอนนี้', empty_keep: 'ไม่มีลูกค้าฝากเก็บ', empty_ship: 'ไม่มีลูกค้าขอส่ง',
      empty_pay: 'ไม่มีรายการให้ตรวจการโอน', lock: 'ล็อก (ใส่รหัสใหม่)', gear: 'ตั้งค่า',
      p30_tab_pack: 'แพ็คเช้า', p30_tab_cs: 'CS', p30_tab_ship: 'ขอส่ง', p30_tab_input: 'กรอกพัสดุ',
      p30_sum: 'แพ็คเช้า <b>{n}</b> คน · สินค้า <b>{m}</b> ชิ้น · รวม <b class="won">{w}</b> วอน',
      p30_f_all: 'ทั้งหมด', p30_f_done: '🤖 AI ตรวจครบ', p30_f_warn: '⚠️ ต้องตรวจ',
      p30_f_ship: '📦 ขอส่ง', p30_f_cs: '💬 ดูแล CS',
      p30_guide: 'ช่องกรอกพัสดุของพนักงาน <b>แยกแท็บไว้เหมือนเดิม</b> · รายการขอส่ง ข้อมูลพัสดุ <b>AI เก็บอัตโนมัติ</b>',
      p30_cnt: 'ทั้งหมด {n} ชิ้น', p30_won: ' วอน', p30_src_tt: 'ติ๊กต็อก', p30_src_fb: 'Facebook',
      p30_ai_head: '🤖 AI ตรวจหลัก', p30_ai_sub: 'อัตโนมัติ 8 โมงเช้า · แตะเพื่อเปลี่ยน',
      p30_pay_on: '✅ ยืนยันการโอน', p30_pay_off: '⚠️ ต้องตรวจการโอน',
      p30_pay_on_s: 'AI โอนแล้ว', p30_pay_off_s: 'AI ต้องตรวจการโอน',
      p30_ship_t: '📦 ขอส่ง', p30_ship_on_s: 'AI ขอส่ง', p30_ship_off_s: 'ขอฝากเก็บ · งดส่ง',
      p30_cs_t: '💬 ดูแล CS', p30_cs_on_s: 'AI ต้องตรวจ', p30_cs_off_s: 'ไม่มี',
      p30_st_paid: '🤖 AI โอนแล้ว', p30_st_need: '⚠️ ต้องตรวจการโอน',
      p30_fee: 'สินค้า <b>{a}</b> วอน + ค่าส่ง <b>{b}</b> วอน', p30_fee_free: 'สินค้า <b>{a}</b> วอน + ค่าส่ง <b>ฟรี</b>',
      p30_pack: '✅ แพ็คเสร็จ', p30_packed: '✅ แพ็คเสร็จแล้ว', p30_keep: '📦 ฝากเก็บ',
      p30_wm_ship: 'ส่ง', p30_wm_keep: 'ฝากเก็บ',
      p30_foot: 'การ์ดที่ <b>AI ตรวจไว้ตอน 8 โมงเช้า</b> · พนักงานแตะช่องตรวจใหญ่เพื่อแก้ แล้วกด <b>✅ แพ็คเสร็จ</b> / <b>📦 ฝากเก็บ</b> ได้เลย',
      p30_empty: 'ไม่มีลูกค้าที่ตรงกับตัวกรองนี้', p30_none: 'วันนี้ไม่มีลูกค้าที่ต้องแพ็ค',
      p30_loading: 'กำลังโหลดตารางลูกค้าของ Dream Sales…',
      p30_err: 'โหลดตารางลูกค้าของ Dream Sales ไม่ได้ — ตรวจการเชื่อมต่อ',
      p30_reload: '🔄 โหลดใหม่',
      bar_a4: '🖨️ พิมพ์ A4 · แชร์',
      a4_title: 'รายการแพ็คเช้า', a4_bundle: 'ชุด {i}/{n}', a4_cap: 'ชุด {i}/{n} · {d}',
      a4_today: 'วันนี้ ({d})', a4_printed: 'พิมพ์ {t}',
      a4_sum: 'ลูกค้า {n} คน · สินค้า {m} ชิ้น · 📦 ส่ง {s} · 📦 ฝากเก็บ {k} · ⚠️ ต้องตรวจการโอน {u} · รวม {w} วอน',
      a4_h_cust: 'ลูกค้า', a4_h_no: 'เลขสินค้า', a4_h_sum: 'รวม', a4_h_pay: 'โอน', a4_h_st: 'ส่ง/ฝากเก็บ',
      a4_paid: 'โอนแล้ว', a4_unpaid: 'ยังไม่โอน', a4_st_ship: '📦 ส่ง', a4_st_keep: '📦 ฝากเก็บ',
      a4_tot: 'รวม ({n} คน · ชุด {i}/{p})', a4_all: 'ทั้งหมด {n} คน {w} วอน',
      a4_brand: 'Dream Studio Vintage · TikTok @dreamstudiovtg20',
      a4_save: '📥 บันทึก PNG · แชร์', a4_print: '🖨️ พิมพ์ (PC)',
      a4_saved: '📥 บันทึก A4 {n} ชุดเป็น PNG แล้ว', a4_printing: '🖨️ เปิดหน้าต่างพิมพ์แล้ว',
      a4_loading: 'กำลังโหลดรายการแพ็คเช้า…', a4_empty: 'วันนี้ไม่มีลูกค้าที่ต้องแพ็ค',
      day_n: 'วัน', back: '← ย้อนกลับ', no_name: '(ไม่มีชื่อ)', no_addr: 'ไม่มีที่อยู่',
      amount_ph: 'จำนวนเงิน', photo_n: 'รูป', src_photo: 'รูปที่อยู่', big_photo: 'ดูใหญ่',
      box_n: 'กล่อง', q_more: 'ดูเพิ่ม',
      r_title: '🚨 ตีกลับ · เปลี่ยน · ส่งผิด · รับคืน',
      r_sub: 'ตีกลับ·เปลี่ยน·ส่งผิด·รับคืน <b>{n} รายการ</b> · วันนี้ก็ยังอยู่',
      r_keep: 'กด <b>แก้เสร็จแล้ว</b> ถึงจะหาย · ค้างไว้ <b>ทุกวัน</b> · แสดง <b>D+</b>',
      r_all: 'ทั้งหมด', r_hot: 'สำคัญ', r_old: 'ตั้งแต่ {d}', r_reply_wait: 'รอตอบ',
      r_sec_hot: 'สำคัญ · ทำก่อน', r_sec_norm: 'ปกติ',
      r_sec_hot_r: 'ขึ้นบนทุกวัน', r_sec_norm_r: 'หายเมื่อแก้เสร็จ',
      r_return: 'ตีกลับ', r_change: 'เปลี่ยนสินค้า', r_wrong: 'ส่งผิด', r_pickup: 'รับคืน·เช็คส่ง',
      r_return_s: 'ที่อยู่ผิด → ส่งใหม่', r_change_s: 'เปลี่ยนไซซ์/สี',
      r_wrong_s: 'ส่งผิดบ้าน/หาย', r_pickup_s: 'คนขับไม่มารับ',
      r_reg_open: '＋ ลงรายการใหม่ · รูป · โน้ต', r_reg_type: 'ใช้ประเภทที่เลือกด้านบน',
      r_reg_fb: '＋ ชื่อ Facebook', r_reg_memo: 'โน้ต 1 บรรทัด — เช่น กล่อง 3 · คนขับไม่มา',
      r_reg_photo: 'รูป', r_reg_add: 'ลง',
      r_fb: '💬 เปิดแชท Facebook', r_resend: '📦 ออกใบปะหน้าส่งใหม่', r_resend_done: '📦 ส่งใบปะหน้าใหม่แล้ว',
      r_done: '✅ แก้เสร็จแล้ว', r_note: 'อยู่ตรงนี้ทุกวันจนกว่าจะกดแก้เสร็จแล้ว',
      r_claim: 'เคลมขนส่ง', r_claim_ph: 'เช่น โทรตาม CJ 1588-1255',
      r_claim_ok: 'บันทึกโน้ตเคลมแล้ว',
      r_day: 'วัน',
      r_empty: 'ยังไม่มีรายการตีกลับ·เปลี่ยน·ส่งผิด·รับคืน',
      r_empty_f: 'ตอนนี้ไม่มีรายการประเภทนี้',
      r_reg_need: 'ใส่รูป ชื่อ Facebook หรือโน้ตก่อน',
      r_reg_ok: '✅ ลงบอร์ดตีกลับแล้ว',
      r_done_ok: '✅ ย้ายไปแก้เสร็จแล้ว',
      r_undo_ok: '↩️ ย้ายกลับเข้ารายการ',
      r_resend_ok: '📦 เข้าใบปะหน้าส่งใหม่แล้ว — เจ้าของตรวจอีกรอบ',
      r_resend_already: 'รายการนี้เข้าใบปะหน้าแล้ว',
      r_help: '📖 วิธีแก้ปัญหา · เช็คพัสดุ CJ ตีกลับ',
      r_help_cj_t: 'เช็คพัสดุ CJ',
      r_help_cj_p: 'คัดลอกเลขพัสดุ แล้วเปิดเช็คที่เว็บ CJ ได้เลย',
      r_help_ret_t: 'งานตีกลับ',
      r_help_ret_p: 'ถามที่อยู่ใหม่กับลูกค้า → แก้ชื่อ/เบอร์ แล้วออกใบปะหน้าส่งใหม่',
      r_help_pick_t: 'คนขับไม่มารับ',
      r_help_pick_p: 'ถ้าขอรับคืนเกิน D+2 ให้โทรตาม CJ 1588-1255',
      r_help_wrong_t: 'ส่งผิด · เปลี่ยนสินค้า',
      r_help_wrong_p: 'ขอรูปจากลูกค้าก่อน → รับคืน → ส่งใหม่ หรือเคลมกับขนส่ง',
      r_help_claim_b: '💰 จดเคลมขนส่ง',
      r_done_list: '✅ แก้เสร็จแล้ว {n} รายการ', r_undo: '↩️ ย้อนกลับ',
      r_st_return: 'ตีกลับถึง|ตรวจใหม่|รอส่งใหม่|เสร็จ',
      r_st_change: 'รับเปลี่ยน|สินค้าถึง|ส่งใหม่',
      r_st_wrong: 'ตรวจส่งผิด|รับคืน|ส่งใหม่',
      r_st_pickup: 'ขอรับคืน|รับคืนแล้ว|ส่งใหม่',
      /* ── v21 (2026-12-17) ── */
      q_ph: 'ชื่อ Facebook · ชื่อ · เบอร์โทร',
      q_none: 'ไม่พบลูกค้าที่ค้นหา',
      arch_btn: '📁 คลังที่อยู่',
      arch_t: '📁 คลังที่อยู่',
      arch_s: 'เก็บที่อยู่ที่เคยส่งไว้เป็นความจำ · ไม่ขึ้นซ้ำในรายการวันนี้',
      arch_today: 'วันนี้',
      arch_memo: 'ความจำ',
      arch_empty: 'ยังไม่มีที่อยู่ที่เก็บไว้',
      arch_savebtn: '💾 เก็บรายการที่ตรวจแล้ว', arch_save_toast: '💾 เก็บ {n} รายการที่ตรวจแล้วเข้าคลังวันที่ {d} แล้ว',
      arch_save_none: 'ไม่มีรายการที่ตรวจแล้วให้เก็บ',
      arch_own_t: '📂 คลังที่อยู่',
      arch_orig_ai: '📄 ต้นฉบับ · 🤖 AI วิเคราะห์', arch_view: 'ดู ▾', arch_hide: 'ย่อ ▴',
      arch_orig: '📄 ต้นฉบับ', arch_ai: '🤖 AI วิเคราะห์', arch_ai_done: 'สำเร็จ', arch_no_raw: 'ไม่มีข้อความต้นฉบับ',
      arch_pick: 'เลือก', arch_total: 'ทั้งหมด {n} รายการ', arch_dn: '{n} รายการ', arch_paren: ' ({n} รายการ)',
      arch_rest_btn: '↩️ กู้คืน', arch_xlsx_btn: '📥 Excel ใบปะหน้า CJ + แชร์',
      arch_rest_ok: '↩️ กู้คืน {n} รายการเข้าบอร์ดแล้ว', arch_rest_need: 'เลือกก่อนว่าต้องการกู้คืนรายการใด',
      arch_xlsx_need: 'เลือกก่อนว่าจะออกใบปะหน้ารายการใด',
      arch_xlsx: '📥 สร้าง+แชร์ Excel อีกครั้ง',
      arch_xlsx_note: 'สร้างไฟล์ Excel จากใบปะหน้าที่เก็บไว้วันนั้นแล้วแชร์ต่อ',
      rev_ok_btn: '✅ ตรวจแล้ว',
      a_undo: '↩️ คืนค่า', undo_none: 'ไม่มีอะไรให้ย้อน', undo_ok: '↩️ ย้อนกลับแล้ว',
      undo_del_ok: '↩️ กลับขึ้นบอร์ดแล้ว', undo_del_t: 'เพิ่งลบ', undo_del_btn: '↩️ คืนค่า',
      undo_ok_t: 'เพิ่งยืนยัน', undo_keep_t: 'เพิ่งเลิกฝากเก็บ', undo_pay_t: 'เพิ่งยืนยันโอน',
      undo_off: 'การ์ดนี้ไม่มีประวัติให้ย้อน',
      del_ok_owner: '🗑️ ลบแล้ว — กู้คืนได้ที่ปุ่ม ↩️ ด้านบน', del_ok_staff: '🗑️ ลบแล้ว — กู้คืนได้ที่ปุ่ม ↩️ ด้านบน',
      cs_t_reply: 'รอตอบ',
      cs_t_ret: 'ตีกลับ·เปลี่ยน', cs_t_ret_full: 'ตีกลับ·เปลี่ยน·ส่งผิด·รับคืน',
      cs_t_all: 'ทั้งหมด',
      cs_title: '💬 ตรวจ CS',
      cs_sub: 'รอตอบ <b>{a}</b> · พักไว้ <b class="h">{h}</b> · ตีกลับ·เปลี่ยน <b class="r">{b}</b> · วันนี้ก็ยังอยู่',
      cs_hint: 'แตะแท็บเดียวเพื่อสลับ — จบได้ในหน้าเดียว',
      cs_sec_reply: 'รอตอบ',
      ship_t: 'ใบปะหน้าเก็บวันนี้',
      ship_sub: 'AI อ่าน {a} · เพิ่มใหม่ {b}',
      ship_warn: '⚠️ ต้องตรวจ {n}',
      ship_n: '{n} รายการ',
      sel_all: 'เลือกทั้งหมด',
      sel_cnt: 'เลือก {a}/{b}',
      sel_note: 'เฉพาะ {n} รายการที่เลือกจะออกเป็นไฟล์ Excel',
      xsel: '📥 สร้าง Excel ใบปะหน้า CJ {n} รายการที่เลือก',
      xsel_none: 'เลือกช่องลูกค้าที่จะออกใบปะหน้าก่อน',
      xsel_arch: 'เมื่อดาวน์โหลดแล้ว รายการนั้นจะย้ายไปคลังของวันนี้',
      xsel_wait: 'เฉพาะรายการที่เจ้าของหรือ Pickle ตรวจแล้วเท่านั้นที่สั่งได้',
      xsel_gate: 'ออกเฉพาะ {m} รายการที่ตรวจแล้ว — อีก {n} รายการที่ยังไม่ตรวจจะถูกตัดออก',
      xsel_done: '📄 สร้าง Excel ใบปะหน้า CJ {n} รายการแล้ว',
      own_ok: '✅ เจ้าของตรวจแล้ว',
      own_pkl: '✅ Pickle ตรวจแล้ว',
      own_wait: '⏳ ยังไม่ตรวจ',
      ai_done: '✅ AI วิเคราะห์เสร็จ',
      chk_done: '✅ ตรวจแล้ว',
      w_prov: "⚠️ ไม่มีจังหวัด — เติม '{p}' ให้",
      w_typo: '⚠️ แก้คำผิด · {a} → {b}',
      w_dup: '⚠️ อาจซ้ำ · เบอร์เดียวกับ {n}',
      w_dup2: '⚠️ อาจซ้ำ · ที่อยู่เดียวกัน',
      w_photo: '⚠️ รูปไม่ชัด · ที่อยู่ไม่ชัดเจน',
      w_addr: '⚠️ ที่อยู่ไม่ชัดเจน — ตรวจรูป/ข้อความ',
      w_need: 'ต้องตรวจ',
      ai_run: '🤖 AI กำลังวิเคราะห์รอบแรก…',
      ai_ok: '🤖 AI วิเคราะห์รอบแรกเสร็จ — ดู badge ที่การ์ด',
      ai_skip: 'ไม่มีคีย์ AI จึงข้ามการวิเคราะห์และตรวจให้เฉพาะที่ทำได้'      ,
      /* ── v27 (2026-12-21) ── */
      cs_t_wait: 'รอตอบ', cs_t_hold: 'พักไว้', cs_t_done: 'ตรวจแล้ว',
      csx_prev: 'คนก่อนหน้า', csx_next: 'คนถัดไป',
      csx_prog: '<b>{i}</b> / {n} คน<span class="sd">·</span><em class="{cls}">{w}</em>',
      csx_unit_wait: 'รอตอบ {n}', csx_unit_hold: 'พักไว้ {n}', csx_unit_done: 'ตรวจแล้ว {n}',
      csx_plat: 'เฟซบุ๊ก',
      csx_b_wait: '🔴 รอตอบ', csx_b_hold: '⏸️ พักอยู่', csx_b_done: '✅ ตรวจแล้ว',
      csx_last: '🕐 {t}', csx_dplus: 'D+{n}',
      csx_cs_lab: '💬 เรื่อง CS',
      csx_hold_lab: '⏸️ เหตุผลที่พัก', csx_hold_at: 'พักเมื่อ {t}',
      csx_cap_lab: '📷 ภาพแชท Messenger', csx_zoom_full: 'ดูเต็มจอ ⤢',
      csx_zoom_hint: '🔍 แตะเพื่อดูเต็มจอ', csx_cap_n: 'ทั้งหมด {n} รูป', csx_cap_page: '{i} / {n}',
      csx_cap_none_t: 'ยังไม่มีภาพแชท', csx_cap_none_s: 'เปิดแชท Facebook เพื่อดูข้อความ',
      csx_cap_alt: 'ภาพแชท Facebook', csx_zoom_aria: 'ดูภาพแชทเต็มจอ',
      csx_z_title: '{n} · ภาพแชท Facebook',
      csx_b_fb: '💬 เปิดแชท Facebook', csx_b_copy: '📋 คัดลอกข้อความตอบ',
      csx_btn_hold: '⏸️ พักไว้', csx_btn_done: '✅ ตรวจแล้ว', csx_btn_back: '↩️ กลับไปรอตอบ',
      csx_hs_t: '⏸️ พักรายการนี้ไว้ไหม?', csx_hs_s: 'ลูกค้า: {n} · เรื่องที่ไว้ดูใหม่ตอนเช้า เก็บไว้ที่พัก',
      csx_hs_c1: 'รอลูกค้าตอบ', csx_hs_c2: 'รอเจ้าของตรวจ', csx_hs_c3: 'รอตรวจการโอน', csx_hs_c4: 'พรุ่งนี้ค่อยดู',
      csx_hs_memo: 'เหตุผลที่พัก 1 บรรทัด (ไม่จำเป็น)', csx_hs_cancel: 'ยกเลิก', csx_hs_ok: '⏸️ พักไว้',
      csx_empty_wait_t: '🎉 ตรวจ CS ที่รอตอบครบแล้ว', csx_empty_wait_s: 'ดูรายการที่พักไว้ได้ที่แท็บ พักไว้',
      csx_empty_hold_t: '⏸️ ไม่มีรายการที่พักไว้', csx_empty_hold_s: 'เรื่องที่รอลูกค้าหรือไว้ดูทีหลัง กด ⏸️ พักไว้ เก็บไว้ที่นี่',
      csx_empty_done_t: 'ยังไม่มีรายการที่ตรวจแล้ว', csx_empty_done_s: 'รายการที่กด ✅ ตรวจแล้ว จะมาอยู่ที่นี่',
      csx_toast_hold: '⏸️ ย้าย {n} ไปพักไว้แล้ว', csx_toast_back: '↩️ ย้าย {n} กลับไปรอตอบแล้ว',
      csx_toast_done: '✅ ตรวจ {n} แล้ว · ไปคนถัดไป', csx_toast_copy: '📋 คัดลอกข้อความตอบแล้ว',
      csx_notice_hold: '⏸️ ย้าย {n} ไปพักไว้ · ไปคนถัดไป',
      csx_notice_done: '✅ ตรวจ {n} แล้ว · ไปคนถัดไป',
      csx_notice_back: '↩️ ย้าย {n} กลับไปรอตอบแล้ว',
      csx_chip_paid: 'โอนแล้ว', csx_chip_unpaid: 'ยังไม่โอน', csx_chip_check: 'ต้องตรวจ',
      csx_chip_slip: 'สลิป', csx_chip_waitpay: 'จะโอน', csx_chip_return: 'ตีกลับ', csx_chip_exchange: 'เปลี่ยน',
      csx_chip_refund: 'คืนเงิน', csx_chip_addr: 'ที่อยู่', csx_chip_track: 'เช็คพัสดุ', csx_chip_lost: 'ไม่ได้รับ',
      csx_chip_stmt: 'ใบสรุปยอด', csx_chip_job: 'สมัครงาน', csx_chip_price: 'ถามราคา', csx_chip_waitreply: 'ต้องตอบ',
      /* ── v33: แถบวันที่ด้านบน · ปฏิทิน · คลังที่อยู่แยกตามวัน ── */
      dd_yday: 'เมื่อวาน', dd_today: 'วันนี้',
      dd_datebar_aria: 'เปลี่ยนวันที่', dd_cal_aria: 'เลือกวันที่',
      dd_prev_m: 'เดือนก่อน', dd_next_m: 'เดือนถัดไป', dd_close: 'ปิด',
      dd_ym: 'เดือน {m} ปี {y}',
      dd_cal_hint: 'ตัวเลขใต้วันที่ = <b>จำนวนที่อยู่ที่เก็บไว้</b> ของวันนั้น · แตะเพื่อไปวันนั้น',
      dd_other: 'วันอื่น', dd_go: 'ไป',
      dd_past_txt: 'กำลังดูสำเนาที่เก็บไว้ · ทุกแท็บใช้ข้อมูลวันนี้', dd_to_today: 'กลับวันนี้ ↩️',
      dd_no_rec: 'วันที่ {d} ไม่มีบันทึกที่เก็บไว้', dd_switched: '📅 เปลี่ยนเป็นข้อมูลวันที่ {d} แล้ว',
      dd_past_cs: 'สำเนาวันก่อนไม่มีบันทึก CS',
      dd_past_input: 'สำเนาวันก่อนกรอกพัสดุไม่ได้ — กลับไปวันนี้แล้วกรอก',
      dd_work_today: '🏢 งานจริงใช้ข้อมูลของวันนี้',
      dd_note_1150: 'เวลา <b>23:50</b> ที่อยู่ของวันนี้จะย้ายเข้าคลังตามวัน',
      dd_days: ' วัน', dd_alln: 'ดูทั้งหมด {n} รายการ ▸', dd_less: 'ย่อ ▴', dd_more_days: 'ดูวันก่อนหน้าเพิ่ม',
      dd_past_badge: '📦 เก็บไว้ {d}', dd_boxes: '📦 {n} กล่อง', dd_past_t: '📦 ที่อยู่ที่เก็บไว้ {d}',
      dd_past_empty: 'วันที่ {d} ไม่มีที่อยู่ที่เก็บไว้',
      a4_st_arch: '📦 เก็บไว้', a4_none: '—',
      a4_sum_past: 'ลูกค้า {n} คน · สินค้า {m} รายการ · รวม {w} วอน · 📦 สำเนา {d}',
      /* ── v35 ── */
      v35_cal: 'ปฏิทิน',
      v35_aux_keep: '🔖 ฝากเก็บ', v35_aux_ship: '🚚 ขอส่ง', v35_aux_arch: '📁 คลัง', v35_aux_ai: '🤖 AI',
      v35_th_keep: 'ฝากเก็บ', v35_th_ship: 'ขอส่ง', v35_th_arch: 'คลัง',
      v35_close: '☰ เมนู',
      hd_lock_aria: 'สลับเจ้าของ·พนักงาน (ล็อก)',
      v35_search_ph: 'ค้นหาไอดี Facebook · TikTok',
      v35_res: 'ผลการค้นหา', v35_ppl: '{n} คน', v35_times: 'รวม {n} ครั้ง',
      v35_keep_head: '🔖 ค้นหาฝากเก็บ',
      v35_keep_hint: 'ใส่ไอดี Facebook · TikTok เพื่อดูประวัติการซื้อ 1 เดือนล่าสุด',
      v35_keep_foot1: 'เก็บเฉพาะประวัติ 30 วันล่าสุด · ลบอัตโนมัติ',
      v35_keep_foot2: 'ฝากเก็บแสดงที่นี่ที่เดียว · ไม่ขึ้นหน้าหลัก',
      v35_none_res: 'ไม่พบผลการค้นหา',
      v35_loading: 'กำลังโหลด…', v35_ld_err: 'โหลดไม่สำเร็จ — ตรวจการเชื่อมต่อ',
      v35_ship_head: '🚚 ขอส่ง',
      v35_ship_empty: '{d} · ไม่มีคำขอส่ง',
      v35_ship_note: 'ไม่แสดงที่อยู่ที่นี่ · แสดงเฉพาะข้อมูลซื้อ',
      v35_pack_empty: '{d} · ไม่มียอดขาย · แพ็ค 0 คน',
      v35_sum: 'แพ็ค <b>{n} คน</b> · สินค้า <b>{m} ชิ้น</b> · <span class="won">รวม <b>{w} วอน</b></span>',
      v35_cs_wrong: 'ส่งผิด', v35_cs_refund: 'คืนเงิน', v35_cs_late: 'ส่งล่าช้า', v35_cs_change: 'เปลี่ยนสินค้า',
      v35_cs_imp: 'CS สำคัญ <b>{n}</b>', v35_rollover: 'ยกมา 0',
      v35_cs_note1: '🌅 CS สำคัญที่พลาดไป จะแจ้งในรายงานเช้า 8 โมง',
      v35_cs_note2: 'CS ทั่วไป · วันที่ผ่านมา ไม่แสดงในหน้าจอ · เก็บในคลังเท่านั้น',
      v35_cs_empty: 'ไม่มี CS สำคัญ',
      v35_cs_msg: '💬 ข้อความ',
      v35_reg_none: '{d} · ไม่มีรายการลงทะเบียน',
      v35_ord_no: 'ออเดอร์ #{n}',
      v35_hub_pack: '📦 แพ็คเช้า', v35_hub_cs: '💬 CS', v35_hub_input: '✍️ กรอกพัสดุ',
      v35_hub_pack_s: 'แพ็คเช้า · วันนี้ {n} คน', v35_hub_cs_s: 'ตรวจ CS · วันนี้ {n} รายการ', v35_hub_input_s: 'กรอกพัสดุ · วันนี้',
      v35_hub_today: 'วันนี้ {d} · เฉพาะวันนี้',
      v35_hub_n: '{n} คน', v35_hub_cs_n: '{n} รายการ',
      v35_ph_name: 'ชื่อ', v35_ph_tel: 'เบอร์', v35_ph_addr: 'ที่อยู่', v35_ph_pay: 'โอน', v35_ph_req: 'คำขอ',
      v35_src_photo: 'รูป', v35_ai_done: 'สำเร็จ', v35_ai_wait: '—',
      v35_nophoto: 'ไม่มีรูปที่อยู่',
      v35_pack_chk_aria: 'ทำเครื่องหมายแพ็คแล้ว',
      v37_pack_done: 'แพ็คเสร็จ',
      /* ── v40 (2026-12-30): 🔍 ค้นหาลูกค้า · ประวัติการซื้อรายวัน ── */
      v40_search_ph: 'ค้นหาลูกค้า',
      v40_search_aria: 'ค้นหาลูกค้า — TikTok · Facebook · ชื่อ · เบอร์โทร',
      v40_clear_aria: 'ล้างคำค้นหา',
      v40_res: 'ผลการค้นหา {n} คน',
      v40_nohit: '"{q}" — ไม่พบผลการค้นหา',
      v40_nohit2: 'ลองค้นด้วยชื่อ TikTok · Facebook · ชื่อ · เบอร์โทร',
      v40_res_close: '✕ ปิด',
      v40_hist: '🧾 ประวัติการซื้อ',
      v40_hist_n: 'รวม {n} รายการ · {w} วอน',
      v40_total: 'รวม {n} ชิ้น · {w} วอน',
      v40_day_sum: 'รวม {n} ชิ้น {w} วอน',
      v40_item: '#{no} ({w})',
      v40_find_aria: 'ค้นหาลูกค้านี้',
      v40_cam_aria: 'ดูรูป {n} รูป',
      /* ── v41 (2026-12-30): วันที่ซื้อล่าสุดบนการ์ดผลการค้นหา ── */
      v40_last: 'ล่าสุด {d}',
      v40_nolast: 'ไม่มีประวัติซื้อ',
      /* ── v42 (2026-12-30): ตราปั๊ม · แถบล่าง 1 บรรทัด (ป้ายสถานะ + รูปสลิปแยกใบ) ── */
      v42_paid: 'โอนแล้ว', v42_ship: 'ส่งเลย', v42_keep: 'ฝากเก็บ',
      v42_baht: 'เช็กบาท', v42_claim: 'รอยืนยันโอน',
      v42_payshot: 'สลิปโอนเงิน', v42_csshot: 'แชท CS',
      v42_bank: 'เช็ก KakaoBank', v42_zoom_aria: 'ดู{t}ขนาดใหญ่',
      v44_notice_ok: 'รับทราบ', v44_notice_head: '📢 แจ้งเตือน',
      v44_zhint: 'แตะ → ขยายทีละรูป',
      /* ── v45 (2026-12-31): ปุ่ม 📋 คัดลอกชื่อ Facebook ข้าง 🔍 ── */
      v45_copy_aria: 'คัดลอกชื่อ Facebook'
    },
    en: {
      role_staff: 'Staff', role_owner: 'Owner', today: 'Today',
      b_cs: 'CS check', b_keep: 'Keep', b_ship: 'Ship',
      l_cs: '💬 CS to check', l_keep: '📦 Keep requests', l_ship: '🚚 Ship requests',
      people: '', tap_hint: 'Tap a card for the full detail',
      k_msg: '💬 Customer message', k_ai: '🤖 AI summary', k_auto: 'auto',
      k_sum: 'Summary', k_pay: 'Paid', k_addr: 'Address', k_hold: 'Hold', k_read: 'Read',
      v_paid: 'Paid', v_unpaid: 'Unpaid', v_check: 'Needs check', v_none: 'None',
      v_hold: 'Combined-ship hold', v_ready: 'Ready for the invoice',
      hint_staff: 'Everyone who needs a reply is in 💬 CS check',
      hint_owner: 'Tap a board to open the customers · Pickle can send the reply',
      note_cs: 'Customers without a reply are all collected here',
      reply_t: '📋 Suggested reply', reply_th: 'Thai', reply_ko: 'Korean', reply_edit: '✏️ Edit',
      b_copy: 'Copy reply', b_copy_done: 'Copied ✓', b_fb: 'Open FB chat', b_pkl: 'Let Pickle reply',
      pkl_note: 'Copied — paste it in the Pickle chat and send, and Pickle will polish the reply.',
      copy_ok: 'Thai reply copied', copy_bad: 'Could not copy — long-press the reply to copy it',
      fb_open: 'Opened the Facebook chat', fb_none: 'No thread ID for this customer — opening the page inbox',
      btn_reply_done: '✅ Replied', btn_keep: '📦 Keep',
      btn_unkeep: '✅ Release keep', btn_keep_more: '📦 Keep longer',
      btn_ship_ok: '✅ Mark to ship', btn_hold: '📦 Hold',
      box_title: '✍️ Add parcel info', box_one: 'one at a time',
      fb_ph: 'Facebook ID',
      paste_t: 'Address photo · paste text', paste_s: 'Tap to pick a photo · long-press to paste',
      raw_ph: "Paste the customer's address text here (name · phone · address)",
      slip: '＋ Payment capture (optional)', add: 'Add to board',
      bar_done: '✅ Today’s invoices done', bar_excel: '🤖 AI Excel maker',
      m_pack: 'Morning pack', m_pack_s: 'Ship · Keep board',
      m_work: '🏢 Real work', m_work_s: 'Owner check · invoice', m_ai: '🤖 AI test', m_ai_s: 'Compare with staff board',
      /* ── v34: owner 3 axes · date on every tab · 1-tap hold + one-line memo · next-day cleanup ── */
      ax_pack: 'Pack', ax_review: 'Owner check', ax_cs: 'CS check',
      ax_pack_today: 'Today {n}', ax_people: '', ax_review_s: 'Check {n}', ax_archive_s: 'Archived {n}',
      ax_wrong: 'Wrong {n}', ax_pay: 'Pay {n}', ax_cs_none: 'No critical CS',
      seg_review: '👀 Owner check', seg_ship: '🚚 Ship requests', seg_keep: '📦 Hold', seg_pay: '💰 Payment',
      day_warn: '⚠️ Need check {n}', day_note: '📅 By date · earlier via calendar·archive',
      legend_warn: '⚠️ Red = unpaid · duplicate · jibun only · unclear address',
      day_pack_only_t: 'this date only (no carry-over)', day_pack_list_t: 'pack list of that day', day_pack_arch_t: 'shipped archive of that day',
      day_cs_head: '📅 {d} · critical CS only (wrong delivery · wrong payment)', day_cs_keep: 'Wrong delivery · wrong payment stay until resolved',
      day_cs_gen: 'General CS {n} → cleared tomorrow', day_cs_gen0: 'General CS → cleared tomorrow',
      rev_arch_head: '📅 {d} archive · {n} people', rev_arch_note: 'Past-day archive (read-only) · press [Today] to go back',
      own_ok_btn: '✅ Confirm', own_hold_btn: '⏸ Hold', own_edit_btn: '✏️ Edit', own_del_btn: '🗑️ Delete', p_side_src: 'photo',
      hold1_toast: '⏸ Held · Undo', hold1_done: '⏸ {n} held',
      hold1_memo_ph: 'One-line memo (optional) — leave empty to continue', hold1_undo: 'Undo',
      hold1_undone: '↩️ Hold undone', hold1_memo_saved: '📝 Memo saved', undo_hold_t: 'Just held',
      cs_imp_wrong: 'Wrong delivery', cs_imp_pay: 'Wrong payment', cs_imp_legend: 'Critical CS only · wrong delivery · wrong payment',
      cs_imp_empty_t: 'No critical CS (wrong delivery · wrong payment)', cs_imp_empty_s: 'General / done CS are cleared tomorrow morning',
      cs_imp_held: '⏸️ On hold', cs_imp_done_btn: '✅ Mark done', cs_imp_hold_btn: '⏸ Hold',
      cs_imp_back: '↩️ Release hold', cs_imp_backed: '↩️ Hold released', cs_imp_done_toast: '✅ {n} done',
      cs_imp_past: 'Past days do not keep CS records — only critical CS (wrong delivery · wrong payment) remain',
      nextday_t: '🌙 Tomorrow morning auto cleanup', nextday_keep: 'Keep', nextday_clear: 'Clear screen',
      nextday_rule: 'Keep: wrong delivery · wrong payment | Clear: normal invoices · keep requests · general/done CS (backed up to archive)',
      nextday_keepnote: '🏷 Keep requests never become CS — shown only as a tiny badge in the list',
      p30_undated: '🗂 {n} old AI tags without a date are kept separately (undated) — not mixed into this date',
      p30_day_empty: 'No packing items registered on {d}',
      p30_prev_left: '📅 {n} unfinished from earlier dates — pick that date in 📅 calendar',
      ai_day_head: '📅 {d}', ai_day_none: '📅 No AI test data for {d} · last AI data {a}',
      ai_day_go: 'Go to that date', ai_day_src: 'AI test data date {a}',
      /* ── v31: lock / owner 1-tap (same as Dream Sales) ── */
      rb_owner: '🔓 <b>Owner mode</b> — final parcel check · invoice approval',
      rb_staff: '🔒 <b>Staff mode</b> — 📦 Morning pack · CS · Ship requests',
      rb_lock: '🔒 Lock', rb_ownerbtn: '🔑 Owner',
      rb_lock_aria: 'Lock to staff mode', rb_owner_aria: 'Enter owner PIN for owner mode',
      rb_gate_sub: 'Owner PIN (4 digits)',
      rb_to_staff: '🔒 Switched to staff mode', rb_to_owner: '🔓 Owner mode — final parcel check is open',
      c_review: 'Waiting for owner', c_ship: 'To invoice', c_pay: 'Payment unchecked',
      sec_review: '👀 Owner check', sec_right: 'Original ↔ invoice address',
      p_src: '📄 What the customer sent', p_dst: '✅ Address for the invoice',
      f_name: 'Name', f_addr: 'Address', f_zip: 'ZIP', f_phone: 'Phone', f_msg: 'Message',
      a_ok: '✅ Confirm — send to invoice', a_edit: '✏️ Edit', a_hold: '📦 Combine-hold',
      a_del: '🗑️ Delete', del_arm: 'Tap again to delete',
      s_cs: '💬 CS', s_pay: '💰 Payment', s_arch: '📂 Archive',
      bar_cj: '📥 Excel file · create + share', bar_close: '🌙 Close today',
      tag_new: 'New', tag_staff: 'Staff marked', tag_auto: 'Auto', tag_ai: 'AI read',
      cs_todo: 'Needs reply', cs_doing: 'In progress', cs_done: 'Solved',
      e_save: 'Save', e_cancel: 'Cancel',
      e_ai: '🤖 Read address (AI)', e_ai_again: '🤖 Read again (AI)', e_ai_sub: 'needs a key in settings',
      e_juso: '🔍 Find on juso', e_paste_ph: 'Paste (ZIP) road address', e_apply: 'Apply',
      ed_name: 'Name', ed_addr: 'Address · detail', ed_zip: 'ZIP', ed_phone: 'Phone', ed_msg: 'Message',
      arch_title: '📂 Invoices by date', arch_n: 'items', arch_restore: '↩️ Restore this day',
      arch_arm: 'Tap again to restore', arch_empty: 'No saved invoices yet',
      empty_cs: 'No CS to check', empty_keep: 'No keep requests', empty_ship: 'No ship requests',
      empty_pay: 'No payment to check', lock: 'Lock (enter PIN again)', gear: 'Settings',
      p30_tab_pack: 'Morning pack', p30_tab_cs: 'CS', p30_tab_ship: 'Ship', p30_tab_input: 'Parcel input',
      p30_sum: 'Morning pack <b>{n}</b> people · <b>{m}</b> items · <b class="won">{w}</b> KRW',
      p30_f_all: 'All', p30_f_done: '🤖 AI checked', p30_f_warn: '⚠️ Needs check',
      p30_f_ship: '📦 Ship request', p30_f_cs: '💬 Needs CS',
      p30_guide: 'Staff parcel input <b>stays on its own tab</b> · for ship requests parcel info is <b>filled in by AI</b>',
      p30_cnt: '<b>Total</b> {n}', p30_won: ' KRW', p30_src_tt: 'TikTok', p30_src_fb: 'Facebook',
      p30_ai_head: '🤖 AI big check', p30_ai_sub: 'Auto at 8 AM · tap to change',
      p30_pay_on: '✅ Payment OK', p30_pay_off: '⚠️ Check payment',
      p30_pay_on_s: 'AI: paid', p30_pay_off_s: 'AI: payment to check',
      p30_ship_t: '📦 Ship request', p30_ship_on_s: 'AI: ship requested', p30_ship_off_s: 'Keep request · on hold',
      p30_cs_t: '💬 CS needed', p30_cs_on_s: 'AI: needs check', p30_cs_off_s: 'None',
      p30_st_paid: '🤖 AI paid', p30_st_need: '⚠️ Check payment',
      p30_fee: 'Items <b>{a}</b> KRW + shipping <b>{b}</b> KRW', p30_fee_free: 'Items <b>{a}</b> KRW + shipping <b>free</b>',
      p30_pack: '✅ Packed', p30_packed: '✅ Packed done', p30_keep: '📦 Keep',
      p30_wm_ship: 'SHIP', p30_wm_keep: 'KEEP',
      p30_foot: 'Cards <b>pre-checked by AI at 8 AM</b> · staff just fix the big checks and tap <b>✅ Packed</b> / <b>📦 Keep</b>',
      p30_empty: 'No customers match this filter', p30_none: 'No customers to pack today',
      p30_loading: 'Loading the Dream Sales customer list…',
      p30_err: 'Could not load the Dream Sales customer list — check the connection',
      p30_reload: '🔄 Reload',
      bar_a4: '🖨️ A4 print · share',
      a4_title: 'Morning pack list', a4_bundle: 'Set {i}/{n}', a4_cap: 'Set {i}/{n} · {d}',
      a4_today: 'Today ({d})', a4_printed: 'Printed {t}',
      a4_sum: 'Customers {n} · Items {m} · 📦 Ship {s} · 📦 Keep {k} · ⚠️ Payment to check {u} · Total {w} KRW',
      a4_h_cust: 'Customer', a4_h_no: 'Item no.', a4_h_sum: 'Total', a4_h_pay: 'Paid', a4_h_st: 'Ship / Keep',
      a4_paid: 'Paid', a4_unpaid: 'Unpaid', a4_st_ship: '📦 Ship', a4_st_keep: '📦 Keep',
      a4_tot: 'Total ({n} people · set {i}/{p})', a4_all: 'All {n} people {w} KRW',
      a4_brand: 'Dream Studio Vintage · TikTok @dreamstudiovtg20',
      a4_save: '📥 Save PNG · share', a4_print: '🖨️ Print (PC)',
      a4_saved: '📥 Saved {n} A4 set(s) as PNG', a4_printing: '🖨️ Print dialog opened',
      a4_loading: 'Loading the morning pack list…', a4_empty: 'No customers to pack today',
      day_n: 'days', back: '← Back', no_name: '(no name)', no_addr: 'No address',
      amount_ph: 'Amount', photo_n: 'photos', src_photo: 'address photo', big_photo: 'View large',
      box_n: 'boxes', q_more: 'more',
      r_title: '🚨 Returns · Exchange · Wrong delivery · Pickup',
      r_sub: '<b>{n}</b> return / exchange / wrong / pickup items · still here today',
      r_keep: 'Stays <b>every day</b> until you press <b>Solved</b> · days shown as <b>D+</b>',
      r_all: 'All', r_hot: 'Important', r_old: 'since {d}', r_reply_wait: 'Waiting reply',
      r_sec_hot: 'Important · do first', r_sec_norm: 'Normal',
      r_sec_hot_r: 'pinned on top daily', r_sec_norm_r: 'gone when solved',
      r_return: 'Return', r_change: 'Exchange', r_wrong: 'Wrong delivery', r_pickup: 'Pickup · delivery check',
      r_return_s: 'Bad address → resend', r_change_s: 'Size or colour swap',
      r_wrong_s: 'Other house · lost', r_pickup_s: 'Driver no-show · delay',
      r_reg_open: '＋ New item · photo · note', r_reg_type: 'uses the type picked above',
      r_reg_fb: '＋ Facebook name', r_reg_memo: 'One-line note — e.g. box 3 · driver didn’t come',
      r_reg_photo: 'Photo', r_reg_add: 'Add',
      r_fb: '💬 FB chat', r_resend: '📦 Add resend invoice', r_resend_done: '📦 Resend invoice added',
      r_done: '✅ Solved', r_note: 'Stays here every day until you press Solved',
      r_claim: 'Carrier claim', r_claim_ph: 'e.g. call CJ 1588-1255 for pickup',
      r_claim_ok: 'Claim note saved',
      r_day: 'days',
      r_empty: 'No returns, exchanges, wrong deliveries or pickups yet',
      r_empty_f: 'Nothing of this type right now',
      r_reg_need: 'Add a photo, a Facebook name or a note',
      r_reg_ok: '✅ Added to the return board',
      r_done_ok: '✅ Moved to solved',
      r_undo_ok: '↩️ Put back in the list',
      r_resend_ok: '📦 Sent to the resend invoice list — the owner still checks it',
      r_resend_already: 'Already on the resend invoice list',
      r_help: '📖 How to fix · CJ tracking',
      r_help_cj_t: 'CJ delivery · return tracking',
      r_help_cj_p: 'Copy the tracking number and check it on the CJ site.',
      r_help_ret_t: 'Return handling',
      r_help_ret_p: 'Ask the customer for the new address → fix name and phone → add the resend invoice.',
      r_help_pick_t: 'Driver no-show',
      r_help_pick_p: 'If pickup is past D+2, call CJ 1588-1255 to chase it.',
      r_help_wrong_t: 'Wrong delivery · exchange',
      r_help_wrong_p: 'Get the customer photo first → collect → resend or close with a carrier claim.',
      r_help_claim_b: '💰 Note it in the claim box',
      r_done_list: '✅ Solved {n}', r_undo: '↩️ Undo',
      r_st_return: 'Returned|Rechecking|Ready to resend|Done',
      r_st_change: 'Requested|Item arrived|Resend',
      r_st_wrong: 'Checking|Collected|Resend',
      r_st_pickup: 'Pickup asked|Picked up|Resend',
      /* ── v21 (2026-12-17) ── */
      q_ph: 'FB name · name · phone',
      q_none: 'No customer found',
      arch_btn: '📁 Address archive',
      arch_t: '📁 Address archive',
      arch_s: 'Past shipped addresses are kept as memory · they do not come back to today’s list',
      arch_today: 'Today',
      arch_memo: 'memory',
      arch_empty: 'No archived address yet',
      arch_savebtn: '💾 Save checked', arch_save_toast: '💾 Saved {n} checked items to the {d} archive',
      arch_save_none: 'Nothing checked to save',
      arch_own_t: '📂 Address archive',
      arch_orig_ai: '📄 Original · 🤖 AI analysis', arch_view: 'View ▾', arch_hide: 'Hide ▴',
      arch_orig: '📄 Original', arch_ai: '🤖 AI analysis', arch_ai_done: 'done', arch_no_raw: 'No original text',
      arch_pick: 'Select', arch_total: '{n} total', arch_dn: '{n} items', arch_paren: ' ({n})',
      arch_rest_btn: '↩️ Restore', arch_xlsx_btn: '📥 CJ invoice Excel + share',
      arch_rest_ok: '↩️ Restored {n} items to the board', arch_rest_need: 'Check items to restore first',
      arch_xlsx_need: 'Check items for the invoice first',
      arch_xlsx: '📥 Create & share Excel again',
      arch_xlsx_note: 'Builds the Excel again from the invoices kept for this day and shares it',
      rev_ok_btn: '✅ Confirm',
      a_undo: '↩️ Undo', undo_none: 'Nothing to undo', undo_ok: '↩️ Undone',
      undo_del_ok: '↩️ Back on the board', undo_del_t: 'Just deleted', undo_del_btn: '↩️ Undo',
      undo_ok_t: 'Just confirmed', undo_keep_t: 'Just released', undo_pay_t: 'Just marked paid',
      undo_off: 'This card has nothing to undo',
      del_ok_owner: '🗑️ Deleted — bring it back with ↩️ Undo above', del_ok_staff: '🗑️ Deleted — bring it back with ↩️ Undo above',
      cs_t_reply: 'Waiting reply',
      cs_t_ret: 'Return·Change', cs_t_ret_full: 'Return · exchange · wrong · pickup',
      cs_t_all: 'All',
      cs_title: '💬 CS check',
      cs_sub: 'Waiting <b>{a}</b> · On hold <b class="h">{h}</b> · Return·Change <b class="r">{b}</b> · still here today',
      cs_hint: 'Switch with one tap — reply and return·exchange·wrong·pickup in one screen',
      cs_sec_reply: 'Waiting reply',
      ship_t: 'Invoices saved today',
      ship_sub: 'AI read {a} · new {b}',
      ship_warn: '⚠️ needs a check {n}',
      ship_n: '{n}',
      sel_all: 'Select all',
      sel_cnt: '{a}/{b} selected',
      sel_note: 'Only the {n} checked items go into the Excel file',
      xsel: '📥 Make CJ invoice Excel for the {n} selected',
      xsel_none: 'Check the customers to invoice first',
      xsel_arch: 'Downloaded items move to today’s archive',
      xsel_wait: 'Only items checked by the owner or Pickle can be printed',
      xsel_gate: 'Only the {m} checked items go out — the {n} not yet checked are left out',
      xsel_done: '📄 Made the CJ invoice Excel for {n}',
      own_ok: '✅ Owner checked',
      own_pkl: '✅ Pickle checked',
      own_wait: '⏳ Not checked yet',
      ai_done: '✅ AI analysed',
      chk_done: '✅ Checked',
      w_prov: "⚠️ No province — filled '{p}'",
      w_typo: '⚠️ Typo fixed · {a} → {b}',
      w_dup: '⚠️ Possible duplicate · same number as {n}',
      w_dup2: '⚠️ Possible duplicate · same address',
      w_photo: '⚠️ Blurry photo · address unclear',
      w_addr: '⚠️ Address unclear — check photo or text',
      w_need: 'needs a check',
      ai_run: '🤖 AI first pass running…',
      ai_ok: '🤖 AI first pass done — check the card badges',
      ai_skip: 'No AI key — skipped the AI pass and checked what can be checked'      ,
      /* ── v27 (2026-12-21) ── */
      cs_t_wait: 'Waiting', cs_t_hold: 'On hold', cs_t_done: 'Done',
      csx_prev: 'Previous customer', csx_next: 'Next customer',
      csx_prog: '<b>{i}</b> / {n}<span class="sd">·</span><em class="{cls}">{w}</em>',
      csx_unit_wait: 'Waiting {n}', csx_unit_hold: 'On hold {n}', csx_unit_done: 'Done {n}',
      csx_plat: 'Facebook',
      csx_b_wait: '🔴 Needs reply', csx_b_hold: '⏸️ On hold', csx_b_done: '✅ Done',
      csx_last: '🕐 {t}', csx_dplus: 'D+{n}',
      csx_cs_lab: '💬 CS summary',
      csx_hold_lab: '⏸️ Hold reason', csx_hold_at: 'Held {t}',
      csx_cap_lab: '📷 Messenger chat capture', csx_zoom_full: 'View full ⤢',
      csx_zoom_hint: '🔍 Tap to view full size', csx_cap_n: 'All {n} photos', csx_cap_page: '{i} / {n}',
      csx_cap_none_t: 'No chat capture yet', csx_cap_none_s: 'Open Facebook chat to check the message',
      csx_cap_alt: 'Facebook chat capture', csx_zoom_aria: 'View full chat capture',
      csx_z_title: '{n} · Facebook chat capture',
      csx_b_fb: '💬 Open Facebook chat', csx_b_copy: '📋 Copy suggested reply',
      csx_btn_hold: '⏸️ Hold', csx_btn_done: '✅ Mark done', csx_btn_back: '↩️ Back to waiting',
      csx_hs_t: 'Put this on hold?', csx_hs_s: 'Customer: {n} · Keep it here to check again later',
      csx_hs_c1: 'Waiting for reply', csx_hs_c2: 'After owner check', csx_hs_c3: 'After payment check', csx_hs_c4: 'Check again tomorrow',
      csx_hs_memo: 'Hold note, one line (optional)', csx_hs_cancel: 'Cancel', csx_hs_ok: '⏸️ Hold',
      csx_empty_wait_t: '🎉 All waiting CS handled', csx_empty_wait_s: 'Check the On hold tab for items you kept',
      csx_empty_hold_t: '⏸️ Nothing on hold', csx_empty_hold_s: 'Put things you wait on or check later in ⏸️ Hold',
      csx_empty_done_t: 'No completed CS yet', csx_empty_done_s: 'Items you mark ✅ Done collect here',
      csx_toast_hold: '⏸️ Moved {n} to On hold', csx_toast_back: '↩️ {n} is back to Waiting',
      csx_toast_done: '✅ {n} marked done · next customer', csx_toast_copy: '📋 Suggested reply copied',
      csx_notice_hold: '⏸️ {n} moved to On hold · next customer',
      csx_notice_done: '✅ {n} marked done · moved to the next customer',
      csx_notice_back: '↩️ {n} is back to Waiting',
      csx_chip_paid: 'Paid', csx_chip_unpaid: 'Unpaid', csx_chip_check: 'Needs check',
      csx_chip_slip: 'Slip', csx_chip_waitpay: 'Payment due', csx_chip_return: 'Return', csx_chip_exchange: 'Exchange',
      csx_chip_refund: 'Refund', csx_chip_addr: 'Address', csx_chip_track: 'Track parcel', csx_chip_lost: 'Not received',
      csx_chip_stmt: 'Statement', csx_chip_job: 'Job inquiry', csx_chip_price: 'Price question', csx_chip_waitreply: 'Needs reply',
      /* ── v33: top date bar · calendar popup · date-grouped address archive ── */
      dd_yday: 'Yesterday', dd_today: 'Today',
      dd_datebar_aria: 'Change date', dd_cal_aria: 'Pick a date',
      dd_prev_m: 'Previous month', dd_next_m: 'Next month', dd_close: 'Close',
      dd_ym: '{y}-{m}',
      dd_cal_hint: 'Number under a date = <b>archived addresses</b> that day · tap to switch',
      dd_other: 'Other date', dd_go: 'Go',
      dd_past_txt: 'Viewing the archived copy · all tabs use this date', dd_to_today: 'Today ↩️',
      dd_no_rec: 'No archived record for {d}', dd_switched: '📅 Switched to {d}',
      dd_past_cs: 'Past archives have no CS records',
      dd_past_input: 'You cannot enter parcels on a past archive — go back to today',
      dd_work_today: '🏢 Live work uses today',
      dd_note_1150: 'At <b>11:50 PM</b> today’s addresses move into the date archive',
      dd_days: ' days', dd_alln: 'View all {n} ▸', dd_less: 'Collapse ▴', dd_more_days: 'Show older dates',
      dd_past_badge: '📦 Archived {d}', dd_boxes: '📦 {n} boxes', dd_past_t: '📦 Archived addresses {d}',
      dd_past_empty: 'No archived addresses for {d}',
      a4_st_arch: '📦 Archived', a4_none: '—',
      a4_sum_past: 'Customers {n} · Items {m} · Total {w} KRW · 📦 {d} archive',
      /* ── v35 ── */
      v35_cal: 'Calendar',
      v35_aux_keep: '🔖 Keep', v35_aux_ship: '🚚 Ship request', v35_aux_arch: '📁 Archive', v35_aux_ai: '🤖 AI',
      v35_th_keep: 'ฝากเก็บ', v35_th_ship: 'ขอส่ง', v35_th_arch: 'คลัง',
      v35_close: '☰ Menu',
      hd_lock_aria: 'Switch owner · staff (lock)',
      v35_search_ph: 'Search FB · TikTok ID',
      v35_res: 'Results', v35_ppl: '{n}', v35_times: '{n} purchases',
      v35_keep_head: '🔖 Keep search',
      v35_keep_hint: 'Type a FB · TikTok ID to see the last month of purchases',
      v35_keep_foot1: 'Only the last 30 days kept · auto-removed',
      v35_keep_foot2: 'Keep shows only here · never on the main screen',
      v35_none_res: 'No results',
      v35_loading: 'Loading…', v35_ld_err: 'Could not load — check the connection',
      v35_ship_head: '🚚 Ship requests',
      v35_ship_empty: '{d} · No ship requests',
      v35_ship_note: 'Addresses are not shown here · purchase info only',
      v35_pack_empty: '{d} · No sales · 0 to pack',
      v35_sum: 'Pack <b>{n}</b> · Items <b>{m}</b> · <span class="won">Total <b>{w} KRW</b></span>',
      v35_cs_wrong: 'Wrong delivery', v35_cs_refund: 'Refund', v35_cs_late: 'Late delivery', v35_cs_change: 'Exchange',
      v35_cs_imp: 'Critical CS <b>{n}</b>', v35_rollover: 'Carried over 0',
      v35_cs_note1: '🌅 Missed critical CS shows in the 8 AM report',
      v35_cs_note2: 'General CS · past days stay off screen and are kept in archive only',
      v35_cs_empty: 'No critical CS',
      v35_cs_msg: '💬 Message',
      v35_reg_none: '{d} · None registered',
      v35_ord_no: 'Order #{n}',
      v35_hub_pack: '📦 Morning pack', v35_hub_cs: '💬 CS', v35_hub_input: '✍️ Parcel input',
      v35_hub_pack_s: 'แพ็คเช้า · Today {n}', v35_hub_cs_s: 'ตรวจ CS · Today {n}', v35_hub_input_s: 'กรอกพัสดุ · Today',
      v35_hub_today: 'Today {d} · this date only',
      v35_hub_n: '{n}', v35_hub_cs_n: '{n}',
      v35_ph_name: 'Name', v35_ph_tel: 'Phone', v35_ph_addr: 'Address', v35_ph_pay: 'Paid', v35_ph_req: 'Request',
      v35_src_photo: 'Photo', v35_ai_done: 'Done', v35_ai_wait: '—',
      v35_nophoto: 'No address photo',
      v35_pack_chk_aria: 'Mark packed',
      v37_pack_done: 'Packed',
      /* ── v40 (2026-12-30): 🔍 customer search · purchase history by date ── */
      v40_search_ph: 'Find customer',
      v40_search_aria: 'Search customer — TikTok · Facebook · name · phone',
      v40_clear_aria: 'Clear search',
      v40_res: 'Search results {n}',
      v40_nohit: '"{q}" — no results',
      v40_nohit2: 'Try TikTok · Facebook name · name · phone',
      v40_res_close: '✕ Close',
      v40_hist: '🧾 Purchase history',
      v40_hist_n: 'Total {n} · {w} KRW',
      v40_total: 'Total {n} items · {w} KRW',
      v40_day_sum: 'Total {n} · {w} KRW',
      v40_item: '#{no} ({w})',
      v40_find_aria: 'Search this customer',
      v40_cam_aria: 'View {n} photos',
      /* ── v41 (2026-12-30): latest purchase date on search result card ── */
      v40_last: 'Latest {d}',
      v40_nolast: 'No purchases',
      /* ── v42 (2026-12-30): stamp watermark · slim bottom row (status pill + individual shot thumbs) ── */
      v42_paid: 'PAID', v42_ship: 'SHIP', v42_keep: 'KEEP',
      v42_baht: 'CHECK THB', v42_claim: 'CHECK PAID',
      v42_payshot: 'Payment shot', v42_csshot: 'CS shot',
      v42_bank: 'KBank check', v42_zoom_aria: 'View {t} larger',
      v44_notice_ok: 'OK', v44_notice_head: '📢 Notice',
      v44_zhint: 'Tap → one at a time',
      /* ── v45 (2026-12-31): 📋 copy-Facebook-ID button beside 🔍 ── */
      v45_copy_aria: 'Copy Facebook ID'
    }
  };
  function R(k) {
    var d = D[LANG] || D.ko;
    return (d && d[k] !== undefined) ? d[k] : (D.ko[k] !== undefined ? D.ko[k] : k);
  }
  function L3(ko, th, en) { return LANG === 'en' ? en : (LANG === 'th' ? th : ko); }

  /* ── 상태 ─────────────────────────────────────────────── */
  var ROLE = '';                 /* 'staff' | 'owner' */
  var STAB = '';                 /* 직원: 열린 보드 '' (접힘) | cs | keep | ship — 2026-12-16 첫 화면은 늘 접힘 */
  var OTAB = '';                 /* 사장: 열린 보드 '' (접힘) | cs | keep | ship */
  var PICKL = {};                /* 🤖 피클 답변 시키기 안내를 펼친 카드 */
  var OVIEW = 'work';            /* 사장: pack(① 택배포장·아침 포장) | work(② 사장주소확인) | cs(③ CS 확인) | ai(🤖 AI 테스트) (v34) */
  var OSUB = '';                 /* 사장: '' | 'pay' (② 사장주소확인 안의 입금 목록) */
  var OCSF = '';                 /* v34 — ③ CS 확인 필터 '' 전체 | 'wrong' 오배송 | 'pay' 오입금 */
  var RBSW = '';                 /* v31 — 역할 전환 직후 보여 줄 화면: 'pack' 이면 사장님이 📦 아침 포장 보드로 바로 */
  var OPEN = {};                 /* 펼친 카드 id */
  var EDIT = {};                 /* 수정 중인 카드 {name,address,zip,phone,msg} */
  var QOPEN = {};                /* 원본 글 펼침 */
  var DAYOPEN = {};              /* 보관함에서 펼친 날짜 */
  var ARM = '';                  /* 복구 1탭 무장 */
  var ARMT = null;
  var drPend = [];               /* 주소 사진 (이 화면에서 만든 것) */
  var drSlip = [];               /* 입금 캡처 */
  var Q = { cs: '', keep: '', ship: '', rev: '', arch: '' };   /* 🔍 목록 검색어 (v21) */
  var SEL = {};                 /* 🚚 발송 요청 — 체크한 고객 id (v21) */
  var DEL = {};                 /* 🗑️ 삭제 — 한 번 더 누르기를 기다리는 고객 id (v22) */
  var RTAB = 'wait';            /* 💬 CS 확인 탭: wait 답장 대기 | hold 보류 | ret 반송·교환 | done 확인완료 (v27) */
  var CSX = { cur: { wait: 0, hold: 0, done: 0 }, notice: null, hs: null, zoom: null, page: {}, regFb: '', regMemo: '', ho: null };  /* v27 큰화면 CS 보드 · v34 ho = 방금 1탭 보류한 손님 {id,name,memo} */
  var ARPOP = false;            /* 📁 주소 보관함 열림 (v21) */
  var ASEL = {};                /* 📂 주소 보관함 — 체크한 행 key (v24 · 사장 전용) */
  var AOPEN = {};               /* 📄 원본 · 🤖 AI 분석 펼친 행 key (v24 — 보관함 key · 사장 보드 card:종류:id) */
  var UNDO = {};                /* ↩️ 복구 — id 별로 방금 바꾼 값(prev) · 방금 지운 건(del) 기억 (v25) */
  var UNDEL = [];               /* 🗑️ 최근 지운 id (지운 순서) — 위 복구 줄에 쓴다 (v25) */
  var ui = {};                   /* 자주 쓰는 요소 */
  var aiNode = null, aiParent = null, cloudBar = null;
  var built = '';
  var builtLang = '';

  /* ── v33 (2026-12-23 · 승인 시안 _dream_delivery_v33_date_preview) — 날짜별 보관 · 상단 📅 달력 ──
     · VD = 보고 있는 날짜. '' = 오늘(라이브 보드) · 'YYYY-MM-DD' = 그날 보관본(getDaylog(d).items)
     · 오늘 화면은 v32 그대로(드림 정산 고객 분류표 · 실시간 제목)이고, 지난 날짜는 daylog/{날짜} 만 읽는다(쓰기 없음). */
  var VD = '';                   /* '' = 오늘(라이브) | 'YYYY-MM-DD' = 그날 보관본 */
  var CALOPEN = false;           /* 📅 달력 팝업 열림 */
  var CALM = '';                 /* 달력에서 보고 있는 달 'YYYY-MM' */
  var ARGOPEN = {};              /* 📁 주소 보관함 날짜 묶음 펼침 { 'YYYY-MM-DD': true/false } */
  var ARGALLD = {};              /* 그 날짜 묶음 전부 보기 */
  var ARGALL = false;            /* 지난 날짜 더 보기 */
  var ARG_SHOWN = 4;             /* 기본은 최근 4일 묶음(오늘 + 3일)만 */

  /* ── v35 (2026-12-24 · 승인 시안 work/dd_v35_mockup) — 날짜별 초단순 · 3축 + 보조 버튼 ──
     · AUX = 사장 보조 화면: '' | 'keep'(킵 검색) | 'ship'(발송요청)
     · KSQ/SHQ = 킵 검색 · 발송요청 검색어
     · KS = 드림 정산 판매(sales)+킵(keep) 문서를 읽어 만든 『최근 30일 구매 이력』(읽기 전용 · 원본 삭제 없음) */
  var AUX = '';
  var KSQ = '';
  var SHQ = '';
  var KS = { ok: false, loading: false, err: false, at: 0, cust: [], byKey: {}, from: '' };
  /* v40 (2026-12-30) — 🔍 고객 검색(전 날짜 구매기록 · 날짜별 묶음 · 보낸 사진) 상태. 원천은 전부 읽기 전용. */
  var V40 = { q: '', open: {}, ok: false, loading: false, err: false, at: 0, list: [], byKey: {} };

  /* ── v44 (2026-12-31 · 지원님 승인) — 🔍 검색 카드 도장·하단 스샷 · 밝은 아이콘·배지 · 한·태 공지 팝업(하루 1회) ──
     · 공지: 앱에 들어올 때(역할 들어가기) 하루 한 번만 — localStorage 'dd_v44_notice_YYYY-MM-DD' (기기 안에만 · Firestore 저장 X)
       [확인 / รับทราบ] 을 누르면 닫히고 그 날은 다시 안 뜬다. */
  var V44N = { open: false };
  var V44N_PRE = 'dd_v44_notice_';
  var V44_NOTE = {
    ko: 'AI 도장(입금완료/발송 · 킵 · 바트 확인)은 1차 참고용입니다. 최종 발송 전 입금자명 · 금액 · 바트 입금 · 주소/킵 여부를 꼭 한 번 더 확인해 주세요!',
    th: 'ตราประทับ AI (โอนแล้ว/ส่งเลย · ฝากเก็บ · เช็กบาท) ใช้สำหรับอ้างอิงเบื้องต้นเท่านั้นค่ะ ก่อนแพ็กส่ง กรุณาเช็ก ชื่อผู้โอน · ยอดเงิน · ยอดเงินบาท · ที่อยู่/ฝากถุง อีกครั้งนะคะ',
    en: 'AI stamps (PAID/SHIP · KEEP · CHECK THB) are a first reference only. Before packing, please double-check the depositor name, the amount, THB payment and the address/keep request.'
  };
  /* 밝은 컬러 SVG 아이콘 (v44) — 아침포장 상자 · 돋보기 · 틱톡 · 페이스북 */
  var V44_SVG_BOX = '<svg viewBox="0 0 36 36" width="24" height="24" aria-hidden="true"><rect x="5.5" y="13.5" width="25" height="16.5" rx="4.2" fill="#F4B266"/><rect x="5.5" y="13.5" width="25" height="5.4" rx="2.6" fill="#FF8468"/><rect x="15.6" y="13.5" width="4.8" height="16.5" fill="#FFF3DC" opacity=".92"/><circle cx="12.2" cy="23.4" r="1.5" fill="#7A4E22" opacity=".55"/><circle cx="23.8" cy="23.4" r="1.5" fill="#7A4E22" opacity=".55"/><path d="M15.1 24.7c1.7 1.9 4.1 1.9 5.8 0" stroke="#7A4E22" stroke-width="1.6" stroke-linecap="round" fill="none" opacity=".7"/><path d="M27.5 5.2l.9 2.1 2.1.9-2.1.9-.9 2.1-.9-2.1-2.1-.9 2.1-.9z" fill="#FFC94D"/></svg>';
  var V44_SVG_SEARCH = '<svg viewBox="0 0 24 24" width="15" height="15" aria-hidden="true"><circle cx="10.5" cy="10.5" r="6.2" fill="none" stroke="#17AF95" stroke-width="2.6"/><path d="M15.3 15.3l4.3 4.3" stroke="#17AF95" stroke-width="2.8" stroke-linecap="round"/><circle cx="8.4" cy="8.4" r="1.6" fill="#8FE6D6"/></svg>';
  var V44_SVG_TT = '<svg viewBox="0 0 24 24" width="11" height="11" aria-hidden="true"><path fill="#FF5C9E" d="M16 3c.6 2.3 2.1 3.7 4.4 4v3.1c-1.6.1-3-.3-4.4-1.2v6.3c0 3.8-2.6 5.8-5.7 5.8-2.8 0-5.3-2-5.3-5 0-3.2 2.7-5.2 6-4.8v3.2c-1.6-.5-2.8.3-2.8 1.6 0 1.1.9 1.9 2.1 1.9 1.4 0 2.3-.9 2.3-2.7V3H16z"/></svg>';
  var V44_SVG_FB = '<svg viewBox="0 0 24 24" width="11" height="11" aria-hidden="true"><circle cx="12" cy="12" r="11" fill="#fff"/><path fill="#1877F2" d="M13.5 21v-7h2.4l.4-2.8h-2.8V9.4c0-.8.2-1.4 1.4-1.4h1.5V5.5c-.3 0-1.2-.1-2.3-.1-2.3 0-3.9 1.4-3.9 4v2.2H7.9V14h2.3v7h3.3z"/></svg>';
  function v44NoticeSeen() { try { return localStorage.getItem(V44N_PRE + todayStr()) === '1'; } catch (e) { return true; } }
  function v44NoticeMark() { try { localStorage['setItem'](V44N_PRE + todayStr(), '1'); } catch (e) {} }
  function v44NoticeHtml() {
    return '<div class="d-scrim v44-scrim" id="dV44Notice">' +
      '<section class="v44-modal" role="dialog" aria-modal="true" aria-labelledby="dV44NHead">' +
        '<div class="v44-nh" id="dV44NHead"><span class="v44-nico" aria-hidden="true">' + V44_SVG_BOX + '</span>' + drEsc(String(R('v44_notice_head')).replace('📢 ', '')) + '</div>' +
        '<p class="v44-np ko">' + drEsc(V44_NOTE.ko) + '</p>' +
        '<p class="v44-np th">' + drEsc(V44_NOTE.th) + '</p>' +
        (LANG === 'en' ? '<p class="v44-np en">' + drEsc(V44_NOTE.en) + '</p>' : '') +
        '<button type="button" class="v44-ok" data-act="v44notice">' + drEsc(R('v44_notice_ok')) + '</button>' +
      '</section></div>';
  }
  function v44NoticePaint() {
    var root = $('ddRole');
    if (!root) return;
    var cur = $('dV44Notice');
    if (!V44N.open) { if (cur && cur.parentNode) cur.parentNode.removeChild(cur); return; }
    if (!cur) root.insertAdjacentHTML('beforeend', v44NoticeHtml());
    else cur.outerHTML = v44NoticeHtml();
  }

  function drShift(ds, n) {
    var p = String(ds || '').split('-').map(Number);
    var t = new Date(p[0], p[1] - 1, p[2] + n);
    return t.getFullYear() + '-' + pad2(t.getMonth() + 1) + '-' + pad2(t.getDate());
  }
  function drVdLabel(ds) { return mmdd(ds) + ' (' + wdName(ds) + ')'; }           /* 12/23 (수) */
  function drVdFull(ds) { return String(ds || '').replace(/-/g, '/') + ' (' + wdName(ds) + ')'; }   /* 2026/12/23 (수) */
  function drDateCurLbl(ds) { return drVdFull(ds); }        /* v35 — 상단 날짜 바: 2026/12/24 (목) */
  function drHeadSub() {
    return '<span class="d-role' + (ROLE === 'owner' ? ' own' : '') + '">' + R(ROLE === 'owner' ? 'role_owner' : 'role_staff') + '</span>' +
      (VD ? drEsc(drVdLabel(VD)) : (R('today') + ' ' + drToday()));
  }
  function drAgOpen(d, today) {
    if (ARGOPEN[d] !== undefined) return !!ARGOPEN[d];
    return d === (VD || today);
  }

  function $(id) { return document.getElementById(id); }
  function drEsc(s) {
    return String(s === null || s === undefined ? '' : s).replace(/[&<>"']/g, function (m) {
      return { '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;' }[m];
    });
  }
  function drHasThai(s) { return /[\u0E00-\u0E7F]/.test(String(s || '')); }

  /* ── v34 — 모든 탭 날짜 표기 · 날짜별 정리 (지원님: "모든탭 날짜 표기 날짜별 정리" · "자꾸 이월해서 충첩되니") ──
     · 사장(3535): 지금 보고 있는 날짜(VD || 오늘)에 등록된 것만 화면에 보인다 — 이월 중첩 없음.
       이전 날짜는 상단 📅 달력 / 📁 주소 보관함 / 보관본(daylog)에서만.
     · 직원(1515): 기존 그대로(drOwnerDayOn 은 항상 true). */
  function drDayKey(iso) {
    if (!iso) return '';
    var d;
    if (typeof iso === 'string' && /^\d{4}-\d{2}-\d{2}$/.test(iso)) d = parseDate(iso);
    else d = new Date(iso);
    if (isNaN(d.getTime())) return '';
    try { return dateStr(d); } catch (e) { return ''; }
  }
  function drOfDay(c, fields) {
    var f = fields || ['addedAt', 'csAt', 'holdAt', 'addrAt', 'ownerAt'];
    for (var i = 0; i < f.length; i++) {
      var k = drDayKey(c && c[f[i]]);
      if (k) return k;
    }
    return '';
  }
  function drOwnerDay() { return VD || todayStr(); }
  function drOwnerDayOn(c) { return ROLE !== 'owner' ? true : drOfDay(c) === drOwnerDay(); }
  function drOwnerAllToday() {
    var t = todayStr();
    return all().filter(function (c) { return drOfDay(c) === t; });
  }
  function drDayLabel(d) {
    d = d || drOwnerDay();
    return (d === todayStr() ? R('today') + ' ' : '') + drVdLabel(d);
  }
  /* ── v34 — 중요 CS = 오배송 · 오입금 (지원님: "중요건은 오배송 오입금") ──
     · 오배송: rkind 'wrong' 이거나 내용에 오배송·다른 집·분실
     · 오입금: 미입금/false 이거나 내용에 슬립·입금 확인·송금(โอน/สลิป)
     · 해결(done) 된 건은 중요 CS가 아니다 → 익일 정리 대상. */
  /* ── v35 — 중요 CS = 오배송 · 환불 · 배송 연착 · 교환 (시안 ③ · 지원님 확정) ──
     · 선택한 날짜 것만 표시(이월 0). 일반 CS · 지난 날짜 건은 화면에 안 띄우고 보관함(데이터)에만 저장(삭제 0건).
     · 기존 오입금 등 예전 분류 CS 문서는 지우지 않고 그대로 보존(화면에서만 분리). */
  var V35_CSK = ['wrong', 'refund', 'late', 'change'];
  function drCsKind35(c) {
    if (!c || c.cs === 'done' || c.doneAt) return '';
    var txt = [c.issue, c.raw, c.note].join(' ');
    if (c.rkind === 'wrong' || /오배송|ส่งผิด|ผิดบ้าน|ผิดคน|ผิดที่|ของคนอื่น|ได้เสื้อของคนอื่น|ได้ของคนอื่น/.test(txt)) return 'wrong';
    if (/환불|คืนเงิน|คืนยอด|ขอยกเลิก|ยกเลิก.*คืน|입금\s*후\s*취소|refund/i.test(txt)) return 'refund';
    if (c.rkind === 'change' || /교환|เปลี่ยนสินค้า|เปลี่ยนตัว|ขอเปลี่ยน/.test(txt)) return 'change';
    if (/배송\s*연착|연착|지연|늦어|미도착|아직.{0,6}(안|못)\s*(왔|받)|언제\s*(도착|와|올|มาถึง)|ตามสถานะพัสดุ|สถานะพัสดุ|เช็คของ|운송장\s*조회|조회\s*후\s*답장|ยังไม่ได้รับ|ถึงวันไหน|물건이 언제/.test(txt)) return 'late';
    return '';
  }
  function drCsDay35(c) { return drOfDay(c, ['csAt', 'addedAt', 'holdAt']); }
  function drCsImpList35(day) {
    day = day || drOwnerDay();
    return csRecords().filter(function (c) { return !!drCsKind35(c) && drCsDay35(c) === day; });
  }
  function drCsKindN35(day) {
    var m = { wrong: 0, refund: 0, late: 0, change: 0, all: 0 };
    drCsImpList35(day).forEach(function (c) { var k = drCsKind35(c); if (m[k] !== undefined) m[k]++; m.all++; });
    return m;
  }
  /* 예전 이름(다른 코드 호환) — v35 분류로 통일 */
  function drCsImpKind(c) { return drCsKind35(c); }
  function drCsImpList() { return drCsImpList35(drOwnerDay()); }
  function drCsGenToday() {
    var t = todayStr();
    return csRecords().filter(function (c) {
      return !drCsKind35(c) && c.cs !== 'done' && !c.doneAt && drCsDay35(c) === t;
    });
  }

  /* ── 데이터 갈래 ──────────────────────────────────────── */
  /* 사장 확인을 마친 건인가 — ownerAt 이 있으면 그 시각, 예전 데이터는 approved 로 본다 */
  function drOwnerOk(c) { return !!c.ownerAt || (c.approved === true && c.ownerAt === undefined); }
  /* 🔎 검수를 마친 건인가 — 사장(ownerAt/approved) 또는 피클(pickleChecked)이 검수한 건만
     직원 화면에서 송장으로 뽑을 수 있다 (v22 · 지원님 규칙: "검수는 나나 피클을 통해서만"). */
  function drChecked(c) { return drOwnerOk(c) || c.pickleChecked === true; }
  function drShip() { return all().filter(function (c) { return !!c.approved && !c.hold && drOwnerOk(c) && drOwnerDayOn(c); }); }
  function drReview() { return all().filter(function (c) { return !c.hold && !drOwnerOk(c) && drOwnerDayOn(c); }); }
  function drKeep() { return all().filter(function (c) { return !!c.hold && drOwnerDayOn(c); }); }
  /* 🚚 발송 요청 = 오늘 보드에 남아 있는 건
     · 아직 직원이 '송장 대상'으로 안 넘긴 건(사장 확인 전) + ✓ 검수를 마친 건(사장/피클).
     · 직원이 '✅ 송장 대상'을 누른 건은 예전처럼 사장 확인으로 넘어간다(여기서 내려감).
     v22 — 검수 완료된 건도 목록에 남겨 두어, 직원이 그 건만 골라 송장으로 뽑을 수 있게 했다.
     송장 엑셀로 나간 건은 ownerAt 이 찍혀 drLive 가 걸러 준다. */
  function drStaffShip() {
    return all().filter(function (c) {
      return !c.hold && drLive(c) && drOwnerDayOn(c) && (!c.approved || drChecked(c));
    });
  }

  /* ── 🔍 찾기 (페북 닉네임 · 이름 · 전화 · 주소) — v21 ─────────────
     직원이 번호 일부만 알아도, 페북 닉네임만 알아도 바로 걸리게 한다.
     공백·하이픈·괄호를 지우고 비교한다 (010-1234-5678 → 01012345678). */
  function drFlat(s) {
    return String(s === null || s === undefined ? '' : s).toLowerCase().replace(/[\s\-().]/g, '');
  }
  function drHit(c, q) {
    var n = drFlat(q);
    if (!n) return true;
    return drFlat([c.fb, c.name, c.phone, c.address, c.issue, c.raw].join(' ')).indexOf(n) >= 0;
  }
  function drHitList(list, q) { return q ? list.filter(function (c) { return drHit(c, q); }) : list; }
  function drQInput(kind) {
    return '<label class="d-qrow"><span class="qi">🔍</span>' +
      '<input type="text" data-q="' + kind + '" autocomplete="off" spellcheck="false" ' +
      'value="' + drEsc(Q[kind] || '') + '" placeholder="' + drEsc(R('q_ph')) + '" ' +
      'aria-label="' + drEsc(R('q_ph')) + '" /></label>';
  }

  /* ── 🚚 발송 요청 체크 (v21 → v22) — 체크한 건만 CJ 송장 엑셀로 ───────
     v22(2026-12-17 지원님 정정) — 목록 열람·체크는 누구나,
       사장(3535): 고른 그대로 내려받는다 = 그 선택이 그대로 검수 완료(ownerAt).
       직원(1515): **사장/피클 검수 완료된 건만** 내려받는다 (미검수 건은 잠금).
     화면은 지금 그대로이고, 여기서는 체크한 id 만 들고 있는다(저장하지 않음). */
  function drSelList() { return drStaffShip().filter(function (c) { return !!SEL[c.id]; }); }
  function drSelExportable() {
    var sel = drSelList();
    if (ROLE === 'owner') return sel;      /* 사장이 고르고 내려받는 것이 그대로 검수 완료 */
    return sel.filter(drChecked);          /* 직원은 검수 완료된 건만 (v22) */
  }
  function drCs() {
    return csRecords().filter(function (c) { return c.cs !== 'done'; });
  }
  /* 💬 CS 확인 통합(v21) — 답장 대기(반송 유형이 아닌 CS)만 따로 센다.
     반송·교환·오배송·수거는 rkind 로 갈래가 나뉘고 `해결됨(doneAt)` 전까지 매일 남는다. */
  function drReplyCs() {
    return drCs().filter(function (c) { return !c.rkind; });
  }
  function drCsN() {
    var n = drReplyCs().length;
    try { n += rOpenList().length; } catch (e) {}
    return n;
  }
  /* 아직 송장으로 나가지 않은 건 (보관함으로 넘어간 건은 빼고) */
  function drLive(c) { return !(drOwnerOk(c) && !c.approved); }
  function drPayList() {
    return all().filter(function (c) { return drLive(c) && c.paid !== true && drOwnerDayOn(c); });
  }
  function drFind(id) {
    var list = all(), i;
    for (i = 0; i < list.length; i++) if (list[i].id === id) return list[i];
    var cs = csRecords(), j;
    for (j = 0; j < cs.length; j++) if (cs[j].id === id) return cs[j];
    return null;
  }
  function drDays(c) {
    var t0 = c.holdAt || c.addedAt || c.csAt || '';
    var d = new Date(t0);
    if (isNaN(d.getTime())) return 0;
    return Math.max(1, Math.ceil((Date.now() - d.getTime()) / 86400000));
  }
  function drWhen(c) {
    var t0 = c.addedAt || c.csAt || c.holdAt || '';
    var d = new Date(t0);
    if (isNaN(d.getTime())) return '';
    function p(n) { return ('0' + n).slice(-2); }
    return p(d.getHours()) + ':' + p(d.getMinutes());
  }
  function drSummary(c) {
    var txt = String(c.issue || '').trim();
    if (txt) return txt;
    var raw = String(c.raw || '').replace(/\s+/g, ' ').trim();
    if (raw) return raw.length > 46 ? raw.slice(0, 46) + '…' : raw;
    if (c.hold) return R('v_hold');
    return c.approved ? R('v_ready') : '—';
  }
  function drPayCell(c) {
    var amt = won(c.amount) || '';
    if (c.paid === true) return '<span class="d-pill ok">' + R('v_paid') + '</span> ' + drEsc(amt);
    if (c.paid === false) return '<span class="d-pill red">' + R('v_unpaid') + '</span> ' + drEsc(amt);
    return '<span class="d-pill">' + R('v_check') + '</span> ' + drEsc(amt);
  }
  function drAddrCell(c) {
    var a = String(c.address || '').trim();
    if (!a) return R('no_addr');
    var jib = !ddHasRoad(a);
    return (c.zip ? '<b>' + drEsc(c.zip) + '</b> ' : '') + drEsc(a) +
      (jib ? ' <span class="d-pill">' + L3('도로명없음', 'ไม่มีถนน', 'jibun only') + '</span>' : '');
  }
  function drReadCell(c) {
    if (c.aiRead) return '<span class="d-pill teal">' + R('tag_ai') + '</span> ' +
      drEsc(String((c.aiRead.result && (c.aiRead.result.address || c.aiRead.result.zip)) || ''));
    if (c.roadSrc === 'juso') return R('tag_auto');
    if (c.roadSrc === 'owner') return L3('사장이 직접 확인', 'เจ้าของตรวจเอง', 'Checked by owner');
    if (c.roadSrc === 'parse' || c.roadSrc === '') return L3('글에서 읽음', 'อ่านจากข้อความ', 'Read from text');
    return '—';
  }

  /* ═══════════════════════════════════════════════════════════════════
     🤖 1차 GPT 자동 분석 + 2차 2중 검수 (v21 · 2026-12-17)
     ───────────────────────────────────────────────────────────────────
     · 1차: 직원이 `보드에 추가` · `송장으로 보내기` 를 누를 때, 아직 판독(aiRead)이
       없고 주소 사진이 있으면 GPT Vision(gpt-4o-mini)으로 이름·전화·우편번호·주소를 읽는다.
       → 키가 없거나 사진이 없으면 부과금 없이 건너뜀다(2차 검수는 그대로 돕니다).
     · 2차: 기기 안에서만 도는 검수 — 시·도 자동 보완 · 시·군·구 오타 보정 힌트 ·
       전화·주소 중복 의심 · 사진 흐림/주소 불명확. 결과는 고객 문서에 ai2 로 남간다.
     · 카드에는 ✅/⚠️ 배지로만 보여 준다 — 임의로 건을 빼거나 지우지 않는다
       (승인·송장은 지금처럼 사람이 사장 확인에서 한다).
     · 기존 고객 문서에 필드(ai2)만 더한다 — 새 저장 키는 만들지 않는다.
     ═══════════════════════════════════════════════════════════════════ */
  var DR_PROV = {};              /* '순천시' → '전라남도' — 한 곳에만 있는 이름만 */
  var DR_CITIES = [];            /* 알려진 시·군·구 (오타 보정 대조군) */
  (function () {
    var SRC = [
      '서울특별시:종로구,중구,용산구,성동구,광진구,동대문구,중랑구,성북구,강북구,도봉구,노원구,은평구,서대문구,마포구,양천구,강서구,구로구,금천구,영등포구,동작구,관악구,서초구,강남구,송파구,강동구',
      '부산광역시:중구,서구,동구,영도구,부산진구,동래구,남구,북구,해운대구,사하구,금정구,강서구,연제구,수영구,사상구,기장군',
      '대구광역시:중구,동구,서구,남구,북구,수성구,달서구,달성군,군위군',
      '인천광역시:중구,동구,미추홀구,연수구,남동구,부평구,계양구,서구,강화군,옹진군',
      '광주광역시:동구,서구,남구,북구,광산구',
      '대전광역시:동구,중구,서구,유성구,대덕구',
      '울산광역시:중구,남구,동구,북구,울주군',
      '세종특별자치시:',
      '경기도:수원시,성남시,의정부시,안양시,부천시,광명시,평택시,동두천시,안산시,고양시,과천시,구리시,남양주시,오산시,시흥시,군포시,의왕시,하남시,용인시,파주시,이천시,안성시,김포시,화성시,광주시,양주시,포천시,여주시,연천군,가평군,양평군',
      '강원특별자치도:춘천시,원주시,강릉시,동해시,태백시,속초시,삼척시,홍천군,횡성군,영월군,평창군,정선군,철원군,화천군,양구군,인제군,고성군,양양군',
      '충청북도:청주시,충주시,제천시,보은군,옥천군,영동군,증평군,진천군,괴산군,음성군,단양군',
      '충청남도:천안시,공주시,보령시,아산시,서산시,논산시,계룡시,당진시,금산군,부여군,서천군,청양군,홍성군,예산군,태안군',
      '전북특별자치도:전주시,군산시,익산시,정읍시,남원시,김제시,완주군,진안군,무주군,장수군,임실군,순창군,고창군,부안군',
      '전라남도:목포시,여수시,순천시,나주시,광양시,담양군,곡성군,구례군,고흥군,보성군,화순군,장흥군,강진군,해남군,영암군,무안군,함평군,영광군,장성군,완도군,진도군,신안군',
      '경상북도:포항시,경주시,김천시,안동시,구미시,영주시,영천시,상주시,문경시,경산시,의성군,청송군,영양군,영덕군,청도군,고령군,성주군,칠곡군,예천군,봉화군,울진군,울릉군',
      '경상남도:창원시,진주시,통영시,사천시,김해시,밀양시,거제시,양산시,의령군,함안군,창녕군,고성군,남해군,하동군,산청군,함양군,거창군,합천군',
      '제주특별자치도:제주시,서귀포시'
    ];
    var seen = {};
    SRC.forEach(function (row) {
      var cut = row.indexOf(':');
      var prov = row.slice(0, cut);
      var names = row.slice(cut + 1).split(',').filter(Boolean);
      names.forEach(function (nm) {
        DR_CITIES.push(nm);
        if (!seen[nm]) seen[nm] = [];
        seen[nm].push(prov);
      });
    });
    Object.keys(seen).forEach(function (nm) {
      if (seen[nm].length === 1) DR_PROV[nm] = seen[nm][0];
    });
  })();
  var DR_PROV_WORDS = ['서울특별시', '서울시', '서울', '부산광역시', '부산시', '부산', '대구광역시', '대구', '인천광역시', '인천',
    '광주광역시', '광주', '대전광역시', '대전', '울산광역시', '울산', '세종특별자치시', '세종',
    '경기도', '경기', '강원특별자치도', '강원도', '강원', '충청북도', '충북', '충청남도', '충남',
    '전북특별자치도', '전라북도', '전북', '전라남도', '전남', '경상북도', '경북', '경상남도', '경남',
    '제주특별자치도', '제주도', '제주'];

  /* '.' 한 글자만 다른가 (순전시 → 순천시) */
  function drNear1(a, b) {
    if (a === b) return false;
    if (Math.abs(a.length - b.length) > 1) return false;
    var i = 0;
    while (i < a.length && i < b.length && a.charAt(i) === b.charAt(i)) i++;
    if (a.length === b.length) return a.slice(i + 1) === b.slice(i + 1);
    if (a.length > b.length) return a.slice(i + 1) === b.slice(i);
    return a.slice(i) === b.slice(i + 1);
  }
  function drHasProv(s) {
    var t = String(s || '').trim();
    for (var i = 0; i < DR_PROV_WORDS.length; i++) {
      if (t.indexOf(DR_PROV_WORDS[i]) === 0) return true;
    }
    return false;
  }
  /* 사진이 흔들렸는가 — 작은 회색 그림의 라플라시안 분산 (낮으면 흔들림) */
  function drBlurScore(src) {
    return new Promise(function (resolve) {
      try {
        var im = new Image();
        im.onload = function () {
          try {
            var w = 64, h = 64;
            var cv = document.createElement('canvas');
            cv.width = w; cv.height = h;
            var cx = cv.getContext('2d');
            cx.drawImage(im, 0, 0, w, h);
            var d = cx.getImageData(0, 0, w, h).data;
            var g = [];
            for (var i = 0; i < d.length; i += 4) g.push(0.299 * d[i] + 0.587 * d[i + 1] + 0.114 * d[i + 2]);
            var sum = 0, sum2 = 0, n = 0;
            for (var y = 1; y < h - 1; y++) {
              for (var x = 1; x < w - 1; x++) {
                var k = y * w + x;
                var lap = 4 * g[k] - g[k - 1] - g[k + 1] - g[k - w] - g[k + w];
                sum += lap; sum2 += lap * lap; n++;
              }
            }
            var mean = sum / n;
            var varr = (sum2 / n) - mean * mean;
            resolve(Math.round(varr));
          } catch (e) { resolve(-1); }
        };
        im.onerror = function () { resolve(-1); };
        im.src = src;
      } catch (e) { resolve(-1); }
    });
  }

  /* 2차 검수 — 시·도 보완 · 오타 보정 · 중복 의심 · 사진 흐름/주소 불명확 */
  function drSecondPass(id, blur) {
    var c = drFind(id);
    if (!c || c._src === 'cs') return;
    var warns = [];
    var addr = String(c.address || '').trim();
    var fixed = {};
    var prevFix = (c.ai2 && c.ai2.fixed) || {};
    /* 앞서 자동으로 고쳐 둔 것은 배지를 그대로 남긴다 (사장이 확인할 때까지) */
    if (prevFix.typo && addr.indexOf(prevFix.typo.b) >= 0) {
      fixed.typo = { a: prevFix.typo.a, b: prevFix.typo.b };
      warns.push({ k: 'typo', a: prevFix.typo.a, b: prevFix.typo.b });
    }
    if (prevFix.prov && addr.indexOf(prevFix.prov) === 0) {
      fixed.prov = prevFix.prov;
      warns.push({ k: 'prov', p: prevFix.prov });
    }
    /* (1) 시·군·구 오타 — 알려진 이름과 한 글자만 다른 경우 보정
       · 시·도 이름(서울시·부산시 등)은 오타 후보로 보지 않는다 (v39 — '서울시'→'서산시' 오보정)
       · 앞에 이미 시·군·구 이름이 나온 뒤의 토큰은 하위 행정구(수원시 영통구·청주시 흥덕구 등)라
         DR_CITIES 에 없는 이름도 많으므로 건드리지 않는다 (v39 — '영통구'→'영도구' 오보정) */
    var out = [];
    var seenCity = false;
    addr.split(/\s+/).filter(Boolean).forEach(function (tk) {
      var bare = tk.replace(/[(),]/g, '');
      var known = DR_CITIES.indexOf(bare) >= 0;
      if (known) seenCity = true;
      if (/[시군구]$/.test(bare) && bare.length >= 2 && !known && !seenCity && DR_PROV_WORDS.indexOf(bare) < 0) {
        var cand = [], seen = {};
        DR_CITIES.forEach(function (nm) {
          if (seen[nm]) return;
          if (drNear1(bare, nm)) { seen[nm] = 1; cand.push(nm); }
        });
        if (cand.length === 1) {
          out.push(tk.replace(bare, cand[0]));
          if (!fixed.typo) {
            fixed.typo = { a: bare, b: cand[0] };
            warns.push({ k: 'typo', a: bare, b: cand[0] });
          }
          return;
        }
      }
      out.push(tk);
    });
    if (out.length) addr = out.join(' ');
    /* (2) 시·도 누락 — 시·군 이름이 한 곳에만 있으면 채워 준다 */
    if (addr && !drHasProv(addr)) {
      var toks = addr.split(/[\s,]+/).filter(Boolean);
      for (var i = 0; i < toks.length; i++) {
        var pv = DR_PROV[toks[i]];
        if (pv) {
          if (!fixed.prov) { fixed.prov = pv; warns.push({ k: 'prov', p: pv }); }
          addr = pv + ' ' + addr;
          break;
        }
      }
    }
    /* (3) 전화·주소 중복 의심 — 지금 보드의 다른 손님과 비교 */
    var ph = String(c.phone || '').replace(/[^0-9]/g, '');
    var dup = null, dupAddr = null;
    all().forEach(function (o) {
      if (!o || o.id === c.id) return;
      var op = String(o.phone || '').replace(/[^0-9]/g, '');
      if (ph && ph.length >= 9 && op === ph && !dup) {
        dup = String(o.fb || o.name || '').trim() || R('no_name');
      }
      if (!dupAddr && o.address && addr && String(o.address).replace(/\s+/g, '') === addr.replace(/\s+/g, '')) {
        dupAddr = String(o.fb || o.name || '').trim() || R('no_name');
      }
    });
    if (dup) warns.push({ k: 'dup', n: dup });
    else if (dupAddr) warns.push({ k: 'dup', n: dupAddr, addr: 1 });
    /* (4) 사진 흐름 · 주소 불명확 */
    var phs = drPhotos(c).filter(function (p) { return p.kind === 'addr'; });
    if (!addr || addr.replace(/\s+/g, '').length < 8) warns.push({ k: 'addr' });
    else if (!phs.length) warns.push({ k: 'photo' });
    else if (typeof blur === 'number' && blur >= 0 && blur < 40) warns.push({ k: 'photo' });
    var patch = {};
    if (addr !== String(c.address || '').trim()) patch.address = addr;
    var next = { at: nowISO(), warns: warns, fixed: fixed };
    if (typeof blur === 'number' && blur >= 0) next.blur = blur;
    var prev = c.ai2 || {};
    var same = JSON.stringify(prev.warns || []) === JSON.stringify(warns) &&
      JSON.stringify(prev.fixed || {}) === JSON.stringify(fixed) &&
      patch.address === undefined && prev.blur === next.blur;
    if (!same) {
      patch.ai2 = next;
      try { drSave(c.id, patch); } catch (e) {}
    }
  }

  /* 사진 흐름까지 포함한 2차 검수 (첫 주소 사진만 본다) */
  function drSecondPassAll(id) {
    var c = drFind(id);
    if (!c || c._src === 'cs') return Promise.resolve();
    var phs = drPhotos(c).filter(function (p) { return p.kind === 'addr'; });
    if (!phs.length) { drSecondPass(id); return Promise.resolve(); }
    return drBlurScore(phs[0].src).then(function (v) {
      drSecondPass(id, v);
    }, function () { drSecondPass(id); });
  }

  /* ── v23 1차 GPT + 2차 검수 — 보드에 추가 · 송장으로 보내기 순간에 돌린다 ──
     · 사진만 / 사진 밑 글(raw)만 / 둘 다 → 입력이 하나라도 있으면 무조건 gpt-4o-mini 1차 분석.
     · 공용 OpenAI 키는 로그인 뒤에 비동기로 온다 — 아직 안 왔으면 DD_AI.waitKey() 로 잠깐 기다린다.
     · 키 없음·연결 실패·한도 초과는 조용히 넘기지 않고 토스트로 알리며,
       사장 확인(3535)의 ✏️ 수정 안 🤖 다시 읽기 로 같은 일을 다시 돌릴 수 있다. */
  var DRAI = {};                 /* id 별 진행 중인 분석 (같은 건 두 번 부르지 않는다) */
  function drHasAiInput(c) {
    var ph = drPhotos(c).some(function (p) { return p.kind === 'addr'; });
    return ph || !!String(c.raw || c.issue || '').trim();
  }
  /* 행안부가 준 도로명주소를 기존 주소에 합친다 — 꼬리의 동·층·호 상세는 살린다 */
  function drMergeRoad(cur, road) {
    cur = String(cur || '').replace(/\s+/g, ' ').trim();
    road = String(road || '').replace(/\s+/g, ' ').trim();
    if (!cur) return road;
    if (!road) return cur;
    var nc = cur.replace(/\s+/g, ''), nr = road.replace(/\s+/g, '');
    if (nr && nc.indexOf(nr) >= 0) return cur;      /* 이미 도로명주소가 들어 있으면 그대로 */
    var det = '';
    var comma = cur.lastIndexOf(',');
    if (comma >= 0) det = cur.slice(comma + 1).trim();
    else {
      var tk = cur.split(' ');
      var i = tk.length - 1;
      while (i >= 1 && /(동|층|호|호수|Room|room|아파트|빌라|하우스|팰리스|오피스텔|타운|빌딩)\s*\d*$|^\d+\s*(동|층|호)$/.test(tk[i])) i--;
      if (i < tk.length - 1) det = tk.slice(i + 1).join(' ');
    }
    if (det && nr.indexOf(det.replace(/\s+/g, '').slice(0, 4)) >= 0) det = '';
    return (road + (det ? ' ' + det : '')).trim();
  }
  /* GPT 가 채운 주소 뒤 행안부 도로명주소 조회 — 가능할 때만 우편번호·정식 도로명 보완.
     브라우저 CORS 로 막히면 jusoSearch 가 표시를 남기고 조용히 넘어간다 (기존과 같음). */
  function drJusoRefine(id) {
    var c = drFind(id);
    if (!c || c._src === 'cs') return Promise.resolve(false);
    var cur = String(c.address || '').trim();
    if (!cur) return Promise.resolve(false);
    if (ddHasRoad(cur) && /^\d{5}$/.test(String(c.zip || '').trim())) return Promise.resolve(false);
    try { if (jusoBlocked()) return Promise.resolve(false); } catch (e) { return Promise.resolve(false); }
    return jusoSearch(cur).then(function (list) {
      if (!list || !list.length) return false;
      var best = list[0], fresh = drFind(id);
      if (!fresh) return false;
      var addrNew = drMergeRoad(String(fresh.address || '').trim() || cur, best.road);
      var patch = { address: addrNew, zip: best.zip || fresh.zip || '', roadSrc: 'juso', roadAt: nowISO(), roadAlts: list.slice(0, 3) };
      if (addrNew === String(fresh.address || '').trim() && patch.zip === String(fresh.zip || '').trim()) return false;
      drSave(id, patch);
      return true;
    }).catch(function () { return false; });
  }
  function drAutoRead(id, force) {
    var c = drFind(id);
    if (!c || c._src === 'cs') return Promise.resolve(false);
    if (DRAI[id]) return DRAI[id];
    drSecondPassAll(id);                       /* 2차는 기기에서 바로 (기다림 없음) */
    if (!force && c.aiRead) return Promise.resolve(true);    /* 이미 판독한 건은 다시 부르지 않는다 */
    var ai = window.DD_AI;
    if (!ai || typeof ai.read !== 'function') return Promise.resolve(false);
    if (!drHasAiInput(c)) return Promise.resolve(false);
    var p = (typeof ai.waitKey === 'function' ? ai.waitKey() : Promise.resolve(ai.enabled() ? 'k' : ''))
      .then(function (key) {
        if (!key) {
          toast(R('ai_skip'));
          return drJusoRefine(id).then(function () { return false; }, function () { return false; });
        }
        toast(R('ai_run'));
        return ai.read(id, { force: true }).then(function () {
          toast(R('ai_ok'));
          return drJusoRefine(id).then(function () { return true; }, function () { return true; });
        }, function (e) {
          var m = (e && e.message) ? e.message : '';
          if (m === 'no-key') toast(R('ai_skip'));
          else if (/Failed to fetch|NetworkError|Load failed/i.test(m)) {
            toast(L3('🤖 AI 연결이 막혔어요 — 사장 확인에서 🤖 다시 읽기를 눌러 주세요',
              '🤖 เชื่อมต่อ AI ไม่ได้ — กด 🤖 อ่านซ้ำที่หน้าเจ้าของ',
              '🤖 Could not reach AI — tap 🤖 Read again in the owner check'));
          } else if (/401|invalid_api_key|Incorrect API key/i.test(m)) {
            toast(L3('🤖 OpenAI 가 키를 거절했어요 — ⚙️ 설정에서 새 키를 넣어 주세요',
              '🤖 OpenAI ปฏิเสธคีย์ — ใส่คีย์ใหม่ใน ⚙️ ตั้งค่า',
              '🤖 OpenAI rejected the key — add a new key in ⚙️ Settings'));
          } else if (/429|quota|billing/i.test(m)) {
            toast(L3('🤖 OpenAI 사용 한도/결제 문제예요 — 키 계정의 결제·한도를 확인해 주세요',
              '🤖 โควตา/การชำระเงินของ OpenAI มีปัญหา',
              '🤖 OpenAI quota or billing problem'));
          } else {
            toast(L3('🤖 AI 1차 분석 실패 — ' + (m || '다시 시도해 주세요'),
              '🤖 AI วิเคราะห์รอบแรกไม่สำเร็จ — ' + (m || 'ลองอีกครั้ง'),
              '🤖 AI first pass failed — ' + (m || 'try again')));
          }
          return drJusoRefine(id).then(function () { return false; }, function () { return false; });
        });
      })
      .then(function (r) {
        return drSecondPassAll(id).then(function () { return r; }, function () { return r; });
      });
    DRAI[id] = p.then(function (r) { delete DRAI[id]; return r; },
      function () { delete DRAI[id]; return false; });
    return DRAI[id];
  }

  /* ✏️ 수정 안의 🤖 다시 읽기 — 사진·글을 다시 GPT 로 읽고, 열려 있는 수정 칸에도 새 값을 채운다 */
  function drAiAgain(id) {
    var cur = drFind(id);
    if (!cur || cur._src === 'cs') return;
    if (!drHasAiInput(cur)) {
      toast(L3('주소 사진이나 글이 있어야 AI로 읽을 수 있어요',
        'ต้องมีรูปที่อยู่หรือข้อความก่อนให้ AI อ่าน', 'AI needs an address photo or text'));
      return;
    }
    drAutoRead(id, true).then(function (ok) {
      var c2 = drFind(id);
      if (ok && c2 && EDIT[id]) {
        EDIT[id].name = c2.name || '';
        EDIT[id].address = c2.address || '';
        EDIT[id].zip = c2.zip || '';
        EDIT[id].phone = c2.phone || '';
        EDIT[id].msg = c2.msg || '';
      }
      try { drRefresh(); } catch (e) {}
    });
  }

  /* 카드의 ✅/⚠️ 배지 (v21) */
  function drBadgeHtml(c, kind) {
    var w = (c.ai2 && c.ai2.warns) || [];
    var h = '';
    w.forEach(function (x) {
      if (x.k === 'prov') h += '<span class="d-badge warn">' + drEsc(R('w_prov').replace('{p}', x.p)) + '</span>';
      else if (x.k === 'typo') h += '<span class="d-badge warn">' + drEsc(R('w_typo').replace('{a}', x.a).replace('{b}', x.b)) + '</span>';
      else if (x.k === 'dup') h += '<span class="d-badge warn">' + drEsc(R(x.addr ? 'w_dup2' : 'w_dup').replace('{n}', x.n)) + '</span>';
      else if (x.k === 'photo') h += '<span class="d-badge warn">' + drEsc(R('w_photo')) + '</span>';
      else if (x.k === 'addr') h += '<span class="d-badge warn">' + drEsc(R('w_addr')) + '</span>';
    });
    if (c.aiRead) h += '<span class="d-badge ok">' + drEsc(R('ai_done')) + '</span>';
    else if (c.ai2 && c.ai2.at) h += '<span class="d-badge ok">' + drEsc(R('chk_done')) + '</span>';
    if (kind === 'ship') {
      /* v22 — 검수를 마친 건(사장 ownerAt · 피클 pickleChecked)은 ✅, 아직인 건은 직원 화면에서만 ⏳.
         검수 완료된 건은 직원도 그대로 송장으로 뽑을 수 있다. */
      if (drOwnerOk(c)) h += '<span class="d-badge own">' + drEsc(R('own_ok')) + '</span>';
      else if (c.pickleChecked === true) h += '<span class="d-badge own">' + drEsc(R('own_pkl')) + '</span>';
      else if (ROLE === 'staff') h += '<span class="d-badge wait">' + drEsc(R('own_wait')) + '</span>';
    }
    return h ? '<div class="d-badges">' + h + '</div>' : '';
  }
  function drWarnN(c) { return ((c.ai2 && c.ai2.warns) || []).length; }
  function drPhotos(c) {
    var out = [];
    try {
      photoList(c).forEach(function (p) { out.push(p); });
    } catch (e) { out = []; }
    return out;
  }
  function drToday() {
    var d = new Date();
    var ko = ['일', '월', '화', '수', '목', '금', '토'];
    var th = ['อา.', 'จ.', 'อ.', 'พ.', 'พฤ.', 'ศ.', 'ส.'];
    var en = ['Sun', 'Mon', 'Tue', 'Wed', 'Thu', 'Fri', 'Sat'];
    var md = LANG === 'th' ? (d.getDate() + '/' + (d.getMonth() + 1)) : ((d.getMonth() + 1) + '/' + d.getDate());
    var w = LANG === 'en' ? en[d.getDay()] : (LANG === 'th' ? th[d.getDay()] : ko[d.getDay()]);
    return md + ' (' + w + ')';
  }

  /* ── 📋 추천 답장 (태국어 + 한국어 뜻) ─────────────────────
     OpenAI 호출 없이 손님 글이나 AI 정리에서 갈래를 골라 문구를 냅니다(과금 없음).
     직원이 화면에서 고친 문구는 이 기기에 남겨 다시 열어도 그대로 나옵니다. */
  var REPLYK = 'dd_reply_v1';
  function drReplyStore() {
    try { return JSON.parse(localStorage.getItem(REPLYK) || '{}') || {}; } catch (e) { return {}; }
  }
  function drReplyRemember(id, txt) {
    var m = drReplyStore();
    var v = String(txt === null || txt === undefined ? '' : txt).replace(/\s+/g, ' ').trim();
    if (v) m[id] = v; else delete m[id];
    try { localStorage.setItem(REPLYK, JSON.stringify(m)); } catch (e) {}
  }
  function drReplyTemplate(c) {
    var txt = (String(c.raw || '') + ' ' + String(c.issue || '')).toLowerCase();
    function has() {
      for (var i = 0; i < arguments.length; i++) if (txt.indexOf(arguments[i]) >= 0) return true;
      return false;
    }
    if (has('주소', 'ที่อยู่', '이사', 'address')) return {
      th: 'สวัสดีค่ะ รบกวนส่งที่อยู่ใหม่มาทางแชทได้เลยค่ะ',
      ko: '안녕하세요, 새 주소를 채팅으로 보내주세요'
    };
    if (has('교환', '반품', '환불', '사이즈', '색깔', '색상', 'เปลี่ยน', 'คืน')) return {
      th: 'สวัสดีค่ะ รับทราบเรื่องเปลี่ยนสินค้านะคะ จะจัดส่งให้ใหม่เร็วที่สุดค่ะ',
      ko: '교환 요청 확인했어요. 최대한 빨리 다시 보내드릴게요'
    };
    if (has('입금', '송금', '캡처', '슬립', '계좌', 'โอน', 'สลิป')) return {
      th: 'สวัสดีค่ะ รบกวนส่งสลิปโอนเงินอีกครั้งได้ไหมคะ',
      ko: '입금 캡처를 한 번만 다시 보내주세요'
    };
    if (has('킵', '같이', '합배송', '다음주', '다음 주', '기다', 'รวม', 'รอ')) return {
      th: 'สวัสดีค่ะ รับทราบค่ะ จะเก็บไว้ส่งพร้อมรอบถัดไปนะคะ',
      ko: '네, 다음 발송에 함께 보내드릴게요'
    };
    if (has('언제', '발송', '보내', '출고', 'ส่ง', 'เมื่อไหร่')) return {
      th: 'สวัสดีค่ะ จะจัดส่งวันนี้และส่งเลขพัสดุให้ค่ะ',
      ko: '오늘 발송하고 송장번호 보내드릴게요'
    };
    if (c.paid === false) return {
      th: 'สวัสดีค่ะ รบกวนส่งสลิปโอนเงินอีกครั้งได้ไหมคะ',
      ko: '입금 캡처를 한 번만 다시 보내주세요'
    };
    return {
      th: 'สวัสดีค่ะ รับทราบแล้วค่ะ จะตรวจสอบและแจ้งให้ทราบโดยเร็วที่สุดค่ะ',
      ko: '네, 확인하고 바로 알려드릴게요'
    };
  }
  function drReplyOf(c) {
    var t = drReplyTemplate(c);
    var m = drReplyStore();
    t.edited = false;
    if (m[c.id]) {
      t.th = m[c.id];
      t.edited = (t.th !== drReplyTemplate(c).th);
    }
    return t;
  }

  /* ── 📋 복사 (클립보드가 막힌 브라우저는 글자 칸으로 대신) ──────── */
  function drCopyText(txt) {
    return new Promise(function (resolve) {
      function fallback() {
        var ok = false;
        try {
          var ta = document.createElement('textarea');
          ta.value = txt;
          ta.setAttribute('readonly', '');
          ta.style.position = 'fixed';
          ta.style.top = '-1000px';
          ta.style.opacity = '0';
          document.body.appendChild(ta);
          ta.select();
          ta.setSelectionRange(0, ta.value.length);
          ok = document.execCommand('copy');
          document.body.removeChild(ta);
        } catch (e) { ok = false; }
        resolve(!!ok);
      }
      try {
        if (navigator.clipboard && navigator.clipboard.writeText) {
          navigator.clipboard.writeText(txt).then(function () { resolve(true); }, fallback);
          return;
        }
      } catch (e) {}
      fallback();
    });
  }

  /* ── 💬 페북 채팅 열기 ───────────────────────────────────
     threadId(대화방 번호)가 있으면 그 손님 대화방으로 직행,
     없으면 페이지 인박스로. 페이지 번호는 ⚙️ 설정에서 한 번 넣으면 모든 기기가 씁니다. */
  /* 새 창으로 열기 — 앱 화면은 그대로 둔다(팝업이 막히면 같은 창으로 가지 않는다) */
  function drOpenUrl(url) {
    try {
      var a = document.createElement('a');
      a.href = url;
      a.target = '_blank';
      a.rel = 'noopener noreferrer';
      a.style.position = 'fixed';
      a.style.opacity = '0';
      document.body.appendChild(a);
      a.click();
      setTimeout(function () { try { document.body.removeChild(a); } catch (e) {} }, 0);
      return;
    } catch (e) {}
    try { window.open(url, '_blank'); } catch (e2) {}
  }
  /* 드림 페이지(ดรีมห้องเสื้อ)의 메타 비즈니스 스위트 asset_id —
     ⚙️ 설정에 페이지 번호를 넣지 않아도 이 페이지 인박스로 간다(2026-12-16 확인 #16805). */
  var DR_FB_ASSET = '314307355090791';
  function drFbPageCfg() {                 /* 설정에 넣어 둔 페이지 번호만 */
    var v = '';
    try { v = localStorage.getItem('fbcs_fbpage') || ''; } catch (e) {}
    return String(v).replace(/[^0-9]/g, '');
  }
  function drFbPage() {                    /* 실제로 쓰는 페이지 번호 — 없으면 기본 드림 페이지 */
    return drFbPageCfg() || DR_FB_ASSET;
  }
  function drFbUrl(c) {
    var page = drFbPage();
    var tid = String((c && (c.threadId || c.thread)) || '').replace(/[^0-9A-Za-z_.:-]/g, '');
    /* 메타 비즈니스 스위트 수신함 — 페이지 채팅이 실제로 열리는 주소 */
    var url = 'https://business.facebook.com/latest/inbox/all?asset_id=' + page;
    if (tid) url += '&selected_item_id=' + encodeURIComponent(tid);
    return url;
  }
  function drPickleText(c, rp) {
    var name = String(c.fb || c.name || '').trim() || R('no_name');
    return L3(
      '피클, 이 고객 답장을 도와줘.\n' +
      '고객: ' + name + (c.name && c.fb ? ' (' + c.name + ')' : '') + '\n' +
      '보낼 문구(태국어): ' + rp.th + '\n' +
      '한국어 뜻: ' + rp.ko + '\n' +
      '요청: 페북 메신저에 보낼 수 있게 태국어 답장을 자연스럽게 다듬어 줘. 존댓말(ค่ะ/คะ)로 짧게.',
      'พิกเคิล ช่วยตอบลูกค้าคนนี้หน่อย\n' +
      'ลูกค้า: ' + name + '\n' +
      'ข้อความ (ไทย): ' + rp.th + '\n' +
      'ความหมาย (เกาหลี): ' + rp.ko + '\n' +
      'ขอ: เกลาข้อความภาษาไทยให้เป็นธรรมชาติและสั้น เพื่อส่งใน Messenger',
      'Pickle, help me reply to this customer.\n' +
      'Customer: ' + name + '\n' +
      'Message (Thai): ' + rp.th + '\n' +
      'Meaning (Korean): ' + rp.ko + '\n' +
      'Request: polish the Thai reply, short and polite, ready to send in Messenger.');
  }

  /* ── 저장 도우미 ──────────────────────────────────────── */
  function drSave(id, patch) {
    var c = drFind(id);
    if (c && c._src === 'cs') saveCsRec(c, patch);
    else save(id, patch);
  }
  function drDefaults(c) {
    var p = {};
    if (!String(c.phone || '').trim()) p.phone = DEF_PHONE;
    if (!String(c.msg || '').trim()) p.msg = DEF_MSG;
    if (!String(c.name || '').trim()) p.name = c.fb || '';
    return p;
  }

  /* ── v33 — 📅 날짜 바 · 달력 팝업 · 날짜 전환 ─────────────────────────────
     · 달력의 날짜 아래 숫자 = 그날 주소 보관 건수(drArchGroups 과 같은 원천)
     · 날짜를 고르면 VD 가 바꿔고 STAB · 아침 포장 · 주소 보관함 · 요약이 전부 그 날짜 기준
       (오늘 = 라이브 보드, 지난 날 = getDaylog(d).items — 읽기 전용 · 쓰기 없음) */
  function drCalCounts() {
    var m = {};
    drArchGroups().forEach(function (g) { m[g.d] = g.n; });
    return m;
  }
  function drCalWd() {
    if (LANG === 'th') return ['อา', 'จ', 'อ', 'พ', 'พฤ', 'ศ', 'ส'];
    if (LANG === 'en') return ['Su', 'Mo', 'Tu', 'We', 'Th', 'Fr', 'Sa'];
    return ['일', '월', '화', '수', '목', '금', '토'];
  }
  function drSetDate(d, silent) {
    d = String(d || '');
    if (!/^\d{4}-\d{2}-\d{2}$/.test(d)) return;
    var today = todayStr();
    /* v35 — 날짜별 초단순: 어느 날짜든 고를 수 있다(판매·정산서가 있는 날은 분류표, 없는 날은 ‘판매 없음’ 한 줄) */
    VD = (d === today) ? '' : d;
    CALOPEN = false;
    A4P = false;
    ARGOPEN = {}; ARGALLD = {}; ARGALL = false;
    P30.f = 'all';
    drRefresh();
    drViewSave();
    if (!silent) toast(R('dd_switched').replace('{d}', drVdLabel(d)));
  }
  function drDateBarPaint() {
    var root = $('ddRole');
    if (!root) return;
    var today = todayStr();
    var cur = VD || today;
    var lbl = $('dDateLbl');
    if (lbl) lbl.textContent = drDateCurLbl(cur);
    var yb = $('dYdayBtn');
    if (yb) yb.classList.toggle('on', cur === drShift(today, -1));
    var tb = $('dTodayBtn');
    if (tb) tb.classList.toggle('on', !VD);
    var db = $('dDateBtn');
    if (db) db.setAttribute('aria-expanded', CALOPEN ? 'true' : 'false');
  }
  /* 📅 달력 팝업 — 드림 정산 v39 달력과 같은 모양: ◀ 2026년 12월 ▶ ✕ · 요일 7 · 날짜 아래 건수 · 오늘/어제 · 다른 날짜 [date] [이동] */
  function drCalPaint() {
    var root = $('ddRole');
    if (!root || !ROLE) return;
    var box = $('dCalBox');
    if (!CALOPEN) {
      if (box) box.hidden = true;
      return;
    }
    if (!box || box.parentNode !== root) {
      box = document.createElement('div');
      box.id = 'dCalBox';
      box.className = 'calbox';
      root.appendChild(box);
    }
    box.hidden = false;
    var today = todayStr();
    var cur = VD || today;
    var ym = /^\d{4}-\d{2}$/.test(CALM) ? CALM : cur.slice(0, 7);
    var p = ym.split('-').map(Number);
    var y = p[0], m = p[1];
    var counts = drCalCounts();
    var first = new Date(y, m - 1, 1).getDay();
    var days = new Date(y, m, 0).getDate();
    var h = '';
    for (var i = 0; i < first; i++) h += '<span class="cal-cell blank" aria-hidden="true"></span>';
    for (var dn = 1; dn <= days; dn++) {
      var ds = y + '-' + pad2(m) + '-' + pad2(dn);
      var n = counts[ds] || 0;
      var cls = 'cal-cell' + (n ? ' has' : '') + (ds === today ? ' today' : '') + (ds === cur ? ' sel' : '');
      var lab = drVdLabel(ds) + (n ? ' · ' + n + R('arch_n') : '');
      h += '<button type="button" class="' + cls + '" data-act="calpick" data-date="' + ds + '" aria-label="' + drEsc(lab) + '">' +
        '<span class="cn">' + dn + '</span>' + (n ? '<span class="cc">' + n + '</span>' : '') + '</button>';
    }
    box.innerHTML = '<section class="cal-card" role="dialog" aria-modal="true" aria-label="' + drEsc(R('dd_cal_aria')) + '">' +
      '<div class="cal-hd">' +
        '<button type="button" class="cal-nav" data-act="calprev" aria-label="' + drEsc(R('dd_prev_m')) + '">◀</button>' +
        '<span class="cal-ttl" id="dCalTtl">' + drEsc(R('dd_ym').replace('{y}', String(y)).replace('{m}', String(m))) + '</span>' +
        '<button type="button" class="cal-nav" data-act="calnext" aria-label="' + drEsc(R('dd_next_m')) + '">▶</button>' +
        '<button type="button" class="cal-x" data-act="calclose" aria-label="' + drEsc(R('dd_close')) + '">✕</button>' +
      '</div>' +
      '<div class="cal-wd">' + drCalWd().map(function (w) { return '<span>' + w + '</span>'; }).join('') + '</div>' +
      '<div class="cal-grid" id="dCalGrid">' + h + '</div>' +
      '<div class="cal-hint">' + R('dd_cal_hint') + '</div>' +
      '<div class="cal-foot">' +
        '<button type="button" class="cal-q today" data-act="date-today">' + drEsc(R('dd_today')) + '</button>' +
        '<button type="button" class="cal-q" data-act="date-yday">' + drEsc(R('dd_yday')) + '</button>' +
        '<span class="cal-pick"><span class="olb">' + drEsc(R('dd_other')) + '</span>' +
          '<input type="date" id="dCalDate" value="' + cur + '" aria-label="' + drEsc(R('dd_other')) + '" />' +
          '<button type="button" class="cal-go" data-act="calgo">' + drEsc(R('dd_go')) + '</button></span>' +
      '</div></section>';
    var calIn = $('dCalDate');
    if (calIn) calIn.addEventListener('keydown', function (ev) {
      if (ev.key === 'Enter') { ev.preventDefault(); if (calIn.value) drSetDate(calIn.value); }
    });
  }
  /* 달력에서 보고 있는 달을 앞/뒤로 — 'YYYY-MM' */
  function drCalMove(delta) {
    var base = /^\d{4}-\d{2}$/.test(CALM) ? CALM : (VD || todayStr()).slice(0, 7);
    var p = base.split('-').map(Number);
    var t = new Date(p[0], p[1] - 1 + delta, 1);
    CALM = t.getFullYear() + '-' + pad2(t.getMonth() + 1);
  }

  /* ── 동작 (data-act) ──────────────────────────────────── */
  function drAct(act, id, el) {
    var c = id ? drFind(id) : null;
    /* ── 📅 v33 날짜 바 · 달력 · 📁 주소 보관함 날짜 묶음 ─────────── */
    if (act === 'calopen') {
      CALOPEN = !CALOPEN;
      if (CALOPEN) CALM = (VD || todayStr()).slice(0, 7);
      drRefresh();
      return;
    }
    if (act === 'calclose') { CALOPEN = false; drRefresh(); return; }
    if (act === 'calprev') { drCalMove(-1); drRefresh(); return; }
    if (act === 'calnext') { drCalMove(1); drRefresh(); return; }
    if (act === 'calpick') { drSetDate(el.getAttribute('data-date') || ''); return; }
    if (act === 'calgo') { var calIn = $('dCalDate'); drSetDate(calIn ? calIn.value : ''); return; }
    if (act === 'date-today') { drSetDate(todayStr()); return; }
    if (act === 'date-yday') { drSetDate(drShift(todayStr(), -1)); return; }
    if (act === 'ag') {
      var agd = el.getAttribute('data-day') || '';
      if (agd) { ARGOPEN[agd] = !drAgOpen(agd, todayStr()); drRefresh(); }
      return;
    }
    if (act === 'agmore') {
      var agd2 = el.getAttribute('data-day') || '';
      if (agd2) { ARGALLD[agd2] = !ARGALLD[agd2]; drRefresh(); }
      return;
    }
    if (act === 'agall') { ARGALL = true; drRefresh(); return; }
    /* ── 🔒 v31 상단 자물쇠 — 사장님 ↔ 직원 1탭 전환 (드림 정산과 같은 UX) ──
       · 사장님 → `🔒 잠금`: 직원(1515) 모드로 바로. dd_pin_ok 도 직원 해시로 바꿔 새로고침해도 직원으로 남는다.
       · 직원 → `🔑 사장님`: PIN 게이트를 열고 3535 를 넣으면 사장님 모드로 바로. */
    if (act === 'rwlock') {
      A4P = false;
      if (ROLE === 'owner') {
        if (window.DDCloud && typeof window.DDCloud.lockToStaff === 'function') {
          window.DDCloud.lockToStaff();
          try { toast(R('rb_to_staff')); } catch (e) {}
        }
      } else if (window.DDCloud && typeof window.DDCloud.openGate === 'function') {
        RBSW = ((STAB || 'pack') === 'pack' && !RPOP) ? 'pack' : '';   /* 아침 포장을 보다 왔으면 사장님도 그 보드로 */
        window.DDCloud.openGate(R('rb_gate_sub'));
      }
      return;
    }
    /* ── 📦 v30 아침 포장 통합 보드 — 탭 · 필터 · AI 큰 체크 · 포장완료 · 킵 ──
       (카드 버튼은 data-id 가 아니라 data-key=data-key(group key) 를 쓴다) */
    if (act === 'stab') {                 /* 직원 탭: pack | ship | input (다시 누르면 아침 포장으로) */
      var sb30 = el.getAttribute('data-board') || 'pack';
      A4P = false;
      STAB = (sb30 === 'pack' || STAB === sb30) ? 'pack' : sb30;
      OPEN = {};
      drRefresh();
      if (STAB === 'pack' && !VD) p30Load(false);
      return;
    }
    /* ── 🖨️ v32 아침 포장 A4 출력 · 공유 — 열기/닫기 · PNG 저장·공유 · 인쇄 ── */
    if (act === 'a4open') {
      A4P = !A4P;
      if (A4P && !P30.ok) p30Load(false);
      drRefresh();
      return;
    }
    if (act === 'a4close') { A4P = false; drRefresh(); return; }
    if (act === 'a4save') { drA4Save(); return; }
    if (act === 'a4print') { drA4Print(); return; }
    if (act === 'p30f') {                 /* 필터 칩: all | done | warn | ship | cs */
      var f30 = el.getAttribute('data-f') || 'all';
      P30.f = (['all', 'done', 'warn', 'ship', 'cs'].indexOf(f30) >= 0) ? f30 : 'all';
      drRefresh();
      return;
    }
    if (act === 'p30chk' || act === 'p30pack' || act === 'p30keep') {
      var k30 = el.getAttribute('data-key') || '';
      var g30 = p30Find(k30);
      if (!g30) return;
      var st30 = p30StateOf(g30, p30Idx());
      if (act === 'p30chk') {
        var w30 = el.getAttribute('data-k');
        if (w30 === 'pay' || w30 === 'ship' || w30 === 'cs') st30[w30] = !st30[w30];
      } else if (act === 'p30pack') {
        st30.packed = !st30.packed;
      } else if (act === 'p30keep') {
        st30.ship = !st30.ship;          /* 📦 킵 = 발송요청 체크 해제 ↔ 다시 누르면 발송요청 */
      }
      p30Save(g30.key, st30);
      drRefresh();
      return;
    }
    if (act === 'p30reload') { p30Load(true); drRefresh(); return; }
    /* ── 🚨 반송 · 교환 · 오배송 · 수거 큰 팝업 (v20) ───────────── */
    if (act === 'rcs') {                 /* 💬 CS 확인 타일 → 큰 팝업 열기/닫기 */
      if (VD) { toast(R('dd_past_cs')); return; }   /* v33 — 지난 날짜 보관본에는 CS 기록이 없다 */
      RPOP = !RPOP; RHELP = false; RDONE = false; A4P = false;
      if (RPOP) {                        /* 뒤에는 클린 첫 화면 · v27 보드는 답장 대기부터 */
        STAB = ''; OTAB = ''; OPEN = {};
        RTAB = 'wait'; CSX.notice = null; CSX.hs = null; CSX.zoom = null;
      } else { CSX.hs = null; CSX.zoom = null; }
      drRefresh();
      return;
    }
    if (act === 'rclose') { rCloseSheet(); return; }
    if (act === 'rfilt') {               /* 전체 / 중요 / 12/14부터 / 유형 */
      var rf = el.getAttribute('data-filt') || '';
      RFILT = (RFILT === rf) ? '' : rf;
      if (RKINDS.indexOf(RFILT) >= 0) RTYPE = RFILT;
      drSheetPaint();
      return;
    }
    if (act === 'rregopen') {            /* 빠른 등록 접기/펼치기 */
      RREG = !RREG;
      drSheetPaint();
      if (RREG) setTimeout(function () {
        var b0 = $('dRFb');
        if (b0) { try { b0.focus({ preventScroll: true }); } catch (e) {} }
      }, 60);
      return;
    }
    if (act === 'rpick') { var rf2 = $('dRFile'); if (rf2) rf2.click(); return; }
    if (act === 'rclear') { rPend = []; rPaintPend(); return; }
    if (act === 'radd') { rAddItem(); return; }
    if (act === 'rhelp') { RHELP = !RHELP; drSheetPaint(); return; }
    if (act === 'rdone-list') { RDONE = !RDONE; drSheetPaint(); return; }
    if (act === 'rreply') {              /* 💬 답장 대기 — 기존 CS 손님 목록 */
      RPOP = false; RHELP = false;
      if (ROLE === 'staff') STAB = 'cs'; else OTAB = 'cs';
      OPEN = {};
      drRefresh();
      return;
    }
    /* ── 💬 CS 확인 큰화면 보드 (v27) — 탭 · 넘기기 · 보류 · 확인 · 확대 ── */
    if (act === 'cstab' || act === 'csx-tab') {
      var tb = el.getAttribute('data-tab') || 'wait';
      if (tb === 'reply' || tb === 'all') tb = 'wait';
      csxHoFlush();
      RTAB = (['wait', 'hold', 'ret', 'done'].indexOf(tb) >= 0) ? tb : 'wait';
      CSX.notice = null; CSX.hs = null; CSX.zoom = null; RHELP = false;
      drSheetPaint();
      return;
    }
    if (act === 'csx-prev' || act === 'csx-next') {
      if (RTAB === 'ret') return;
      var cl = csxList(RTAB);
      if (!cl.length) return;
      var ci = Number(CSX.cur[RTAB] || 0) || 0;
      ci = (act === 'csx-next') ? (ci + 1) % cl.length : (ci - 1 + cl.length) % cl.length;
      CSX.cur[RTAB] = ci; CSX.notice = null; CSX.hs = null; CSX.zoom = null;
      if (CSX.ho) csxHoFlush();
      drSheetPaint();
      return;
    }
    if (act === 'csx-page') {
      if (!c) return;
      var pph = csxPhotos(c);
      if (!pph.length) return;
      var pd = Number(el.getAttribute('data-d')) || 1;
      var pi = csxPage(c, pph) + pd;
      CSX.page[c.id] = ((pi % pph.length) + pph.length) % pph.length;
      CSX.zoom = null;
      drSheetPaint();
      return;
    }
    if (act === 'csx-zoom') {
      if (!c) return;
      var zph = csxPhotos(c);
      if (!zph.length) return;
      CSX.zoom = { id: c.id, page: csxPage(c, zph) };
      drSheetPaint();
      return;
    }
    if (act === 'csx-zoom-close') { CSX.zoom = null; drSheetPaint(); return; }
    if (act === 'csx-zoom-prev' || act === 'csx-zoom-next') {
      if (!CSX.zoom) return;
      var zc = drFind(CSX.zoom.id);
      var zl = zc ? csxPhotos(zc) : [];
      if (!zl.length) { CSX.zoom = null; drSheetPaint(); return; }
      var zi = Number(CSX.zoom.page) || 0;
      zi += (act === 'csx-zoom-next') ? 1 : -1;
      CSX.zoom.page = ((zi % zl.length) + zl.length) % zl.length;
      CSX.page[CSX.zoom.id] = CSX.zoom.page;
      drSheetPaint();
      return;
    }
    if (act === 'csx-hold-open') {        /* v34 — [보류] 1탭 즉시 보류 (팝업·사유 칩 4개 없음) + 선택 한 줄 메모 */
      if (!c) return;
      var hname0 = csxName(c);
      CSX.hs = null; CSX.zoom = null;
      drSnap(c, 'csx', ['cs', 'csDoneAt', 'csHold', 'csHoldReason', 'csHoldNote', 'csHoldAt']);
      CSX.ho = { id: c.id, name: hname0, memo: '' };
      CSX.notice = null;
      toast(R('hold1_toast'));
      drSave(c.id, { csHold: true, csHoldReason: '', csHoldNote: '', csHoldAt: nowISO() });
      /* 보류된 손님은 답장 대기에서 빠지고 다음 손님이 같은 자리로 온다 (바로 넘어감) */
      var wl1 = csxWaitList();
      var ci1 = Number(CSX.cur.wait || 0) || 0; if (ci1 >= wl1.length) ci1 = 0;
      CSX.cur.wait = ci1;
      drSheetPaint();
      return;
    }
    if (act === 'csx-hold-cancel') { CSX.hs = null; drSheetPaint(); return; }
    if (act === 'csx-hold-pick') { return; }   /* v34 — 사유 칩 4개 없음 */
    if (act === 'csx-hold-ok') { return; }
    if (act === 'csx-done') {
      if (!c) return;
      var dn = csxName(c);
      csxHoFlush();
      CSX.hs = null; CSX.zoom = null; CSX.ho = null;
      CSX.notice = { cls: '', text: R('csx_notice_done').replace('{n}', dn) };
      toast(R('csx_toast_done').replace('{n}', dn));
      drSnap(c, 'csx', ['cs', 'csDoneAt', 'csHold', 'csHoldReason', 'csHoldNote', 'csHoldAt']);
      CSX.page[c.id] = 0;
      drSave(c.id, { cs: 'done', csDoneAt: nowISO(), csHold: false, csHoldAt: null, csHoldReason: '', csHoldNote: '' });
      drSheetPaint();
      return;
    }
    if (act === 'csx-back') {
      if (!c) return;
      var bn = csxName(c), fromTab = RTAB;
      csxHoFlush();
      CSX.hs = null; CSX.zoom = null; CSX.ho = null;
      CSX.notice = { cls: '', text: R('csx_notice_back').replace('{n}', bn) };
      toast(R('csx_toast_back').replace('{n}', bn));
      drSnap(c, 'csx', ['cs', 'csDoneAt', 'csHold', 'csHoldReason', 'csHoldNote', 'csHoldAt']);
      drSave(c.id, { cs: 'todo', csDoneAt: null, csHold: false, csHoldAt: null, csHoldReason: '', csHoldNote: '' });
      if (fromTab === 'done' || fromTab === 'hold') {
        RTAB = 'wait';
        var wl = csxWaitList(), wx = -1;
        for (var wi = 0; wi < wl.length; wi++) if (wl[wi].id === c.id) { wx = wi; break; }
        CSX.cur.wait = wx >= 0 ? wx : 0;
      }
      drSheetPaint();
      return;
    }
    /* ── 📁 주소 보관함 (v21) ─────────────────────────────── */
    if (act === 'arch') { ARPOP = !ARPOP; drArchPaint(); return; }
    if (act === 'archclose') { ARPOP = false; drArchPaint(); return; }
    /* ── 📂 주소 보관함 · 💾 확인건 보관 (v24 · 사장님 3535 전용) ──────── */
    if (act === 'archpick') {
      var ak = el.getAttribute('data-key') || '';
      if (ASEL[ak]) delete ASEL[ak]; else ASEL[ak] = 1;
      drArchPaint();
      return;
    }
    if (act === 'archall') {
      var vrows = drArchHit();
      var allOn = vrows.length > 0 && vrows.every(function (r) { return !!ASEL[r.key]; });
      vrows.forEach(function (r) { if (allOn) delete ASEL[r.key]; else ASEL[r.key] = 1; });
      drArchPaint();
      return;
    }
    if (act === 'archexp') {
      var ek = el.getAttribute('data-key') || '';
      if (AOPEN[ek]) delete AOPEN[ek]; else AOPEN[ek] = 1;
      drArchPaint();
      return;
    }
    if (act === 'archrestore') {
      var rs = drArchSel();
      if (!rs.length) { toast(R('arch_rest_need')); return; }
      var ritems = rs.map(function (r) {
        return { id: r.id, name: r.name, fb: r.fb, phone: r.phone, zip: r.zip,
                 address: r.address, msg: r.msg, boxCount: r.boxCount, amount: r.amount, kind: 'addr' };
      });
      var rr = { n: rs.length };
      try { rr = applyItems(ritems, false); } catch (e) { console.warn(e); }
      var rn = (rr && rr.n) || rs.length;
      ASEL = {};
      drRefresh();
      drArchPaint();
      toast(R('arch_rest_ok').replace('{n}', rn));
      return;
    }
    if (act === 'archxlsx') {
      var xs = drArchSel();
      if (!xs.length) { toast(R('arch_xlsx_need')); return; }
      var xitems = xs.map(function (r) {
        return { id: r.id, name: r.name, fb: r.fb, phone: r.phone, zip: r.zip,
                 address: r.address, msg: r.msg, boxCount: r.boxCount, amount: r.amount };
      });
      /* 이미 보관된 주소를 다시 뽑는 것 → archiveShipped(오늘 보관함으로 이동·hidden 변경) 건너뜀 */
      try { exportCj(xitems, { share: true, noArchive: true }); } catch (e) { console.warn(e); }
      return;
    }
    if (act === 'arch-confirmed') {
      /* 💾 확인건 보관 — 지금 송장 대상(approved && !hold && ownerAt)을 오늘 보관함에 합쳐 보관 */
      var okList = drShip();
      if (!okList.length) { toast(R('arch_save_none')); return; }
      var savedN = 0;
      try { savedN = saveDaylog(true); } catch (e) { savedN = 0; }
      toast(R('arch_save_toast').replace('{n}', String(savedN || okList.length)).replace('{d}', todayStr()));
      drRefresh();
      return;
    }
    if (act === 'day-xlsx') {
      /* 📥 다시 엑셀생성공유 — 그 날 보관 데이터 그대로 엑셀을 다시 만들어 공유 (보관함은 안 바뀜) */
      var dx = el.getAttribute('data-day');
      var recx = getDaylog(dx);
      if (!recx || !recx.items || !recx.items.length) { toast(R('arch_empty')); return; }
      try { exportCj(recx.items, { share: true, noArchive: true }); } catch (e) { console.warn(e); }
      return;
    }
    /* ── 🚚 발송 요청 체크 · 선택 송장 (v21) ──────────────────── */
    if (act === 'sel') {
      if (SEL[c.id]) delete SEL[c.id]; else SEL[c.id] = true;
      drPaintBody('ship');
      return;
    }
    if (act === 'selall') {
      var hitAll = drHitList(drStaffShip(), Q.ship || '');
      var allOn = hitAll.length > 0;
      hitAll.forEach(function (x) { if (!SEL[x.id]) allOn = false; });
      hitAll.forEach(function (x) { if (allOn) delete SEL[x.id]; else SEL[x.id] = true; });
      drPaintBody('ship');
      return;
    }
    if (act === 'xsel') {
      var send = drSelExportable();
      if (!send.length) { toast(R('xsel_wait')); return; }
      /* 내려받는 건은 그 순간 검수·송장 완료로 기록한다 (보관함으로 넘기고 보드에서 내린다)
         · 사장(3535): 고른 건 전부 — ownerAt 이 없으면 지금 시각으로.
         · 직원(1515): 검수 완료된 건만 — 직원이 낸 건은 staffShipAt 도 함께 남긴다. */
      send.forEach(function (x) {
        var d = drDefaults(x);
        d.approved = true; d.hold = false;
        if (!drOwnerOk(x)) d.ownerAt = nowISO();
        if (ROLE === 'staff' && !x.staffShipAt) d.staffShipAt = nowISO();
        try { drSave(x.id, d); } catch (e) {}
      });
      var ids = send.map(function (x) { return x.id; });
      try { exportCj(send); } catch (e) { console.warn(e); }
      ids.forEach(function (i) { delete SEL[i]; });
      drRefresh();
      return;
    }
    if (act === 'tab') {                 /* 직원 보드 — 한 번 더 누르면 접힘 */
      var b = el.getAttribute('data-board');
      STAB = (STAB === b) ? '' : b;
      OPEN = {};
      drRefresh();
      return;
    }
    if (act === 'otab') {                /* 사장 보드 */
      var ob = el.getAttribute('data-board');
      OTAB = (OTAB === ob) ? '' : ob;
      OPEN = {};
      drRefresh();
      return;
    }
    if (act === 'bclose') {              /* ✕ 접기 — 첫 화면(클린 메인)으로 */
      STAB = ''; OTAB = ''; OPEN = {};
      drRefresh();
      try { window.scrollTo(0, 0); } catch (e) {}
      return;
    }
    if (act === 'acc') {                 /* 카드 펼치기 */
      if (c) { if (OPEN[c.id]) delete OPEN[c.id]; else OPEN[c.id] = true; drRefresh(); }
      return;
    }
    if (act === 'revopen' || act === 'owopen') {   /* 📄 원본 · 🤖 AI 분석 펼치기/접기 (v24 사장 확인 → v25 모든 사장 보드 · v34 사장 확인은 기본 펼침) */
      if (c) {
        var okd = el.getAttribute('data-kind') || 'rev';
        var rk = 'card:' + okd + ':' + c.id;
        if (okd === 'rev') {
          var curOp = (AOPEN[rk] === undefined) ? true : !!AOPEN[rk];   /* undefined = 기본 펼침 */
          AOPEN[rk] = curOp ? false : 1;
        } else if (AOPEN[rk]) delete AOPEN[rk]; else AOPEN[rk] = 1;
        drRefresh();
      }
      return;
    }
    if (act === 'undo-del' || act === 'undo-one') {   /* ↩️ 위 복구 줄 — 방금 처리한/지운 건 되돌리기 */
      var uone = el.getAttribute('data-id');
      if (!uone) {
        var uids = UNDEL.filter(function (x) { return !!UNDO[x] && !!UNDO[x].del; });
        uone = uids.length ? uids[uids.length - 1] : '';
      }
      if (!uone || !UNDO[uone]) { toast(R('undo_none')); return; }
      drUndo(uone);
      return;
    }
    if (act === 'undo') {                /* ↩️ 복구 — 이 카드의 방금 바꾼 상태로 되돌리기 */
      if (c) drUndo(c.id);
      return;
    }
    /* data-id 없이도 되는 동작 (서브 탭 · 아래 바 · 보관함 · 잠금 …) 은 c 없이 진행 */
    var NOID = {
      back: 1, sub: 1, oview: 1, cj: 1, 'close-day': 1, gear: 1, lock: 1,
      day: 1, restore: 1, zoom: 1, 'clear-pend': 1, 'clear-slip': 1,
      bclose: 1, cstab: 1, selall: 1, xsel: 1, arch: 1, archclose: 1,
      calopen: 1, calclose: 1, calprev: 1, calnext: 1, calpick: 1, calgo: 1,
      'date-today': 1, 'date-yday': 1, ag: 1, agmore: 1, agall: 1,
      'csx-tab': 1, 'csx-prev': 1, 'csx-next': 1, 'csx-zoom-close': 1, 'csx-zoom-prev': 1, 'csx-zoom-next': 1,
      'csx-hold-cancel': 1, 'csx-hold-ok': 1,
      'oseg': 1, 'ocs-f': 1, 'cs-hold-undo': 1, 'ai-go-date': 1,
      'v35aux': 1, 'v35ai': 1, 'v35ksclear': 1, 'v35shclear': 1, 'staffgo': 1,
      'v40clear': 1, 'v40find': 1, 'v40day': 1, 'v40zoom': 1, 'v40reload': 1, 'v42zoom': 1, 'v44notice': 1, 'v45copy': 1
    };
    if (!c && !NOID[act]) { return; }

    /* ── 🚨 반송 팝업 카드 안 (id 가 있는 동작) ──────────────── */
    if (act === 'rstage') {              /* 단계 막대 — 한 번 누르면 그 단계로, 지금 단계면 다음으로 */
      var si = Number(el.getAttribute('data-i'));
      var steps = rSteps(c.rkind);
      if (!isFinite(si)) return;
      si = Math.max(0, Math.min(steps.length - 1, Math.round(si)));
      if (si === rStage(c) && si < steps.length - 1) si = si + 1;
      drSave(c.id, { rstage: si });
      toast('🔄 ' + steps[si]);
      return;
    }
    if (act === 'rdone') {               /* ✅ 해결됨 — doneAt 기록 → 목록에서 내려간다 */
      drSave(c.id, {
        doneAt: nowISO(), csDoneAt: nowISO(), cs: 'done',
        rstage: rSteps(c.rkind).length - 1
      });
      toast(R('r_done_ok'));
      return;
    }
    if (act === 'rundone') {             /* ↩️ 되돌리기 — 다시 매일 목록으로 */
      drSave(c.id, { doneAt: null, csDoneAt: null, cs: 'todo' });
      toast(R('r_undo_ok'));
      return;
    }
    if (act === 'rfb') {                 /* 💬 페북 채팅 */
      drOpenUrl(drFbUrl(c));
      if (String(c.threadId || c.thread || '') === '' && !drFbPageCfg()) toast(R('fb_none'));
      else toast(R('fb_open'));
      return;
    }
    if (act === 'rresend') { rResend(c); return; }

    if (act === 'copy') {                 /* 📋 추천 답장 복사 (화면에서 고친 문구 우선) */
      var card = el.closest ? el.closest('.d-who') : null;
      var box = card ? card.querySelector('.d-reply-th') : null;
      var txt = String((box ? box.textContent : drReplyOf(c).th) || '').trim();
      drReplyRemember(c.id, txt);
      var lab = el.querySelector('.t');
      var oldLab = lab ? lab.textContent : '';
      var csxBtn = !!(el.classList && el.classList.contains('csx-qbtn'));
      drCopyText(txt).then(function (ok) {
        toast(ok ? (csxBtn ? R('csx_toast_copy') : R('copy_ok')) : R('copy_bad'));
        if (!ok) return;
        el.classList.add('done');
        if (lab) lab.textContent = R('b_copy_done');
        setTimeout(function () {
          el.classList.remove('done');
          if (lab && lab.textContent === R('b_copy_done')) lab.textContent = oldLab || R('b_copy');
        }, 1600);
      });
      return;
    }
    if (act === 'fb') {                   /* 💬 페북 채팅 열기 — 앱 화면은 그대로 두고 새 창 */
      drOpenUrl(drFbUrl(c));
      if (String(c.threadId || c.thread || '') === '' && !drFbPageCfg()) toast(R('fb_none'));
      else toast(R('fb_open'));
      return;
    }
    if (act === 'pkl') {                  /* 🤖 피클 답변 시키기 (사장) */
      var pcard = el.closest ? el.closest('.d-who') : null;
      var pbox = pcard ? pcard.querySelector('.d-reply-th') : null;
      var rp = drReplyOf(c);
      if (pbox) rp.th = String(pbox.textContent || '').trim() || rp.th;
      drReplyRemember(c.id, rp.th);
      PICKL[c.id] = true;
      drCopyText(drPickleText(c, rp)).then(function (ok) {
        toast(ok ? R('pkl_note') : R('copy_bad'));
      });
      drRefresh();
      return;
    }

    if (act === 'cs-done') {
      drSave(c.id, { cs: 'done', csDoneAt: nowISO() });
      toast(L3('✅ 답장 완료로 옮겼어요', '✅ ย้ายไป "ตอบแล้ว"', '✅ Moved to replied'));
      return;
    }
    if (act === 'cs-keep') {
      drSave(c.id, { hold: true, approved: false, holdAt: nowISO() });
      toast(L3('📦 킵 요청으로 옮겼어요', '📦 ย้ายไปฝากเก็บ', '📦 Moved to keep'));
      return;
    }
    if (act === 'keep-off') {
      drSnap(c, 'keep', ['hold', 'approved']);          /* ↩️ 복구 — 다시 킵으로 */
      drSave(c.id, { hold: false });
      toast(L3('✅ 킵을 풀었어요 — 사장 확인으로 갑니다', '✅ เลิกฝากเก็บ — ส่งให้เจ้าของตรวจ',
        '✅ Keep released — sent to the owner check'));
      return;
    }
    if (act === 'keep-more') {
      toast(L3('📦 그대로 킵해 둡니다', '📦 ฝากเก็บต่อ', '📦 Kept as is'));
      return;
    }
    if (act === 'ship-ok') {
      var d0 = drDefaults(c);
      d0.approved = true; d0.hold = false; d0.ownerAt = null; d0.addrAt = nowISO();
      drSave(c.id, d0);
      toast(L3('✅ 송장 대상으로 표시했어요 — 사장 확인에서 검수합니다',
        '✅ ตั้งเป็นใบปะหน้าแล้ว — เจ้าของตรวจอีกครั้ง', '✅ Marked to ship — the owner still checks it'));
      drAutoRead(c.id);              /* 송장으로 보낼 때도 1차 분석 + 2차 검수 (v21) */
      return;
    }
    if (act === 'hold') {
      drSave(c.id, { hold: true, approved: false, holdAt: nowISO() });
      toast(L3('📦 합배송 보류로 옮겼어요', '📦 พักรวมส่งแล้ว', '📦 Moved to combine-hold'));
      return;
    }
    if (act === 'del-item') {          /* 🗑️ 삭제 (v22) — 한 번 더 누를 때만. 문서는 지우지 않고 숨김 목록에 넣는다 */
      if (!DEL[c.id]) {
        DEL[c.id] = 1;
        drRefresh();
        setTimeout(function () { if (DEL[c.id]) { delete DEL[c.id]; try { drRefresh(); } catch (e) {} } }, 4000);
        toast(R('del_arm'));
        return;
      }
      delete DEL[c.id];
      try { pushBackup([c]); } catch (e) {}          /* ↩️ 복구(설정)로 되살릴 수 있게 백업 */
      /* v25 — ↩️ 복구 : 지운 카드는 목록에서 사라지니 위 복구 줄(UNDEL)과 카드별 이력(UNDO)에 남긴다 */
      UNDO[c.id] = { act: 'del', del: true, at: Date.now(), prev: null, name: String(c.name || c.fb || '').trim() };
      if (UNDEL.indexOf(c.id) < 0) UNDEL.push(c.id);
      var hid = drHidden();
      if (hid.indexOf(c.id) < 0) hid.push(c.id);
      drSetHidden(hid);            /* v26 — lsSet 으로 저장해 Firestore(kv/fbcs_hidden)에도 올린다 */
      delete SEL[c.id]; delete OPEN[c.id]; delete EDIT[c.id];
      try { toast(ROLE === 'owner' ? R('del_ok_owner') : R('del_ok_staff')); } catch (e) {}
      try { renderAll(); } catch (e) { drRefresh(); }
      return;
    }
    if (act === 'owner-ok') {
      drSnap(c, 'ok', ['approved', 'hold', 'ownerAt', 'addrAt', 'ai2']);   /* ↩️ 복구 — 사장 확인으로 */
      var d1 = drDefaults(c);
      d1.approved = true; d1.hold = false; d1.ownerAt = nowISO(); d1.addrAt = nowISO();
      d1.ai2 = null;                 /* 사장이 확인했으니 검수 배지는 걷어 둔다 (aiRead 는 남긴다) */
      delete EDIT[c.id];
      drSave(c.id, d1);
      toast(L3('✅ 확인 — 송장 대상으로 보냈어요', '✅ ยืนยัน — ส่งเข้าใบปะหน้าแล้ว', '✅ Confirmed — sent to the invoice'));
      return;
    }
    if (act === 'edit') {
      if (EDIT[c.id]) delete EDIT[c.id];
      else EDIT[c.id] = { name: c.name || '', address: c.address || '', zip: c.zip || '', phone: c.phone || DEF_PHONE, msg: c.msg || DEF_MSG };
      drRefresh();
      return;
    }
    if (act === 'edit-cancel') { delete EDIT[c.id]; drRefresh(); return; }
    if (act === 'edit-save') {
      var v = EDIT[c.id] || {};
      delete EDIT[c.id];        /* 먼저 닫고 저장 — 다시 그릴 때 수정 칸이 남지 않게 (v22) */
      drSave(c.id, {
        name: v.name || '', address: v.address || '', zip: v.zip || '', phone: v.phone || '',
        msg: v.msg || '', roadSrc: 'owner', roadAt: nowISO(), ai2: null
      });
      toast(L3('저장했어요', 'บันทึกแล้ว', 'Saved'));
      return;
    }
    if (act === 'juso') { try { jusoOpen(c); } catch (e) {} return; }
    if (act === 'ai') {
      /* ✏️ 수정 안의 🤖 다시 읽기 (v23) — 숨은 옛 화면 버튼을 거치지 않고 바로 다시 분석한다 */
      drAiAgain(c.id);
      return;
    }
    if (act === 'juso-apply') {
      var box = el.closest('.d-ed');
      var inp = box ? box.querySelector('[data-f="juso"]') : null;
      var got = inp ? parseJusoPaste(inp.value) : null;
      if (!got) { toast(L3('(우편번호) 도로명주소를 붙여넣어 주세요', 'วาง (รหัสไปรษณีย์) ที่อยู่', 'Paste the (ZIP) road address')); return; }
      var cur = EDIT[c.id] || {};
      cur.address = got.addr || cur.address;
      cur.zip = got.zip || cur.zip;
      EDIT[c.id] = cur;
      drRefresh();
      toast(L3('주소를 채웠어요 — 저장을 눌러 주세요', 'เติมที่อยู่แล้ว — กดบันทึก', 'Filled in — press Save'));
      return;
    }
    if (act === 'quote') { if (QOPEN[c.id]) delete QOPEN[c.id]; else QOPEN[c.id] = true; drRefresh(); return; }
    if (act === 'cs-adv') {
      var next = (c.cs === 'doing') ? 'done' : 'doing';
      setCsStage(c, next);
      toast(next === 'done' ? L3('✅ 문제 해결', '✅ แก้แล้ว', '✅ Solved') : L3('🟡 처리중으로 옮겼어요', '🟡 กำลังทำ', '🟡 In progress'));
      return;
    }
    if (act === 'paid-on') { drSnap(c, 'pay', ['paid']); drSave(c.id, { paid: true }); toast(L3('입금 확인', 'โอนแล้ว', 'Paid')); return; }
    if (act === 'paid-off') { drSnap(c, 'pay', ['paid']); drSave(c.id, { paid: false }); toast(L3('미입금으로 표시', 'ยังไม่โอน', 'Marked unpaid')); return; }
    if (act === 'day') {
      var dk = el.getAttribute('data-day');
      if (DAYOPEN[dk]) delete DAYOPEN[dk]; else DAYOPEN[dk] = true;
      drRefresh();
      return;
    }
    if (act === 'restore') {
      var day = el.getAttribute('data-day');
      if (ARM === day) {
        ARM = ''; clearTimeout(ARMT);
        restoreDaylog(day);
        drRefresh();
        return;
      }
      ARM = day;
      clearTimeout(ARMT);
      ARMT = setTimeout(function () { ARM = ''; drRefresh(); }, 4000);
      drRefresh();
      return;
    }
    if (act === 'back') { OSUB = ''; drRefresh(); return; }
    if (act === 'sub') { OSUB = el.getAttribute('data-sub'); drRefresh(); return; }
    if (act === 'oview') {
      var v = el.getAttribute('data-view');
      A4P = false;
      OVIEW = (v === 'ai') ? 'ai' : (v === 'pack' ? 'pack' : (v === 'cs' ? 'cs' : 'work'));
      AUX = '';                         /* v35 — 축을 누르면 보조 화면(킵·발송요청)은 닫힌다 */
      if (OVIEW !== 'work') OSUB = '';
      if (OVIEW !== 'work' && OVIEW !== 'cs') OTAB = '';
      if (OVIEW !== 'cs') OCSF = '';
      drRefresh();
      if (OVIEW === 'pack') p30Load(false);   /* v35 — 사장님 택배포장: 선택한 날짜 기준 */
      return;
    }
    /* ── v35 보조 버튼 — 🔖 킵 검색 · 🚚 발송요청 (사장: AUX / 직원: STAB) ── */
    if (act === 'v35aux') {
      var ax0 = el.getAttribute('data-aux') || '';
      var axv = (ax0 === 'keep' || ax0 === 'ship') ? ax0 : '';
      A4P = false; OPEN = {};
      if (ROLE === 'staff') {
        STAB = axv || 'hub';
      } else {
        AUX = (axv && AUX === axv) ? '' : axv;
        if (AUX) OVIEW = (OVIEW === 'ai') ? 'pack' : OVIEW;
      }
      drRefresh();
      if (axv) ksLoad(false);
      return;
    }
    if (act === 'v35ai') {               /* 🤖 AI — 보조 화면 닫고 AI 테스트 탭 (다시 누르면 ① 택배포장) */
      A4P = false;
      AUX = '';
      OVIEW = (OVIEW === 'ai') ? 'pack' : 'ai';
      drRefresh();
      return;
    }
    if (act === 'v35ksclear') {
      KSQ = '';
      drRefresh();
      setTimeout(function () { var e0 = $('dKSQ'); if (e0) { try { e0.focus(); } catch (e1) {} } }, 40);
      return;
    }
    if (act === 'v35shclear') {
      SHQ = '';
      drRefresh();
      setTimeout(function () { var e0 = $('dSHQ'); if (e0) { try { e0.focus(); } catch (e1) {} } }, 40);
      return;
    }
    /* ── v40 — 🔍 고객 검색 · 날짜별 구매기록 ── */
    if (act === 'v40clear') {
      V40.q = ''; V40.open = {};
      var iq0 = $('v40Q'); if (iq0) { try { iq0.value = ''; } catch (e0) {} }
      v40PaintBody();
      return;
    }
    if (act === 'v40find') {             /* 카드 이름 옆 🔍 — 그 손님으로 바로 검색 */
      V40.q = el.getAttribute('data-q') || ''; V40.open = {};
      drRefresh();
      v41RevealHead();
      setTimeout(function () { var i1 = $('v40Q'); if (i1) { try { i1.focus({ preventScroll: true }); } catch (e1) {} } }, 40);
      return;
    }
    if (act === 'v45copy') {             /* v45 — 🔍 옆 📋: 이 손님의 페이스북 아이디만 원탭 복사 */
      var fbTxt = el.getAttribute('data-q') || '';
      if (!fbTxt) return;
      drCopyText(fbTxt).then(function (okc) {
        if (okc) toast(LANG === 'en' ? '📋 Copied!' : '📋 복사됨! / คัดลอกแล้ว!');
        else toast(L3('복사가 막혔어요 — 길게 눌러 복사해 주세요', 'คัดลอกไม่ได้ — แตะค้างเพื่อคัดลอก', 'Copy blocked — long-press to copy'));
      });
      return;
    }
    if (act === 'v40day') {              /* 날짜 줄 탭 — 그날 보낸 사진을 사진 갯수만큼 펼치기/접기 */
      var dk0 = el.getAttribute('data-k') || '', dd0 = el.getAttribute('data-d') || '';
      var kk0 = dk0 + '|' + dd0, on0 = !V40.open[kk0];
      if (on0) V40.open[kk0] = 1; else delete V40.open[kk0];
      el.setAttribute('aria-expanded', on0 ? 'true' : 'false');
      el.classList.toggle('open', on0);
      var box0 = el.parentNode ? el.parentNode.querySelector('.v40-ph') : null;
      if (box0) {
        if (on0) {
          if (box0.getAttribute('data-filled') !== '1') { box0.innerHTML = v40PhotosHtml(dk0, dd0); box0.setAttribute('data-filled', '1'); }
          box0.hidden = false;
        } else box0.hidden = true;
      }
      return;
    }
    if (act === 'v40zoom') {             /* 사진 누르면 크게 (기존 확대 모달) */
      var im0 = el.querySelector('img');
      var ss0 = (im0 && im0.getAttribute('src')) || el.getAttribute('data-src') || '';
      if (ss0) openZoom(ss0, R('v35_src_photo'));
      return;
    }
    if (act === 'v42zoom') {             /* v42 — 썰네일 1장만 그 1장만 크게 (개별 확대) */
      var vsrc = el.getAttribute('data-src') || '';
      if (!vsrc) { var vim = el.querySelector('img'); vsrc = (vim && vim.getAttribute('src')) || ''; }
      if (vsrc) openZoom(vsrc, el.getAttribute('data-cap') || R('v42_payshot'));
      return;
    }
    if (act === 'v44notice') {            /* v44 — 한·태 공지 팝업 [확인 / รับทราบ] → 오늘은 다시 안 뜬다 */
      v44NoticeMark(); V44N.open = false; v44NoticePaint();
      return;
    }
    if (act === 'v40reload') { V40.ok = false; V40.err = false; v40Load(); v40PaintBody(); return; }
    if (act === 'staffgo') {             /* 직원 허브 ↔ 아침포장 · CS · 택배입력 (hub 로 돌아오기) */
      var g0 = el.getAttribute('data-go') || 'hub';
      A4P = false; OPEN = {}; V40.q = ''; V40.open = {};
      STAB = (['hub', 'pack', 'cs', 'input', 'keep', 'ship'].indexOf(g0) >= 0) ? g0 : 'hub';
      drRefresh();
      if (STAB === 'keep' || STAB === 'ship') ksLoad(false);
      return;
    }
    if (act === 'v35msg') {              /* ③ CS 카드 💬 메시지 — CS 답장 큰 보드에서 그 손님을 바로 연다 */
      if (!c) return;
      RPOP = true; RHELP = false; RDONE = false; A4P = false;
      CSX.zoom = null; CSX.hs = null; CSX.notice = null; CSX.ho = null; OPEN = {};
      var wl0 = csxWaitList(), hl0 = csxHoldList(), i0 = -1;
      for (var a0 = 0; a0 < wl0.length; a0++) if (wl0[a0].id === c.id) { i0 = a0; break; }
      if (i0 >= 0) { RTAB = 'wait'; CSX.cur.wait = i0; }
      else {
        i0 = -1;
        for (var b0 = 0; b0 < hl0.length; b0++) if (hl0[b0].id === c.id) { i0 = b0; break; }
        if (i0 >= 0) { RTAB = 'hold'; CSX.cur.hold = i0; }
        else RTAB = 'ret';
      }
      drRefresh();
      return;
    }
    /* ── v34 사장 ② 사장주소확인 안의 목록 전환 (사장 확인 | 발송 요청 | 보류 | 입금) ── */
    if (act === 'oseg') {
      var sg = el.getAttribute('data-seg') || 'rev';
      if (sg === 'pay') { OTAB = ''; OSUB = 'pay'; }
      else if (sg === 'ship') { OTAB = 'ship'; OSUB = ''; }
      else if (sg === 'keep') { OTAB = 'keep'; OSUB = ''; }
      else { OTAB = ''; OSUB = ''; }
      OPEN = {};
      drRefresh();
      return;
    }
    /* ── v34 사장 확인 카드 ⏸ 보류 — 1탭 즉시 보류 + 되돌리기 (팝업 없음) ── */
    if (act === 'own-hold') {
      if (!c) return;
      drSnap(c, 'hold', ['hold', 'approved', 'holdAt']);
      drSave(c.id, { hold: true, approved: false, holdAt: nowISO() });
      toast(R('hold1_toast'));
      return;
    }
    /* ── v34 ③ CS 확인 — 필터 · 1탭 보류 · 보류 해제 · 확인 완료 ── */
    if (act === 'ocs-f') {
      var of0 = el.getAttribute('data-f') || '';
      OCSF = (OCSF === of0) ? '' : of0;
      drRefresh();
      return;
    }
    if (act === 'cs-imp-hold') {
      if (!c) return;
      var hnm0 = csxName(c);
      drSnap(c, 'csx', ['cs', 'csDoneAt', 'csHold', 'csHoldReason', 'csHoldNote', 'csHoldAt']);
      CSX.ho = { id: c.id, name: hnm0, memo: '' };
      toast(R('hold1_toast'));
      drSave(c.id, { csHold: true, csHoldReason: '', csHoldNote: '', csHoldAt: nowISO() });
      return;
    }
    if (act === 'cs-imp-back') {
      if (!c) return;
      drSnap(c, 'csx', ['cs', 'csDoneAt', 'csHold', 'csHoldReason', 'csHoldNote', 'csHoldAt']);
      if (CSX.ho && CSX.ho.id === c.id) CSX.ho = null;
      toast(R('cs_imp_backed'));
      drSave(c.id, { csHold: false, csHoldAt: null, csHoldReason: '', csHoldNote: '' });
      return;
    }
    if (act === 'cs-imp-done') {
      if (!c) return;
      drSnap(c, 'csx', ['cs', 'csDoneAt', 'csHold', 'csHoldReason', 'csHoldNote', 'csHoldAt']);
      if (CSX.ho && CSX.ho.id === c.id) CSX.ho = null;
      toast(R('cs_imp_done_toast').replace('{n}', csxName(c)));
      drSave(c.id, { cs: 'done', csDoneAt: nowISO(), csHold: false, csHoldAt: null, csHoldReason: '', csHoldNote: '' });
      return;
    }
    if (act === 'cs-hold-undo') {        /* 토스트·보류 바의 되돌리기 (CS 큰 보드 · ③ CS 확인 공통) */
      var huid = el.getAttribute('data-id') || (CSX.ho && CSX.ho.id) || '';
      if (!huid || !UNDO[huid]) { toast(R('undo_none')); return; }
      CSX.ho = null;
      toast(R('hold1_undone'));
      drUndo(huid);
      if (RPOP) {
        if (RTAB === 'hold') RTAB = 'wait';
        var wlh = csxWaitList();
        for (var wh = 0; wh < wlh.length; wh++) if (wlh[wh].id === huid) { CSX.cur.wait = wh; break; }
        CSX.notice = { cls: '', text: R('hold1_undone') };
        drSheetPaint();
      } else { drRefresh(); }
      return;
    }
    if (act === 'ai-go-date') {          /* AI 테스트: 마지막 AI 자료 날짜로 이동 */
      var adt = el.getAttribute('data-day') || '';
      if (adt) drSetDate(adt);
      return;
    }
    if (act === 'cj') {
      /* 예전 데이터(ownerAt 없이 approved=true)로 남은 건도 내보내는 순간 사장 확인 표시를 남긴다
         — 다음에 또 사장 확인 목록에 되살아나지 않게 */
      try {
        shipList().forEach(function (c) {
          if (c.ownerAt === undefined) save(c.id, { ownerAt: nowISO() }, false);
        });
      } catch (e) {}
      try {
        /* v24 — 사장님(3535)은 엑셀 생성 + 바로 공유 (공유 창 없으면 다운로드 폴백). 직원은 기존 그대로 */
        if (ROLE === 'owner') exportCj(null, { share: true });
        else exportCj();
      } catch (e) { console.warn(e); }
      return;
    }
    if (act === 'close-day') {
      var n = 0;
      try { n = saveDaylog(); } catch (e) { n = 0; }
      if (!n) toast(L3('오늘 송장 대상이 없어요', 'วันนี้ยังไม่มีใบปะหน้า', 'No invoice to close today'));
      return;
    }
    if (act === 'gear') { try { drWireSettings(); openSettings(); } catch (e) {} return; }
    if (act === 'lock') {
      try { localStorage.removeItem('dd_pin_ok'); } catch (e) {}
      location.reload();
      return;
    }
    if (act === 'zoom') {
      var src = el.getAttribute('data-src');
      if (src) openZoom(src, R('src_photo'));
      return;
    }
    if (act === 'clear-pend') {
      drPend = []; drPaintPend();
      return;
    }
    if (act === 'clear-slip') {
      drSlip = []; drPaintPend();
      return;
    }
  }

  /* ═══════════════════════════════════════════════════════════════════════
     🚨 반송 · 교환 · 오배송 · 수거 — 💬 CS 확인 큰 팝업 (2026-12-16 v20)
     ───────────────────────────────────────────────────────────────────────
     · 지원님이 승인한 시안(`_tests/return_preview/`) 그대로: 94% 너비 · 91vh 시트.
     · 자료는 기존 CS 문서(`fbcs_cs_*`)에 필드만 더한다 (새 저장 키를 만들지 않는다):
         rkind   'return' | 'change' | 'wrong' | 'pickup'  (반송·교환·오배송·수거)
         since   접수일 'YYYY-MM-DD' — D+ 경과일 계산 기준
         rstage  지금 단계 (단계 막대 한 탭으로 바뀜)
         doneAt  해결됨 시각 — **없으면 매일 그대로 남는다**
         claim   택배사 클레임 메모(사장) · resendId 재발송 송장으로 복제한 고객 id
       `kind` 는 사진 갈래(photoInfo)가 이미 쓰고 있어 건드리지 않는다.
     · 해결됨(doneAt) 이 없는 건은 🌙 오늘 마감 · 📄 송장 엑셀 · 🧹 새 작업 어느 것도
       지우지 않는다(그 셋은 송장 대상 고객만 본다) — 날짜가 바뀌어도 그대로 남는다.
     ═══════════════════════════════════════════════════════════════════════ */
  var RKINDS = ['return', 'change', 'wrong', 'pickup'];
  var RKIND_ICON = { return: '🔄', change: '🔁', wrong: '⚠️', pickup: '🚚' };
  var RPOP = false;             /* 큰 팝업 열림 */
  var RFILT = '';               /* '' 전체 | hot 중요 | old D+2 이상 | 유형 */
  var RTYPE = 'return';         /* 새로 등록할 유형 (마지막으로 고른 유형) */
  var RREG = false;             /* 빠른 등록 펼침 */
  var RHELP = false;            /* 하단 해결법 펼침 */
  var RDONE = false;            /* 해결됨 목록 펼침 */
  var rPend = [];               /* 등록할 사진 */

  function rAll() { return csRecords().filter(function (c) { return RKINDS.indexOf(c.rkind) >= 0; }); }
  function rOpenList() { return rAll().filter(function (c) { return !c.doneAt; }); }
  function rDoneList() { return rAll().filter(function (c) { return !!c.doneAt; }); }
  function rSince(c) {          /* 접수일 — since 가 없던 건은 접수 시각으로 */
    var s = String(c.since || '').slice(0, 10);
    if (/^\d{4}-\d{2}-\d{2}$/.test(s)) {
      var d = new Date(s + 'T00:00:00');
      if (!isNaN(d.getTime())) return s;
    }
    var d2 = new Date(c.csAt || c.addedAt || '');
    return isNaN(d2.getTime()) ? todayStr() : dateStr(d2);
  }
  function rAge(c) {            /* D+ 경과일 (날짜 기준 — 당일이면 0) */
    var t0 = parseDate(rSince(c)).getTime();
    if (isNaN(t0)) return 0;
    var n = new Date();
    var t1 = new Date(n.getFullYear(), n.getMonth(), n.getDate()).getTime();
    return Math.max(0, Math.round((t1 - t0) / 86400000));
  }
  /* 중요 판정: 오배송(분실·다른 집)이거나 D+2 이상 — 시안의 자동 판정 규칙 */
  function rHot(c) { return c.rkind === 'wrong' || rAge(c) >= 2; }
  function rHotN() { return rOpenList().filter(rHot).length; }
  function rSteps(kind) {
    var k = RKINDS.indexOf(kind) >= 0 ? kind : 'return';
    return String(R('r_st_' + k)).split('|');
  }
  function rStage(c) {
    var n = rSteps(c.rkind).length;
    var i = Number(c.rstage);
    if (!isFinite(i) || i < 0) i = 0;
    return Math.min(n - 1, Math.round(i));
  }
  function rSort(list) {
    return list.slice().sort(function (a, b) {
      var ha = rHot(a) ? 1 : 0, hb = rHot(b) ? 1 : 0;
      if (ha !== hb) return hb - ha;
      return rAge(b) - rAge(a);
    });
  }
  function rFilt() {
    var list = rOpenList();
    if (RFILT === 'hot') list = list.filter(rHot);
    else if (RFILT === 'old') list = list.filter(function (c) { return rAge(c) >= 2; });
    else if (RKINDS.indexOf(RFILT) >= 0) list = list.filter(function (c) { return c.rkind === RFILT; });
    return rSort(list);
  }
  function rOldSince() {        /* '12/14부터' 칩에 쓸 가장 오래된 접수일 */
    var old = rOpenList().filter(function (c) { return rAge(c) >= 2; });
    if (!old.length) return '';
    old.sort(function (a, b) { return rAge(b) - rAge(a); });
    return mmdd(rSince(old[0]));
  }
  function rKindLabel(k) { return RKIND_ICON[k] + ' ' + R('r_' + k); }

  /* 새 CS 문서 — 이 기기(localStorage) + 클라우드(fbcs_cs_*) */
  function rPut(id, rec) {
    try { lsSet(K_CS_ITEM + id, JSON.stringify(rec)); }
    catch (e) { toast(L3('저장하지 못했어요 — 기기 공간을 확인해 주세요', 'บันทึกไม่ได้ — ตรวจที่ว่างในเครื่อง', 'Could not save — check device storage')); return false; }
    var ids = readJSON(K_CS_IDS, []);
    if (!Array.isArray(ids)) ids = [];
    if (ids.indexOf(id) < 0) {
      ids.push(id);
      try { lsSet(K_CS_IDS, JSON.stringify(ids)); } catch (e2) {}
    }
    renderAll();
    return true;
  }

  /* ── 등록 ─────────────────────────────────────────────── */
  function rAddItem() {
    var fb = ($('dRFb') && $('dRFb').value || '').trim();
    var memo = ($('dRMemo') && $('dRMemo').value || '').trim();
    if (!fb && !memo && !rPend.length) { toast(R('r_reg_need')); return; }
    var kind = (RKINDS.indexOf(RFILT) >= 0) ? RFILT : RTYPE;
    var id = 'cs_' + Date.now();
    var rec = {
      id: id, kind: 'cs', fb: fb, name: '', issue: memo, note: '',
      photos: rPend.map(function (p) { return { kind: 'cs', src: p.src }; }),
      csNeed: true, cs: 'todo', csAt: nowISO(), csDoneAt: null,
      rkind: kind, since: todayStr(), rstage: 0, doneAt: null, claim: ''
    };
    if (!rPut(id, rec)) return;
    RTYPE = kind;
    rPend = [];
    CSX.regFb = ''; CSX.regMemo = '';
    if ($('dRFb')) $('dRFb').value = '';
    if ($('dRMemo')) $('dRMemo').value = '';
    rPaintPend();
    toast(R('r_reg_ok'));
  }
  function rAddPhotos(files) {
    var arr = Array.prototype.slice.call(files || []).filter(function (f) { return f && /^image\//.test(f.type || ''); });
    if (!arr.length) return;
    var room = 4 - rPend.length;
    if (room <= 0) { toast(L3('사진은 4장까지', 'สูงสุด 4 รูป', 'Up to 4 photos')); return; }
    if (arr.length > room) arr = arr.slice(0, room);
    var left = arr.length;
    arr.forEach(function (f) {
      resizePhoto(f).then(function (got) {
        if (got) rPend.push({ src: got.full, thumb: got.thumb });
        if (--left <= 0) rPaintPend();
      }).catch(function () { if (--left <= 0) rPaintPend(); });
    });
  }
  function rPaintPend() {
    var box = $('dRShots');
    if (!box) return;
    box.innerHTML = rPend.map(function (p) {
      return '<img src="' + drEsc(p.thumb || p.src) + '" alt="" data-act="zoom" data-src="' + drEsc(p.src) + '" />';
    }).join('') + (rPend.length ? '<button type="button" class="r-clear" data-act="rclear">✕ ' +
      L3('비우기', 'ล้าง', 'Clear') + '</button>' : '');
    drPendSave();       /* v27 — 반송 빠른등록 사진도 임시저장 */
  }

  /* 📦 재발송 송장 넣기 (사장) — 이 고객을 👀 사장 확인/송장 대상 목록에 복제 */
  function rResend(c) {
    if (c.resendId) { toast(R('r_resend_already')); return; }
    var id = 're' + Date.now().toString(36);
    var photos = drPhotos(c).map(function (p) { return { kind: 'addr', src: p.src }; });
    var rec = {
      id: id, manual: true, kind: 'addr',
      fb: String(c.fb || ''), name: String(c.name || c.fb || ''),
      phone: String(c.phone || DEF_PHONE), address: String(c.address || ''),
      zip: String(c.zip || ''), msg: String(c.msg || DEF_MSG),
      photos: photos, approved: false, hold: false, ownerAt: null,
      addedAt: nowISO(), resendOf: c.id, resendKind: c.rkind
    };
    try { lsSet(K_ITEM + id, JSON.stringify(rec)); }
    catch (e) { toast(L3('저장하지 못했어요 — 기기 공간을 확인해 주세요', 'บันทึกไม่ได้ — ตรวจที่ว่างในเครื่อง', 'Could not save — check device storage')); return; }
    var ids = readJSON(K_NEWIDS, []);
    if (!Array.isArray(ids)) ids = [];
    if (ids.indexOf(id) < 0) {
      ids.push(id);
      try { lsSet(K_NEWIDS, JSON.stringify(ids)); } catch (e2) {}
    }
    drSave(c.id, { resendId: id, resendAt: nowISO() });
    toast(R('r_resend_ok'));
  }

  /* ── 그리기 ─────────────────────────────────────────────── */
  function rCloseSheet() {
    try { csxHoFlush(); } catch (e) {}
    RPOP = false; RHELP = false; RDONE = false;
    CSX.hs = null; CSX.zoom = null; CSX.notice = null; CSX.ho = null;
    drSheetPaint();
    drRefresh();
  }
  /* ═══════════════════════════════════════════════════════════════════════
     v27 (2026-12-21) — 💬 CS 확인 '한 명씩 크게 보는 보드'
     · 지원님 승인 시안(`work/_dd_v26_cs_preview/`) 그대로:
       머리(제목·요약·4개 상태 필터) → 진행 줄 ◀ n / N명 ▶ → 1명 큰 카드 → 하단 큰 버튼 → 해결법 줄.
     · 새 저장 키 없음 — 기존 fbcs_cs_* 문서에 필드만 더한다:
         csHold(true) · csHoldReason · csHoldNote · csHoldAt
       (cs 값은 건드리지 않으므로 타일 배지 drCsN·기존 집계에는 그대로 남는다)
     · 기존 cs:'doing' 은 '답장 대기' 로 보인다.
     · 대화 캡처 = CS 사진(photos/csPhotos 중 kind:'cs' 우선, 없으면 전체 사진) 첫 장을 크게,
       여러 장이면 1/N 넘기기 · 탭하면 전체 화면 확대(#dRCsZoom).
     ═══════════════════════════════════════════════════════════════════════ */
  function csxName(c) { return String(c.fb || c.name || '').trim() || R('no_name'); }
  function csxTs(s) { var t = new Date(s || '').getTime(); return isNaN(t) ? 0 : t; }
  function csxWaitList() {     /* 오래 기다린 순 */
    return drReplyCs().filter(function (c) { return !c.csHold; }).slice().sort(function (a, b) {
      return csxTs(a.csAt || a.addedAt) - csxTs(b.csAt || b.addedAt);
    });
  }
  function csxHoldList() {     /* 먼저 보류한 순 */
    return drReplyCs().filter(function (c) { return !!c.csHold; }).slice().sort(function (a, b) {
      return csxTs(a.csHoldAt || a.csAt) - csxTs(b.csHoldAt || b.csAt);
    });
  }
  function csxDoneList() {     /* 최근 확인한 순 */
    var out = csRecords().filter(function (c) { return c.cs === 'done' && !c.rkind; });
    return out.slice().sort(function (a, b) {
      return csxTs(b.csDoneAt || b.csAt) - csxTs(a.csDoneAt || a.csAt);
    });
  }
  function csxList(tab) {
    return tab === 'hold' ? csxHoldList() : (tab === 'done' ? csxDoneList() : csxWaitList());
  }
  function csxAge(c) {          /* D+n — 날짜 기준 (당일이면 0) */
    var d0 = new Date(c.csAt || c.addedAt || c.holdAt || '');
    if (isNaN(d0.getTime())) return 0;
    var n = new Date();
    var t1 = new Date(n.getFullYear(), n.getMonth(), n.getDate()).getTime();
    var t0 = new Date(d0.getFullYear(), d0.getMonth(), d0.getDate()).getTime();
    return Math.max(0, Math.round((t1 - t0) / 86400000));
  }
  function csxAt(s) {
    var d = new Date(s || '');
    if (isNaN(d.getTime())) return '';
    try { if (typeof shortTime === 'function') return shortTime(s); } catch (e) {}
    function p(n) { return ('0' + n).slice(-2); }
    return p(d.getMonth() + 1) + '/' + p(d.getDate()) + ' ' + p(d.getHours()) + ':' + p(d.getMinutes());
  }
  function csxPhotos(c) {       /* CS 대화 캡처 — kind:'cs' 사진을 먼저, 없으면 카드의 전체 사진 */
    var all = drPhotos(c);
    var cs = all.filter(function (p) { return p.kind === 'cs'; });
    return cs.length ? cs : all;
  }
  function csxPage(c, ph) {
    var n = ph.length;
    if (!n) return 0;
    var i = Number(CSX.page[c.id] || 0);
    if (!isFinite(i)) i = 0;
    i = ((Math.round(i) % n) + n) % n;
    CSX.page[c.id] = i;
    return i;
  }
  /* CS 내용 정리 — issue(태국어 + 한국어 뜻) · raw(원문) · note(메모)를
     한국어 한 줄 요약 / 태국어 원문 으로 나눈다 (데이터는 그대로, 새로 만들지 않는다). */
  function csxSplit(c) {
    var issue = String(c.issue || '').trim();
    var raw = String(c.raw || '').replace(/\r/g, '').trim();
    var note = String(c.note || '').trim();
    function hasThai(s) { return /[\u0E00-\u0E7F]/.test(s); }
    function hasKo(s) { return /[\uAC00-\uD7A3]/.test(s); }
    var ko = '', th = issue;
    if (hasThai(issue)) {
      var kos = [];
      th = issue.replace(/\(([^()]*)\)/g, function (all, inner) {
        if (hasKo(inner) && !hasThai(inner)) { kos.push(inner.trim()); return ' '; }
        return all;
      });
      if (hasKo(th)) th = th.replace(/\s*[—–-]\s*[^—–-]*[\uAC00-\uD7A3][^—–-]*$/, '');
      th = th.replace(/\s{2,}/g, ' ').replace(/\s+([—–·,])/g, ' $1').trim();
      ko = kos.join(' · ');
    } else if (hasKo(issue)) {
      ko = issue; th = '';
    }
    if (!ko) ko = (note && hasKo(note)) ? note : (hasKo(issue) ? issue : (note || issue || String(c.fb || '')));
    if (!th) {           /* 태국어 원문 — raw 첫 태국어 줄 */
      var lines = raw.split(/\n|→/).map(function (x) {
        return x.replace(/^\s*\[원문\]\s*/, '').replace(/^\s*—\s*/, '').trim();
      }).filter(function (x) { return hasThai(x); });
      if (lines.length) th = lines[0];
    }
    return { ko: ko, th: th };
  }
  function csxChips(c) {
    var out = [], text = [c.issue, c.raw, c.note].join(' ');
    var amt = Number(c.amount);
    var paid = c.paid, ps = String(paid === null || paid === undefined ? '' : paid);
    var isPaid = (paid === true) || /입금\s*확인|paid|โอนแล้ว/i.test(ps);
    var isUnpaid = (paid === false) || /미입금|unpaid|ยังไม่โอน/i.test(ps);
    var money = (isFinite(amt) && amt > 0) ? won(amt) : '';
    if (isPaid) out.push(['gold', '✅ ' + R('csx_chip_paid') + (money ? ' ' + money : '')]);
    else if (isUnpaid) out.push(['coral', '⛔ ' + R('csx_chip_unpaid') + (money ? ' ' + money : '')]);
    else if (money) out.push(['coral', '💰 ' + money]);
    else if (/확인\s*필요/.test(ps)) out.push(['gold', '❓ ' + R('csx_chip_check')]);
    var rules = [
      [/ตีกลับ|반송/, 'coral', '🔄', 'csx_chip_return'],
      [/คืนเงิน|환불|คืนยอด/, 'coral', '↩️', 'csx_chip_refund'],
      [/ไม่ได้รับ|분실|미수령/, 'coral', '📦', 'csx_chip_lost'],
      [/เปลี่ยน|교환/, 'gold', '🔁', 'csx_chip_exchange'],
      [/สลิป|슬립/, 'gold', '🧾', 'csx_chip_slip'],
      [/นัดโอน|จะโอน|입금\s*예정|송금\s*예정/, 'gold', '⏳', 'csx_chip_waitpay'],
      [/พัสดุ|운송장|송장|สถานะ/, 'gold', '🔎', 'csx_chip_track'],
      [/ใบสรุปยอด|정산서/, 'gold', '🧾', 'csx_chip_stmt'],
      [/สมัครงาน|구직|직원\s*뽑|รับพนักงาน/, 'gold', '🙋', 'csx_chip_job'],
      [/ราคา|가격/, 'gold', '🏷️', 'csx_chip_price'],
      [/ที่อยู่|주소/, 'gold', '📍', 'csx_chip_addr']
    ];
    for (var i = 0; i < rules.length && out.length < 3; i++) {
      if (!rules[i][0].test(text)) continue;
      var lab = R(rules[i][3]);
      var dup = false;
      out.forEach(function (x) { if (x[1].indexOf(lab) >= 0) dup = true; });
      if (dup) continue;
      out.push([rules[i][1], rules[i][2] + ' ' + lab]);
    }
    if (!out.length) out.push(['coral', '💬 ' + R('csx_chip_waitreply')]);
    return out.slice(0, 3);
  }
  function rTabs() {
    var w = csxWaitList().length, h = csxHoldList().length, t = rOpenList().length, d = csxDoneList().length;
    var items = [['wait', R('cs_t_wait'), w], ['hold', R('cs_t_hold'), h], ['ret', R('cs_t_ret'), t], ['done', R('cs_t_done'), d]];
    return items.map(function (x) {
      return '<button type="button" role="tab" class="csx-tab' + (RTAB === x[0] ? ' on' : '') + '" data-act="csx-tab" data-tab="' + x[0] +
        '" aria-selected="' + (RTAB === x[0] ? 'true' : 'false') + '"><span>' + drEsc(x[1]) + '</span><b>' + x[2] + '</b></button>';
    }).join('');
  }
  function csxProgHtml(tab, i, n, one) {
    var unit = tab === 'hold' ? 'csx_unit_hold' : (tab === 'done' ? 'csx_unit_done' : 'csx_unit_wait');
    var cls = tab === 'hold' ? 'h' : (tab === 'done' ? 'd' : 'w');
    var w = R(unit).replace('{n}', String(n));
    return '<button type="button" class="csx-pa" data-act="csx-prev" aria-label="' + drEsc(R('csx_prev')) + '"' + (one ? ' disabled' : '') + '>◀</button>' +
      '<div class="csx-ptxt">' + R('csx_prog').replace('{i}', String(i + 1)).replace('{n}', String(n)).replace('{w}', drEsc(w)).replace('{cls}', cls) + '</div>' +
      '<button type="button" class="csx-pa" data-act="csx-next" aria-label="' + drEsc(R('csx_next')) + '"' + (one ? ' disabled' : '') + '>▶</button>';
  }
  function csxCardHtml(c, mode) {
    var id = drEsc(c.id);
    var name = csxName(c);
    var nk = name.length >= 24 ? ' long' : (name.length >= 18 ? ' mid' : '');
    var bcls = mode === 'hold' ? 'hold' : (mode === 'done' ? 'done' : 'wait');
    var btxt = R(mode === 'hold' ? 'csx_b_hold' : (mode === 'done' ? 'csx_b_done' : 'csx_b_wait'));
    var dcls = mode === 'hold' ? ' class="holdc"' : (mode === 'done' ? ' class="donec"' : '');
    var at = csxAt(c.csAt || c.addedAt || c.holdAt);
    var h = '<div class="csx-card ' + bcls + '" data-id="' + id + '" data-mode="' + mode + '">' +
      '<div class="csx-who"><span class="csx-plat">' + drEsc(R('csx_plat')) + '</span>' +
      '<b class="csx-nick' + nk + '">' + drEsc(name) + '</b></div>' +
      '<div class="csx-whosub"><span class="csx-badge ' + bcls + '">' + drEsc(btxt) + '</span>' +
      '<span class="csx-last">' + drEsc(R('csx_last').replace('{t}', at)) + (at ? ' · ' : '') +
      '<b' + dcls + '>' + drEsc(R('csx_dplus').replace('{n}', String(csxAge(c)))) + '</b></span></div>';
    if (mode === 'hold') {
      var reason = String(c.csHoldReason || '').trim() || R('csx_hs_c1');
      var memo = String(c.csHoldNote || '').trim();
      h += '<div class="csx-holdbar"><div class="csx-hb1"><b>' + R('csx_hold_lab') + '</b>' +
        '<span class="rsn">' + drEsc(reason) + '</span>' +
        '<span class="at">' + drEsc(R('csx_hold_at').replace('{t}', csxAt(c.csHoldAt || c.csAt))) + '</span></div>' +
        (memo ? '<div class="csx-hb2">📝 ' + drEsc(memo) + '</div>' : '') + '</div>';
    }
    var sp = csxSplit(c);
    var chips = csxChips(c);
    h += '<div class="csx-csbox"><div class="csx-cslab">' + R('csx_cs_lab') + '</div>' +
      '<div class="csx-chips">' + chips.map(function (x) {
        return '<span class="csx-chip ' + x[0] + '">' + drEsc(x[1]) + '</span>';
      }).join('') + '</div>' +
      '<div class="csx-csmain">' + drEsc(sp.ko) + '</div>' +
      (sp.th ? '<div class="csx-csth">' + drEsc(sp.th) + '</div>' : '') + '</div>';
    h += '<div class="csx-quick">' +
      '<button type="button" class="csx-qbtn fb" data-act="fb" data-id="' + id + '"><span class="t">' + R('csx_b_fb') + '</span></button>' +
      '<button type="button" class="csx-qbtn cp" data-act="copy" data-id="' + id + '"><span class="t">' + R('csx_b_copy') + '</span></button></div>';
    var ph = csxPhotos(c);
    if (ph.length) {
      var pg = csxPage(c, ph);
      h += '<div class="csx-caphead"><span class="l">' + R('csx_cap_lab') + '</span><span class="r">' + R('csx_zoom_full') + '</span></div>' +
        '<div class="csx-capframe" id="csxCap" role="button" tabindex="0" data-act="csx-zoom" data-id="' + id + '" aria-label="' + drEsc(R('csx_zoom_aria')) + '">' +
        '<img src="' + drEsc(ph[pg].src) + '" alt="' + drEsc(name + ' ' + R('csx_cap_alt')) + '" />' +
        (ph.length > 1 ?
          '<span class="csx-capn">' + drEsc(R('csx_cap_page').replace('{i}', String(pg + 1)).replace('{n}', String(ph.length))) + '</span>' +
          '<button type="button" class="csx-pg prev" data-act="csx-page" data-id="' + id + '" data-d="-1" aria-label="' + drEsc(R('csx_prev')) + '">‹</button>' +
          '<button type="button" class="csx-pg next" data-act="csx-page" data-id="' + id + '" data-d="1" aria-label="' + drEsc(R('csx_next')) + '">›</button>' : '') +
        '<div class="csx-capfade"><span>' + drEsc(R('csx_zoom_hint')) + '</span><span class="ct">' + drEsc(R('csx_cap_n').replace('{n}', String(ph.length))) + '</span></div></div>';
    } else {
      h += '<div class="csx-caphead"><span class="l">' + R('csx_cap_lab') + '</span></div>' +
        '<div class="csx-capframe nocap"><div class="csx-capnone"><span class="cn-ic">📷</span>' +
        '<b>' + drEsc(R('csx_cap_none_t')) + '</b><span>' + drEsc(R('csx_cap_none_s')) + '</span></div></div>';
    }
    h += '</div>';
    return h;
  }
  function csxBarHtml(mode, c) {
    var id = drEsc(c.id);
    if (mode === 'wait') {
      return '<button type="button" class="csx-sbtn holdb" id="csxHoldBtn" data-act="csx-hold-open" data-id="' + id + '">' + R('csx_btn_hold') + '</button>' +
        '<button type="button" class="csx-sbtn doneb" id="csxDoneBtn" data-act="csx-done" data-id="' + id + '">' + R('csx_btn_done') + '</button>';
    }
    if (mode === 'hold') {
      return '<button type="button" class="csx-sbtn backb" id="csxBackBtn" data-act="csx-back" data-id="' + id + '">' + R('csx_btn_back') + '</button>' +
        '<button type="button" class="csx-sbtn doneb" id="csxDoneBtn" data-act="csx-done" data-id="' + id + '">' + R('csx_btn_done') + '</button>';
    }
    return '<button type="button" class="csx-sbtn backfull" id="csxBackBtn" data-act="csx-back" data-id="' + id + '">' + R('csx_btn_back') + '</button>';
  }
  function csxEmptyHtml(mode) {
    var k = mode === 'hold' ? 'hold' : (mode === 'done' ? 'done' : 'wait');
    var big = k === 'hold' ? '⏸️' : (k === 'done' ? '✅' : '🎉');
    return '<div class="csx-card empty"><div class="csx-emptybox"><div class="big">' + big + '</div>' +
      '<b>' + drEsc(R('csx_empty_' + k + '_t')) + '</b><span>' + drEsc(R('csx_empty_' + k + '_s')) + '</span></div></div>';
  }
  function csxRegBoxHtml() {
    return '<div class="r-reg' + (RREG ? ' open' : '') + '" id="dRRegBox">' +
      '<button type="button" class="r-reg-h" data-act="rregopen">' +
        '<span>' + R('r_reg_open') + '</span><em id="dRType">' + drEsc(rKindLabel(RTYPE)) + '</em></button>' +
      '<div class="r-reg-b">' +
        '<div class="r-reg-row">' +
          '<button type="button" class="r-shot" data-act="rpick">📷<i>' + R('r_reg_photo') + '</i></button>' +
          '<label class="r-f2"><span>' + R('r_reg_fb') + '</span>' +
          '<input id="dRFb" type="text" autocomplete="off" spellcheck="false" value="' + drEsc(CSX.regFb || '') + '" /></label>' +
        '</div>' +
        '<div class="r-reg-row">' +
          '<input id="dRMemo" class="r-memo" type="text" autocomplete="off" value="' + drEsc(CSX.regMemo || '') + '" placeholder="' + drEsc(R('r_reg_memo')) + '" />' +
          '<button type="button" class="r-add" data-act="radd">' + R('r_reg_add') + '</button>' +
        '</div>' +
        '<div class="r-shots" id="dRShots"></div>' +
        '<input type="file" id="dRFile" accept="image/*" multiple style="display:none" />' +
      '</div></div>';
  }
  function csxRetStageHtml() {
    return '<div class="csx-ret">' +
      '<div class="r-keep" id="dRKeep">' + R('r_keep') + '</div>' +
      '<div class="r-counts" id="dRCounts">' + rCounts() + '</div>' +
      '<div id="dRTools"><div id="dRHead">' + rRetHead() + '</div>' +
      '<div class="r-filters" id="dRFilters">' + rFilters() + '</div>' +
      csxRegBoxHtml() + '</div>' +
      '<div id="dRList">' + rRetSection() + '</div>' +
      '</div>';
  }
  function paintCsxHoldSheet() {
    var box = $('dRHs'); if (!box) return;
    box.hidden = true; box.innerHTML = '';      /* v34 — 보류 팝업·사유 칩 4개 없음 ([보류] 1탭 즉시 보류) */
  }
  /* v34 — 방금 1탭 보류한 손님의 보류 바: ⏸ {n}님 보류 처리됨 + 한 줄 메모(선택) + 되돌리기.
     메모는 비워도 그대로 넘어간다 — 입력칸 change/Enter 때만 저장한다. */
  function csxHoFlush() {
    if (!CSX.ho) return;
    var id = CSX.ho.id, memo = String(CSX.ho.memo || '').trim();
    var c = drFind(id);
    CSX.ho = null;
    if (c && String(c.csHoldNote || '').trim() !== memo) {
      try { drSave(id, { csHoldNote: memo }); } catch (e) {}
      if (memo) { try { toast(R('hold1_memo_saved')); } catch (e2) {} }
    }
  }
  function csxHoBarHtml() {
    if (!CSX.ho) return '';
    return '<div class="csx-hnow" role="status">' +
      '<div class="csx-hnow-t">' + drEsc(R('hold1_done').replace('{n}', CSX.ho.name)) + '</div>' +
      '<div class="csx-hnow-r"><input id="dRHoldMemo" class="csx-hnow-in" type="text" autocomplete="off" placeholder="' + drEsc(R('hold1_memo_ph')) + '" value="' + drEsc(CSX.ho.memo || '') + '" />' +
      '<button type="button" class="csx-hnow-u" data-act="cs-hold-undo" data-id="' + drEsc(CSX.ho.id) + '">' + drEsc(R('hold1_undo')) + '</button></div></div>';
  }
  function paintCsxZoom() {
    var root = $('ddRole');
    var z = $('dRCsZoom');
    if (!root) return;
    if (!RPOP || !CSX.zoom) { if (z && z.parentNode) z.parentNode.removeChild(z); return; }
    var c = drFind(CSX.zoom.id);
    var ph = c ? csxPhotos(c) : [];
    if (!c || !ph.length) { CSX.zoom = null; if (z && z.parentNode) z.parentNode.removeChild(z); return; }
    if (!z) { z = document.createElement('div'); z.id = 'dRCsZoom'; z.className = 'csx-zoom'; root.appendChild(z); }
    var n = ph.length;
    var pg = ((Math.round(Number(CSX.zoom.page) || 0) % n) + n) % n;
    CSX.zoom.page = pg; CSX.page[c.id] = pg;
    z.innerHTML = '<div class="csx-zm-top"><button type="button" class="csx-zm-x" data-act="csx-zoom-close" aria-label="' + drEsc(L3('닫기', 'ปิด', 'Close')) + '">✕</button>' +
      '<div class="csx-zm-title">' + drEsc(R('csx_z_title').replace('{n}', csxName(c))) + '</div>' +
      '<div class="csx-zm-cnt">' + drEsc(R('csx_cap_page').replace('{i}', String(pg + 1)).replace('{n}', String(n))) + '</div></div>' +
      '<div class="csx-zm-body"><img src="' + drEsc(ph[pg].src) + '" alt="' + drEsc(csxName(c) + ' ' + R('csx_cap_alt')) + '" /></div>' +
      (n > 1 ? '<button type="button" class="csx-zm-nav prev" data-act="csx-zoom-prev" aria-label="' + drEsc(R('csx_prev')) + '">‹</button>' +
        '<button type="button" class="csx-zm-nav next" data-act="csx-zoom-next" aria-label="' + drEsc(R('csx_next')) + '">›</button>' : '');
  }
  function drSheetPaint() {
    var root = $('ddRole');
    if (!root) return;
    var cur = $('dRScrim');
    if (!RPOP) {
      if (cur && cur.parentNode) cur.parentNode.removeChild(cur);
      var zz = $('dRCsZoom'); if (zz && zz.parentNode) zz.parentNode.removeChild(zz);
      try { document.body.classList.remove('dd-sheet-on'); } catch (e) {}
      return;
    }
    if (!cur || cur.parentNode !== root) { drSheetOpen(); return; }
    if (['wait', 'hold', 'ret', 'done'].indexOf(RTAB) < 0) RTAB = 'wait';
    var sub = $('dRSub');
    if (sub) sub.innerHTML = R('cs_sub').replace('{a}', String(csxWaitList().length)).replace('{h}', String(csxHoldList().length)).replace('{b}', String(rOpenList().length));
    var tabs = $('dRTabs'); if (tabs) tabs.innerHTML = rTabs();
    var prog = $('dRProg'), notice = $('dRNotice'), stage = $('dRStage'), bar = $('dRBar');
    if (RTAB === 'ret') {
      if (prog) prog.hidden = true;
      if (bar) bar.innerHTML = '';
      if (stage) { stage.className = 'csx-stage retmode'; stage.innerHTML = csxRetStageHtml(); }
    } else {
      if (stage) stage.className = 'csx-stage';
      var list = csxList(RTAB);
      if (!list.length) {
        CSX.notice = null;
        if (prog) prog.hidden = true;
        if (bar) bar.innerHTML = '';
        if (stage) stage.innerHTML = csxEmptyHtml(RTAB);
      } else {
        var i = Number(CSX.cur[RTAB] || 0) || 0;
        if (i >= list.length) i = 0;
        if (i < 0) i = list.length - 1;
        CSX.cur[RTAB] = i;
        var c = list[i];
        if (prog) { prog.hidden = false; prog.innerHTML = csxProgHtml(RTAB, i, list.length, list.length <= 1); }
        if (stage) stage.innerHTML = csxCardHtml(c, RTAB);
        if (bar) bar.innerHTML = csxBarHtml(RTAB, c);
      }
    }
    /* v34 — 알림 줄: 1탭 보류 바(한 줄 메모 + 되돌리기) → 일반 안내 → 숨김 */
    if (notice) {
      if (RTAB === 'ret') { notice.hidden = true; notice.textContent = ''; }
      else if (CSX.ho) {
        notice.hidden = false;
        notice.className = 'csx-notice hold hnow';
        notice.innerHTML = csxHoBarHtml();
      } else if (CSX.notice) {
        notice.hidden = false;
        notice.className = 'csx-notice' + (CSX.notice.cls ? ' ' + CSX.notice.cls : '');
        notice.textContent = CSX.notice.text;
      } else { notice.hidden = true; notice.textContent = ''; }
    }
    var hp = $('dRHelp'); if (hp) hp.className = 'r-help' + (RHELP ? ' open' : '');
    paintCsxHoldSheet();
    paintCsxZoom();
    rPaintPend();
  }
  function drSheetOpen() {
    var root = $('ddRole');
    if (!root) return;
    var old = $('dRScrim');
    if (old && old.parentNode) old.parentNode.removeChild(old);
    var wrap = document.createElement('div');
    wrap.className = 'd-scrim';
    wrap.id = 'dRScrim';
    wrap.innerHTML =
      '<section class="d-sheet d-csheet csx" role="dialog" aria-modal="true" aria-label="' + drEsc(R('cs_title')) + '">' +
        '<div class="csx-h">' +
          '<div class="csx-top"><div class="csx-t">' +
            '<span class="csx-title">' + R('cs_title') + '</span>' +
            '<span class="csx-sub" id="dRSub"></span>' +
          '</div><button type="button" class="r-x" data-act="rclose" aria-label="' + drEsc(L3('닫기', 'ปิด', 'Close')) + '">✕</button></div>' +
          '<div class="csx-tabs" id="dRTabs" role="tablist"></div>' +
        '</div>' +
        '<div class="csx-prog" id="dRProg"></div>' +
        '<div class="csx-notice" id="dRNotice" hidden></div>' +
        '<div class="csx-stage" id="dRStage"></div>' +
        '<div class="csx-bar" id="dRBar"></div>' +
        rHelpHtml() +
        '<div class="csx-hs-scrim" id="dRHs" hidden></div>' +
      '</section>';
    root.appendChild(wrap);
    try { document.body.classList.add('dd-sheet-on'); } catch (e) {}
    wrap.addEventListener('click', function (ev) {
      if (ev.target === wrap) rCloseSheet();
      else if (ev.target && ev.target.id === 'dRHs') { CSX.hs = null; drSheetPaint(); }
    });
    drSheetPaint();
  }

  function rCounts() {
    var list = rOpenList();
    var oldN = list.filter(function (c) { return rAge(c) >= 2; }).length;
    var oldD = rOldSince();
    var h = '<button type="button" class="r-cnt' + (RFILT === '' ? ' on' : '') + '" data-act="rfilt" data-filt="">' +
      '<b>' + list.length + '</b>' + R('r_all') + '</button>';
    h += '<button type="button" class="r-cnt hot' + (RFILT === 'hot' ? ' on' : '') + '" data-act="rfilt" data-filt="hot">' +
      '<i></i><b>' + list.filter(rHot).length + '</b>' + R('r_hot') + '</button>';
    if (oldN) {
      h += '<button type="button" class="r-cnt' + (RFILT === 'old' ? ' on' : '') + '" data-act="rfilt" data-filt="old">' +
        '<b>' + oldN + '</b>' + R('r_old').replace('{d}', oldD) + '</button>';
    }
    return h;
  }
  function rFilters() {
    var list = rOpenList();
    return RKINDS.map(function (k) {
      var n = list.filter(function (c) { return c.rkind === k; }).length;
      return '<button type="button" class="r-ft' + (RFILT === k ? ' on' : '') + '" data-act="rfilt" data-filt="' + k + '">' +
        '<span class="r-ftr"><span class="fi">' + RKIND_ICON[k] + '</span>' +
        '<span class="fl">' + R('r_' + k) + '</span><span class="fn">' + n + '</span></span>' +
        '<span class="fs">' + R('r_' + k + '_s') + '</span></button>';
    }).join('');
  }
  /* 답장 대기 — 기존 CS 카드(고객 메시지 · AI 정리 · 태국어 답장 · 복사/페북 · 답장 완료)
     오래 기다린 손님이 위로 오게 접수 시각 순으로 놓는다. */
  function rReplySection() {
    var list = drReplyCs().slice().sort(function (a, b) {
      return String(a.csAt || a.addedAt || '').localeCompare(String(b.csAt || b.addedAt || ''));
    });
    var h = '<div class="r-sec"><b>' + R('cs_sec_reply') + '</b><em>' + list.length + '</em>' +
      '<span>' + L3('오래 기다린 순', 'รอนานสุดก่อน', 'longest wait first') + '</span></div>';
    if (!list.length) h += '<div class="r-empty">' + R('empty_cs') + '</div>';
    else list.forEach(function (c) { h += drCard(c, 'cs', ROLE); });
    return h;
  }

  /* 반송·교환·오배송·수거 — 중요 먼저 · 보통 · 해결됨 */
  function rRetHead() {
    return '<div class="r-sechead"><b>🚨 ' + R('cs_t_ret_full') + '</b><em>' + rOpenList().length + '</em>' +
      '<span>' + R('r_note') + '</span></div>';
  }
  function rRetSection() {
    var list = rFilt();
    var h = '';
    var hot = list.filter(rHot);
    var norm = list.filter(function (c) { return !rHot(c); });
    if (hot.length) {
      h += '<div class="r-sec"><b><i></i>' + R('r_sec_hot') + '</b><em>' + hot.length + '</em>' +
        '<span>' + R('r_sec_hot_r') + '</span></div>';
      hot.forEach(function (c) { h += rCard(c); });
    }
    if (norm.length) {
      h += '<div class="r-sec"><b>' + R('r_sec_norm') + '</b><em>' + norm.length + '</em>' +
        '<span>' + R('r_sec_norm_r') + '</span></div>';
      norm.forEach(function (c) { h += rCard(c); });
    }
    if (!list.length) h += '<div class="r-empty">' + (RFILT ? R('r_empty_f') : R('r_empty')) + '</div>';
    var done = rDoneList();
    if (done.length) {
      h += '<div class="r-dbox"><button type="button" class="r-dh" data-act="rdone-list">' +
        R('r_done_list').replace('{n}', done.length) + '<span class="ar">' + (RDONE ? '▴' : '▾') + '</span></button>';
      if (RDONE) {
        h += '<div class="r-dlist">';
        done.slice().sort(function (a, b) { return String(b.doneAt).localeCompare(String(a.doneAt)); }).forEach(function (c) {
          h += '<article class="r-card d"><div class="r-ctop"><span class="r-type">' + drEsc(rKindLabel(c.rkind)) + '</span>' +
            '<span class="r-dplus">D+' + rAge(c) + '<small>' + R('r_day') + '</small></span></div>' +
            '<div class="r-name">' + drEsc(String(c.fb || c.name || '').trim() || R('no_name')) + '</div>' +
            (String(c.issue || '').trim() ? '<div class="r-meta">' + drEsc(String(c.issue).trim()) + '</div>' : '') +
            '<button type="button" class="r-undo" data-act="rundone" data-id="' + drEsc(c.id) + '">' + R('r_undo') + '</button></article>';
        });
        h += '</div>';
      }
      h += '</div>';
    }
    return h;
  }
  function rCard(c) {
    var owner = (ROLE === 'owner');
    var hot = rHot(c);
    var steps = rSteps(c.rkind);
    var st = rStage(c);
    var name = String(c.fb || c.name || '').trim() || R('no_name');
    var memo = String(c.issue || c.raw || '').trim();
    var ph = drPhotos(c);
    var h = '<article class="r-card' + (hot ? ' hot' : '') + '" data-id="' + drEsc(c.id) + '">';
    h += '<div class="r-ctop">' +
      (hot ? '<span class="r-flag"><i></i>' + R('r_hot') + '</span>' : '') +
      '<span class="r-type' + (c.rkind === 'change' ? ' g' : '') + '">' + drEsc(rKindLabel(c.rkind)) + '</span>' +
      '<span class="r-dplus">D+' + rAge(c) + '<small>' + R('r_day') + '</small></span></div>';
    h += '<div class="r-name">' + drEsc(name) + '</div>';
    h += '<div class="r-meta">' + drEsc(mmdd(rSince(c)) + ' · ' + (memo || R('r_' + c.rkind))) + '</div>';
    if (ph.length) {
      h += '<div class="r-shots2">';
      ph.slice(0, 3).forEach(function (p) {
        h += '<img src="' + drEsc(thumbOf(c, p.src)) + '" alt="" loading="lazy" data-act="zoom" data-src="' + drEsc(p.src) + '" />';
      });
      if (ph.length > 3) h += '<span class="more">+' + (ph.length - 3) + '</span>';
      h += '</div>';
    }
    h += '<div class="r-steps">' + steps.map(function (s, i) {
      return '<button type="button" class="' + (i === st ? 'on' : (i === st + 1 ? 'next' : 'dim')) + '" ' +
        'data-act="rstage" data-id="' + drEsc(c.id) + '" data-i="' + i + '">' + drEsc(s) + '</button>';
    }).join('') + '</div>';
    if (owner) {
      h += '<label class="r-claim"><span>💰 ' + R('r_claim') + '</span>' +
        '<input type="text" data-claim="' + drEsc(c.id) + '" value="' + drEsc(String(c.claim || '')) + '" placeholder="' + drEsc(R('r_claim_ph')) + '" /></label>';
    }
    h += '<div class="r-acts' + (owner ? '' : ' one') + '">' +
      '<button type="button" class="r-fb" data-act="rfb" data-id="' + drEsc(c.id) + '">' + R('r_fb') + '</button>' +
      (owner ? '<button type="button" class="r-ship' + (c.resendId ? ' done' : '') + '" data-act="rresend" data-id="' + drEsc(c.id) + '">' +
        (c.resendId ? R('r_resend_done') : R('r_resend')) + '</button>' : '') +
      '</div>';
    h += '<button type="button" class="r-done" data-act="rdone" data-id="' + drEsc(c.id) + '">' + R('r_done') + '</button>';
    h += '<div class="r-cnote">' + R('r_note') + '</div>';
    h += '</article>';
    return h;
  }
  function rHelpHtml() {
    function item(icon, ttl, txt, link) {
      return '<div class="r-hi"><span class="hn">' + icon + '</span><div class="hc"><b>' + ttl + '</b><p>' + txt + '</p>' + link + '</div></div>';
    }
    return '<div class="r-help" id="dRHelp">' +
      '<button type="button" class="r-help-h" data-act="rhelp"><span>' + R('r_help') + '</span><span class="ar">▾</span></button>' +
      '<div class="r-help-b">' +
        item('📦', R('r_help_cj_t'), R('r_help_cj_p'),
          '<a class="mini" href="https://trace.cjlogistics.com/" target="_blank" rel="noopener noreferrer">trace.cjlogistics.com ↗</a>') +
        item('🔄', R('r_help_ret_t'), R('r_help_ret_p'), '<span class="mini">' + R('r_resend') + '</span>') +
        item('🚚', R('r_help_pick_t'), R('r_help_pick_p'), '<a class="mini warn" href="tel:15881255">☎️ 1588-1255</a>') +
        item('⚠️', R('r_help_wrong_t'), R('r_help_wrong_p'), '<span class="mini warn">' + R('r_help_claim_b') + '</span>') +
      '</div></div>';
  }

  /* Esc 로 큰 팝업 닫기 (확대 사진 → 보류 시트 → 해결법 → 팝업 순서 · v27) */
  document.addEventListener('keydown', function (ev) {
    if (ev.key !== 'Escape' && ev.key !== 'Esc') return;
    var z = $('zoom');
    if (z && z.classList.contains('open')) return;
    if (!RPOP) return;
    if (CSX.zoom) { CSX.zoom = null; drSheetPaint(); return; }
    if (CSX.hs) { CSX.hs = null; drSheetPaint(); return; }
    if (RHELP) { RHELP = false; drSheetPaint(); return; }
    rCloseSheet();
  });
  /* ← → 로 손님 넘기기 (v27 · 확대/보류 시트/해결법이 열려 있으면 건너뜀) */
  document.addEventListener('keydown', function (ev) {
    if (!RPOP || CSX.zoom || CSX.hs || RHELP || RTAB === 'ret') return;
    if (ev.key !== 'ArrowLeft' && ev.key !== 'ArrowRight') return;
    var el = ev.target;
    if (el && el.tagName && /INPUT|TEXTAREA/.test(el.tagName)) return;
    var list = csxList(RTAB);
    if (!list.length) return;
    var i = Number(CSX.cur[RTAB] || 0) || 0;
    i = (ev.key === 'ArrowRight') ? (i + 1) % list.length : (i - 1 + list.length) % list.length;
    CSX.cur[RTAB] = i; CSX.notice = null;
    drSheetPaint();
  });

  /* ── 머리 · 날짜 바 (v35 · 승인 시안 01~05) ─────────────────
     [📅 달력 YYYY/MM/DD (요일) ▾] [어제] [오늘] — 화면마다 날짜를 꼭 보여 준다 */
  function drDateBar() {
    var today = todayStr();
    var cur = VD || today;
    return '<div class="dd-datebar v35-datebar" id="dDateBar" role="group" aria-label="' + drEsc(R('dd_datebar_aria')) + '">' +
      '<button type="button" class="dd-datecur v35-datecur" id="dDateBtn" data-act="calopen" aria-haspopup="dialog" aria-expanded="' + (CALOPEN ? 'true' : 'false') + '">' +
        '<span class="cal">📅</span><span class="dl">' + drEsc(R('v35_cal')) + '</span><span id="dDateLbl">' + drEsc(drDateCurLbl(cur)) + '</span><span class="car">▾</span></button>' +
      '<button type="button" class="dd-dateq' + (cur === drShift(today, -1) ? ' on' : '') + '" id="dYdayBtn" data-act="date-yday">' + drEsc(R('dd_yday')) + '</button>' +
      '<button type="button" class="dd-dateq' + (!VD ? ' on' : '') + '" id="dTodayBtn" data-act="date-today">' + drEsc(R('dd_today')) + '</button>' +
    '</div>';
  }
  /* 지난 날짜 배너 — v35 에서는 날짜 바에 날짜가 크게 있어 따로 띄우지 않는다 */
  function drPastBar() { return ''; }

  function drHead() {
    var owner = ROLE === 'owner';
    var h = '<header class="d-hd v35-hd">' +
      '<span class="d-logo" aria-hidden="true">' + V44_SVG_BOX + '</span>' +
      '<div class="d-hd-t"><h1>' + L3('드림택배', 'ดรีมพัสดุ', 'Dream Delivery') + '</h1>' +
      '<div class="d-hd-s">' + drHeadSub() + '</div></div>' +
      '<div class="d-hd-r">' +
      '<div class="d-seg" role="group" aria-label="Language">' +
      '<b data-l="ko"' + (LANG === 'ko' ? ' class="on"' : '') + '>한국어</b>' +
      '<b data-l="th"' + (LANG === 'th' ? ' class="on"' : '') + '>ไทย</b>' +
      '<b data-l="en"' + (LANG === 'en' ? ' class="on"' : '') + '>EN</b></div>' +
      '<button type="button" class="d-gear" data-act="gear" aria-label="' + drEsc(R('gear')) + '" title="' + drEsc(R('gear')) + '">⚙️</button>' +
      /* v36 — 우측 끝 작은 🔒 잠금: 1탭으로 잠금 화면(비밀번호 다시 넣기) → 사장 3535 / 직원 1515 전환 */
      '<button type="button" class="d-lock v35-lock" data-act="lock" aria-label="' + drEsc(R('hd_lock_aria')) + '" title="' + drEsc(R('hd_lock_aria')) + '">🔒</button>' +
      '</div></header>' +
      /* v35 — 상단 모드 배너·연결 줄 없음 (설정 ⚙️ 안에서 역할·잠금을 바꾼다) */
      drDateBar();
    return h;
  }

  /* ── 직원 화면 (v35 · 승인 시안 05) ─────────────────────────
     첫 진입 = 직원 허브: 큰 버튼 3개(① 아침포장 · ② CS · ③ 택배입력) + 보조 3개(킵 · 발송요청 · 보관함)
     · 모두 100% 날짜별 (이월 없음) · 잡다한 안내문 0 */
  function drStaffBody() {
    return '<div id="dUndoWrap">' + drUndoBar() + '</div>' +
      '<div id="dStaffHub"></div>' +
      '<div id="dStaffPack" hidden></div>' +
      '<div id="dStaffCs" hidden></div>' +
      '<div id="dStaffAux" hidden></div>' +
      '<div id="dStaffInput" hidden><div class="v35-subrow"><span class="big">' + R('v35_hub_input') + '</span><span class="rt"><button type="button" class="v35-xbtn" data-act="staffgo" data-go="hub">' + drEsc(R('v35_close')) + '</button></span></div><div class="dd-pastnote" id="dPastInputNote" hidden></div>' + drInputBox() + '</div>';
  }

  /* v30 직원 탭 — 📦 아침 포장 | 💬 CS n (중요 ● n) | 🚚 발송 요청 n | ✍️ 택배 입력
     v33 — 지난 날짜 보관본을 보고 있을 때는 CS·발송 요청 숫자 배지를 숨긴다(보관본에 저장돼 있지 않아서) */
  function drStaffTabs() {
    var b = STAB || 'pack';
    var past = !!VD;
    var csOn = !past && (RPOP || b === 'cs');
    var hot = 0;
    try { hot = rHotN(); } catch (e) { hot = 0; }
    function tab(key, act, lab, extra, on) {
      return '<button type="button" class="p30-tab' + (on ? ' on' : '') + '" role="tab" aria-selected="' + (on ? 'true' : 'false') + '" data-act="' + act + '" data-board="' + key + '">' + lab + (extra || '') + '</button>';
    }
    return tab('pack', 'stab', '📦 ' + R('p30_tab_pack'), '', b === 'pack' && (past || !RPOP)) +
      tab('cs', 'rcs', '💬 ' + R('p30_tab_cs'), past ? '' : (' <b>' + drCsN() + '</b>' + (hot ? ' <span class="p30-hot">● ' + hot + '</span>' : '')), csOn) +
      tab('ship', 'stab', '🚚 ' + R('p30_tab_ship'), past ? '' : (' <b>' + drStaffShip().length + '</b>'), b === 'ship' && (past || !RPOP)) +
      tab('input', 'stab', '✍️ ' + R('p30_tab_input'), '', b === 'input' && (past || !RPOP));
  }

  /* ── 📁 주소 보관함 날짜별 묶음 (v33 · 승인 시안 그대로) ───────────────────
     · 한 덩어리 주소 목록 → 날짜별 아코디언: 오늘(펼침) · 이전 날짜(접힘) · 지난 날짜 더 보기
     · 자료는 기존 그대로: 오늘 묶음 = 아직 마감 전 보드 주소(all()), 지난 날짜 = daylog/{YYYY-MM-DD}
       (23:50 자동 마감 문서). 새 저장 키를 만들지 않는다. */
  function drArchGroups() {
    var rows = drArchRows();
    var today = todayStr();
    var map = {}, order = [];
    rows.forEach(function (r) {
      var d = r.day || today;
      if (!map[d]) { map[d] = { d: d, today: d === today, n: 0, rows: [] }; order.push(d); }
      map[d].n++;
      map[d].rows.push(r);
    });
    order.sort(function (a, b) {
      if (a === today) return -1;
      if (b === today) return 1;
      return a < b ? 1 : (a > b ? -1 : 0);
    });
    return order.map(function (d) { return map[d]; });
  }
  function drArchSec() {
    var groups = drArchGroups();
    var today = todayStr();
    var total = groups.reduce(function (a, g) { return a + g.n; }, 0);
    var shown = ARGALL ? groups : groups.slice(0, ARG_SHOWN);
    var h = '<section class="dd-arch" id="dArchSec" aria-label="' + drEsc(R('arch_btn')) + '">' +
      '<div class="dd-arch-h"><span class="t">' + R('arch_btn') + '</span>' +
        '<span class="n"><span id="dArchDays">' + groups.length + drEsc(R('dd_days')) + '</span> · <b id="dArchTotal">' + total + '</b>' + drEsc(R('arch_n')) + '</span></div>' +
      '<div class="dd-aglist" id="dAgList">';
    shown.forEach(function (g) {
      var open = drAgOpen(g.d, today);
      var dtxt = mmdd(g.d) + ' (' + (g.today ? R('arch_today') : wdName(g.d)) + ')';
      h += '<div class="dd-ag' + (open ? ' open' : '') + '" data-day="' + g.d + '">' +
        '<button type="button" class="dd-agrow" data-act="ag" data-day="' + g.d + '" aria-expanded="' + (open ? 'true' : 'false') + '">' +
          '<span class="ic">' + (open ? '▾' : '▸') + '</span>' +
          '<span class="dt">' + drEsc(dtxt) + '</span>' +
          '<span class="cnt">' + g.n + '<small>' + drEsc(R('arch_n')) + '</small></span>' +
        '</button>';
      if (open) {
        var showAll = !!ARGALLD[g.d];
        var list = showAll ? g.rows : g.rows.slice(0, 2);
        h += '<div class="dd-abody">';
        list.forEach(function (r) {
          h += '<div class="dd-aitem"><div class="ai-top"><b>' + drEsc(r.name || r.fb || R('no_name')) + '</b>' +
            (r.fb && r.fb !== r.name ? '<em>' + drEsc(r.fb) + '</em>' : '') +
            '<span class="ph">' + drEsc(r.phone || '') + '</span></div>' +
            '<div class="ai-addr">' + drEsc(r.address || R('no_addr')) + '</div></div>';
        });
        if (g.rows.length > 2) {
          h += '<button type="button" class="dd-amore" data-act="agmore" data-day="' + g.d + '">' +
            drEsc(showAll ? R('dd_less') : R('dd_alln').replace('{n}', String(g.n))) + '</button>';
        }
        h += '</div>';
      }
      h += '</div>';
    });
    if (!groups.length) h += '<div class="dd-agnone">' + drEsc(R('arch_empty')) + '</div>';
    if (!ARGALL && groups.length > ARG_SHOWN) {
      var rest = groups.slice(ARG_SHOWN);
      var rn = rest.reduce(function (a, g) { return a + g.n; }, 0);
      h += '<button type="button" class="dd-agmore" data-act="agall">▸ ' + drEsc(R('dd_more_days')) + ' · <b>' +
        rest.map(function (g) { return mmdd(g.d); }).join(' · ') + ' (' + rn + drEsc(R('arch_n')) + ')</b></button>';
    }
    h += '</div>';
    if (!VD) h += '<div class="dd-note">🌙 ' + R('dd_note_1150') + '</div>';
    h += '</section>';
    return h;
  }

  /* 📁 주소 보관함 — 사장님(3535) 보드의 작은 폴더 버튼. 누를 때만 큰 팝업으로 열린다 (v21 · v24 사장 전용) */
  function drArchRow() {
    return '<div class="d-archrow"><button type="button" class="d-archbtn" data-act="arch" ' +
      'aria-expanded="' + (ARPOP ? 'true' : 'false') + '">' + R('arch_btn') +
      ' <b>' + drArchRows().length + '</b></button></div>';
  }

  /* 3개 큰 보드 타일 (직원 d-act=tab · 사장 d-act=otab)
     · 💬 CS 확인 만 큰 팝업(data-act=rcs)을 연다 (v20) — 모서리에 ● 중요 N 코랄 배지 */
  function drTileBtns(act, cur) {
    var n = { cs: drCsN(), keep: drKeep().length, ship: drStaffShip().length };
    var hot = rHotN();
    var h = '<button type="button" class="d-tile' + (RPOP ? ' on' : '') + '" data-act="rcs" data-board="cs" ' +
      'aria-expanded="' + (RPOP ? 'true' : 'false') + '">' +
      '<span class="tic">💬</span><span class="tn">' + n.cs + '</span>' +
      '<span class="tl">' + R('b_cs') + '</span>' +
      (hot ? '<span class="d-tflag"><i></i>' + drEsc(R('r_hot')) + ' ' + hot + '</span>' : '') + '</button>';
    [['keep', '📦', 'b_keep'], ['ship', '🚚', 'b_ship']].forEach(function (b) {
      h += '<button type="button" class="d-tile' + (cur === b[0] ? ' on' : '') + '" data-act="' + act +
        '" data-board="' + b[0] + '" aria-expanded="' + (cur === b[0] ? 'true' : 'false') + '">' +
        '<span class="tic">' + b[1] + '</span><span class="tn">' + n[b[0]] + '</span>' +
        '<span class="tl">' + R(b[2]) + '</span></button>';
    });
    return h;
  }

  function drInputBox() {
    return '<section class="d-box" id="dBox">' +
      '<div class="d-box-h">' + R('box_title') + '<span>' + R('box_one') + '</span></div>' +
      '<label class="d-fld"><span>👤</span>' +
      '<input id="dFb" type="text" autocomplete="off" spellcheck="false" placeholder="' + drEsc(R('fb_ph')) + '" /></label>' +
      '<div class="d-paste" id="dPaste">' +
      '<div class="d-paste-top" id="dPick"><span class="pic">📷</span><b>' + R('paste_t') + '</b><i>' + R('paste_s') + '</i></div>' +
      '<textarea id="dRaw" spellcheck="false" placeholder="' + drEsc(R('raw_ph')) + '"></textarea>' +
      '<div class="d-shots" id="dShots"></div>' +
      '<input type="file" id="dFile" accept="image/*" multiple style="display:none" />' +
      '</div>' +
      '<button type="button" class="d-ghost" id="dSlipBtn">' + R('slip') + '</button>' +
      '<div class="d-shots" id="dSlipShots"></div>' +
      '<input type="file" id="dSlipFile" accept="image/*" multiple style="display:none" />' +
      '<button type="button" class="d-add" id="dAddBtn">' + R('add') + '</button>' +
      '</section>';
  }

  function drStaffLists() {
    /* v33 — 지난 날짜 보관본을 보고 있으면 🚚 발송 요청 탭도 그날 보관 주소로 바뀐다(읽기 전용) */
    if (VD) return drPastList(VD);
    /* v30 — 직원 화면의 📦 킵 요청 보드는 통합 보드 안으로 합쳤다 (keep 목록은 사장 화면에 그대로 있다) */
    var map = [
      ['cs', 'l_cs', 'empty_cs', drCs()],
      ['ship', 'l_ship', 'empty_ship', drStaffShip()]
    ];
    return drBoardLists(map, STAB, 'staff');
  }

  /* ── v33 — 지난 날짜 보관본 (getDaylog(d).items 만 읽는다 · 쓰기 없음) ────────
     시안 컷 3 그대로: 요약 `아침 포장 28명 · 상품 28개 · 총 561,000원`, 칩 `전체 28` · `📦 12/19 보관`,
     카드 = 이름(페북) · 금액 · 박수 · 전화 · 주소 · 메모 (포장완료/킵 같은 라이브 버튼 없음). */
  function drPastRows(d) {
    var rec = getDaylog(d);
    var items = (rec && Array.isArray(rec.items)) ? rec.items : [];
    return items.filter(function (it) {
      return it && (String(it.name || '').trim() || String(it.fb || '').trim() || String(it.phone || '').trim());
    });
  }
  function drPastCard(it, d) {
    var nm = String(it.name || '').trim();
    var fb = String(it.fb || '').trim();
    var title = nm || fb || R('no_name');
    var sub = (fb && fb !== title) ? fb : '';
    var amt = Number(it.amount);
    var hasAmt = isFinite(amt) && amt > 0;
    var ph = String(it.phone || '').trim();
    var bx = Number(it.boxCount);
    if (!isFinite(bx) || bx <= 0) bx = 1;
    var md = mmdd(d);
    return '<article class="p30-card dd-pcard" data-mode="past" data-id="' + drEsc(String(it.id || '')) + '">' +
      '<div class="p30-chead"><h3 class="p30-name' + (drHasThai(title) ? ' th' : '') + '">' + drEsc(title) +
        (sub ? ' <em class="dd-pfb' + (drHasThai(sub) ? ' th' : '') + '">' + drEsc(sub) + '</em>' : '') + '</h3>' +
        (hasAmt ? '<div class="p30-amt">' + p30Won(amt) + '<small>' + drEsc(R('p30_won')) + '</small></div>' : '') + '</div>' +
      '<div class="p30-badges">' +
        '<span class="p30-cnt dd-pboxes">' + drEsc(R('dd_boxes').replace('{n}', String(bx))) + '</span>' +
        (ph ? '<span class="p30-src">' + drEsc(ph) + '</span>' : '') +
        '<span class="p30-state dd-pstate">' + drEsc(R('dd_past_badge').replace('{d}', md)) + '</span></div>' +
      (String(it.address || '').trim() ? '<div class="dd-paddr">' + drEsc(it.address) + '</div>' : '') +
      (String(it.msg || '').trim() ? '<div class="dd-pmsg">💬 ' + drEsc(it.msg) + '</div>' : '') +
    '</article>';
  }
  function drPastBoard(d) {
    var rec = getDaylog(d);
    var items = (rec && Array.isArray(rec.items)) ? rec.items : [];
    var rows = drPastRows(d);
    var has = rows.length > 0;
    var n = has ? ((rec && isFinite(Number(rec.cases))) ? Number(rec.cases) : items.length) : 0;
    var sum = 0;
    items.forEach(function (it) { var a = Number(it && it.amount); if (isFinite(a)) sum += a; });
    var ra = Number(rec && rec.amount);
    var amt = (isFinite(ra) && (ra > 0 || sum === 0)) ? ra : sum;
    if (!has) { n = 0; amt = 0; }
    var md = mmdd(d);
    var h = '<div class="p30-board dd-pastboard" data-date="' + d + '">' +
      '<header class="p30-top"><div class="p30-sum">' + R('p30_sum').replace('{n}', String(n)).replace('{m}', String(has ? items.length : 0)).replace('{w}', p30Won(amt)) + '</div>' +
        '<div class="p30-chips"><div class="p30-chipsrow">' +
          '<span class="p30-chip on" aria-current="true">' + drEsc(R('p30_f_all')) + ' <b>' + n + '</b></span>' +
          '<span class="p30-chip past">' + drEsc(R('dd_past_badge').replace('{d}', md)) + '</span>' +
        '</div></div></header>' +
      '<div class="p30-cards">';
    if (!rows.length) h += '<div class="p30-empty">' + drEsc(R('dd_past_empty').replace('{d}', drVdLabel(d))) + '</div>';
    else rows.forEach(function (it) { h += drPastCard(it, d); });
    h += '</div></div>';
    return h;
  }
  function drPastList(d) {
    var rows = drPastRows(d);
    var h = '<section class="d-list show" data-board="ship">' +
      '<div class="d-list-h"><b>' + drEsc(R('dd_past_t').replace('{d}', drVdLabel(d))) + '</b><i>' + rows.length + drEsc(R('arch_n')) + '</i></div>' +
      '<div class="d-lbody" id="dLbody_ship">';
    if (!rows.length) h += '<div class="d-empty">' + drEsc(R('dd_past_empty').replace('{d}', drVdLabel(d))) + '</div>';
    else rows.forEach(function (it) { h += drPastCard(it, d); });
    h += '</div></section>';
    return h;
  }

  /* 고객 목록 — 직원·사장이 같은 함수를 쓴다 (role 이 카드 내용을 가른다) */
  function drBoardLists(map, cur, role) {
    var h = '';
    map.forEach(function (g) {
      var kind = g[0], list = g[3];
      if (cur !== kind) return;                    /* 접힌 보드는 그리지 않는다 */
      h += '<section class="d-list show" data-board="' + kind + '">' +
        '<div class="d-list-h"><b>' + R(g[1]) + '</b><i>' + list.length + R('people') + '</i>' +
        '<button type="button" class="x" data-act="bclose" aria-label="' + drEsc(L3('접기', 'ปิด', 'Close')) + '">✕</button></div>' +
        (kind === 'cs' ? '<p class="d-list-note">' + R('note_cs') + '</p>' : '') +
        drQInput(kind) +
        '<div class="d-lbody" id="dLbody_' + kind + '">' + drLBody(kind, list, role) + '</div>' +
        '</section>';
    });
    return h;
  }

  /* 목록 본문 — 검색·체크·송장 버튼 때문에 따로 그린다 (검색할 때 이 부분만 다시 그린다) */
  function drLBody(kind, list, role) {
    var q = Q[kind] || '';
    var hit = drHitList(list, q);
    var h = '';
    if (kind === 'ship') h += drShipHead(list, hit);
    if (!hit.length) {
      h += '<div class="d-empty">' + (q ? R('q_none') :
        R(kind === 'cs' ? 'empty_cs' : (kind === 'keep' ? 'empty_keep' : 'empty_ship'))) + '</div>';
    } else if (kind === 'ship') {
      hit.forEach(function (c) {
        h += '<div class="d-pick">' + drChk(c) + drCard(c, kind, role) + '</div>';
      });
      h += drXbar();
    } else {
      hit.forEach(function (c) { h += drCard(c, kind, role); });
    }
    return h;
  }

  /* 🚚 발송 요청 머리 — 오늘 건수 + AI 판독/새로 등록 + 확인 필요 + 전체 선택 */
  function drShipHead(list, hit) {
    var ai = list.filter(function (c) { return !!c.aiRead; }).length;
    var warn = list.filter(function (c) { return drWarnN(c) > 0; }).length;
    var sel = list.filter(function (c) { return !!SEL[c.id]; }).length;
    var unit = String(R('ship_n')).replace('{n}', '').trim();
    var h = '<div class="d-shiphead">' +
      '<div class="d-shiprow"><span class="lb">' + R('ship_t') + '</span>' +
      '<span class="n">' + list.length + '<i>' + drEsc(unit) + '</i></span></div>' +
      '<div class="d-shipchips">' +
      '<span class="d-mini ai">' + R('ship_sub').replace('{a}', ai).replace('{b}', list.length - ai) + '</span>' +
      (warn ? '<span class="d-mini warn">' + drEsc(R('ship_warn').replace('{n}', warn)) + '</span>' : '') +
      '</div></div>' +
      '<div class="d-selbar">' +
      '<button type="button" class="d-selall' + (hit.length && sel >= hit.length ? ' on' : '') + '" data-act="selall">' +
      '<span class="bx">' + (hit.length && sel >= hit.length ? '✓' : '') + '</span>' + R('sel_all') + '</button>' +
      '<span class="d-selcnt">' + drEsc(R('sel_cnt').replace('{a}', sel).replace('{b}', list.length)) + '</span></div>' +
      (sel ? '<p class="d-seln">' + drEsc(R('sel_note').replace('{n}', sel)) + '</p>' : '');
    return h;
  }
  function drChk(c) {
    var on = !!SEL[c.id];
    return '<button type="button" class="d-chk' + (on ? ' on' : '') + '" data-act="sel" data-id="' + drEsc(c.id) + '" ' +
      'role="checkbox" aria-checked="' + (on ? 'true' : 'false') + '" aria-label="' + drEsc(String(c.fb || c.name || '')) + '">' +
      (on ? '✓' : '') + '</button>';
  }
  /* 아래 큰 버튼 — 체크한 건만 CJ 송장 엑셀 (v22: 직원은 검수 완료된 건만) */
  function drXbar() {
    var sel = drSelList().length;
    var ok = drSelExportable().length;
    var note = !sel ? R('xsel_none')
      : (ok === 0 ? R('xsel_wait')
        : (ok < sel ? R('xsel_gate').replace('{n}', sel - ok).replace('{m}', ok)
          : R('xsel_arch')));
    return '<div class="d-xbar">' +
      '<button type="button" class="d-xsel" data-act="xsel"' + (ok ? '' : ' disabled') + '>' +
      drEsc(R('xsel').replace('{n}', sel)) + '</button>' +
      '<span class="d-xnote">' + drEsc(note) + '</span></div>';
  }

  /* 검색어를 칠 때 그 목록 본문만 다시 그린다 (입력 칸과 커서는 그대로) */
  function drPaintBody(kind) {
    if (kind === 'rev') {
      var rv = $('dLbody_rev');
      if (rv) rv.innerHTML = drRevBody();
      return;
    }
    var el = $('dLbody_' + kind);
    if (!el) return;
    var map = { cs: drCs(), keep: drKeep(), ship: drStaffShip() };
    if (!map[kind]) return;
    el.innerHTML = drLBody(kind, map[kind], ROLE);
  }

  /* ── 📁 주소 보관함 (v21 → v24 · 사장(3535) 전용 확장) ──────────────
     지난 발송 주소는 메인에 쌓지 않고 여기에만 기억해 둔다(날짜별 보관함 + 지금 보드).
     누를 때만 큰 팝업으로 열리고, 페북 닉네임 · 이름 · 전화로 찾는다.
     v24(2026-12-18 · 지원님 컨펌 #24110): 사장(3535)만
       · 전체 선택 · 개별 체크 · 날짜별 묶음 · 📄 원본 · 🤖 AI 분석 펼치기
       · 하단 고정 [↩️ 복구 (N건)] [📥 CJ 송장엑셀+공유 (N건)]
       · daylog 항목에 raw·photos·paid 가 비어 있으면 같은 id 의 items 문서에서 찾아 채운다.
       · 직원(1515)은 v21 그대로(drArchBodyOld · drArchPaintOld). */
  function drArchRows() {
    var out = [], seen = {};
    function put(it, day) {
      if (!it) return;
      var nm = String(it.name || it.fb || '').trim();
      var ph = String(it.phone || '').replace(/[^0-9]/g, '');
      if (!nm && !ph) return;
      var dk = (ph || drFlat(nm)) + '|' + drFlat(it.fb || '') + '|' + drFlat(it.address || '').slice(0, 24);
      if (seen[dk]) return;
      seen[dk] = 1;
      /* daylog 항목에는 raw·photos·paid 가 없다 — 같은 id 의 고객 문서(fbcs_item_*)에서 채워 보여 준다 */
      var doc = null;
      if (it.id) {
        try {
          var dv = load(String(it.id));
          if (dv && (dv.id || dv.address || dv.raw || dv.photos)) doc = dv;
        } catch (e) { doc = null; }
      }
      function val(f) {
        var v = it[f];
        if (v !== undefined && v !== null && v !== '') return v;
        return doc ? doc[f] : undefined;
      }
      function arr(f) {
        if (Array.isArray(it[f]) && it[f].length) return it[f];
        return (doc && Array.isArray(doc[f])) ? doc[f] : [];
      }
      out.push({
        key: (day || 'today') + ':' + String(it.id || dk),
        id: String(it.id || ''), fb: String(it.fb || (doc && doc.fb) || ''), name: nm,
        phone: String(it.phone || (doc && doc.phone) || ''),
        zip: String(val('zip') || ''), address: String(val('address') || ''), day: day || '',
        msg: String(val('msg') || ''), raw: String(val('raw') || ''), issue: String(val('issue') || ''),
        boxCount: val('boxCount'), amount: val('amount'),
        paid: (it.paid !== undefined && it.paid !== null) ? it.paid : (doc ? doc.paid : undefined),
        photos: arr('photos'), addrImgs: arr('addrImgs'), addrThumbs: arr('addrThumbs'),
        aiRead: val('aiRead') || null, roadSrc: String(val('roadSrc') || '')
      });
    }
    try {
      daylogIndex().forEach(function (d) {
        var rec = getDaylog(d);
        (((rec && rec.items) || [])).forEach(function (it) { put(it, d); });
      });
    } catch (e) {}
    all().forEach(function (c) { if (c && c.address) put(c, ''); });
    return out;
  }
  function drArchHit() {
    var q = Q.arch || '';
    return drArchRows().filter(function (r) {
      return drHit({ fb: r.fb, name: r.name, phone: r.phone, address: r.address }, q);
    });
  }
  function drArchSel() {
    return drArchRows().filter(function (r) { return !!ASEL[r.key]; });
  }
  function drArchExp(r) {
    var ph = drPhotos(r);
    var raw = String(r.raw || '').trim();
    var h = '<div class="a-exp">' +
      '<div class="a-col a-orig"><div class="a-ch">' + R('arch_orig') + '</div>';
    if (ph.length) h += '<img class="a-photo" src="' + drEsc(thumbOf(r, ph[0].src)) + '" alt="" loading="lazy" />';
    h += raw
      ? '<p class="a-raw">' + drEsc(raw) + '</p>'
      : '<p class="a-raw none">' + R('arch_no_raw') + '</p>';
    h += '</div><div class="a-col a-ai"><div class="a-ch">' + R('arch_ai') +
      '<i class="ok">' + R('arch_ai_done') + '</i></div><dl>' +
      '<dt>' + L3('이름', 'ชื่อ', 'Name') + '</dt><dd>' + drEsc(r.name || r.fb || R('no_name')) + '</dd>' +
      '<dt>' + L3('전화', 'เบอร์', 'Phone') + '</dt><dd>' + drEsc(r.phone || '—') + '</dd>' +
      '<dt>' + R('k_addr') + '</dt><dd>' + drAddrCell(r) + '</dd>' +
      '<dt>' + R('k_pay') + '</dt><dd>' + drPayCell(r) + '</dd>' +
      '</dl></div></div>';
    return h;
  }
  /* v21 그대로 — 직원(1515) 화면은 바뀌지 않게 old 본문/그리기를 남긴다 */
  function drArchBodyOld() {
    var q = Q.arch || '';
    var rows = drArchRows().filter(function (r) {
      return drHit({ fb: r.fb, name: r.name, phone: r.phone, address: r.address }, q);
    });
    if (!rows.length) return '<div class="r-empty">' + R(q ? 'q_none' : 'arch_empty') + '</div>';
    var h = '', last = '\u0000';
    rows.forEach(function (r) {
      var day = r.day || R('arch_today');
      if (day !== last) {
        h += '<div class="d-archday">' + drEsc(day) + '</div>';
        last = day;
      }
      h += '<article class="d-arrow">' +
        '<div class="r1"><b>' + drEsc(r.name || r.fb || R('no_name')) + '</b>' +
        (r.fb ? '<em>' + drEsc(r.fb) + '</em>' : '') + '</div>' +
        '<div class="r2">' + drEsc(r.phone || '') + (r.zip ? ' · ' + drEsc(r.zip) : '') + '</div>' +
        '<div class="r3">' + drEsc(r.address || R('no_addr')) + '</div></article>';
    });
    return h;
  }
  function drArchPaintOld() {
    var root = $('ddRole');
    if (!root) return;
    var cur = $('dAScrim');
    if (!ARPOP) {
      if (cur && cur.parentNode) cur.parentNode.removeChild(cur);
      return;
    }
    if (cur && cur.parentNode === root) {
      var lb = $('dAList');
      if (lb) lb.innerHTML = drArchBodyOld();
      return;
    }
    if (cur && cur.parentNode) cur.parentNode.removeChild(cur);
    var wrap = document.createElement('div');
    wrap.className = 'd-scrim';
    wrap.id = 'dAScrim';
    wrap.innerHTML =
      '<section class="d-sheet" role="dialog" aria-modal="true" aria-label="' + drEsc(R('arch_t')) + '">' +
        '<div class="r-h"><div class="r-top"><div class="r-t">' +
          '<span class="r-title">' + R('arch_t') + '</span>' +
          '<span class="r-sub"><b>' + drArchRows().length + '</b>' +
            drEsc(String(R('ship_n')).replace('{n}', '').trim()) + ' · ' + R('arch_s') + '</span>' +
        '</div><button type="button" class="r-x" data-act="archclose" aria-label="' + drEsc(L3('닫기', 'ปิด', 'Close')) + '">✕</button></div>' +
        drQInput('arch') +
        '</div>' +
        '<div class="r-b" id="dAList">' + drArchBodyOld() + '</div>' +
      '</section>';
    root.appendChild(wrap);
    wrap.addEventListener('click', function (ev) { if (ev.target === wrap) { ARPOP = false; drArchPaint(); } });
  }
  function drArchBody() {
    if (ROLE !== 'owner') return drArchBodyOld();
    var rows = drArchHit();
    if (!rows.length) return '<div class="r-empty">' + R(Q.arch ? 'q_none' : 'arch_empty') + '</div>';
    var selN = 0;
    rows.forEach(function (r) { if (ASEL[r.key]) selN++; });
    var allOn = selN > 0 && selN === rows.length;
    var cntTxt = selN
      ? drEsc(R('sel_cnt')).replace('{a}', '<b>' + selN + '</b>').replace('{b}', String(rows.length))
      : drEsc(R('arch_total').replace('{n}', rows.length));
    var h = '<div class="a-selbar">' +
      '<button type="button" class="a-all' + (allOn ? ' on' : (selN ? ' part' : '')) + '" data-act="archall" ' +
      'role="checkbox" aria-checked="' + (allOn ? 'true' : (selN ? 'mixed' : 'false')) + '">' +
      '<span class="bx">' + (allOn ? '✓' : (selN ? '–' : '')) + '</span>' + drEsc(R('sel_all')) + '</button>' +
      '<span class="a-cnt">' + cntTxt + '</span></div>';
    var last = '\u0000';
    rows.forEach(function (r) {
      var day = r.day || R('arch_today');
      if (day !== last) {
        var dn = 0;
        rows.forEach(function (x) { if ((x.day || R('arch_today')) === day) dn++; });
        h += '<div class="a-dayrow"><span class="d-archday">' + drEsc(day) + '</span><i>' +
          drEsc(R('arch_dn').replace('{n}', dn)) + '</i></div>';
        last = day;
      }
      var on = !!ASEL[r.key], op = !!AOPEN[r.key];
      h += '<div class="a-pick">' +
        '<button type="button" class="a-chk' + (on ? ' on' : '') + '" data-act="archpick" data-key="' + drEsc(r.key) + '" ' +
        'role="checkbox" aria-checked="' + (on ? 'true' : 'false') + '" aria-label="' +
        drEsc(R('arch_pick') + ' ' + (r.name || r.fb || '')) + '">' + (on ? '✓' : '') + '</button>' +
        '<article class="d-arrow a-card' + (on ? ' on' : '') + (op ? ' open' : '') + '">' +
          '<div class="a-top">' +
            '<div class="r1"><b>' + drEsc(r.name || r.fb || R('no_name')) + '</b>' +
              (r.fb ? '<em>' + drEsc(r.fb) + '</em>' : '') + '</div>' +
            '<div class="r2">' + drEsc(r.phone || '') + (r.zip ? ' · ' + drEsc(r.zip) : '') + '</div>' +
            '<div class="r3">' + drEsc(r.address || R('no_addr')) + '</div>' +
          '</div>' +
          '<button type="button" class="a-tog" data-act="archexp" data-key="' + drEsc(r.key) + '" aria-expanded="' + (op ? 'true' : 'false') + '">' +
            '<span>' + R('arch_orig_ai') + '</span>' +
            '<i>' + (op ? R('arch_hide') : R('arch_view')) + '</i></button>' +
          (op ? drArchExp(r) : '') +
        '</article></div>';
    });
    return h;
  }
  function drArchFt() {
    var n = drArchSel().length;
    var nTxt = drEsc(R('arch_paren').replace('{n}', n));
    return '<button type="button" class="a-rest" data-act="archrestore"' + (n ? '' : ' disabled') + '>' +
        R('arch_rest_btn') + nTxt + '</button>' +
      '<button type="button" class="a-xl" data-act="archxlsx"' + (n ? '' : ' disabled') + '>' +
        R('arch_xlsx_btn') + nTxt + '</button>';
  }
  function drArchPaint() {
    if (ROLE !== 'owner') { drArchPaintOld(); return; }
    var root = $('ddRole');
    if (!root) return;
    var cur = $('dAScrim');
    if (!ARPOP) {
      if (cur && cur.parentNode) cur.parentNode.removeChild(cur);
      return;
    }
    if (cur && cur.parentNode === root) {
      var lb = $('dAList');
      if (lb) { var st = lb.scrollTop; lb.innerHTML = drArchBody(); lb.scrollTop = st; }
      var ft = $('dAFt');
      if (ft) ft.innerHTML = drArchFt();
      return;
    }
    if (cur && cur.parentNode) cur.parentNode.removeChild(cur);
    var wrap = document.createElement('div');
    wrap.className = 'd-scrim';
    wrap.id = 'dAScrim';
    wrap.innerHTML =
      '<section class="d-sheet" role="dialog" aria-modal="true" aria-label="' + drEsc(R('arch_own_t')) + '">' +
        '<div class="r-h"><div class="r-top"><div class="r-t">' +
          '<span class="r-title">' + R('arch_own_t') + '</span>' +
          '<span class="r-sub"><b>' + drArchRows().length + '</b> ' +
            drEsc(String(R('ship_n')).replace('{n}', '').trim()) + ' · ' + R('arch_s') + '</span>' +
        '</div><button type="button" class="r-x" data-act="archclose" aria-label="' + drEsc(L3('닫기', 'ปิด', 'Close')) + '">✕</button></div>' +
        drQInput('arch') +
        '</div>' +
        '<div class="r-b" id="dAList">' + drArchBody() + '</div>' +
        '<div class="a-ft" id="dAFt">' + drArchFt() + '</div>' +
      '</section>';
    root.appendChild(wrap);
    wrap.addEventListener('click', function (ev) { if (ev.target === wrap) { ARPOP = false; drArchPaint(); } });
  }


  function drCard(c, kind, role) {
    /* v25 — 사장님(3535) 화면은 보드 카드를 drOwnCard 하나로 그린다 (직원 + CS 답장 팝업 = 아래 그대로)
       · 💬 CS 답장 팝업(#dRReply)은 그 자리에서 답장을 복사·전송하는 화면이라 옛 카드를 그대로 쓴다.
         사장님 CS 보드(서브 탭)는 drSubPane 이 drOwnCard(c,'cs') 로 그린다. */
    if (role === 'owner' && kind !== 'cs') return drOwnCard(c, kind);
    var open = !!OPEN[c.id];
    var owner = (role === 'owner');
    var name = String(c.fb || c.name || '').trim() || R('no_name');
    var addr = c.address ? ((c.zip ? '[' + c.zip + '] ' : '') + c.address) : '';
    var badge = '', badgeCls = '';
    if (kind === 'cs') {
      badge = R(c.cs === 'doing' ? 'cs_doing' : 'cs_todo');
      badgeCls = 'ai';
    } else if (kind === 'keep') {
      badge = drDays(c) + R('day_n');
      badgeCls = 'ai';
    } else {
      if (c.approved) { badge = R('tag_staff'); }
      else if (c.aiRead) { badge = R('tag_ai'); badgeCls = 'ai'; }
      else { badge = R('tag_new'); }
    }
    var h = '<article class="d-who' + (open ? ' open' : '') + '" data-id="' + drEsc(c.id) + '">' +
      '<button type="button" class="d-who-head" data-act="acc" data-id="' + drEsc(c.id) + '">' +
      '<div><div class="d-who-n">' + drEsc(name) +
      (badge ? '<em' + (badgeCls ? ' class="' + badgeCls + '"' : '') + '>' + drEsc(badge) + '</em>' : '') + '</div>' +
      '<div class="d-who-a">' + drEsc(addr || (c.issue ? c.issue : '')) + '</div></div>' +
      '<span class="d-who-go">›</span></button>' +
      drBadgeHtml(c, kind);

    if (open) {
      var msg = String(c.raw || '').trim();
      var issue = String(c.issue || '').trim();
      var rp = drReplyOf(c);
      h += '<div class="d-who-body">';
      h += '<div class="d-msg"><div class="d-blk">' + R('k_msg') + '</div><p>' +
        (msg ? drEsc(msg) : drEsc(issue || L3('(메시지 없음)', '(ไม่มีข้อความ)', '(no message)'))) +
        (issue && msg && String(msg).indexOf(issue) < 0 && !drHasThai(msg) ? '<span class="th">' + drEsc(issue) + '</span>' : '') + '</p></div>';

      h += '<div class="d-ai"><div class="d-blk">' + R('k_ai') + '<i>' + R('k_auto') + '</i></div><dl>';
      h += '<dt>' + R('k_sum') + '</dt><dd>' + drEsc(drSummary(c)) + '</dd>';
      h += '<dt>' + R('k_pay') + '</dt><dd>' + drPayCell(c) + '</dd>';
      h += '<dt>' + R('k_addr') + '</dt><dd>' + drAddrCell(c) + '</dd>';
      if (kind === 'ship') { h += '<dt>' + R('k_read') + '</dt><dd>' + drReadCell(c) + '</dd>'; }
      h += '<dt>' + R('k_hold') + '</dt><dd>' + (c.hold ? '<span class="d-pill">' + R('v_hold') + '</span>' : R('v_none')) + '</dd></dl></div>';

      var ph = drPhotos(c);
      if (ph.length) {
        h += '<div class="d-shots">';
        ph.slice(0, 3).forEach(function (p) {
          h += '<img src="' + drEsc(thumbOf(c, p.src)) + '" alt="" loading="lazy" data-act="zoom" data-src="' + drEsc(p.src) + '" />';
        });
        h += '<span>' + (ph.length > 1 ? ph.length + R('photo_n') : R('src_photo')) + '</span></div>';
      }

      /* 📋 태국어 추천 답장 — 직원이 그 자리에서 고칠 수 있다 */
      h += '<div class="d-reply"><div class="d-rh"><b>' + R('reply_t') + '</b><i>' + R('reply_th') + '</i>' +
        '<i class="ed">' + R('reply_edit') + '</i></div>' +
        '<p class="d-reply-th" contenteditable="true" spellcheck="false" role="textbox" ' +
        'aria-label="' + drEsc(R('reply_t')) + '" data-reply="' + drEsc(c.id) + '">' + drEsc(rp.th) + '</p>' +
        (owner ? '<p class="d-reply-ko"><b>' + R('reply_ko') + '</b> ' + drEsc(rp.ko) +
          (rp.edited ? ' <i class="ed">' + L3('· 고친 문구예요', '· แก้ข้อความเอง', '· edited by hand') + '</i>' : '') + '</p>' : '') +
        '</div>';

      /* 두 개 큰 버튼 — 복사 · 페북 채팅 */
      h += '<div class="d-acts2">' +
        '<button type="button" class="d-big b-copy" data-act="copy" data-id="' + drEsc(c.id) + '">' +
        '<span class="ic">📋</span><span class="t">' + R('b_copy') + '</span></button>' +
        '<button type="button" class="d-big b-fb" data-act="fb" data-id="' + drEsc(c.id) + '">' +
        '<span class="ic">💬</span><span class="t">' + R('b_fb') + '</span></button></div>';

      /* 🤖 피클 답변 시키기 — 사장님만 */
      if (owner) {
        h += '<button type="button" class="d-pkl" data-act="pkl" data-id="' + drEsc(c.id) + '">' +
          '<span class="ic">🤖</span><span class="t">' + R('b_pkl') + '</span></button>';
        if (PICKL[c.id]) {
          h += '<div class="d-pkl-note"><b>' + R('pkl_note') + '</b>' +
            '<span class="txt">' + drEsc(drPickleText(c, rp)) + '</span></div>';
        }
      }

      h += '<div class="d-wacts">';
      if (kind === 'cs') {
        h += '<button type="button" class="pri" data-act="cs-done" data-id="' + drEsc(c.id) + '">' + R('btn_reply_done') + '</button>';
        if (c._src !== 'cs') h += '<button type="button" class="sec" data-act="cs-keep" data-id="' + drEsc(c.id) + '">' + R('btn_keep') + '</button>';
      } else if (kind === 'keep') {
        h += '<button type="button" class="pri" data-act="keep-off" data-id="' + drEsc(c.id) + '">' + R('btn_unkeep') + '</button>' +
          '<button type="button" class="sec" data-act="keep-more" data-id="' + drEsc(c.id) + '">' + R('btn_keep_more') + '</button>';
      } else {
        h += '<button type="button" class="pri" data-act="ship-ok" data-id="' + drEsc(c.id) + '">' + R('btn_ship_ok') + '</button>' +
          '<button type="button" class="sec" data-act="hold" data-id="' + drEsc(c.id) + '">' + R('btn_hold') + '</button>';
      }
      h += '</div>';
      /* ✏️ 수정 · 🗑️ 삭제 — 송장 뽑기 전에 잘못된 주소·중복 카드를 그 자리에서 고친다 (v22) */
      if (kind === 'ship') {
        h += '<div class="d-edits">' +
          '<button type="button" class="d-ghost" data-act="edit" data-id="' + drEsc(c.id) + '">' + R('a_edit') + '</button>' +
          '<button type="button" class="d-ghost del' + (DEL[c.id] ? ' arm' : '') + '" data-act="del-item" data-id="' + drEsc(c.id) + '">' +
          (DEL[c.id] ? R('del_arm') : R('a_del')) + '</button></div>';
        if (EDIT[c.id]) h += drEditor(c);
      }
      h += '</div>';
    }
    h += '</article>';
    return h;
  }

  /* ── 사장 화면 (v35 · 2026-12-24 지원님 승인 시안 work/dd_v35_mockup) ─────────
     · 3축 크게: ① 택배포장 · ② 사장주소확인 · ③ CS 확인
     · 보조 작은 버튼: 🔖 킵(검색) · 🚚 발송요청(주소 비노출) · 📁 보관함(팝업) · 🤖 AI
     · 모든 탭 100% 날짜별 (이월·누적 0) — 선택한 날짜(VD||오늘) 것만 보여 준다. */
  function drAxPackN() {
    var cur = drOwnerDay();
    if (P30.ok && P30.own && P30.day === cur) return { n: P30.groups.length, ok: true };
    return { n: -1, ok: false };
  }
  function drOwnerAxes() {
    var cur = drOwnerDay(), today = todayStr();
    var isToday = (cur === today);
    var pk = drAxPackN();
    var n1 = pk.n < 0 ? '…' : String(pk.n);
    var sub1 = isToday ? R('ax_pack_today').replace('{n}', n1) : (mmdd(cur) + ' · ' + n1 + R('ax_people'));
    var sub2 = R('ax_review_s').replace('{n}', String(drReview().length));
    var cn = 0;
    try { cn = drCsKindN35(cur).all; } catch (e) { cn = 0; }
    var csSub = cn ? '<i class="ax-dot" aria-hidden="true"></i>' + drEsc(L3('중요 ', 'สำคัญ ', 'Critical ') + cn) : drEsc(R('ax_cs_none'));
    function btn(view, num, lab, sub, html) {
      var on = (OVIEW === view && !AUX);
      return '<button type="button" class="d-axis ax' + num + (on ? ' on' : '') + '" data-act="oview" data-view="' + view +
        '" aria-pressed="' + (on ? 'true' : 'false') + '">' +
        '<span class="ax-t"><i class="ax-n">' + num + '</i>' + drEsc(lab) + '</span>' +
        '<span class="ax-s">' + (html || drEsc(sub)) + '</span></button>';
    }
    return btn('pack', '1', R('ax_pack'), sub1) +
      btn('work', '2', R('ax_review'), sub2) +
      btn('cs', '3', R('ax_cs'), csSub, csSub);
  }
  /* 보조 작은 버튼 줄 — 사장: 킵 · 발송요청 · 보관함 · AI / 직원: 킵 · 발송요청 · 보관함(태국어 병기) */
  function drAuxButtons(role) {
    var own = (role === 'owner');
    var st = own ? AUX : ((STAB === 'keep' || STAB === 'ship') ? STAB : '');
    var aiOn = own && OVIEW === 'ai' && !AUX;
    var th = function (k) { return own ? '' : (' <span class="th">' + drEsc(R(k)) + '</span>'); };
    function b(key, icon, lab, on) {
      return '<button type="button" class="auxb' + (on ? ' on' : '') + '" data-act="v35aux" data-aux="' + key +
        '" aria-pressed="' + (on ? 'true' : 'false') + '">' + icon + ' ' + drEsc(lab) + th('v35_th_' + key) + '</button>';
    }
    var h = b('keep', '🔖', L3('킵', 'ฝากเก็บ', 'Keep'), st === 'keep') +
      b('ship', '🚚', L3('발송요청', 'ขอส่ง', 'Ship request'), st === 'ship') +
      '<button type="button" class="auxb" data-act="arch">📁 ' + drEsc(L3('보관함', 'คลัง', 'Archive')) + th('v35_th_arch') + '</button>';
    if (own) h += '<button type="button" class="auxb' + (aiOn ? ' on' : '') + '" data-act="v35ai" aria-pressed="' + (aiOn ? 'true' : 'false') + '">🤖 AI</button>';
    return h;
  }

  /* ── v40 (2026-12-30) — 🔍 고객 검색 · 날짜별 구매기록 ─────────────────────
     · 지원님: "드림택배에도 이걸 넣을건데" — 검색칸은 📦 아침포장 제목과 ☰ 메뉴 사이.
     · 검색 카드 = seori-sales 검색 카드와 같은 모양:
         맨 위 틱톡 → 페이스북 (둘 다 같은 큰 굵은 제목) · 연락처/주소
         🧾 구매기록 — 날짜별 한 줄 `12월 29일 12번(20,000) 18번(20,000) 총 2개 40,000원 📷2`
         · 외 N건 잘림 없음(전 날짜) · 택배비 별도/무료 문구 없음
         · 날짜 줄을 누르면 그날 보낸 사진을 사진 갯수만큼 펼침 · 하단 누적 합계
     · 원천: dream-sales sales·keep (실판매) + dream-delivery items·cs (연락처·주소·사진)
       전부 읽기 전용(getDocs) — 이 경로로 Firestore 에 쓰지 않는다. */
  function v40Norm(s) {
    var t = (s === null || s === undefined) ? '' : String(s);
    try { if (t.normalize) t = t.normalize('NFKC'); } catch (e) {}
    return t.toLowerCase().replace(/\s+/g, ' ').trim();
  }
  function v40Dig(s) { return String(s === null || s === undefined ? '' : s).replace(/[^0-9]/g, ''); }
  function v40DayLabel(ds) {
    var p = String(ds || '').split('-');
    if (LANG === 'ko') return Number(p[1]) + '월 ' + Number(p[2]) + '일';
    return mmdd(ds);
  }
  function v40PhotoSrc(p) {
    var s = (typeof p === 'string') ? p : (p && p.src ? String(p.src) : '');
    if (!s) return '';
    if (s.indexOf('addr:') === 0 || s.indexOf('slip:') === 0) s = s.slice(5);
    else if (s.indexOf('cs:') === 0) s = s.slice(3);
    if (!s || s.indexOf('ddphoto:') >= 0 || s.charCodeAt(0) === 1) return '';
    return s;
  }
  function v40Photos(c) {
    var out = [], seen = {};
    function push(p) {
      var src = v40PhotoSrc(p);
      if (!src || seen[src]) return;
      seen[src] = 1; out.push(src);
    }
    ((c && c.photos) || []).forEach(push);
    (Array.isArray(c && c.addrImgs) ? c.addrImgs : []).forEach(push);
    (Array.isArray(c && c.csPhotos) ? c.csPhotos : []).forEach(push);
    return out;
  }
  function v40TopKey(m) {
    var bk = '', bv = 0;
    Object.keys(m || {}).forEach(function (k) { if (m[k] > bv) { bv = m[k]; bk = k; } });
    return bk;
  }
  function v40PickDay(day, byDate, isCs) {
    if (!day) return '';
    var pref = isCs ? [0, -1, 1, -2, 2] : [-1, 0, -2, -3, 1, -4, 2, 3];
    for (var i = 0; i < pref.length; i++) {
      var d = drShift(day, pref[i]);
      if (byDate[d]) return d;
    }
    return '';
  }
  function v40Build(salesDocs, keepDocs, itemDocs, csDocs, kvDocs) {
    var sales = [], seen = {};
    function addSale(x) {
      if (!x) return;
      var id = String(x.id || x.saleId || '');
      if (id) { if (seen[id]) return; seen[id] = 1; }
      if (x.canceled) return;
      var amt = Number(x.amount) || 0, ref = Math.max(0, Number(x.refundAmount) || 0);
      var val = Math.max(0, amt - ref);
      if (amt && val <= 0) return;                       /* 전액 환불 줄은 뺀다 */
      var date = String(x.date || '').slice(0, 10);
      if (!/^\d{4}-\d{2}-\d{2}$/.test(date)) return;
      var fb = String(x.fb || '').trim(), tt = String(x.tt || '').trim();
      if (fb === '-') fb = '';
      if (tt === '-') tt = '';
      if (!fb && !tt) return;
      sales.push({ id: id, fb: fb, tt: tt, no: (x.no === null || x.no === undefined) ? '' : String(x.no), val: val, date: date });
    }
    (salesDocs || []).forEach(function (d) {
      if (!d) return;
      var rec = null;
      if (typeof d.d === 'string') { try { rec = JSON.parse(d.d); } catch (e) { rec = null; } }
      if (!rec || typeof rec !== 'object') return;
      if (!rec.id) rec.id = d._id || d.id || '';
      if (!rec.date && d.date) rec.date = d.date;
      addSale(rec);
    });
    (keepDocs || []).forEach(function (d) {
      if (!d) return;
      var rec = null;
      if (typeof d.v === 'string') { try { rec = JSON.parse(d.v); } catch (e) { rec = null; } }
      else if (d.v && typeof d.v === 'object') rec = d.v;
      if (!rec) return;
      (rec.items || []).forEach(function (it) { addSale(Object.assign({}, it, { id: it.id || it.saleId || '' })); });
    });
    /* dream-delivery 고객 등록(items) — 이 기기(all()) + 클라우드 읽기본 (같은 id 는 기기 우선) */
    var items = [], itemSeen = {};
    try { all().forEach(function (c) { if (c && c.id) { itemSeen[c.id] = 1; items.push(c); } }); } catch (e) {}
    (itemDocs || []).forEach(function (d) {
      if (!d) return;
      var r = null;
      if (typeof d.d === 'string') { try { r = JSON.parse(d.d); } catch (e) { r = null; } }
      else if (d.d && typeof d.d === 'object') r = d.d;
      if (!r || typeof r !== 'object') return;
      if (!r.id) r.id = d._id || d.id || '';
      if (r.id && itemSeen[r.id]) return;
      if (r.id) itemSeen[r.id] = 1;
      items.push(r);
    });
    /* CS 문서 — 클라우드 + 이 기기 */
    var css = [], csSeen = {};
    (csDocs || []).forEach(function (d) {
      if (!d) return;
      var r = null;
      if (typeof d.d === 'string') { try { r = JSON.parse(d.d); } catch (e) { r = null; } }
      else if (d.d && typeof d.d === 'object') r = d.d;
      if (!r || typeof r !== 'object') return;
      if (!r.id) r.id = d._id || d.id || '';
      if (r.id && csSeen[r.id]) return;
      if (r.id) csSeen[r.id] = 1;
      css.push(r);
    });
    try {
      csRecords().forEach(function (c) {
        if (!c || c._src !== 'cs' || !c.id || csSeen[c.id]) return;
        csSeen[c.id] = 1; css.push(c);
      });
    } catch (e) {}
    /* 같은 손님 묶기 — 페이스북 이름 · 틱톡 이름(정규화)으로 이어진다 */
    var parent = {};
    function find(k) {
      var r = k;
      while (parent[r] !== r) r = parent[r];
      while (parent[k] !== r) { var nx = parent[k]; parent[k] = r; k = nx; }
      return r;
    }
    function Kfb(s) { var n = v40Norm(s); return n && n !== '-' ? ('fb:' + n) : ''; }
    function Ktt(s) { var n = v40Norm(s); return n && n !== '-' ? ('tt:' + n) : ''; }
    function linked(o) {
      var ks = [], a = Kfb(o && o.fb), b = Ktt(o && o.tt);
      if (a) ks.push(a);
      if (b) ks.push(b);
      if (!ks.length) return [];
      ks.forEach(function (k) { if (!(k in parent)) parent[k] = k; });
      for (var i = 1; i < ks.length; i++) {
        var r0 = find(ks[0]), r1 = find(ks[i]);
        if (r0 !== r1) parent[r1] = r0;
      }
      return ks;
    }
    var saleKeys = sales.map(linked), itemKeys = items.map(linked), csKeys = css.map(linked);
    var map = {}, order = [];
    function clusterOf(keys) {
      if (!keys || !keys.length) return null;
      var r = find(keys[0]);
      var c = map[r];
      if (!c) {
        c = map[r] = { key: r, fb: '', tt: '', fbC: {}, ttC: {}, phC: {}, aliasFb: [], aliasTt: [], names: [], phone: '', addr: '', addrAt: '',
          n: 0, total: 0, byDate: {}, dates: [], phPending: [], photos: {}, last: '', blob: '', flat: '', dig: '' };
        order.push(r);
      }
      return c;
    }
    sales.forEach(function (s, i) {
      var c = clusterOf(saleKeys[i]);
      if (!c) return;
      if (s.fb) { c.fbC[s.fb] = (c.fbC[s.fb] || 0) + 1; if (c.aliasFb.indexOf(s.fb) < 0) c.aliasFb.push(s.fb); }
      if (s.tt) { c.ttC[s.tt] = (c.ttC[s.tt] || 0) + 1; if (c.aliasTt.indexOf(s.tt) < 0) c.aliasTt.push(s.tt); }
      var g = c.byDate[s.date];
      if (!g) { g = c.byDate[s.date] = { date: s.date, rows: [], n: 0, sum: 0 }; c.dates.push(s.date); }
      g.rows.push({ no: s.no, val: s.val });
      g.n++; g.sum += s.val;
      c.n++; c.total += s.val;
      if (s.date > c.last) c.last = s.date;
    });
    items.forEach(function (it, i) {
      var c = clusterOf(itemKeys[i]);
      if (!c) return;
      var fb = String(it.fb || '').trim(), tt = String(it.tt || '').trim();
      if (fb && fb !== '-' && c.aliasFb.indexOf(fb) < 0) c.aliasFb.push(fb);
      if (tt && tt !== '-' && c.aliasTt.indexOf(tt) < 0) c.aliasTt.push(tt);
      var nm = String(it.name || '').trim();
      if (nm && c.names.indexOf(nm) < 0) c.names.push(nm);
      var ph = String(it.phone || '').trim();
      if (ph) c.phC[ph] = (c.phC[ph] || 0) + 1;
      var ad = String(it.address || '').trim();
      var at = String(it.addedAt || it.addrAt || it.ownerAt || it.csAt || '');
      if (ad && (!c.addr || at > c.addrAt)) { c.addr = ad; c.addrAt = at; }
      var srcs = v40Photos(it);
      if (srcs.length) {
        var day = drDayKey(it.addedAt || it.addrAt || it.ownerAt || it.csAt);
        if (day) c.phPending.push({ day: day, srcs: srcs, cs: false });
      }
    });
    css.forEach(function (it, i) {
      var c = clusterOf(csKeys[i]);
      if (!c) return;
      var fb = String(it.fb || '').trim(), tt = String(it.tt || '').trim();
      if (fb && fb !== '-' && c.aliasFb.indexOf(fb) < 0) c.aliasFb.push(fb);
      if (tt && tt !== '-' && c.aliasTt.indexOf(tt) < 0) c.aliasTt.push(tt);
      var ph = String(it.phone || '').trim();
      if (ph) c.phC[ph] = (c.phC[ph] || 0) + 1;
      var ad = String(it.address || '').trim();
      var at = String(it.csAt || it.addedAt || '');
      if (ad && (!c.addr || at > c.addrAt)) { c.addr = ad; c.addrAt = at; }
      var srcs = v40Photos(it);
      if (srcs.length) {
        var day = drDayKey(it.csAt || it.addedAt || it.holdAt);
        if (day) c.phPending.push({ day: day, srcs: srcs, cs: true });
      }
    });
    order.forEach(function (r) {
      var c = map[r];
      c.fb = v40TopKey(c.fbC) || c.aliasFb[0] || '';
      c.tt = v40TopKey(c.ttC) || c.aliasTt[0] || '';
      c.phone = v40TopKey(c.phC);
      c.dates.sort(function (a, b) { return a < b ? 1 : (a > b ? -1 : 0); });
      c.dates.forEach(function (d) {
        c.byDate[d].rows.sort(function (a, b) { return (Number(a.no) || 0) - (Number(b.no) || 0); });
      });
      /* 사진 → 그 손님의 구매 날짜 줄에 붙인다 (등록은 보통 주문 다음날 아침이라 −1일 먼저 본다) */
      c.phPending.forEach(function (p) {
        var tgt = v40PickDay(p.day, c.byDate, p.cs);
        if (!tgt) return;
        var arr = c.photos[tgt] || (c.photos[tgt] = []);
        p.srcs.forEach(function (s) { if (arr.indexOf(s) < 0) arr.push(s); });
      });
      c.blob = v40Norm([c.fb, c.tt].concat(c.aliasFb, c.aliasTt, c.names, Object.keys(c.phC)).join(' ')) + ' ' + v40Norm(c.addr);
      c.flat = c.blob.replace(/ /g, '');
      c.dig = v40Dig(Object.keys(c.phC).join(' '));
      delete c.phC; delete c.fbC; delete c.ttC; delete c.phPending;
    });
    var list = order.map(function (r) { return map[r]; });
    list.sort(function (a, b) { return a.last < b.last ? 1 : (a.last > b.last ? -1 : (b.total - a.total)); });
    var byKey = {};
    list.forEach(function (c) { byKey[c.key] = c; });
    /* v44 — sb_ai_tags(아침 8시 AI 체크)를 손님별로 붙인다 (fb:/tt: 소문자 키로 매칭 · 읽기 전용) */
    var aiMap = v40AiMap(kvDocs);
    list.forEach(function (c) {
      var ent = v40FindAi(c, aiMap);
      if (!ent) return;
      var g = { key: c.key, fb: c.fb, tt: c.tt };
      var one = {};
      one[c.key] = ent.e;
      g.ai = p30AiOf(g, one);
      c.ai = g.ai;
      c.aiDate = ent.date || '';
      c.v42 = v42StateOf(g, null);
    });
    return { list: list, byKey: byKey };
  }
  /* v44 — kv 문서에서 sb_ai_tags 만 꺼내 소문자 키(fb:/tt:)로 바꿔 둔 표 */
  function v40AiMap(kvDocs) {
    var out = {};
    (kvDocs || []).forEach(function (d) {
      if (!d) return;
      var k = (typeof d.k === 'string') ? d.k : d._id;
      if (k !== 'sb_ai_tags') return;
      var v = d.v;
      if (typeof v === 'string') { try { v = JSON.parse(v); } catch (e) { v = null; } }
      if (!v || typeof v !== 'object' || Array.isArray(v)) return;
      Object.keys(v).forEach(function (key) {
        var nk = v40Norm(key);
        if (!nk || (nk in out)) return;
        var e = v[key];
        out[nk] = { e: e, k: key, date: (e && typeof e === 'object') ? p30TagDate(e) : '' };
      });
    });
    return out;
  }
  /* v44 — 손님 묶음(틱톡·페이스북 이름들)에 맞는 AI 항목 1개: 날짜가 가장 최신인 것 · 같은 날짜면 묶음 대표 키 우선 */
  function v40FindAi(c, aiMap) {
    var best = null, bestD = '', exact = null, seen = {};
    function tryKey(k) {
      if (!k || seen[k] || !aiMap[k]) return;
      seen[k] = 1;
      var a = aiMap[k];
      if (k === c.key) exact = a;
      if (!best || (a.date || '') > bestD) { best = a; bestD = a.date || ''; }
    }
    tryKey(c.key);
    (c.aliasFb || []).concat(c.fb ? [c.fb] : []).forEach(function (n) { if (n && n !== '-') tryKey('fb:' + v40Norm(n)); });
    (c.aliasTt || []).concat(c.tt ? [c.tt] : []).forEach(function (n) { if (n && n !== '-') tryKey('tt:' + v40Norm(n)); });
    if (!exact) return best;
    if (!best) return exact;
    return ((best.date || '') > (exact.date || '')) ? best : exact;
  }
  function v40Load() {
    var DDC = window.DDCloud;
    if (!DDC || typeof DDC.readShopColl !== 'function') { V40.err = true; V40.ok = false; return; }
    V40.loading = true; V40.err = false;
    Promise.all([
      DDC.readShopColl('dream-sales', 'sales'),
      DDC.readShopColl('dream-sales', 'keep'),
      DDC.readShopColl('dream-delivery', 'items'),
      DDC.readShopColl('dream-delivery', 'cs'),
      DDC.readShopColl('dream-sales', 'kv')
    ]).then(function (res) {
      V40.loading = false;
      if (!res || !res[0] || !res[1]) { V40.err = true; V40.ok = false; }
      else {
        var b = v40Build(res[0], res[1], res[2] || [], res[3] || [], res[4] || []);
        V40.list = b.list; V40.byKey = b.byKey; V40.ok = true; V40.err = false; V40.at = Date.now();
      }
      v40PaintBody();
    }).catch(function () {
      V40.loading = false; V40.err = true; V40.ok = false;
      v40PaintBody();
    });
  }
  function v40Ensure() {
    if (V40.loading) return;
    if (V40.ok && Date.now() - V40.at < 60000) return;
    v40Load();
  }
  function v40PaintBody() {
    var b = (ROLE === 'staff') ? $('dStaffPackBody') : $('dOwnerPackBody');
    if (!b) return;
    b.innerHTML = drPack35Html();
    v41RevealHead();
  }
  /* v41 — 상단 고정줄(날짜줄 + 검색줄)에 검색 결과 머리·첫 카드가 가리지 않게 그 아래로 보여 준다 */
  function v41RevealHead() {
    var root = $('ddRole');
    if (!root || !root.classList.contains('v41-stick')) return;
    var body = (ROLE === 'staff') ? $('dStaffPackBody') : $('dOwnerPackBody');
    if (!body) return;
    var q = String(V40.q || '').trim();
    var head = q ? (body.querySelector('.v40-rhead') || body.querySelector('.v40-load'))
                 : (body.querySelector('.v35-packsum') || body.querySelector('.v35-packempty'));
    if (!head) return;
    var db = $('dDateBar');
    var row = root.querySelector('#dStaffPack > .v40-head, #dOwnerMain > .v40-orow');
    var sb = (db ? db.offsetHeight : 0) + (row ? row.offsetHeight : 0);
    var top = head.getBoundingClientRect().top;
    if (top < sb + 2) {
      try { window.scrollBy(0, top - (sb + 8)); } catch (e) {}
    }
  }
  /* v41 — 검색 결과 정렬(지원님 승인 #58733):
     ① 최근 구매일 최신순(last 내림차순 · 구매기록이 아예 없는 손님은 맨 아래)
     ② 같은 최근 구매일이면 검색어가 틱톡·페북 이름 앞부분과 일치(startsWith) 우선
     ③ 그다음 이름순(가나다/알파벳) → 합계·건수 내림차순 */
  function v40PrefixHit(c, qn) {
    if (!qn) return 0;
    var tt = v40Norm(c.tt), fb = v40Norm(c.fb);
    return ((tt && tt.indexOf(qn) === 0) || (fb && fb.indexOf(qn) === 0)) ? 1 : 0;
  }
  function v40SortName(c) {
    return v40Norm(c.tt || c.fb || (c.names && c.names[0]) || '');
  }
  function v40CmpName(a, b) {
    var na = v40SortName(a), nb = v40SortName(b);
    try { return na.localeCompare(nb, 'ko'); } catch (e) { return na < nb ? -1 : (na > nb ? 1 : 0); }
  }
  function v40Search(q) {
    var qn = v40Norm(q);
    if (!qn) return [];
    var qf = qn.replace(/ /g, ''), qd = v40Dig(qn);
    var out = [];
    V40.list.forEach(function (c) {
      var hit = (c.blob && c.blob.indexOf(qn) >= 0) || (qf && c.flat && c.flat.indexOf(qf) >= 0);
      if (!hit && qd.length >= 4 && c.dig && c.dig.indexOf(qd) >= 0) hit = true;
      if (hit) out.push(c);
    });
    out.sort(function (a, b) {
      var la = a.last || '', lb = b.last || '';
      if (la !== lb) { if (!la) return 1; if (!lb) return -1; return la < lb ? 1 : -1; }   /* ① 최근 구매일 최신순 · 구매기록 없는 손님은 맨 아래 */
      var pa = v40PrefixHit(a, qn), pb = v40PrefixHit(b, qn);
      if (pa !== pb) return pb - pa;                                                          /* ② 이름 앞부분(startsWith) 일치 우선 */
      var nc = v40CmpName(a, b);
      if (nc) return nc;                                                                      /* ③ 이름순 */
      return (b.total - a.total) || (b.n - a.n);
    });
    return out;
  }
  function v40SearchBoxInner() {
    return '<span class="ico" aria-hidden="true">' + V44_SVG_SEARCH + '</span>' +
      '<input id="v40Q" type="search" autocomplete="off" spellcheck="false" enterkeyhint="search" value="' + drEsc(V40.q || '') + '" placeholder="' + drEsc(R('v40_search_ph')) + '" aria-label="' + drEsc(R('v40_search_aria')) + '" />' +
      '<button type="button" class="v40-sx" data-act="v40clear" aria-label="' + drEsc(R('v40_clear_aria')) + '">✕</button>';
  }
  function v35PackHead() {
    return '<div class="v35-subrow v40-head">' +
      '<span class="big"><span class="v44-bico" aria-hidden="true">' + V44_SVG_BOX + '</span>' + drEsc(String(R('v35_hub_pack')).replace('📦 ', '')) + '</span>' +
      '<label class="v40-sbox" role="search">' + v40SearchBoxInner() + '</label>' +
      '<button type="button" class="v35-xbtn" data-act="staffgo" data-go="hub">' + drEsc(R('v35_close')) + '</button></div>';
  }
  function v40OwnerPackHtml() {
    return '<div class="v40-orow"><label class="v40-sbox wide" role="search">' + v40SearchBoxInner() + '</label></div>' +
      '<div id="dOwnerPackBody">' + drPack35Html() + '</div>';
  }
  function v40PhotosHtml(key, date) {
    var c = V40.byKey[key];
    var list = (c && c.photos && c.photos[date]) || [];
    if (!list.length) return '';
    return list.map(function (src) {
      return '<button type="button" class="v40-phb" data-act="v40zoom" aria-label="' + drEsc(R('v35_src_photo')) + '"><img src="' + drEsc(src) + '" loading="lazy" alt="" /></button>';
    }).join('');
  }
  function v40DayHtml(c, g) {
    var its = g.rows.map(function (r) {
      return drEsc(R('v40_item').replace('{no}', r.no || '-').replace('{w}', p30Won(r.val)));
    }).join(' ');
    var sum = drEsc(R('v40_day_sum').replace('{n}', String(g.n)).replace('{w}', p30Won(g.sum)));
    var ph = (c.photos && c.photos[g.date]) || [];
    var kk = c.key + '|' + g.date, open = !!V40.open[kk];
    var h = '<div class="v40-day' + (ph.length ? ' hasph' : '') + '" data-d="' + drEsc(g.date) + '">';
    if (ph.length) {
      h += '<button type="button" class="v40-dbtn' + (open ? ' open' : '') + '" data-act="v40day" data-k="' + drEsc(c.key) + '" data-d="' + drEsc(g.date) + '" aria-expanded="' + (open ? 'true' : 'false') + '">' +
        '<b class="v40-dd">' + drEsc(v40DayLabel(g.date)) + '</b>' +
        '<span class="v40-its">' + its + '</span>' +
        '<span class="v40-rt"><b class="v40-sum">' + sum + '</b>' +
        '<span class="v40-cam" aria-label="' + drEsc(R('v40_cam_aria').replace('{n}', String(ph.length))) + '">📷' + ph.length + '</span>' +
        '<span class="v40-chev" aria-hidden="true">▾</span></span></button>' +
        '<div class="v40-ph"' + (open ? ' data-filled="1">' + v40PhotosHtml(c.key, g.date) : ' hidden></div>');
    } else {
      h += '<div class="v40-dbtn static">' +
        '<b class="v40-dd">' + drEsc(v40DayLabel(g.date)) + '</b>' +
        '<span class="v40-its">' + its + '</span>' +
        '<span class="v40-rt"><b class="v40-sum">' + sum + '</b></span></div>';
    }
    return h + '</div>';
  }
  /* v44 — 검색 카드용 v42 도장·하단 줄 (아침포장 v42 와 같은 표시 · 카드 안에서만 색·위치를 다르게) */
  function v42StampOf(v42) {
    if (!v42) return '';
    var stlTh = (LANG === 'th') ? ' stl-th' : '';
    if (v42.kind === 'ship' || v42.kind === 'keep') {
      return '<div class="stamp-wm ' + v42.kind + stlTh + '" aria-hidden="true"><small>' + drEsc(R('v42_paid')) + '</small><b>' + drEsc(R(v42.kind === 'ship' ? 'v42_ship' : 'v42_keep')) + '</b></div>';
    }
    if (v42.kind === 'baht' || v42.kind === 'claim') {
      return '<div class="stamp-wm baht' + (v42.kind === 'claim' ? ' claim' : '') + stlTh + '" aria-hidden="true">' + drEsc(R(v42.kind === 'baht' ? 'v42_baht' : 'v42_claim')) + '</div>';
    }
    return '';
  }
  function v42BarOf(v42) {
    if (!v42 || v42.kind === 'none') return '';
    var barCls = (v42.kind === 'keep') ? 'keep' : ((v42.kind === 'ship' || v42.kind === 'paid') ? 'ship' : 'tiny');
    var left = '';
    if (v42.kind === 'ship' || v42.kind === 'keep' || v42.kind === 'paid') {
      var pill = '✅ ' + R('v42_paid') + (v42.kind === 'ship' ? ' · ' + R('v42_ship') : (v42.kind === 'keep' ? ' · ' + R('v42_keep') : ''));
      left = '<span class="v42-wm">' + drEsc(pill) + '</span>';
    } else {
      left = '<span class="v42-tinywm">' + drEsc(R(v42.kind === 'baht' ? 'v42_baht' : 'v42_claim')) + '</span>';
    }
    var shots = '';
    function thumb(src, base, idx, n) {
      var cap = base + (n > 1 ? ' ' + (idx + 1) + '/' + n : '');
      return '<button type="button" class="v42-thumb' + (base === R('v42_csshot') ? ' cs' : '') + '" data-act="v42zoom" data-src="' + drEsc(src) + '" data-cap="' + drEsc(cap) + '" aria-label="' + drEsc(String(R('v42_zoom_aria')).replace('{t}', cap)) + '"><img src="' + drEsc(src) + '" loading="lazy" alt="" /></button>';
    }
    (v42.payShots || []).forEach(function (src, i) { shots += thumb(src, R('v42_payshot'), i, v42.payShots.length); });
    (v42.csShots || []).forEach(function (src, i) { shots += thumb(src, R('v42_csshot'), i, v42.csShots.length); });
    var hint = shots ? ('<span class="zhint">' + drEsc(R('v44_zhint')) + '</span>') : '';
    var bank = (!v42.payShots.length && v42.depositName)
      ? ('<span class="v42-bank">🏦 ' + drEsc(R('v42_bank')) + ' · <b>' + drEsc(v42.depositName) + '</b></span>') : '';
    return '<div class="pc-v42 ' + barCls + '">' + left + (shots ? '<span class="v42-shots">' + shots + '</span>' : '') + hint + bank + '</div>';
  }
  function v40CardHtml(c) {
    var nm = '';
    if (c.tt) nm += '<div class="v40-nrow"><em class="v40-ntag t">' + V44_SVG_TT + '<span>' + drEsc(R('p30_src_tt')) + '</span></em><b class="v40-nm' + (drHasThai(c.tt) ? ' thai' : '') + '">' + drEsc(c.tt) + '</b></div>';
    if (c.fb) nm += '<div class="v40-nrow"><em class="v40-ntag f">' + V44_SVG_FB + '<span>' + drEsc(R('p30_src_fb')) + '</span></em><b class="v40-nm' + (drHasThai(c.fb) ? ' thai' : '') + '">' + drEsc(c.fb) + '</b></div>';
    if (!nm) nm = '<div class="v40-nrow"><b class="v40-nm">' + drEsc(c.names[0] || '-') + '</b></div>';
    var info = '';
    if (c.phone) info += '<div class="v40-irow"><span class="v40-ic" aria-hidden="true">📞</span><span class="v40-iv">' + drEsc(c.phone) + '</span></div>';
    if (c.addr) info += '<div class="v40-irow"><span class="v40-ic" aria-hidden="true">🏠</span><span class="v40-iv">' + drEsc(c.addr) + '</span></div>';
    var rows = '';
    c.dates.forEach(function (d) { rows += v40DayHtml(c, c.byDate[d]); });
    var lastChip = '<span class="v40-hlast' + (c.last ? '' : ' none') + '">' +
      drEsc(c.last ? R('v40_last').replace('{d}', v40DayLabel(c.last)) : R('v40_nolast')) + '</span>';
    var st = v42StampOf(c.v42);
    var bar = v42BarOf(c.v42);
    return '<article class="v40-card' + (st ? ' has-stamp' : '') + '" data-k="' + drEsc(c.key) + '" data-last="' + drEsc(c.last || '') + '" data-v42="' + drEsc(c.v42 ? c.v42.kind : 'none') + '">' + st +
      '<div class="v40-names">' + nm + '</div>' +
      (info ? '<div class="v40-info">' + info + '</div>' : '') +
      '<div class="v40-hist">' +
        '<div class="v40-hh"><span class="v40-hl">' + drEsc(R('v40_hist')) + '</span>' + lastChip +
          '<span class="v40-hn">' + drEsc(R('v40_hist_n').replace('{n}', String(c.n)).replace('{w}', p30Won(c.total))) + '</span></div>' +
        rows +
        '<div class="v40-total"><b>' + drEsc(R('v40_total').replace('{n}', String(c.n)).replace('{w}', p30Won(c.total))) + '</b></div>' +
      '</div>' + bar + '</article>';
  }
  function v40ResultsHtml() {
    var q = String(V40.q || '').trim();
    if (!q) return '';
    if (!V40.ok) {
      if (V40.err) {
        return '<div class="v40-res"><div class="v40-rhead"><span class="v40-rtitle">' + drEsc(R('v40_res').replace('{n}', '0')) + '</span>' +
          '<button type="button" class="v40-rclose" data-act="v40clear">' + drEsc(R('v40_res_close')) + '</button></div>' +
          '<div class="v35-msg">' + drEsc(R('v35_ld_err')) + ' <button type="button" class="v35-retry" data-act="v40reload">↻</button></div></div>';
      }
      v40Ensure();
      return '<div class="v40-res"><div class="v40-load">' + drEsc(R('v35_loading')) + '</div></div>';
    }
    var list = v40Search(q);
    var h = '<div class="v40-res"><div class="v40-rhead"><span class="v40-rtitle">' + drEsc(R('v40_res').replace('{n}', String(list.length))) + '</span>' +
      '<span class="v40-rq">"<b>' + drEsc(q) + '</b>"</span>' +
      '<button type="button" class="v40-rclose" data-act="v40clear">' + drEsc(R('v40_res_close')) + '</button></div>';
    if (!list.length) {
      h += '<div class="v40-empty">' + drEsc(R('v40_nohit').replace('{q}', q)) + '<br>' + drEsc(R('v40_nohit2')) + '</div>';
    } else {
      list.forEach(function (c) { h += v40CardHtml(c); });
    }
    return h + '</div>';
  }

  /* ── ① 택배포장 (v35) — 선택한 날짜에 실제 판매·정산서가 작성된 고객 분류표만 ──
     · 이월·킵·보류·미분류 안내문 0 · 필터 칩 0 · AI 큰 체크 0 · 워터마크 0
     · 방송 안 한 날(매출 0건): "MM/DD (요일) · 판매 없음 · 포장 0명" 한 줄만 */
  function drPack35Html() {
    if (String(V40.q || '').trim()) return v40ResultsHtml();
    var cur = drOwnerDay();
    if (P30.err) return '<div class="v35-msg">' + drEsc(R('v35_ld_err')) + ' <button type="button" class="v35-retry" data-act="p30reload">↻</button></div>';
    if (!P30.ok || P30.day !== cur) return '<div class="v35-msg">' + drEsc(R('v35_loading')) + '</div>';
    var idx = p30Idx();
    var rows = P30.groups.map(function (g, i) {
      var st = p30StateOf(g, idx);
      return { g: g, st: st, v42: v42StateOf(g, st), i: i };
    });
    /* v42 — 아침포장 정렬(#58941): ① 입금완료·발송 ② 입금완료·킵 ③ 입금완료 ④ 바트 확인/입금주장 확인 ⑤ 미확인
       · 같은 등급 안에서는 기존 순서 그대로(안정 정렬) */
    rows.sort(function (a, b) { return (a.v42.grade - b.v42.grade) || (a.i - b.i); });
    if (!rows.length) return '<div class="v35-packempty">' + drEsc(R('v35_pack_empty').replace('{d}', drVdLabel(cur))) + '</div>';
    var totItems = 0, totAmt = 0;
    rows.forEach(function (r) { totItems += r.g.items.length; totAmt += r.g.total; });
    var h = '<div class="v35-packsum"><span class="big">' + R('v35_sum').replace('{n}', String(rows.length)).replace('{m}', String(totItems)).replace('{w}', p30Won(totAmt)) + '</span>' +
      '<span class="v35-dpill">📅 ' + drEsc(drVdLabel(cur)) + '</span></div>' +
      '<div class="v35-packlist">';
    rows.forEach(function (r) { h += v35PackCard(r.g, r.st, r.v42); });
    h += '</div>';
    return h;
  }
  function v35PackCard(g, st, v42) {
    v42 = v42 || v42StateOf(g, st);
    var hasFb = !!(g.fb && g.fb !== '-');
    var hasTt = !!(g.tt && g.tt !== '-');
    var nm = hasFb ? g.fb : (hasTt ? g.tt : R('no_name'));
    var canChk = !VD;     /* 오늘만 포장완료 표시 가능 (지난 날짜는 읽기 전용) */
    var chkBtn = canChk
      ? '<button type="button" class="pchk' + (st.packed ? ' on' : '') + '" data-act="p30pack" data-key="' + drEsc(g.key) + '" role="checkbox" aria-checked="' + (st.packed ? 'true' : 'false') + '" aria-label="' + drEsc(R('v35_pack_chk_aria')) + '">' + (st.packed ? '✓' : '') + '</button>'
      : '<span class="pchk off" aria-hidden="true"></span>';
    /* v37 — 체크 동그라미 위 `포장 완료` 라벨 (평소 #8E7E68 → 완료 시 #0b5b52) · 태국어는 `.thai`( .th 숨김 규칙 회피 ) */
    var chk = '<div class="pc-chk' + (st.packed ? ' on' : '') + '"><span class="pchk-lb' + (LANG === 'th' ? ' thai' : '') + '">' + drEsc(R('v37_pack_done')) + '</span>' + chkBtn + '</div>';
    var pay = st.pay ? ('<span class="pc-state ok">' + drEsc(R('p30_pay_on')) + '</span>')
      : ('<span class="pc-state">' + drEsc(R('p30_pay_off')) + '</span>');
    /* v37 — 맨 위 굵은 자리 = 틱톡 아이디(앞에 `틱톡` 칩 10.5px) · 아래 배지 = 페이스북 <고객명> (틱톡 없으면 페북명만 맨 위 · 중복 배지 없음) */
    var nameH, fbPill = '';
    if (hasTt) {
      nameH = '<h3 class="pc-name"><em class="pc-srctag' + (drHasThai(g.tt) ? ' thai' : '') + '">' + drEsc(R('p30_src_tt')) + '</em>' +
        '<span class="pc-id' + (drHasThai(g.tt) ? ' thai' : '') + '">' + drEsc(g.tt) + '</span></h3>';
      if (hasFb) fbPill = '<span class="pc-fbpill' + (drHasThai(g.fb) ? ' thai' : '') + '"><em>' + drEsc(R('p30_src_fb')) + '</em><b>' + drEsc(g.fb) + '</b></span>';
    } else {
      nameH = '<h3 class="pc-name"><span class="pc-id' + (drHasThai(nm) ? ' thai' : '') + '">' + drEsc(nm) + '</span></h3>';
    }
    /* v40 — 이름 옆 작은 🔍: 누르면 이 손님으로 검색이 바로 열린다 */
    var findBy = hasFb ? g.fb : (hasTt ? g.tt : '');
    var findBtn = findBy ? ('<button type="button" class="pc-find" data-act="v40find" data-q="' + drEsc(findBy) + '" aria-label="' + drEsc(R('v40_find_aria')) + '">🔍</button>') : '';
    /* v45 — 🔍 바로 옆 📋: 이 손님의 페이스북 아이디만 원탭 복사 (data-act → 카드 접힘·검색 이동 전파 차단) */
    var copyBtn = hasFb ? ('<button type="button" class="pc-copy" data-act="v45copy" data-q="' + drEsc(g.fb) + '" aria-label="' + drEsc(R('v45_copy_aria')) + '">📋</button>') : '';
    /* v42 — 카드 도장 워터마크(언어 자동 전환) · 맨 밑 슬림 1줄(상태 알약 + 스샷 1장=1썸네일)
       · 미확인(none)은 도장·하단줄 없음(빈칸 그대로) */
    var stampHtml = '';
    var stlTh = (LANG === 'th') ? ' stl-th' : '';
    if (v42.kind === 'ship' || v42.kind === 'keep') {
      stampHtml = '<div class="stamp-wm ' + v42.kind + stlTh + '" aria-hidden="true"><small>' + drEsc(R('v42_paid')) + '</small>' + drEsc(R(v42.kind === 'ship' ? 'v42_ship' : 'v42_keep')) + '</div>';
    } else if (v42.kind === 'baht' || v42.kind === 'claim') {
      stampHtml = '<div class="stamp-wm baht' + (v42.kind === 'claim' ? ' claim' : '') + stlTh + '" aria-hidden="true">' + drEsc(R(v42.kind === 'baht' ? 'v42_baht' : 'v42_claim')) + '</div>';
    }
    var v42bar = '';
    if (v42.kind !== 'none') {
      var barCls = (v42.kind === 'keep') ? 'keep' : ((v42.kind === 'ship' || v42.kind === 'paid') ? 'ship' : 'tiny');
      var left = '';
      if (v42.kind === 'ship' || v42.kind === 'keep' || v42.kind === 'paid') {
        var pill = '✅ ' + R('v42_paid') + (v42.kind === 'ship' ? ' · ' + R('v42_ship') : (v42.kind === 'keep' ? ' · ' + R('v42_keep') : ''));
        left = '<span class="v42-wm">' + drEsc(pill) + '</span>';
      } else {
        left = '<span class="v42-tinywm">' + drEsc(R(v42.kind === 'baht' ? 'v42_baht' : 'v42_claim')) + '</span>';
      }
      var shots = '';
      function v42Thumb(src, base, idx, n) {
        var cap = base + (n > 1 ? ' ' + (idx + 1) + '/' + n : '');
        return '<button type="button" class="v42-thumb' + (base === R('v42_csshot') ? ' cs' : '') + '" data-act="v42zoom" data-src="' + drEsc(src) + '" data-cap="' + drEsc(cap) + '" aria-label="' + drEsc(String(R('v42_zoom_aria')).replace('{t}', cap)) + '"><img src="' + drEsc(src) + '" loading="lazy" alt="" /></button>';
      }
      v42.payShots.forEach(function (src, i) { shots += v42Thumb(src, R('v42_payshot'), i, v42.payShots.length); });
      v42.csShots.forEach(function (src, i) { shots += v42Thumb(src, R('v42_csshot'), i, v42.csShots.length); });
      var bank = (!v42.payShots.length && v42.depositName)
        ? ('<span class="v42-bank">🏦 ' + drEsc(R('v42_bank')) + ' · <b>' + drEsc(v42.depositName) + '</b></span>') : '';
      v42bar = '<div class="pc-v42 ' + barCls + '">' + left + (shots ? '<span class="v42-shots">' + shots + '</span>' : '') + bank + '</div>';
    }
    var h = '<article class="v35-pcard" data-key="' + drEsc(g.key) + '" data-v42="' + v42.kind + '">' + stampHtml +
      '<div class="pc-head">' + chk + nameH +
        '<div class="pc-amt">' + p30Won(g.total) + '<small>' + drEsc(R('p30_won')) + '</small></div></div>' +
      '<div class="pc-badges"><span class="pc-cnt">' + drEsc(String(R('p30_cnt')).replace(/\{n\}/, String(g.items.length)).replace(/<[^>]+>/g, '')) + '</span>' +
        fbPill + findBtn + copyBtn + pay + '</div>' +
      '<div class="pc-items">';
    g.items.forEach(function (x, i) {
      var fee = (i === 0)
        ? (g.shipFee > 0 ? R('p30_fee').replace('{a}', p30Won(x.amount)).replace('{b}', p30Won(g.shipFee))
          : R('p30_fee_free').replace('{a}', p30Won(x.amount)))
        : ('상품 <b>' + p30Won(x.amount) + drEsc(R('p30_won')) + '</b>');
      h += '<div class="pc-item"><span class="pc-no">#' + drEsc(x.no || '-') + '</span>' +
        '<span class="pc-price">' + p30Won(x.amount) + drEsc(R('p30_won')) + '</span>' +
        '<span class="pc-fee">' + fee + '</span></div>';
    });
    h += '</div>' + v42bar + '</article>';
    return h;
  }

  /* ── ② 사장주소확인 (v35) — 선택한 날짜 등록 건만 · 카드 [원본 사진 | AI 분석] + ✅ 확인 처리 · ✏️ 수정 · 🗑️ 삭제 ── */
  function v35PayChip(c) {
    if (c.paid === true) return '<span class="bg ok tiny">' + drEsc(R('v_paid')) + '</span>';
    if (c.paid === false) return '<span class="bg red tiny">' + drEsc(R('v_unpaid')) + (c.amount ? ' ' + won(c.amount) : '') + '</span>';
    return '<span class="bg amber tiny">' + drEsc(R('v_check')) + '</span>';
  }
  function drRevCard35(c) {
    var nm = String(c.name || c.fb || '').trim() || R('no_name');
    var fb = String(c.fb || '').trim();
    var pill = (fb && fb !== nm) ? '<span class="thpill' + (drHasThai(fb) ? ' th' : '') + '">' + drEsc(fb) + '</span>' : '';
    var addr = String(c.address || '').trim();
    var photos = drPhotos(c).filter(function (p) { return p.kind === 'addr' || p.kind === 'cs'; });
    if (!photos.length) photos = drPhotos(c);
    var map = (c.aiRead && c.aiRead.result) ? c.aiRead.result : {};
    var aiName = String(c.name || map.name || c.fb || '-');
    var aiPhone = String(c.phone || map.phone || DEF_PHONE);
    var aiAddr = addr || String(map.address || '');
    var badges = drBadgeHtml(c, 'rev') || '';
    var h = '<article class="ocard v35-ocard" data-id="' + drEsc(c.id) + '" data-kind="rev">' +
      '<div class="oc-head"><h3 class="oc-name' + (drHasThai(nm) ? ' th' : '') + '">' + drEsc(nm) + '</h3>' + pill +
        '<span class="oc-time">' + drEsc(drWhen(c)) + '</span></div>' +
      '<div class="oc-meta">' + drEsc(String(c.phone || DEF_PHONE)) + (c.zip ? ' · ' + drEsc(String(c.zip)) : '') + '</div>' +
      '<div class="oc-addr">' + drEsc(addr || R('no_addr')) + '</div>' +
      (badges ? '<div class="v35-ocbd">' + badges + '</div>' : '') +
      '<div class="media v35-media">' +
        '<section class="mcol src" aria-label="' + drEsc(L3('원본 사진', 'รูปต้นฉบับ', 'Original photo')) + '">' +
          '<div class="mh">📄 ' + drEsc(L3('원본', 'ต้นฉบับ', 'Original')) + ' <span class="st">' + drEsc(R('v35_src_photo')) + '</span></div>' +
          (photos.length ? '<img class="photo" src="' + drEsc(thumbOf(c, photos[0].src)) + '" alt="" loading="lazy" data-act="zoom" data-src="' + drEsc(photos[0].src) + '" />'
            : '<div class="nophoto">' + drEsc(R('v35_nophoto')) + '</div>') +
          '<div class="srcname">' + drEsc(nm) + '<small>' + drEsc(String(c.phone || DEF_PHONE).replace(/[^0-9]/g, '')) + '</small></div></section>' +
        '<section class="mcol ai" aria-label="' + drEsc(L3('AI 분석', 'AI วิเคราะห์', 'AI read')) + '">' +
          '<div class="mh">🤖 ' + drEsc(L3('AI 분석', 'AI วิเคราะห์', 'AI read')) + ' <span class="st t">' + drEsc(c.aiRead ? R('v35_ai_done') : R('v35_ai_wait')) + '</span></div>' +
          '<div class="arow"><b>' + drEsc(R('v35_ph_name')) + '</b><span>' + drEsc(aiName) + '</span></div>' +
          '<div class="arow"><b>' + drEsc(R('v35_ph_tel')) + '</b><span>' + drEsc(aiPhone) + '</span></div>' +
          '<div class="arow"><b>' + drEsc(R('v35_ph_addr')) + '</b><span>' + drEsc(aiAddr || '-') + '</span></div>' +
          '<div class="arow"><b>' + drEsc(R('v35_ph_pay')) + '</b><span class="chips">' + v35PayChip(c) + '</span></div>' +
          (c.msg ? '<div class="arow"><b>' + drEsc(R('v35_ph_req')) + '</b><span>' + drEsc(String(c.msg)) + '</span></div>' : '') +
        '</section></div>' +
      '<div class="obtns v35-obtns">' +
        '<button type="button" class="obtn confirm" data-act="owner-ok" data-id="' + drEsc(c.id) + '">' + drEsc(R('own_ok_btn')) + '</button>' +
        '<button type="button" class="obtn edit" data-act="edit" data-id="' + drEsc(c.id) + '">' + drEsc(R('own_edit_btn')) + '</button>' +
        '<button type="button" class="obtn del' + (DEL[c.id] ? ' arm' : '') + '" data-act="del-item" data-id="' + drEsc(c.id) + '">' +
          (DEL[c.id] ? drEsc(R('del_arm')) : drEsc(R('own_del_btn'))) + '</button>' +
      '</div>' +
      (EDIT[c.id] ? drEditor(c) : '') +
      '</article>';
    return h;
  }
  function drRev35Html() {
    var cur = drOwnerDay(), today = todayStr();
    var list = drReview();
    var lbl = drVdLabel(cur);
    var head = '<div class="v35-subrow"><span class="big">' + drEsc((cur === today ? R('today') + ' ' : '') + lbl) + ' · <b>' + list.length + drEsc(R('arch_n')) + '</b></span></div>';
    if (!list.length) return head + '<div class="v35-packempty">' + drEsc(R('v35_reg_none').replace('{d}', lbl)) + '</div>';
    var h = head + '<div class="v35-ocrds">';
    list.forEach(function (c) { h += drRevCard35(c); });
    h += '</div>';
    return h;
  }

  /* ── ③ CS 확인 (v35) — 중요 CS 4종(오배송 · 환불 · 배송 연착 · 교환) · 선택한 날짜 것만(이월 0) ──
     · 일반 CS · 지난 날짜 건은 화면에 안 띄우고 보관함(데이터)에만 저장(삭제 0건) */
  var V35_CS_META = {
    wrong: { icon: '🚚', key: 'v35_cs_wrong' },
    refund: { icon: '💰', key: 'v35_cs_refund' },
    late: { icon: '🕒', key: 'v35_cs_late' },
    change: { icon: '🔁', key: 'v35_cs_change' }
  };
  function drCsCard35(c) {
    var k = drCsKind35(c);
    var meta = V35_CS_META[k] || V35_CS_META.wrong;
    var name = csxName(c);
    var sp = csxSplit(c);
    var amt = Number(c.amount);
    var d = drCsDay35(c);
    var metaTxt = drEsc(R('csx_plat')) + ' · ' + drEsc(drVdLabel(d)) + ((isFinite(amt) && amt > 0) ? ' · ' + drEsc(won(amt)) : '');
    var h = '<article class="cscard v35-cscard k-' + k + '" data-id="' + drEsc(c.id) + '" data-kind="' + k + '">' +
      '<div class="cs-head"><span class="cstype ' + k + '">' + meta.icon + ' ' + drEsc(R(meta.key)) + '</span>' +
        '<h3 class="cs-name' + (drHasThai(name) ? ' th' : '') + '">' + drEsc(name) + '</h3>' +
        '<span class="cs-time">' + drEsc(drWhen(c)) + '</span></div>' +
      '<div class="cs-meta">' + metaTxt + '</div>' +
      '<div class="cs-msg ' + k + '"><b>' + drEsc(sp.ko) + '</b>' + (sp.th ? '<small>' + drEsc(sp.th) + '</small>' : '') + '</div>' +
      '<div class="cs-act">' +
        '<button type="button" class="cs-done" data-act="cs-imp-done" data-id="' + drEsc(c.id) + '">' + drEsc(R('csx_btn_done')) + '</button>' +
        '<button type="button" class="cs-reply" data-act="v35msg" data-id="' + drEsc(c.id) + '">' + drEsc(R('v35_cs_msg')) + '</button>' +
      '</div></article>';
    return h;
  }
  function drCsV35Html() {
    var cur = drOwnerDay();
    var m = drCsKindN35(cur);
    var list = drCsImpList35(cur);
    var show = list.filter(function (c) { return !OCSF || drCsKind35(c) === OCSF; });
    show.sort(function (a, b) { return csxTs(a.csAt || a.addedAt) - csxTs(b.csAt || b.addedAt); });
    var lbl = drVdLabel(cur);
    function chip(f, lab, n, sw) {
      var on = (OCSF === f);
      return '<button type="button" class="fchip' + (on ? ' on' : '') + ((n === 0 && !on) ? ' zero' : '') + '" role="tab" aria-selected="' + (on ? 'true' : 'false') +
        '" data-act="ocs-f" data-f="' + f + '">' + (sw ? '<i class="sw ' + sw + '"></i>' : '') + drEsc(lab) + ' <b>' + n + '</b></button>';
    }
    var h = '<div class="v35-subrow"><span class="big">' + drEsc((cur === todayStr() ? R('today') + ' ' : '') + lbl) + ' · ' + R('v35_cs_imp').replace('{n}', String(m.all)) + '</span>' +
        '<span class="v35-roll">' + drEsc(R('v35_rollover')) + '</span></div>' +
      '<div class="fchips" role="tablist" aria-label="' + drEsc(R('ax_cs')) + '">' +
        '<div class="frow r3">' + chip('', R('p30_f_all'), m.all, '') + chip('wrong', R('v35_cs_wrong'), m.wrong, 'wrong') + chip('refund', R('v35_cs_refund'), m.refund, 'refund') + '</div>' +
        '<div class="frow r2">' + chip('late', R('v35_cs_late'), m.late, 'late') + chip('change', R('v35_cs_change'), m.change, 'change') + '</div>' +
      '</div>' +
      '<div class="cslist v35-cslist">';
    if (!show.length) h += '<div class="v35-csempty">' + drEsc(R('v35_cs_empty')) + '</div>';
    else show.forEach(function (c) { h += drCsCard35(c); });
    h += '</div>' +
      '<div class="csnote v35-csnote"><div class="n1">' + drEsc(R('v35_cs_note1')) + '</div><div class="n2">' + drEsc(R('v35_cs_note2')) + '</div></div>';
    return h;
  }
  /* (예전 v34 함수 — 다른 코드가 부를 때를 위해 남겨 둔다) */
  function drOwnCsCard(c) { return drCsCard35(c); }
  function drOwnerCsPane() { return drCsV35Html(); }

  /* ── v35 — 최근 30일 구매 이력 (킵 검색 · 발송요청 공용) ─────────────
     · 원천: dream-sales/sales · keep 문서 (읽기 전용 GET). 원본은 절대 지우지 않는다.
     · 30일이 지난 이력은 읽기 필터에서 빼 보여 주지 않는다 (보관 30일 · 자동 삭제 규칙). */
  function ksLoad(force) {
    if (KS.loading) return;
    if (!force && KS.ok && Date.now() - KS.at < 60000) return;
    var DDC = window.DDCloud;
    if (!DDC || typeof DDC.readShopColl !== 'function') { KS.err = true; try { drRefresh(); } catch (e) {} return; }
    KS.loading = true; KS.err = false;
    Promise.all([
      DDC.readShopColl('dream-sales', 'sales'),
      DDC.readShopColl('dream-sales', 'keep')
    ]).then(function (res) {
      KS.loading = false;
      if (!res || !res[0] || !res[1]) KS.err = true;
      else {
        var b = ksBuild(res[0], res[1], todayStr());
        KS.cust = b.cust; KS.byKey = b.byKey; KS.from = b.from; KS.at = Date.now(); KS.ok = true; KS.err = false;
      }
      try { drRefresh(); } catch (e2) {}
    }).catch(function () {
      KS.loading = false; KS.err = true;
      try { drRefresh(); } catch (e2) {}
    });
  }
  function ksBuild(salesDocs, keepDocs, today) {
    var from = drShift(today, -29);
    var rows = [], seen = {};
    function addRec(x) {
      if (!x || x.canceled) return;
      var amt = Number(x.amount) || 0, ref = Math.max(0, Number(x.refundAmount) || 0);
      var val = Math.max(0, amt - ref);
      if (amt && val <= 0) return;                        /* 전액 환불 줄은 제외 */
      var date = String(x.date || '').slice(0, 10);
      if (!/^\d{4}-\d{2}-\d{2}$/.test(date)) return;
      if (date < from || date > today) return;            /* 최근 30일만 (읽기 필터) */
      var id = String(x.id || x.saleId || '');
      if (id) { if (seen[id]) return; seen[id] = 1; }
      var fb = String(x.fb || '').trim(), tt = String(x.tt || '').trim();
      if (fb === '-') fb = '';
      if (tt === '-') tt = '';
      var key = fb ? ('fb:' + fb.toLowerCase()) : (tt ? ('tt:' + tt.toLowerCase()) : '');
      if (!key) return;
      rows.push({ key: key, fb: fb, tt: tt, date: date, no: (x.no === null || x.no === undefined) ? '' : String(x.no),
        amount: amt, val: val, paid: (x.paid === 'paid' || x.paid === true), id: id });
    }
    (salesDocs || []).forEach(function (d) {
      if (!d) return;
      var rec = null;
      if (typeof d.d === 'string') { try { rec = JSON.parse(d.d); } catch (e) { rec = null; } }
      if (!rec || typeof rec !== 'object') return;
      if (!rec.id) rec.id = d._id || '';
      if (!rec.date && d.date) rec.date = d.date;
      addRec(rec);
    });
    (keepDocs || []).forEach(function (d) {
      if (!d) return;
      var rec = null;
      if (typeof d.v === 'string') { try { rec = JSON.parse(d.v); } catch (e) { rec = null; } }
      else if (d.v && typeof d.v === 'object') rec = d.v;
      if (!rec) return;
      (rec.items || []).forEach(function (it) { addRec(Object.assign({}, it, { id: it.saleId || it.id || '' })); });
    });
    var map = {}, order = [];
    rows.forEach(function (r) {
      var c = map[r.key];
      if (!c) { c = map[r.key] = { key: r.key, fb: r.fb, tt: r.tt, rows: [], days: {}, dateList: [], n: 0, total: 0, last: '' }; order.push(r.key); }
      if (r.fb && !c.fb) c.fb = r.fb;
      if (r.tt && !c.tt) c.tt = r.tt;
      c.rows.push(r); c.n++; c.total += (r.val || r.amount);
      if (r.date > c.last) c.last = r.date;
      var g = c.days[r.date];
      if (!g) g = c.days[r.date] = { date: r.date, rows: [] };
      g.rows.push(r);
    });
    var cust = order.map(function (k) { return map[k]; });
    cust.forEach(function (c) {
      c.dateList = Object.keys(c.days).sort().reverse().map(function (d) {
        var g = c.days[d];
        g.rows.sort(function (a, b) { return (Number(a.no) || 0) - (Number(b.no) || 0); });
        return g;
      });
      c.name = c.fb || c.tt || '';
      c.hasTt = !!c.tt;
      c.src = c.hasTt ? R('p30_src_tt') : R('p30_src_fb');
      c.srcId = c.hasTt ? c.tt : c.fb;
    });
    cust.sort(function (a, b) { return a.last < b.last ? 1 : (a.last > b.last ? -1 : (b.n - a.n)); });
    return { cust: cust, byKey: map, from: from };
  }
  function ksHit(c, q) {
    var n = drFlat(q);
    if (!n) return true;
    return drFlat([c.fb, c.tt, c.name].join(' ')).indexOf(n) >= 0;
  }
  function ksAva(name) {
    var s = String(name || '').trim();
    return drEsc(s ? s.charAt(0) : '?');
  }
  function ksRowsHtml(c, onlyDate) {
    var h = '';
    var list = (c && c.dateList) ? c.dateList : [];
    if (onlyDate) list = list.filter(function (g) { return g.date === onlyDate; });
    list.forEach(function (g) {
      var all = g.rows.map(function (r) {
        return '#' + drEsc(r.no || '-') + ' ' + p30Won(r.val || r.amount) + drEsc(R('p30_won'));
      });
      /* 한 날짜에 3건 이상이면 앞 2건만 + 『외 N개』 (긴 목록으로 화면이 번지지 않게) */
      var parts = (all.length > 2) ? all.slice(0, 2) : all;
      var more = (all.length > 2) ? (' <small>' + drEsc(L3('외 ' + (all.length - 2) + '개', 'และอีก ' + (all.length - 2), '+' + (all.length - 2) + ' more')) + '</small>') : '';
      h += '<div class="krow"><span class="kdate">📅 ' + drEsc(drVdLabel(g.date)) + '</span>' +
        '<span class="kitem">' + parts.join(' <i>·</i> ') + more + (all.length > 1 ? ' <small>×' + all.length + '</small>' : '') + '</span></div>';
    });
    return h;
  }

  /* ── ④ 킵 검색 (v35 신규) — 보조 [킵] 버튼을 누를 때만 열린다 ──
     검색창 1개 + 고객별 『총 N회』 + 날짜별 구매 상품(주문번호·금액) 목록만 */
  function drKeepSearchHtml() {
    var h = '<div class="v35-subrow"><span class="big">' + drEsc(R('v35_keep_head')) + '</span>' +
      '<button type="button" class="v35-xbtn" data-act="v35aux" data-aux="">' + drEsc(R('v35_close')) + '</button></div>' +
      '<label class="searchbox v35-search"><span class="ico" aria-hidden="true">🔍</span>' +
      '<input id="dKSQ" type="search" autocomplete="off" spellcheck="false" enterkeyhint="search" value="' + drEsc(KSQ || '') + '" placeholder="' + drEsc(R('v35_search_ph')) + '" aria-label="' + drEsc(R('v35_search_ph')) + '" />' +
      '<button type="button" class="clear" data-act="v35ksclear" aria-label="clear">✕</button>' +
      '</label>' +
      '<div id="dKsRes">' + drKeepResHtml() + '</div>' +
      '<div class="v35-kfoot"><div class="f1">' + drEsc(R('v35_keep_foot1')) + '</div><div class="f2">' + drEsc(R('v35_keep_foot2')) + '</div></div>';
    return h;
  }
  function drKeepResHtml() {
    if (KS.err) return '<div class="v35-msg">' + drEsc(R('v35_ld_err')) + '</div>';
    if (!KS.ok) return '<div class="v35-msg">' + drEsc(R('v35_loading')) + '</div>';
    var q = String(KSQ || '').trim();
    if (!q) return '<div class="v35-hintline">' + drEsc(R('v35_keep_hint')) + '</div>';
    var hit = KS.cust.filter(function (c) { return ksHit(c, q); }).slice(0, 30);
    var h = '<div class="rescap"><span>' + drEsc(R('v35_res')) + '</span><span class="rt">' + drEsc(R('v35_ppl').replace('{n}', String(hit.length))) + '</span></div>';
    if (!hit.length) return h + '<div class="v35-packempty">' + drEsc(R('v35_none_res')) + '</div>';
    hit.forEach(function (c) {
      h += '<article class="kcard v35-kcard">' +
        '<div class="khead"><span class="kava' + (drHasThai(c.name) ? ' th' : '') + '" aria-hidden="true">' + ksAva(c.name) + '</span>' +
          '<div class="kwho"><h3 class="kname' + (drHasThai(c.name) ? ' th' : '') + '">' + drEsc(c.name) + '</h3>' +
          '<div class="ksub">' + drEsc(c.src) + ' · ' + drEsc(c.srcId) + '</div></div>' +
          '<span class="kcnt">' + drEsc(R('v35_times').replace('{n}', String(c.n))) + '</span></div>' +
        '<hr class="kdiv" />' +
        '<div class="khist">' + ksRowsHtml(c, '') + '</div>' +
        '</article>';
    });
    return h;
  }

  /* 검색어를 칠 때 — 입력칸은 그대로 두고 결과 본문만 다시 그린다 (커서 유지) */
  function drPaintKsRes() {
    var el = $('dKsRes');
    if (el) el.innerHTML = drKeepResHtml();
  }
  function drPaintShipRes() {
    var el = $('dShRes');
    if (el) el.innerHTML = drShipResHtml();
  }

  /* ── 🚚 발송요청 (v35 신규) — 주소를 화면에 절대 노출하지 않는다 ──
     고객별 구매정보(날짜 · 상품(주문번호·금액) · 횟수 · 입금상태)만 검색/확인
     (주소는 AI 송장 비교·검수용 내부 데이터로만 유지) */
  function v35ShipRows() {
    var cur = drOwnerDay();
    if (!P30.ok || P30.day !== cur) return null;
    var idx = p30Idx();
    return P30.groups.map(function (g) { return { g: g, st: p30StateOf(g, idx) }; })
      .filter(function (r) { return r.st.ship; });
  }
  function drShipReqHtml() {
    var h = '<div class="v35-subrow"><span class="big">' + drEsc(R('v35_ship_head')) + '</span>' +
      '<button type="button" class="v35-xbtn" data-act="v35aux" data-aux="">' + drEsc(R('v35_close')) + '</button></div>' +
      '<label class="searchbox v35-search"><span class="ico" aria-hidden="true">🔍</span>' +
      '<input id="dSHQ" type="search" autocomplete="off" spellcheck="false" enterkeyhint="search" value="' + drEsc(SHQ || '') + '" placeholder="' + drEsc(R('v35_search_ph')) + '" aria-label="' + drEsc(R('v35_search_ph')) + '" />' +
      '<button type="button" class="clear" data-act="v35shclear" aria-label="clear">✕</button>' +
      '</label>' +
      '<div id="dShRes">' + drShipResHtml() + '</div>' +
      '<div class="v35-kfoot"><div class="f1">' + drEsc(R('v35_ship_note')) + '</div></div>';
    return h;
  }
  function drShipResHtml() {
    var cur = drOwnerDay();
    if (P30.err) return '<div class="v35-msg">' + drEsc(R('v35_ld_err')) + '</div>';
    if (!P30.ok || P30.day !== cur) return '<div class="v35-msg">' + drEsc(R('v35_loading')) + '</div>';
    var rows = v35ShipRows() || [];
    var q = String(SHQ || '').trim();
    var hit = rows.filter(function (r) {
      if (!q) return true;
      var g = r.g;
      return drFlat([g.fb, g.tt].join(' ')).indexOf(drFlat(q)) >= 0;
    });
    var h = '<div class="rescap"><span>' + drEsc(R('v35_res')) + '</span><span class="rt">' + drEsc(R('v35_ppl').replace('{n}', String(hit.length))) + '</span></div>';
    if (!hit.length) return h + '<div class="v35-packempty">' + drEsc(R('v35_ship_empty').replace('{d}', drVdLabel(cur))) + '</div>';
    hit.forEach(function (r) {
      var g = r.g;
      var nm = (g.fb && g.fb !== '-') ? g.fb : ((g.tt && g.tt !== '-') ? g.tt : R('no_name'));
      var hasTt = !!(g.tt && g.tt !== '-');
      var k = KS.byKey ? KS.byKey[g.key] : null;
      var n = k ? k.n : g.items.length;
      var krows = '';
      if (k) krows = ksRowsHtml(k, '');
      else {
        var parts = g.items.map(function (x) { return '#' + drEsc(x.no || '-') + ' ' + p30Won(x.amount) + drEsc(R('p30_won')); });
        krows = '<div class="krow"><span class="kdate">📅 ' + drEsc(drVdLabel(cur)) + '</span><span class="kitem">' + parts.join(' <i>·</i> ') + '</span></div>';
      }
      var pay = r.st.pay ? '<span class="v35-pay ok">' + drEsc(R('p30_pay_on')) + '</span>'
        : '<span class="v35-pay need">' + drEsc(R('p30_pay_off')) + '</span>';
      h += '<article class="kcard v35-kcard v35-srcard" data-key="' + drEsc(g.key) + '">' +
        '<div class="khead"><span class="kava' + (drHasThai(nm) ? ' th' : '') + '" aria-hidden="true">' + ksAva(nm) + '</span>' +
          '<div class="kwho"><h3 class="kname' + (drHasThai(nm) ? ' th' : '') + '">' + drEsc(nm) + '</h3>' +
          '<div class="ksub">' + (hasTt ? (R('p30_src_tt') + ' · ' + drEsc(g.tt)) : (R('p30_src_fb') + ' · ' + drEsc(g.fb))) + '</div></div>' +
          '<span class="kcnt">' + drEsc(R('v35_times').replace('{n}', String(n))) + '</span></div>' +
        '<div class="v35-payrow">' + pay + '<span class="v35-dpill">📅 ' + drEsc(drVdLabel(cur)) + '</span></div>' +
        '<hr class="kdiv" />' +
        '<div class="khist">' + krows + '</div>' +
        '</article>';
    });
    return h;
  }

  /* ── ⑤ 직원 모드 허브 (v35 · 승인 시안 05) ─────────────────────
     큰 버튼 3개 세로(① 아침포장 · ② CS · ③ 택배입력) + 작은 보조 3개(킵 · 발송요청 · 보관함) + 그날 요약 */
  function v35StaffSub(title) {
    return '<div class="v35-subrow"><span class="big">' + drEsc(title) + '</span>' +
      '<span class="rt"><button type="button" class="v35-xbtn" data-act="staffgo" data-go="hub">' + drEsc(R('v35_close')) + '</button></span></div>';
  }
  function drStaffHubHtml() {
    var cur = drOwnerDay(), today = todayStr();
    var pk = (P30.ok && P30.own && P30.day === cur) ? P30.groups.length : -1;
    var cn = 0;
    try { cn = drCsKindN35(cur).all; } catch (e) { cn = 0; }
    var totItems = 0, totAmt = 0;
    if (pk > 0 && P30.ok && P30.day === cur) P30.groups.forEach(function (g) { totItems += g.items.length; totAmt += g.total; });
    var pn = pk < 0 ? '…' : String(pk);
    var lbl = drVdLabel(cur);
    var h = '<nav class="bigs v35-bigs" aria-label="' + drEsc(L3('직원 메뉴', 'เมนูพนักงาน', 'Staff menu')) + '">' +
      '<button type="button" class="big" data-act="staffgo" data-go="pack">' +
        '<i class="bnum">1</i><span class="bmain"><span class="bt">' + R('v35_hub_pack') + '</span>' +
        '<span class="bs">' + drEsc(R('v35_hub_pack_s').replace('{n}', pn)) + '</span></span>' +
        '<span class="bcnt">' + drEsc(R('v35_hub_n').replace('{n}', pn)) + '</span><span class="chev">›</span></button>' +
      '<button type="button" class="big" data-act="staffgo" data-go="cs">' +
        '<i class="bnum">2</i><span class="bmain"><span class="bt">' + R('v35_hub_cs') + '</span>' +
        '<span class="bs">' + drEsc(R('v35_hub_cs_s').replace('{n}', String(cn))) + '</span></span>' +
        '<span class="bcnt' + (cn ? ' hot' : '') + '">' + (cn ? '<i class="rd"></i>' : '') + drEsc(R('v35_hub_cs_n').replace('{n}', String(cn))) + '</span><span class="chev">›</span></button>' +
      '<button type="button" class="big" data-act="staffgo" data-go="input">' +
        '<i class="bnum">3</i><span class="bmain"><span class="bt">' + R('v35_hub_input') + '</span>' +
        '<span class="bs">' + drEsc(R('v35_hub_input_s')) + '</span></span><span class="chev">›</span></button>' +
      '</nav>' +
      '<nav class="aux v35-aux" aria-label="' + drEsc(L3('보조 기능', 'เมนูเสริม', 'More')) + '">' + drAuxButtons('staff') + '</nav>' +
      '<div class="today v35-today"><div class="th1">' + drEsc((cur === today ? R('today') + ' ' : '') + lbl + ' · ' + L3('이 날짜 것만', 'เฉพาะวันนี้', 'this date only')) + '</div>' +
      '<div class="th2">' + R('v35_sum').replace('{n}', String(pk < 0 ? 0 : pk)).replace('{m}', String(totItems)).replace('{w}', p30Won(totAmt)) + '</div></div>';
    return h;
  }
  /* (예전 v34 함수 이름 — 남겨 둔다) */
  function drOwnerSegs() { return ''; }
  function drOwnerDayRow() { return ''; }

  /* 🤖 AI 테스트 탭 날짜 줄 — 선택한 날짜와 AI 자료 날짜를 맞춘다 */
  function drAiDayHtml() {
    var curDay = drOwnerDay(), today = todayStr();
    var ad = String(window.__ddAiDate || '');
    var h = '<div class="d-aiday-row"><b>📅 ' + drEsc(drDayLabel(curDay)) + '</b>';
    if (!ad) {
      h += '<span class="d-aiday-note">' + drEsc(R('p30_loading')) + '</span>';
    } else if (ad === curDay) {
      h += '<span class="d-aiday-note ok">' + drEsc(R('ai_day_src').replace('{a}', drVdLabel(ad))) + '</span>';
    } else {
      h += '<span class="d-aiday-note warn">' + drEsc(R('ai_day_none').replace('{d}', drVdLabel(curDay)).replace('{a}', drVdLabel(ad))) + '</span>' +
        '<button type="button" class="d-aiday-go" data-act="ai-go-date" data-day="' + drEsc(ad) + '">📅 ' + drEsc(R('ai_day_go')) + '</button>';
    }
    return h + '</div>';
  }

  function drOwnerBody() {
    /* v35 — 3축(① 택배포장 · ② 사장주소확인 · ③ CS 확인) + 보조 작은 버튼(킵 · 발송요청 · 보관함 · AI) */
    return '<nav class="d-modes d-axes v35-axes" id="dModes" aria-label="' + drEsc(L3('사장 메뉴', 'เมนูเจ้าของ', 'Owner menu')) + '">' + drOwnerAxes() + '</nav>' +
      '<nav class="aux v35-aux" id="dAux" aria-label="' + drEsc(L3('보조 기능', 'เมนูเสริม', 'More')) + '">' + drAuxButtons('owner') + '</nav>' +
      '<div id="dUndoWrap">' + drUndoBar() + '</div>' +
      '<div id="dOwnerMain"></div>' +
      '<div id="dAiDay" class="d-aiday" hidden></div>' +
      '<div class="d-aihost" id="dAiHost" hidden></div>';
  }

  /* 사장 화면 내용 채우기 (v35 — 날짜별 초단순 · 보조 화면은 AUX) */
  function drPaintOwner() {
    var root = $('ddRole');
    if (!root) return;
    var ax = $('dModes'); if (ax) ax.innerHTML = drOwnerAxes();
    var aux = $('dAux'); if (aux) aux.innerHTML = drAuxButtons('owner');
    var main = $('dOwnerMain'), host = $('dAiHost'), aid = $('dAiDay');
    var aiMode = (OVIEW === 'ai' && !AUX);
    if (main) {
      main.hidden = aiMode;
      if (aiMode) main.innerHTML = '';
      else if (AUX === 'keep') main.innerHTML = drKeepSearchHtml();
      else if (AUX === 'ship') main.innerHTML = drShipReqHtml();
      else if (OVIEW === 'cs') main.innerHTML = drCsV35Html();
      else if (OVIEW === 'work') main.innerHTML = drRev35Html();
      else main.innerHTML = v40OwnerPackHtml();
    }
    if (host) {
      host.hidden = !aiMode;
      if (aiMode) drMountAi();
      else drUnmountAi();
    }
    if (aid) {
      aid.hidden = !aiMode;
      aid.innerHTML = aiMode ? drAiDayHtml() : '';
    }
    /* 복구 줄은 내용을 다 그린 뒤에 (카드가 아직 화면에 있으면 숨김) */
    var uw = $('dUndoWrap'); if (uw) uw.innerHTML = drUndoBar();
  }

  /* 🤖 AI 테스트 날짜 줄만 다시 (extra.js 가 자료 날짜를 알려 줄 때) */
  window.__ddAiDayRefresh = function () {
    try {
      if (ROLE !== 'owner' || OVIEW !== 'ai') return;
      var aid = $('dAiDay');
      if (aid) aid.innerHTML = drAiDayHtml();
      drMountAi();
      var ax = $('dModes'); if (ax) ax.innerHTML = drOwnerAxes();
    } catch (e) {}
  };

  function drReviewBoard() {
    var list = drReview();
    var okN = drShip().length;
    var h = '<section class="d-board">' +
      '<div class="d-sec-h"><b>' + R('sec_review') + '</b><i>' + list.length + R('people') + '</i>' +
      '<span class="r">' + R('sec_right') + '</span>' +
      '<button type="button" class="d-savebtn" data-act="arch-confirmed"' + (okN ? '' : ' disabled') + '>' +
      R('arch_savebtn') + '<b>' + okN + '</b></button></div>' +
      drQInput('rev') +
      '<div id="dLbody_rev">' + drRevBody() + '</div>' +
      '</section>';
    return h;
  }
  function drRevBody() {
    var list = drHitList(drReview(), Q.rev || '');
    if (!list.length) {
      return '<div class="d-empty">' +
        (Q.rev ? R('q_none') : L3('확인할 새 건이 없어요', 'ยังไม่มีรายการใหม่ให้ตรวจ', 'Nothing new to check')) +
        '</div>';
    }
    var h = '';
    list.forEach(function (c) { h += drOrdCard(c); });
    return h;
  }

  /* ═══════════════════════════════════════════════════════════════════
     v25 (2026-12-18 · 지원님 #24203) — 사장님(3535) 보드 카드 통일
     "이렇게 합배송 보류 대신 복구 삭제만 있으면 됨 / 모든 칸이 주소 원본 ai 분석으로"
     · 사장 화면의 **모든 보드 카드**(👀 사장 확인 · 📦 킵 요청 · 🚚 발송 요청 · 💰 입금 · 💬 CS)가
       v24 👀 사장 확인 카드와 같은 모양이다 — 콤팩트 머리 + 📄 원본 · 🤖 AI 분석 2칸.
     · 📦 합배송 보류 버튼은 사장 화면에서 없앤다. 카드 아래 두 줄로 정리:
         1줄 [그 보드의 처리 버튼 | ✏️ 수정] · 2줄 [↩️ 복구 | 🗑️ 삭제]
     · 직원(1515) 카드는 v22 그대로 — drCard 가 role 을 보고 옛 카드를 그린다.
     ═══════════════════════════════════════════════════════════════════ */

  /* ↩️ 복구 — 방금 지운 건 되살리기 / 방금 바꾼 상태(확인 처리 · 킵 해제 · 입금) 되돌리기
     · UNDO[id] = { act, at, prev, name } — 값을 바꾸기 **직전** 값을 담아 둔다.
     · 삭제는 문서를 지우지 않고 fbcs_hidden 에만 넣으므로, 목록에서 빼면 그대로 살아난다. */
  function drHidden() {
    try {
      var h = JSON.parse(localStorage.getItem('fbcs_hidden') || '[]');
      return Array.isArray(h) ? h : [];
    } catch (e) { return []; }
  }
  /* v26 (2026-12-20) — fbcs_hidden 저장은 반드시 lsSet 경유(기기 저장 + Firestore kv/fbcs_hidden).
     예전 v22~v25 는 role.js 안에서 localStorage.setItem 을 직접 불러 서버로 안 올라갔다
     (12-19 오전 지운 7건이 다른 기기에 그대로 남아 있던 원인). */
  function drSetHidden(hid) {
    var raw = JSON.stringify(hid);
    try {
      if (typeof lsSet === 'function') lsSet('fbcs_hidden', raw);
      else localStorage.setItem('fbcs_hidden', raw);
    } catch (e) {}
  }
  function drSnap(c, act, fields) {
    if (!c || !c.id) return;
    var prev = {};
    fields.forEach(function (f) { prev[f] = (c[f] === undefined ? null : c[f]); });
    UNDO[c.id] = { act: act, at: Date.now(), prev: prev, name: String(c.name || c.fb || '').trim() };
    UNDEL = UNDEL.filter(function (x) { return x !== c.id; });
  }
  function drHasUndo(id) { return !!UNDO[id]; }
  function drUndo(id) {
    var u = UNDO[id];
    if (!u) { toast(R('undo_none')); return; }
    if (u.del) {                       /* 🗑️ 삭제 되돌리기 — 숨김 목록에서 빼면 보드에 다시 올라온다 */
      var hid = drHidden(), i = hid.indexOf(id);
      if (i >= 0) hid.splice(i, 1);
      drSetHidden(hid);            /* v26 — lsSet 경유(서버 동기화) */
      UNDEL = UNDEL.filter(function (x) { return x !== id; });
      delete UNDO[id];
      try { renderAll(); } catch (e) { drRefresh(); }
      toast(R('undo_del_ok'));
      return;
    }
    var c = drFind(id);
    if (!c) { delete UNDO[id]; toast(R('undo_none')); return; }
    var prev = u.prev;
    delete UNDO[id];
    UNDEL = UNDEL.filter(function (x) { return x !== id; });
    drSave(c.id, prev);
    toast(R('undo_ok'));
  }
  /* 위쪽 복구 줄 — 방금 처리한 건이 목록에서 사라졌을 때(=지운 건 · 입금 확인한 건 · 다른 보드로 넘어간 건)
     보드 위 한 줄로 『방금 … 한 {이름} · ↩️ 복구』를 띄운다. 카드가 화면에 보이면 카드 안 ↩️ 복구로 충분하다. */
  function drRecentUndo() {
    var best = null;
    Object.keys(UNDO).forEach(function (id) {
      var u = UNDO[id];
      if (!u) return;
      if (!best || (u.at || 0) > (best.at || 0)) {
        best = { id: id, at: u.at || 0, act: u.act || '', del: !!u.del, name: u.name || '' };
      }
    });
    return best;
  }
  function drUndoBar() {
    var r = drRecentUndo();
    if (!r) return '';
    if (!r.del) {
      var vis = null;
      try { vis = document.querySelector('#ddRole [data-id="' + r.id + '"]'); } catch (e) { vis = null; }
      if (vis) return '';            /* 카드가 화면에 보이면 카드 안 ↩️ 복구로 되돌린다 */
    }
    var label = R(r.del ? 'undo_del_t' : (r.act === 'pay' ? 'undo_pay_t' : (r.act === 'keep' ? 'undo_keep_t' : (r.act === 'hold' ? 'undo_hold_t' : 'undo_ok_t'))));
    return '<div class="d-undo" id="dUndo"><span class="t">' + label + ' <b>' + drEsc(r.name) + '</b></span>' +
      '<button type="button" class="u" data-act="undo-one" data-id="' + drEsc(r.id) + '">' + R('undo_del_btn') + '</button></div>';
  }

  /* 📄 원본 · 🤖 AI 분석 — 펼친 내용 (원본 사진 + 원문 | AI 분석 이름·전화·우편번호·주소·입금) */
  function drOwnExp(c, kind) {
    var photos = drPhotos(c).filter(function (p) { return p.kind === 'addr' || p.kind === 'cs'; });
    if (!photos.length) photos = drPhotos(c);
    var raw = String(c.sheetRaw || c.raw || '').trim();
    var h = '<div class="a-exp d-pair">' +
      '<div class="a-col a-orig"><div class="a-ch">' + R('arch_orig') + '</div>';
    if (photos.length) {
      h += '<img class="a-photo" src="' + drEsc(thumbOf(c, photos[0].src)) + '" alt="' + drEsc(R('p_src')) +
        '" loading="lazy" data-act="zoom" data-src="' + drEsc(photos[0].src) + '" />';
    } else {
      h += '<div class="a-nophoto">' + L3('주소 사진 없음', 'ไม่มีรูปที่อยู่', 'No address photo') + '</div>';
    }
    h += raw
      ? '<p class="a-raw d-quote">' + drEsc(raw) + '</p>'
      : '<p class="a-raw none d-quote">' + L3('(올린 글이 없어요)', '(ไม่มีข้อความ)', '(no text)') + '</p>';
    h += '</div><div class="a-col a-ai"><div class="a-ch">' + R('arch_ai') +
      (c.aiRead ? '<i class="ok">' + R('arch_ai_done') + '</i>' : '') + '</div><dl class="d-kv">' +
      '<dt>' + L3('이름', 'ชื่อ', 'Name') + '</dt><dd>' + drEsc(String(c.name || c.fb || '-')) + '</dd>' +
      '<dt>' + L3('전화', 'เบอร์', 'Phone') + '</dt><dd>' + drEsc(String(c.phone || DEF_PHONE)) + '</dd>' +
      '<dt>' + R('k_addr') + '</dt><dd>' + drAddrCell(c) + '</dd>' +
      '<dt>' + R('k_pay') + '</dt><dd>' + drPayCell(c) + '</dd>' +
      (kind === 'ship' ? '<dt>' + R('k_read') + '</dt><dd>' + drReadCell(c) + '</dd>' : '') +
      (c.msg ? '<dt>' + R('f_msg') + '</dt><dd>' + drEsc(String(c.msg)) + '</dd>' : '') +
      '</dl></div></div>';
    return h;
  }

  /* 카드 아래 버튼 — 보드 성격에 맞는 처리 버튼 + ✏️ 수정 / ↩️ 복구 + 🗑️ 삭제 */
  function drOwnActs(c, kind) {
    var id = drEsc(c.id);
    var edit = '<button type="button" class="mini edit" data-act="edit" data-id="' + id + '">' + R('a_edit') + '</button>';
    var can = drHasUndo(c.id);
    var undo = '<button type="button" class="mini undo' + (can ? '' : ' off') + '" data-act="undo" data-id="' + id +
      '" data-off="' + (can ? '0' : '1') + '" title="' + drEsc(can ? R('a_undo') : R('undo_off')) + '">' + R('a_undo') + '</button>';
    var del = '<button type="button" class="mini del' + (DEL[c.id] ? ' arm' : '') + '" data-act="del-item" data-id="' + id + '">' +
      (DEL[c.id] ? R('del_arm') : R('a_del')) + '</button>';

    /* 💰 입금 — 처리 버튼이 둘(입금 확인 / 미입금)이라 세 칸짜리 줄을 쓴다 */
    if (kind === 'pay') {
      return '<div class="d-acts own-acts">' +
        '<div class="oa-row">' +
          '<button type="button" class="mini on-pay' + (c.paid === true ? ' act' : '') + '" data-act="paid-on" data-id="' + id + '">✅ ' + R('v_paid') + '</button>' +
          '<button type="button" class="mini on-nopay' + (c.paid === false ? ' act' : '') + '" data-act="paid-off" data-id="' + id + '">' + R('v_unpaid') + '</button>' +
        '</div>' +
        '<div class="oa-row three">' + edit + undo + del + '</div></div>';
    }
    /* 💬 CS — 답장 대화용이라 처리(단계) 버튼만. 삭제·복구는 CS 문서에 없다 */
    if (kind === 'cs') {
      if (c.cs === 'done') return '';
      return '<div class="d-acts own-acts"><div class="oa-row">' +
        '<button type="button" class="ok" data-act="cs-adv" data-id="' + id + '">' +
        (c.cs === 'doing' ? L3('✅ 문제 해결', '✅ แก้แล้ว', '✅ Mark solved')
          : L3('🟡 처리중으로', '🟡 กำลังทำ', '🟡 In progress')) + '</button></div></div>';
    }

    var h = '<div class="d-acts own-acts"><div class="oa-row">';
    if (kind === 'rev') {
      h += '<button type="button" class="ok" data-act="owner-ok" data-id="' + id + '">' + R('rev_ok_btn') + '</button>' + edit;
    } else if (kind === 'keep') {
      h += '<button type="button" class="ok" data-act="keep-off" data-id="' + id + '">' + R('btn_unkeep') + '</button>' + edit;
    } else if (drOwnerOk(c)) {   /* 🚚 발송 요청 — 사장 확인을 마친 건은 고치거나 지운다 */
      h += '<button type="button" class="ok edit-only" data-act="edit" data-id="' + id + '">' + R('a_edit') + '</button>';
    } else {                     /* 🚚 발송 요청 — 아직 확인 전이면 그 자리에서 확인 처리 */
      h += '<button type="button" class="ok" data-act="owner-ok" data-id="' + id + '">' + R('rev_ok_btn') + '</button>' + edit;
    }
    h += '</div><div class="oa-row">' + undo + del + '</div></div>';
    return h;
  }

  /* ── v34 — 사장주소확인 카드 (지원님 확정 시안 01 그대로) ───────────────
     머리(이름 · 태국어 별명 · 시각 / 전화 · 우편번호 / 주소) → 경고 배지 →
     📄 원본 사진 | 🤖 AI 분석 나란히 → 큼직한 4버튼(✅ 확인 처리 · ⏸ 보류 · ✏️ 수정 · 🗑️ 삭제)
     · 원본·AI 분석은 기본 펼침, a-tog 로 접기/펼치기. */
  function drRevPair(c) {
    var photos = drPhotos(c).filter(function (p) { return p.kind === 'addr' || p.kind === 'cs'; });
    if (!photos.length) photos = drPhotos(c);
    var raw = String(c.sheetRaw || c.raw || '').trim();
    var h = '<div class="a-exp d-pair v34-pair">' +
      '<div class="a-col a-orig"><div class="a-ch">' + R('arch_orig') + '<i class="side">' + drEsc(R('p_side_src')) + '</i></div>';
    if (photos.length) {
      h += '<img class="a-photo" src="' + drEsc(thumbOf(c, photos[0].src)) + '" alt="' + drEsc(R('p_src')) +
        '" loading="lazy" data-act="zoom" data-src="' + drEsc(photos[0].src) + '" />';
    } else {
      h += '<div class="a-nophoto">' + L3('주소 사진 없음', 'ไม่มีรูปที่อยู่', 'No address photo') + '</div>';
    }
    h += '<div class="v34-src-name">' + drEsc(String(c.name || c.fb || R('no_name')).trim()) +
      '<small>' + drEsc(String(c.phone || DEF_PHONE).replace(/[^0-9]/g, '')) + '</small></div>';
    if (raw) h += '<p class="a-raw d-quote">' + drEsc(raw) + '</p>';
    h += '</div><div class="a-col a-ai"><div class="a-ch">' + R('arch_ai') +
      (c.aiRead ? '<i class="ok">' + R('arch_ai_done') + '</i>' : '') + '</div><dl class="d-kv">' +
      '<dt>' + L3('이름', 'ชื่อ', 'Name') + '</dt><dd>' + drEsc(String(c.name || c.fb || '-')) + '</dd>' +
      '<dt>' + L3('전화', 'เบอร์', 'Phone') + '</dt><dd>' + drEsc(String(c.phone || DEF_PHONE)) + '</dd>' +
      '<dt>' + R('k_addr') + '</dt><dd>' + drAddrCell(c) + '</dd>' +
      '<dt>' + R('k_pay') + '</dt><dd>' + drPayCell(c) + '</dd>' +
      (c.msg ? '<dt>' + R('f_msg') + '</dt><dd>' + drEsc(String(c.msg)) + '</dd>' : '') +
      '</dl></div></div>';
    return h;
  }
  function drRevCardV34(c) {
    var key = 'card:rev:' + c.id;
    var op = (AOPEN[key] === undefined) ? true : !!AOPEN[key];   /* v34 — 기본 펼침(원본 | AI 분석 나란히) */
    var nm = String(c.name || c.fb || '').trim() || R('no_name');
    var fb = String(c.fb || '').trim();
    var addr = String(c.address || '').trim();
    var bd = drBadgeHtml(c, 'rev') || '';
    var ex = '';
    if (c.paid === false) ex += '<span class="d-badge warn">⚠️ ' + drEsc(R('v_unpaid') + (c.amount ? ' ' + won(c.amount) : '')) + '</span>';
    if (addr && !ddHasRoad(addr)) ex += '<span class="d-badge warn">' + drEsc(L3('도로명없음', 'ไม่มีถนน', 'jibun only')) + '</span>';
    var badges = (bd || ex) ? '<div class="rev-bd">' + bd + ex + '</div>' : '';
    var h = '<article class="d-ord d-revcard d-owncard v34-rev' + (op ? ' open' : '') + '" data-id="' + drEsc(c.id) + '" data-kind="rev">' +
      '<div class="a-top d-ord-top">' +
        '<div class="r1"><b>' + drEsc(nm) + '</b>' +
          (fb && fb !== nm ? '<em>' + drEsc(fb) + '</em>' : '') +
          '<span class="t">' + drEsc(drWhen(c)) + '</span></div>' +
        '<div class="r2">' + drEsc(String(c.phone || DEF_PHONE)) + (c.zip ? ' · ' + drEsc(String(c.zip)) : '') + '</div>' +
        '<div class="r3">' + drEsc(addr || R('no_addr')) + '</div>' +
      '</div>' +
      badges +
      '<button type="button" class="a-tog" data-act="owopen" data-kind="rev" data-id="' + drEsc(c.id) + '" aria-expanded="' + (op ? 'true' : 'false') + '">' +
        '<span>' + R('arch_orig_ai') + '</span><i>' + (op ? R('arch_hide') : R('arch_view')) + '</i></button>' +
      (op ? drRevPair(c) : '') +
      '<div class="v34-btns">' +
        '<button type="button" class="v34b confirm" data-act="owner-ok" data-id="' + drEsc(c.id) + '">' + drEsc(R('own_ok_btn')) + '</button>' +
        '<button type="button" class="v34b hold" data-act="own-hold" data-id="' + drEsc(c.id) + '">' + drEsc(R('own_hold_btn')) + '</button>' +
        '<button type="button" class="v34b edit" data-act="edit" data-id="' + drEsc(c.id) + '">' + drEsc(R('own_edit_btn')) + '</button>' +
        '<button type="button" class="v34b del' + (DEL[c.id] ? ' arm' : '') + '" data-act="del-item" data-id="' + drEsc(c.id) + '">' +
          (DEL[c.id] ? drEsc(R('del_arm')) : drEsc(R('own_del_btn'))) + '</button>' +
      '</div>' +
      (EDIT[c.id] ? drEditor(c) : '') +
      '</article>';
    return h;
  }

  /* 사장님 보드 카드 하나 — 모든 보드가 이 함수를 쓴다 (v25) */
  function drOwnCard(c, kind) {
    if (kind === 'rev') return drRevCardV34(c);    /* v34 — 사장주소확인 카드(확정 시안 01) */
    var key = 'card:' + kind + ':' + c.id;
    var op = !!AOPEN[key];
    var nm = String(c.name || c.fb || '').trim() || R('no_name');
    var fb = String(c.fb || '').trim();
    var addr = String(c.address || '').trim();
    var noRoad = (addr && !ddHasRoad(addr))
      ? '<span class="d-badge warn">' + L3('도로명없음', 'ไม่มีถนน', 'jibun only') + '</span>' : '';
    var bd = drBadgeHtml(c, kind) || '';
    if (kind === 'keep') {                        /* 📦 킵 요청 — 며칠째 묶여 있는지 */
      bd = '<span class="d-badge">' + drEsc(drDays(c) + R('day_n')) + '</span>' + bd;
    }
    if (kind === 'cs') {                          /* 💬 CS — 답장 단계 (+ v27 보류) */
      var stg = R(c.cs === 'done' ? 'cs_done' : (c.cs === 'doing' ? 'cs_doing' : 'cs_todo'));
      bd = '<span class="d-badge warn">' + drEsc(stg) + '</span>' + bd;
      if (!!c.csHold && c.cs !== 'done') {
        bd = '<span class="d-badge wait">' + drEsc(R('csx_b_hold')) + '</span>' + bd;
      }
    }
    if (noRoad) {
      bd = bd ? bd.replace('<div class="d-badges">', '<div class="d-badges">' + noRoad)
              : '<div class="d-badges">' + noRoad + '</div>';
    }
    var badges = bd ? '<div class="rev-bd">' + bd + '</div>' : '';

    var h = '<article class="d-ord d-revcard d-owncard' + (op ? ' open' : '') + '" data-id="' + drEsc(c.id) +
      '" data-kind="' + kind + '">' +
      '<div class="a-top d-ord-top">' +
        '<div class="r1"><b>' + drEsc(nm) + '</b>' +
          (fb ? '<em>' + drEsc(fb) + '</em>' : '') +
          '<span class="t">' + drEsc(drWhen(c)) + '</span></div>' +
        '<div class="r2">' + drEsc(String(c.phone || DEF_PHONE)) + (c.zip ? ' · ' + drEsc(String(c.zip)) : '') + '</div>' +
        '<div class="r3">' + drEsc(addr || R('no_addr')) + '</div>' +
      '</div>' +
      badges +
      '<button type="button" class="a-tog" data-act="owopen" data-kind="' + kind + '" data-id="' + drEsc(c.id) +
        '" aria-expanded="' + (op ? 'true' : 'false') + '">' +
        '<span>' + R('arch_orig_ai') + '</span>' +
        '<i>' + (op ? R('arch_hide') : R('arch_view')) + '</i></button>' +
      (op ? drOwnExp(c, kind) : '') +
      (kind === 'pay'
        ? '<div class="d-amount own-amt"><span class="lb">' + R('k_pay') + '</span>' +
          '<input type="number" inputmode="numeric" min="0" step="1000" data-pay="' + drEsc(c.id) + '" placeholder="' +
          R('amount_ph') + '" value="' +
          (c.amount === null || c.amount === undefined || c.amount === '' ? '' : drEsc(String(c.amount))) + '" /></div>'
        : '') +
      drOwnActs(c, kind) +
      (EDIT[c.id] ? drEditor(c) : '') +
      '</article>';
    return h;
  }

  /* 👀 사장 확인 카드 — v24 모양 그대로 (v25 부터 drOwnCard('rev') 가 그린다) */
  function drOrdCard(c) { return drOwnCard(c, 'rev'); }

  function drEditor(c) {
    var v = EDIT[c.id] || {};
    function fld(f, label, value) {
      return '<label>' + label + '<input type="text" data-f="' + f + '" data-id="' + drEsc(c.id) + '" value="' +
        drEsc(value || '') + '" /></label>';
    }
    function area(f, label, value) {
      return '<label>' + label + '<textarea data-f="' + f + '" data-id="' + drEsc(c.id) + '">' +
        drEsc(value || '') + '</textarea></label>';
    }
    return '<div class="d-ed">' +
      fld('name', R('ed_name'), v.name) +
      fld('address', R('ed_addr'), v.address) +
      '<div class="d-ed-row">' + fld('zip', R('ed_zip'), v.zip) + fld('phone', R('ed_phone'), v.phone) + '</div>' +
      area('msg', R('ed_msg'), v.msg) +
      '<div class="d-ed-row"><button type="button" class="d-ghost" data-act="juso" data-id="' + drEsc(c.id) + '">' + R('e_juso') + '</button>' +
      '<button type="button" class="d-ghost" data-act="juso-apply" data-id="' + drEsc(c.id) + '">' + R('e_apply') + '</button></div>' +
      '<div class="d-ed-row"><button type="button" class="d-ghost" data-act="ai" data-id="' + drEsc(c.id) + '">' + R(c.aiRead ? 'e_ai_again' : 'e_ai') + '</button>' +
      '<span style="font-size:10px;font-weight:700;color:var(--sub);align-self:center">' + R('e_ai_sub') + '</span></div>' +
      '<label>' + R('e_paste_ph') + '<input type="text" data-f="juso" data-id="' + drEsc(c.id) + '" value="" placeholder="' + drEsc(R('e_paste_ph')) + '" /></label>' +
      '<div class="d-ed-btns"><button type="button" class="save" data-act="edit-save" data-id="' + drEsc(c.id) + '">' + R('e_save') + '</button>' +
      '<button type="button" class="cancel" data-act="edit-cancel" data-id="' + drEsc(c.id) + '">' + R('e_cancel') + '</button></div>' +
      '</div>';
  }

  /* 사장 서브 탭: CS · 입금 · 보관함 */
  function drSubPane(sub) {
    var h = '<div class="d-sub-h"><b>' + (sub === 'cs' ? R('s_cs') : sub === 'pay' ? R('s_pay') : R('s_arch')) + '</b>' +
      '<button type="button" class="back" data-act="back">' + R('back') + '</button></div><div class="d-board">';
    if (sub === 'cs') {
      var list = csRecords();
      if (!list.length) h += '<div class="d-empty">' + R('empty_cs') + '</div>';
      /* v25 — 사장님 CS 카드도 주소 · 📄 원본 · 🤖 AI 분석 2칸 카드로 통일 (처리 버튼은 답장 단계만) */
      list.forEach(function (c) { h += drOwnCard(c, 'cs'); });
    } else if (sub === 'pay') {
      /* 입금: 금액을 적고 입금완료/미입금만 정한다 (송장과 무관) — v25 카드 통일 */
      var pl = drPayList();
      if (!pl.length) h += '<div class="d-empty">' + R('empty_pay') + '</div>';
      pl.forEach(function (c) { h += drOwnCard(c, 'pay'); });
    } else {
      var idx = daylogIndex();
      if (!idx.length) h += '<div class="d-empty">' + R('arch_empty') + '</div>';
      idx.forEach(function (d) {
        var rec = getDaylog(d);
        var items = (rec && rec.items) || [];
        var open = !!DAYOPEN[d];
        h += '<article class="d-day' + (open ? ' open' : '') + '">' +
          '<button type="button" class="d-day-h" data-act="day" data-day="' + drEsc(d) + '">' +
          '<b>' + drEsc(d) + '</b><span>' + items.length + R('arch_n') + '</span>' +
          '<span class="cn">' + (rec ? drEsc(String(rec.cases || items.length)) + ' · ' + drEsc(Number(rec.boxes || 0)) + R('box_n') : '') + '</span></button>' +
          '<div class="d-day-b">';
        items.forEach(function (it) {
          h += '<div class="row">' + drEsc(String(it.fb || it.name || it.id)) +
            '<i>' + drEsc(String(it.address || '')) + '</i></div>';
        });
        /* v24 — 그 날 보관한 송장 그대로 엑셀을 다시 만들어 공유 (사장 전용) */
        h += '<div class="d-day-xlsx">' +
          '<button type="button" class="xls" data-act="day-xlsx" data-day="' + drEsc(d) + '">' + R('arch_xlsx') + '</button>' +
          '<i class="note">' + R('arch_xlsx_note') + '</i></div>' +
          '<button type="button" class="rest' + (ARM === d ? ' arm' : '') + '" data-act="restore" data-day="' + drEsc(d) + '">' +
          (ARM === d ? R('arch_arm') : R('arch_restore')) + '</button></div></article>';
      });
    }
    h += '</div>';
    return h;
  }

  /* ── 아래 고정 바 — v32 (2026-12-23 · 지원님 승인 #39418) 탭마다 다르다 ──
     · 📦 아침 포장 (직원 · 사장님) → 🖨️ A4 출력 · 공유 1개만 (전체 너비 · A4 미리보기 열기/닫기)
     · 💬 CS · 🚚 발송 요청 (중간 탭) → 없음 (숨김)
     · ✍️ 택배 입력 (마지막 탭) → ✅ 오늘 송장 등록 완료 | 🤖 AI 엑셀 만들기 (기존 CJ 송장 엑셀 기능 그대로)
     · 사장님 🏢 실제 작업 · 🤖 AI 테스트 → 기존 그대로 (📥 엑셀파일생성+공유 · 🌙 오늘 마감) */
  function drBar() {
    /* v35 — 아래 고정 바: ① 택배포장·② 사장주소확인(오늘) = 📥 엑셀파일생성+공유 | 🌙 오늘 마감
       · ③ CS 확인 · 보조 화면(킵·발송요청·AI) = 없음
       · 지난 날짜 = 📅 오늘로 하나만
       · 직원 = ✍️ 택배입력 화면에서만 ✅ 오늘 송장 등록 완료 | 🤖 AI 엑셀 만들기 */
    if (ROLE === 'staff') {
      if (RPOP) return '';
      if (STAB === 'input') {
        return '<div class="d-bar">' +
          '<button type="button" class="primary" data-act="close-day">' + R('bar_done') + '</button>' +
          '<button type="button" class="second" data-act="cj">' + R('bar_excel') + '</button></div>';
      }
      return '';
    }
    if (ROLE === 'owner') {
      if (AUX || OVIEW === 'ai' || OVIEW === 'cs') return '';
      if (VD) return '<div class="d-bar one"><button type="button" class="primary" data-act="date-today">' + R('dd_to_today') + '</button></div>';
      return '<div class="d-bar">' +
        '<button type="button" class="primary" data-act="cj">' + R('bar_cj') + '</button>' +
        '<button type="button" class="second" data-act="close-day">' + R('bar_close') + '</button></div>';
    }
    return '';
  }

  /* ══════════════════════════════════════════════════════════════════════
     v27 — 화면 유지 (2026-12-21 지원님: "모든 앱에서 화면 유지좀 하게해줘 ㅠ 사진올리다 다시하고")
     모바일 크롬에서 카메라·갤러리를 열거나 다른 앱에 갔다 와 탭이 새로고침돼도
       · PIN(cloud.js 가 dd_pin_ok 로 유지) · 역할
       · 열린 탭(직원 STAB · 사장 OTAB/OVIEW/OSUB) · CS 확인 모달(RPOP) + 상태 탭 + 보고 있던 손님 · 보류 시트
       · 입력값(dFb·dRaw·검색어 Q·반송 빠른등록 칸·✏️ 수정 중인 카드 EDIT)
       · 올리던 사진(drPend 주소 사진 · drSlip 입금 캡처 · rPend 반송 사진 → IndexedDB 임시저장)
     이 그대로 돌아온다. 화면 상태 = 이 기기 localStorage `dd_view_v1`, 사진 = IndexedDB `dd_pending_v1`.
     ═══════════════════════════════════════════════════════════════════════ */
  var DDVIEWK = 'dd_view_v1';
  var SAVED = { fb: '', raw: '', scrollY: 0 };
  var PENDREADY = false;
  var PendDB = (function () {
    var dbp = null;
    function open() {
      if (dbp) return dbp;
      dbp = new Promise(function (res) {
        try {
          if (!window.indexedDB) { res(null); return; }
          var rq = indexedDB.open('dd_pending_v1', 1);
          rq.onupgradeneeded = function () { try { if (!rq.result.objectStoreNames.contains('kv')) rq.result.createObjectStore('kv'); } catch (e) {} };
          rq.onsuccess = function () { res(rq.result); };
          rq.onerror = function () { res(null); };
          rq.onblocked = function () { res(null); };
        } catch (e) { res(null); }
      });
      return dbp;
    }
    function set(key, val) {
      return open().then(function (db) {
        if (!db) { try { localStorage.setItem('dd_pend_' + key, JSON.stringify(val)); } catch (e) {} return; }
        return new Promise(function (res) {
          try {
            var tx = db.transaction('kv', 'readwrite');
            tx.objectStore('kv').put(val, key);
            tx.oncomplete = function () { res(); };
            tx.onerror = function () { res(); };
            tx.onabort = function () { res(); };
          } catch (e) { res(); }
        });
      }).catch(function () {});
    }
    function get(key) {
      return open().then(function (db) {
        if (!db) {
          try { var s = localStorage.getItem('dd_pend_' + key); return s ? JSON.parse(s) : null; } catch (e) { return null; }
        }
        return new Promise(function (res) {
          try {
            var tx = db.transaction('kv', 'readonly');
            var rq = tx.objectStore('kv').get(key);
            rq.onsuccess = function () { res(rq.result === undefined ? null : rq.result); };
            rq.onerror = function () { res(null); };
          } catch (e) { res(null); }
        });
      }).catch(function () { return null; });
    }
    return { set: set, get: get };
  })();
  function drPendSave() {
    if (!PENDREADY) return;
    try {
      PendDB.set('addr', drPend || []);
      PendDB.set('slip', drSlip || []);
      PendDB.set('rpend', rPend || []);
    } catch (e) {}
  }
  function drPendRestore(cb) {
    try {
      Promise.all([PendDB.get('addr'), PendDB.get('slip'), PendDB.get('rpend')]).then(function (a) {
        var ch = false;
        if (Array.isArray(a[0]) && a[0].length && !drPend.length) { drPend = a[0]; ch = true; }
        if (Array.isArray(a[1]) && a[1].length && !drSlip.length) { drSlip = a[1]; ch = true; }
        if (Array.isArray(a[2]) && a[2].length && !rPend.length) { rPend = a[2]; ch = true; }
        PENDREADY = true;
        if (ch) { try { drPaintPend(); } catch (e) {} try { rPaintPend(); } catch (e2) {} if (RPOP) drSheetPaint(); }
        if (cb) cb(ch);
      }).catch(function () { PENDREADY = true; });
    } catch (e) { PENDREADY = true; }
  }
  function csxCurId() {
    try {
      if (!RPOP || RTAB === 'ret') return '';
      var l = csxList(RTAB), i = Number(CSX.cur[RTAB] || 0) || 0;
      if (l[i]) return String(l[i].id);
    } catch (e) {}
    return '';
  }
  function drViewSave() {
    if (!ROLE) return;
    try {
      var fbEl = $('dFb'), rawEl = $('dRaw');
      if (fbEl) SAVED.fb = fbEl.value || '';
      if (rawEl) SAVED.raw = rawEl.value || '';
      var sy = 0;
      try { sy = Math.round(window.scrollY || 0); } catch (e) {}
      if (!RPOP && !ARPOP) SAVED.scrollY = sy;
      var v = {
        v: 1, role: ROLE, at: Date.now(),
        stab: STAB, otab: OTAB, oview: OVIEW, osub: OSUB, p30f: P30.f, a4: A4P, ocf: OCSF,
        aux: AUX, ksq: KSQ, shq: SHQ,                              /* v35 — 보조 화면·검색어 */
        vd: VD, arg: ARGOPEN, argall: ARGALL, argd: ARGALLD,     /* v33 — 보고 있던 날짜·보관함 묶음 */
        rpop: RPOP, rtab: RTAB, rhelp: RHELP, rreg: RREG, rfilt: RFILT, rtype: RTYPE, rdone: RDONE,
        cur: CSX.cur, page: CSX.page, curId: csxCurId(),
        hs: (CSX.hs && CSX.hs.id) ? CSX.hs : null, notice: CSX.notice,
        q: Q, regFb: CSX.regFb, regMemo: CSX.regMemo, fb: SAVED.fb, raw: SAVED.raw,
        open: OPEN, edit: EDIT, scrollY: SAVED.scrollY
      };
      localStorage.setItem(DDVIEWK, JSON.stringify(v));
    } catch (e) {}
  }
  var __vwT = 0;
  function drViewSaveSoon() {
    if (__vwT) return;
    __vwT = setTimeout(function () { __vwT = 0; drViewSave(); }, 250);
  }
  function drViewRestore() {
    var v = null;
    try { v = JSON.parse(localStorage.getItem(DDVIEWK) || 'null'); } catch (e) { v = null; }
    if (!v || v.role !== ROLE) return null;
    /* v35 — 직원: hub | pack | cs | input | keep | ship · 사장: ①②③ 축 + 보조(aux) */
    STAB = (ROLE === 'staff')
      ? ((['hub', 'pack', 'cs', 'input', 'keep', 'ship'].indexOf(v.stab) >= 0) ? v.stab : 'hub')
      : (v.stab || '');
    P30.f = (['all', 'done', 'warn', 'ship', 'cs'].indexOf(v.p30f) >= 0) ? v.p30f : 'all';
    OTAB = v.otab || '';
    OVIEW = (v.oview === 'ai' || v.oview === 'pack' || v.oview === 'cs' || v.oview === 'work') ? v.oview : 'pack';
    OSUB = v.osub || '';
    OCSF = (['wrong', 'refund', 'late', 'change'].indexOf(v.ocf) >= 0) ? v.ocf : '';
    AUX = (v.aux === 'keep' || v.aux === 'ship') ? v.aux : '';
    KSQ = String(v.ksq || ''); SHQ = String(v.shq || '');
    /* v32 — A4 미리보기를 열어 둔 채 새로고침되면 그대로 (아침 포장 탭일 때만) */
    A4P = false;
    /* v33 — 보고 있던 날짜 (지난 날짜는 그날 daylog 나 판매가 있을 때만 복원 — v35 는 판매 날짜도 허용) */
    VD = (v.vd && /^\d{4}-\d{2}-\d{2}$/.test(String(v.vd)) && v.vd !== todayStr()) ? String(v.vd) : '';
    ARGOPEN = (v.arg && typeof v.arg === 'object') ? v.arg : {};
    ARGALLD = (v.argd && typeof v.argd === 'object') ? v.argd : {};
    ARGALL = !!v.argall;
    RPOP = !!v.rpop;
    RTAB = (['wait', 'hold', 'ret', 'done'].indexOf(v.rtab) >= 0) ? v.rtab : 'wait';
    RHELP = !!v.rhelp; RREG = !!v.rreg; RFILT = v.rfilt || ''; RTYPE = v.rtype || 'return'; RDONE = !!v.rdone;
    CSX.cur = { wait: (v.cur && Number(v.cur.wait)) || 0, hold: (v.cur && Number(v.cur.hold)) || 0, done: (v.cur && Number(v.cur.done)) || 0 };
    CSX.page = (v.page && typeof v.page === 'object') ? v.page : {};
    CSX.notice = v.notice || null;
    CSX.hs = (v.hs && v.hs.id) ? v.hs : null;
    Q = { cs: (v.q && v.q.cs) || '', keep: (v.q && v.q.keep) || '', ship: (v.q && v.q.ship) || '', rev: (v.q && v.q.rev) || '', arch: (v.q && v.q.arch) || '' };
    CSX.regFb = v.regFb || ''; CSX.regMemo = v.regMemo || '';
    SAVED.fb = v.fb || ''; SAVED.raw = v.raw || '';
    SAVED.scrollY = Number(v.scrollY) || 0;
    OPEN = (v.open && typeof v.open === 'object') ? v.open : {};
    EDIT = (v.edit && typeof v.edit === 'object') ? v.edit : {};
    if (v.curId && RTAB !== 'ret') {
      var l = csxList(RTAB), ix = -1;
      for (var i = 0; i < l.length; i++) if (String(l[i].id) === String(v.curId)) { ix = i; break; }
      if (ix >= 0) CSX.cur[RTAB] = ix;
    }
    if (CSX.hs) {   /* 보류 시트를 열어 둔 채 새로고침됐으면 그 손님이 아직 답장 대기에 있을 때만 */
      var okh = false, wl = csxWaitList();
      for (var j = 0; j < wl.length; j++) if (String(wl[j].id) === String(CSX.hs.id)) okh = true;
      if (!okh || RTAB !== 'wait' || !RPOP) CSX.hs = null;
    }
    if (VD) {                       /* v35 — 지난 날짜를 보고 있으면 CS 답장 팝업은 닫아 둔다 (화면은 그 날짜 그대로) */
      RPOP = false;
    }
    return v;
  }
  try {
    window.addEventListener('pagehide', drViewSave);
    window.addEventListener('beforeunload', drViewSave);
    document.addEventListener('visibilitychange', function () { if (document.visibilityState === 'hidden') drViewSave(); });
    window.addEventListener('scroll', function () {
      if (__vwT) return;
      __vwT = setTimeout(function () { __vwT = 0; drViewSave(); }, 300);
    }, { passive: true });
  } catch (e) {}

  /* ── 그리기 ───────────────────────────────────────────── */
  function drBuild() {
    var root = $('ddRole');
    if (!root) {
      root = document.createElement('div');
      root.id = 'ddRole';
      document.body.appendChild(root);
    }
    /* 언어를 바꾸거나 역할이 바뀌어 다시 그릴 때 — 직원이 치던 글은 잃지 않게 */
    var keepFb = ($('dFb') && $('dFb').value) || '';
    var keepRaw = ($('dRaw') && $('dRaw').value) || '';
    root.setAttribute('data-role', ROLE);
    root.innerHTML = '<div class="d-wrap">' + drHead() +
      (ROLE === 'staff' ? drStaffBody() : drOwnerBody()) + '</div>' + drBar();
    root.hidden = false;
    built = ROLE;
    builtLang = LANG;
    drWire();
    drWireInput();
    drMountCloudBar();
    if (keepFb && $('dFb')) $('dFb').value = keepFb;
    if (keepRaw && $('dRaw')) $('dRaw').value = keepRaw;
    if ($('dFb') && !$('dFb').value && SAVED.fb) $('dFb').value = SAVED.fb;    /* v27 — 새로고침 전에 치던 글 복원 */
    if ($('dRaw') && !$('dRaw').value && SAVED.raw) $('dRaw').value = SAVED.raw;
    drPaintPend();
    drRefresh();
  }

  function drRefresh() {
    if (!ROLE) return;
    if (built !== ROLE || builtLang !== LANG) { drBuild(); return; }
    var root = $('ddRole');
    if (!root || root.hidden) return;

    /* 머리(날짜·언어·역할)는 그대로 두고 언어 표시만 맞춘다 */
    var h1 = root.querySelector('.d-hd-t h1');
    if (h1 && h1.textContent !== L3('드림택배', 'ดรีมพัสดุ', 'Dream Delivery')) {
      h1.textContent = L3('드림택배', 'ดรีมพัสดุ', 'Dream Delivery');
    }
    var hs = root.querySelector('.d-hd-s');
    if (hs) hs.innerHTML = drHeadSub();
    Array.prototype.forEach.call(root.querySelectorAll('.d-seg b'), function (b) {
      b.classList.toggle('on', b.getAttribute('data-l') === LANG);
    });
    drDateBarPaint();      /* v35 — 📅 달력 YYYY/MM/DD (요일) ▾ · 어제 · 오늘 */

    if (ROLE === 'staff') {
      /* v35 — 직원 허브(① 아침포장 · ② CS · ③ 택배입력) + 보조(킵 · 발송요청 · 보관함) · 100% 날짜별 */
      if (['hub', 'pack', 'cs', 'input', 'keep', 'ship'].indexOf(STAB) < 0) STAB = 'hub';
      var onHub = (STAB === 'hub'), onPack = (STAB === 'pack'), onCs = (STAB === 'cs'), onIn = (STAB === 'input');
      var onKeep = (STAB === 'keep'), onShip = (STAB === 'ship');
      root.classList.toggle('v41-stick', onPack);     /* v41 — 아침포장 화면만 날짜줄+검색줄 상단 고정 */
      var hubS = $('dStaffHub'), packS = $('dStaffPack'), csS = $('dStaffCs'), auxS = $('dStaffAux'), inS = $('dStaffInput');
      if (hubS) { hubS.hidden = !onHub; hubS.innerHTML = onHub ? drStaffHubHtml() : ''; }
      if (packS) { packS.hidden = !onPack; packS.innerHTML = onPack ? (v35PackHead() + '<div id="dStaffPackBody">' + drPack35Html() + '</div>') : ''; }
      if (csS) { csS.hidden = !onCs; csS.innerHTML = onCs ? (v35StaffSub('💬 ' + R('p30_tab_cs')) + drCsV35Html()) : ''; }
      if (auxS) { auxS.hidden = !(onKeep || onShip); auxS.innerHTML = onKeep ? drKeepSearchHtml() : (onShip ? drShipReqHtml() : ''); }
      if (inS) {
        inS.hidden = !onIn;
        var pinS = $('dPastInputNote'), bxS = $('dBox');
        if (pinS) { pinS.hidden = !VD; pinS.textContent = VD ? ('📅 ' + R('dd_past_input')) : ''; }
        if (bxS) bxS.hidden = !!VD;
      }
      var uwS = $('dUndoWrap');
      if (uwS) uwS.innerHTML = drUndoBar();
      /* 🔄 필요한 자료: 드림 정산 고객 분류표(P30) · 최근 30일 구매 이력(KS) */
      if ((onHub || onPack || onShip) && !P30.err) {
        var tgps = p30Target();
        if (!P30.loading && (!P30.ok || P30.day !== tgps.day || !!P30.own !== tgps.own)) p30Load(true);
      }
      if ((onKeep || onShip) && !KS.ok && !KS.loading && !KS.err) ksLoad(false);
    } else {
      Array.prototype.forEach.call(root.querySelectorAll('.d-mode'), function (b) {
        b.classList.toggle('on', b.getAttribute('data-view') === OVIEW);
      });
      /* 수정 중인 칸에 커서가 있으면 그 값을 잠시 기억했다가 되돌려 놓는다 */
      var act = document.activeElement;
      var kf = act && act.getAttribute ? act.getAttribute('data-f') : null;
      var kfid = act && act.getAttribute ? act.getAttribute('data-id') : null;
      var kpos = null;
      try { if (kf && act && act.selectionStart !== null) kpos = act.selectionStart; } catch (e) {}
      root.classList.toggle('v41-stick', (OVIEW === 'pack' && !AUX));     /* v41 — 사장 ① 택배포장만 날짜줄+검색줄 상단 고정 */
      drPaintOwner();
      /* v35 — ① 택배포장 · 🚚 발송요청: 선택한 날짜의 분류표(P30) · 최근 30일 이력(KS) */
      if (((OVIEW === 'pack' && !AUX) || AUX === 'ship') && !P30.err) {
        var tgp = p30Target();
        if (!P30.loading && (!P30.ok || P30.day !== tgp.day || !!P30.own !== tgp.own)) p30Load(true);
      }
      if ((AUX === 'keep' || AUX === 'ship') && !KS.ok && !KS.loading && !KS.err) ksLoad(false);
      if (kf && kf !== 'juso') {
        var back = root.querySelector('[data-f="' + kf + '"][data-id="' + kfid + '"]');
        if (back) {
          try {
            back.focus({ preventScroll: true });
            if (kpos !== null) back.setSelectionRange(kpos, kpos);
          } catch (e) {}
        }
      }
    }
    /* 아래 바 — v32 탭마다 다른 바 (없는 탭도 있다 → 없으면 새로 넣는다) */
    var old = root.querySelector('.d-bar');
    var nb = drBar();
    if (old) { if (nb) old.outerHTML = nb; else old.parentNode.removeChild(old); }
    else if (nb) root.insertAdjacentHTML('beforeend', nb);
    /* 🚨 반송 · 교환 · 오배송 · 수거 큰 팝업 (열려 있으면 내용만 맞춘다) */
    drSheetPaint();
    /* 🖨️ v32 — 아침 포장 A4 미리보기 (열려 있으면 내용만 맞춘다) */
    drA4Paint();
    /* 📅 v33 — 달력 팝업 (열려 있으면 내용만 맞춘다) */
    drCalPaint();
    /* 📢 v44 — 한·태 공지 팝업 (하루 1회 · 열려 있을 때만) */
    v44NoticePaint();
    drViewSave();          /* v27 — 지금 화면(탭·모달·입력값)을 기기에 기억 */
  }

  /* ── AI 테스트: 기존 화면(#mode-ai)을 그대로 담아 쓴다 (v34 — 선택 날짜와 AI 자료 날짜가 다르면 그 날짜 것만 안 보여 준다) ── */
  function drMountAi() {
    var host = $('dAiHost');
    if (!host || !aiNode) return;
    if (aiNode.parentNode !== host) host.appendChild(aiNode);
    var ad = String(window.__ddAiDate || '');
    var curDay = drOwnerDay();
    var diff = !!(ad && ad !== curDay);
    try { aiNode.style.display = diff ? 'none' : ''; } catch (e) {}
    var miss = $('dAiMiss');
    if (diff) {
      if (!miss) {
        miss = document.createElement('div');
        miss.id = 'dAiMiss';
        miss.className = 'd-aimiss';
        host.parentNode.insertBefore(miss, host);
      }
      miss.hidden = false;
      miss.innerHTML = '<div class="big">📅</div><b>' + drEsc(R('ai_day_none').replace('{d}', drVdLabel(curDay)).replace('{a}', drVdLabel(ad))) + '</b>' +
        '<button type="button" class="d-aiday-go" data-act="ai-go-date" data-day="' + drEsc(ad) + '">📅 ' + drEsc(R('ai_day_go')) + ' · ' + drEsc(drVdLabel(ad)) + '</button>';
    } else if (miss) { miss.hidden = true; miss.innerHTML = ''; }
    try { setMode('ai', true); } catch (e) {}
  }
  function drUnmountAi() {
    var miss = $('dAiMiss'); if (miss) { miss.hidden = true; miss.innerHTML = ''; }
    if (!aiNode) return;
    try { aiNode.style.display = ''; } catch (e) {}
    try { setMode('work', true); } catch (e) {}
    if (aiParent && aiNode.parentNode !== aiParent) aiParent.appendChild(aiNode);
  }
  function drMountCloudBar() {
    var slot = $('dCloudSlot');
    if (slot && cloudBar && cloudBar.parentNode !== slot) slot.appendChild(cloudBar);
  }

  /* ── 이벤트 ───────────────────────────────────────────── */
  function drWire() {
    var root = $('ddRole');
    if (!root || root.getAttribute('data-wired') === '1') return;
    root.setAttribute('data-wired', '1');

    root.addEventListener('click', function (ev) {
      /* v33 — 📅 달력 팝업 바깥(어두운 바탕) 누르면 닫힘 */
      if (ev.target && ev.target.id === 'dCalBox') { CALOPEN = false; drRefresh(); return; }
      var lang = ev.target.closest ? ev.target.closest('.d-seg b[data-l]') : null;
      if (lang) {
        var l = lang.getAttribute('data-l');
        try { setLang(l); } catch (e) { LANG = l; }
        drRefresh();
        return;
      }
      var el = ev.target.closest ? ev.target.closest('[data-act]') : null;
      if (!el) return;
      var act = el.getAttribute('data-act');
      var id = el.getAttribute('data-id');
      /* 카드 안 버튼이 카드 접기로 번지지 않게 */
      if (act && act !== 'acc' && act !== 'quote') ev.stopPropagation();
      drAct(act, id, el);
    });

    /* 수정 칸 입력값은 다시 그려도 남게 여기에 모아 둔다 */
    root.addEventListener('input', function (ev) {
      var t = ev.target;
      if (!t || !t.getAttribute) return;
      var qk = t.getAttribute('data-q');
      if (qk) {                             /* 🔍 목록 검색 — 본문만 다시 그린다 */
        Q[qk] = t.value || '';
        drViewSaveSoon();
        if (qk === 'arch') drArchPaint();
        else drPaintBody(qk);
        return;
      }
      if (t.id === 'dKSQ') { KSQ = t.value || ''; drPaintKsRes(); drViewSaveSoon(); return; }   /* v35 — 킵 검색 */
      if (t.id === 'dSHQ') { SHQ = t.value || ''; drPaintShipRes(); drViewSaveSoon(); return; }  /* v35 — 발송요청 검색 */
      if (t.id === 'v40Q') {               /* v40 — 고객 검색: 검색칸은 그대로 두고 결과 본문만 다시 그린다 */
        V40.q = t.value || '';
        if (String(V40.q).trim()) v40Ensure();
        v40PaintBody();
        return;
      }
      var f = t.getAttribute('data-f');
      var id = t.getAttribute('data-id');
      if (f && id && EDIT[id] && f !== 'juso') { EDIT[id][f] = t.value; drViewSaveSoon(); }
      if (t.id === 'dFb') { SAVED.fb = t.value || ''; drViewSaveSoon(); return; }
      if (t.id === 'dRaw') { SAVED.raw = t.value || ''; drViewSaveSoon(); return; }
      if (t.id === 'dRHoldMemo' && CSX.ho) { CSX.ho.memo = t.value || ''; drViewSaveSoon(); return; }
      if (t.id === 'dRHsMemo' && CSX.hs) { CSX.hs.memo = t.value || ''; drViewSaveSoon(); return; }
      if (t.id === 'dRFb') { CSX.regFb = t.value || ''; drViewSaveSoon(); return; }
      if (t.id === 'dRMemo') { CSX.regMemo = t.value || ''; drViewSaveSoon(); return; }
      var rep = t.getAttribute('data-reply');
      if (rep) drReplyRemember(rep, t.textContent);
      var pay = t.getAttribute('data-pay');
      if (pay && (t.type === 'number')) {
        var v = String(t.value || '').trim();
        save(pay, { amount: v === '' ? null : Number(v) }, false);
      }
    });
    root.addEventListener('change', function (ev) {
      var t = ev.target;
      if (t && t.id === 'dRHoldMemo' && CSX.ho) {          /* v34 — 한 줄 메모: Enter/칸 벗어나면 저장 (비워도 그대로 넘어감) */
        if (!String(CSX.ho.memo || '').trim()) CSX.ho.memo = t.value || '';
        var hmem = String(CSX.ho.memo || t.value || '').trim();
        var hid0 = CSX.ho.id;
        if (hmem) CSX.ho.memo = hmem; else CSX.ho.memo = '';
        var hc0 = drFind(hid0);
        if (hc0 && String(hc0.csHoldNote || '').trim() !== CSX.ho.memo) {
          try { drSave(hid0, { csHoldNote: CSX.ho.memo }); } catch (e) {}
          if (CSX.ho.memo) toast(R('hold1_memo_saved'));
        }
        return;
      }
      if (t && t.id === 'dRFile') { rAddPhotos(t.files); try { t.value = ''; } catch (e) {} return; }
      if (t && t.getAttribute && t.getAttribute('data-pay')) {
        var v = String(t.value || '').trim();
        save(t.getAttribute('data-pay'), { amount: v === '' ? null : Number(v) });
      }
    });
    /* v32 — A4 미리보기: 화면 크기가 바뀌면 위치 다시 · ESC 로 닫기 */
    window.addEventListener('resize', function () { if (A4P) { try { a4Place(); } catch (e) {} } });
    document.addEventListener('keydown', function (ev) {
      if (ev.key === 'Escape' && A4P && !RPOP) { A4P = false; drRefresh(); }
      else if (ev.key === 'Escape' && CALOPEN) { CALOPEN = false; drRefresh(); }
    });
    drWireInput();
  }

  /* 직원 입력 칸 — 앱 본체의 등록 처리(#addBtn)를 그대로 불러 쓴다 */
  function drWireInput() {
    var box = $('dBox');
    if (!box || box.getAttribute('data-wired') === '1') return;
    box.setAttribute('data-wired', '1');
    var paste = $('dPaste'), file = $('dFile'), pick = $('dPick'), raw = $('dRaw');
    var slipBtn = $('dSlipBtn'), slipFile = $('dSlipFile'), addBtn = $('dAddBtn');

    if (pick && file) pick.addEventListener('click', function (ev) { ev.stopPropagation(); file.click(); });
    if (file) file.addEventListener('change', function () {
      drAddPhotos(file.files, 'addr');
      file.value = '';
    });
    if (slipBtn && slipFile) slipBtn.addEventListener('click', function () { slipFile.click(); });
    if (slipFile) slipFile.addEventListener('change', function () {
      drAddPhotos(slipFile.files, 'slip');
      slipFile.value = '';
    });
    if (paste) {
      paste.addEventListener('paste', function (ev) {
        var dt = ev.clipboardData || window.clipboardData;
        if (!dt) return;
        var files = imageFilesFrom(dt);
        if (files.length) { ev.preventDefault(); drAddPhotos(files, 'addr'); return; }
        var txt = clipText(dt);
        if (txt && txt.trim() && raw && document.activeElement !== raw) {
          ev.preventDefault();
          raw.value = (raw.value ? raw.value.replace(/\s+$/, '') + '\n' : '') + txt.trim();
        }
      });
      ['dragenter', 'dragover'].forEach(function (k) {
        paste.addEventListener(k, function (ev) {
          if (!ev.dataTransfer) return;
          ev.preventDefault();
          paste.classList.add('over');
        });
      });
      ['dragleave', 'dragend', 'drop'].forEach(function (k) {
        paste.addEventListener(k, function () { paste.classList.remove('over'); });
      });
      paste.addEventListener('drop', function (ev) {
        var files = ev.dataTransfer ? imageFilesFrom(ev.dataTransfer) : [];
        if (!files.length) return;
        ev.preventDefault();
        drAddPhotos(files, 'addr');
      });
    }
    if (addBtn) addBtn.addEventListener('click', drAddCustomer);
  }

  function drAddPhotos(files, kind) {
    var arr = Array.prototype.slice.call(files || []).filter(function (f) { return f && /^image\//.test(f.type || 'image/'); });
    if (!arr.length) return;
    var room = 6 - (kind === 'addr' ? drPend.length : drSlip.length);
    if (room <= 0) { toast(L3('사진은 6장까지', 'สูงสุด 6 รูป', 'Up to 6 photos')); return; }
    if (arr.length > room) arr = arr.slice(0, room);
    var left = arr.length;
    arr.forEach(function (f) {
      resizePhoto(f).then(function (got) {
        if (got) (kind === 'addr' ? drPend : drSlip).push({ kind: kind, src: got.full, thumb: got.thumb });
        if (--left <= 0) drPaintPend();
      }).catch(function () { if (--left <= 0) drPaintPend(); });
    });
  }

  function drPaintPend() {
    var a = $('dShots'), s = $('dSlipShots');
    if (a) {
      a.innerHTML = drPend.map(function (p, i) {
        return '<img src="' + drEsc(p.thumb || p.src) + '" alt="" data-act="zoom" data-src="' + drEsc(p.src) + '" />';
      }).join('') + (drPend.length ? '<button type="button" class="d-ghost" data-act="clear-pend" style="align-self:center">✕ ' +
        L3('사진 비우기', 'ล้างรูป', 'Clear') + '</button>' : '');
    }
    if (s) {
      s.innerHTML = drSlip.map(function (p) {
        return '<img src="' + drEsc(p.thumb || p.src) + '" alt="" data-act="zoom" data-src="' + drEsc(p.src) + '" />';
      }).join('') + (drSlip.length ? '<button type="button" class="d-ghost" data-act="clear-slip" style="align-self:center">✕ ' +
        L3('캡처 비우기', 'ล้างสลิป', 'Clear') + '</button>' : '');
    }
    drPendSave();       /* v27 — 올리던 사진을 IndexedDB 에 임시저장 (새로고침돼도 유지) */
  }

  function drAddCustomer() {
    var fb = ($('dFb') && $('dFb').value || '').trim();
    var raw = ($('dRaw') && $('dRaw').value || '').trim();
    if (!fb && !raw && !drPend.length) {
      toast(L3('페이스북 아이디나 주소 사진·글을 넣어 주세요', 'ใส่ชื่อ Facebook หรือรูป/ข้อความที่อยู่',
        'Add a Facebook ID, or an address photo / text'));
      return;
    }
    /* 앱 본체의 등록 처리에 그대로 넘긴다 (주소 뽑기 · 행안부 조회 · 보드 추가) */
    var before = {};
    try { all().forEach(function (c) { before[c.id] = 1; }); } catch (e) {}
    try {
      pendingPhotos = drPend.concat(drSlip);
      $('addFb').value = fb;
      $('addRaw').value = raw;
      $('addBtn').click();
    } catch (e) {
      console.warn('[dd] add failed', e);
      toast(L3('등록하지 못했어요 — 다시 시도해 주세요', 'เพิ่มไม่สำเร็จ — ลองอีกครั้ง', 'Could not add — try again'));
      return;
    }
    /* 방금 등록한 고객을 찾아 🤖 1차 GPT 분석 + 2차 검수를 바로 돌린다 (v21 → v23: 사진·글 전부) */
    try {
      var fresh = all().filter(function (c) { return !before[c.id]; });
      if (fresh.length) drAutoRead(fresh[0].id);
    } catch (e2) { console.warn('[dd] ai auto read', e2); }
    drPend = []; drSlip = [];
    if ($('dFb')) $('dFb').value = '';
    if ($('dRaw')) $('dRaw').value = '';
    SAVED.fb = ''; SAVED.raw = '';
    drPaintPend();
    drViewSave();
    setTimeout(function () { if ($('dFb')) { try { $('dFb').focus({ preventScroll: true }); } catch (e) {} } }, 60);
  }

  /* ── 역할 들어가기 ────────────────────────────────────── */
  function drEnter(role, opts) {
    var fromPack = (RBSW === 'pack');   /* v31 — 직원 📦 아침 포장을 보다가 🔑 사장님으로 들어오면 그 보드 그대로 */
    RBSW = '';
    ROLE = (role === 'owner') ? 'owner' : 'staff';
    var startHub = !!(opts && opts.startHub && ROLE === 'staff');   /* v38 — 열 때마다 직원 3버튼 허브부터 */
    document.body.classList.add('dd-role-on');
    document.documentElement.setAttribute('data-dd-role', ROLE);
    STAB = 'hub';                  /* v35 — 직원 첫 화면은 직원 허브(큰 버튼 3개) */
    OTAB = ''; OSUB = '';
    OVIEW = 'pack';                /* v35 — 사장님 기본 화면은 ① 택배포장 (시안 01) */
    AUX = ''; KSQ = ''; SHQ = '';   /* v35 — 보조 화면·검색어 */
    V40.q = ''; V40.open = {};     /* v40 — 역할 바꿀 때 검색은 닫는다 */
    PICKL = {};
    OPEN = {};
    RPOP = false; RREG = false; RHELP = false; RDONE = false;
    RFILT = ''; RTYPE = 'return';
    RTAB = 'wait'; SEL = {}; Q = { cs: '', keep: '', ship: '', rev: '', arch: '' }; ARPOP = false;
    CSX.cur = { wait: 0, hold: 0, done: 0 }; CSX.notice = null; CSX.hs = null; CSX.zoom = null; CSX.page = {}; CSX.regFb = ''; CSX.regMemo = ''; CSX.ho = null;
    ASEL = {}; AOPEN = {}; A4P = false; OCSF = '';
    VD = ''; CALOPEN = false; CALM = ''; ARGOPEN = {}; ARGALLD = {}; ARGALL = false;   /* v33 — 날짜·달력 */
    built = '';
    var rv = drViewRestore();      /* v27 — 새로고침 전 화면(탭·CS 보드·입력값) 복원 */
    if (startHub) {
      /* v38 (2026-12-25 지원님): 페이지를 열 때(새로고침·홈 화면 실행)마다
         이전에 보던 탭·CS 팝업·지난 날짜를 되살리지 않고 항상 3버튼 허브
         (1 아침포장 · 2 CS · 3 택배입력)로 시작한다. 사장 모드(3535)는 상단 🔒 자물쇠로. */
      STAB = 'hub';
      RPOP = false; RHELP = false; RDONE = false; RREG = false; ARPOP = false; CALOPEN = false; A4P = false;
      VD = ''; AUX = ''; KSQ = ''; SHQ = '';
      CSX.zoom = null; CSX.hs = null; CSX.ho = null; CSX.notice = null;
      rv = null;
    }
    if (ROLE === 'owner' && fromPack) OVIEW = 'pack';
    drBuild();
    /* v44 — 앱에 들어올 때 하루 한 번만 한·태 공지 팝업 */
    if (!v44NoticeSeen()) { V44N.open = true; drRefresh(); }
    drPendRestore();               /* v27 — 올리던 사진(IndexedDB) 복원 */
    p30Load(false);                /* v35 — 드림 정산 고객 분류표 읽기 (읽기 전용 · 선택한 날짜 기준) */
    if (rv && rv.scrollY && !RPOP) setTimeout(function () { try { window.scrollTo(0, rv.scrollY || 0); } catch (e) {} }, 80);
    if (ROLE === 'owner' && fromPack) { try { toast(R('rb_to_owner')); } catch (e) {} }
  }
  window.DD_ROLE_ENTER = drEnter;
  window.DD_ROLE_REFRESH = drRefresh;
  window.DD_DICT = D;              /* 검사용 — 세 언어 문구가 빠짐없이 있는지 테스트가 확인한다 */

  /* ── 설정: 사장님 비밀번호 · 지금 역할 ────────────────── */
  function drWireSettings() {
    /* 💬 페북 페이지 번호 — 💬 페북 채팅 열기 주소에 쓴다 (한 번 넣으면 모든 기기 공유) */
    var fpIn = $('ddFbPage');
    if (fpIn && fpIn.getAttribute('data-wired') !== '1') {
      fpIn.setAttribute('data-wired', '1');
    }
    var fpCur = drFbPageCfg();
    if (fpIn && document.activeElement !== fpIn) fpIn.value = fpCur;
    var fpState = $('ddFbPageState');
    if (fpState) {
      fpState.textContent = fpCur
        ? fpCur
        : drFbPage() + L3(' (기본 드림 페이지)', ' (เพจหลัก)', ' (default page)');
    }
    var fpSave = $('ddFbPageSave');
    if (fpSave && fpSave.getAttribute('data-wired') !== '1') {
      fpSave.setAttribute('data-wired', '1');
      fpSave.addEventListener('click', function () {
        var v = String(($('ddFbPage') && $('ddFbPage').value) || '').replace(/[^0-9]/g, '');
        try {
          if (window.lsSet) window.lsSet('fbcs_fbpage', v);
          else localStorage.setItem('fbcs_fbpage', v);
        } catch (e) {}
        if ($('ddFbPage')) $('ddFbPage').value = v;
        var stEl = $('ddFbPageState');
        if (stEl) stEl.textContent = v || (drFbPage() + L3(' (기본 드림 페이지)', ' (เพจหลัก)', ' (default page)'));
        var m = $('ddFbPageMsg');
        if (m) {
          m.className = 'ddmsg ok';
          m.textContent = v
            ? L3('✅ 저장했어요 — 💬 페북 채팅 열기가 이 페이지 인박스로 갑니다',
              '✅ บันทึกแล้ว — ปุ่มเปิดแชทจะไปที่กล่องข้อความเพจนี้',
              '✅ Saved — the chat button opens this page inbox')
            : L3('지웠어요 — 기본 드림 페이지 인박스로 엽니다', 'ลบแล้ว — เปิดกล่องข้อความเพจหลัก', 'Cleared — opens the default page inbox');
        }
      });
    }
    var b = $('ddOwPinSave');
    if (b && b.getAttribute('data-wired') !== '1') {
      b.setAttribute('data-wired', '1');
      b.addEventListener('click', function () {
        var a = String(($('ddOwPin1') && $('ddOwPin1').value) || '').trim();
        var b2 = String(($('ddOwPin2') && $('ddOwPin2').value) || '').trim();
        var m = $('ddOwPinMsg');
        if (!window.DDCloud || !window.DDCloud.changePin) return;
        window.DDCloud.changePin(a, b2, 'owner', function (ok, msg) {
          if (!m) return;
          m.className = 'ddmsg ' + (ok ? 'ok' : 'bad');
          m.textContent = ok ? L3('✅ 사장님 비밀번호를 바꿨어요 (다른 기기도 새 번호를 씁니다)',
            '✅ เปลี่ยนรหัสเจ้าของแล้ว (เครื่องอื่นใช้รหัสใหม่)',
            '✅ Owner PIN changed (other devices use the new one)') : msg;
          if (ok) { if ($('ddOwPin1')) $('ddOwPin1').value = ''; if ($('ddOwPin2')) $('ddOwPin2').value = ''; }
        });
      });
    }
    var rn = $('ddRoleNow');
    if (rn) {
      rn.textContent = (ROLE === 'owner' ? L3('사장님 모드', 'โหมดเจ้าของ', 'Owner mode')
        : L3('직원 모드', 'โหมดพนักงาน', 'Staff mode'));
    }
    var lk = $('ddLockBtn');
    if (lk && lk.getAttribute('data-wired') !== '1') {
      lk.setAttribute('data-wired', '1');
      lk.addEventListener('click', function () {
        try { localStorage.removeItem('dd_pin_ok'); } catch (e) {}
        location.reload();
      });
    }
    /* 사장 전용 관리(전체 삭제 · 복구) — 기존 줄을 설정 안으로 옮긴다 (직원 화면에는 없음) */
    var mg = document.querySelector('.manage-row');
    var setCard = document.querySelector('#ddSettings .ddset-card');
    if (mg && setCard && mg.parentNode !== setCard) {
      var hd = document.createElement('div');
      hd.className = 'ddset-sec';
      hd.textContent = L3('🗑️ 관리 — 전체 삭제 · 복구', '🗑️ จัดการ — ล้างทั้งหมด · กู้คืน', '🗑️ Manage — reset · restore');
      setCard.appendChild(hd);
      setCard.appendChild(mg);
      var foot = setCard.querySelector('.ddset-foot');
      if (foot) setCard.appendChild(foot);
    }
  }

  /* ═══════════════════════════════════════════════════════════════════════
     📦 v30 — 아침 포장 통합 보드 (2026-12-23 지원님 승인 #38728)
     ───────────────────────────────────────────────────────────────────────
     · 자료: `드림 정산` 의 당일 고객 분류표를 Firestore 에서 **읽기만** 해서 보여 준다.
         shops/dream-sales/sales  판매 줄 (d JSON — date·no·amount·fb·tt·paid·packed …)
         shops/dream-sales/keep   고객별 킵 장부 items[] (판매표에 없는 상품)
         shops/dream-sales/kv     sb_daylog_index · sb_cls_index · sb_cls_day_* · sb_ai_tags · sb_hold_by_fb
       → dream-sales `buildGroups()` 와 같은 규칙(오늘 판매 + 마감 안 된 날의 미포장 상품 + 킵 장부)으로 묶는다.
       → `sb_ai_tags`(아침 8시 AI 체크)가 있으면 3줄 체크의 기본값으로 쓴다.
           tag 'paid' → 입금확인 ON · 'check'/'none' → OFF · delivery true → 발송요청 ON · cs true → CS필요 ON
       → AI 태그가 없을 때 기본값: 입금확인 = 판매 줄이 모두 paid 일 때만 ON
                                  발송요청 = 주소(드림택배 items)가 있는 손님 ON (보류 hold 면 OFF)
                                  CS필요 = 드림택배 CS 보드에 열린 건이 있으면 ON
     · 직원이 누른 값은 이 기기 + Firestore kv 에 **고객·날짜마다 1개** 로 저장:
         localStorage `fbcs_p30|<YYYY-MM-DD>|<고객 key>` = {pay,ship,cs,packed,at}
       (cloud.js 가 fbcs_* → shops/dream-delivery/kv 로 올린다. 기존 items·cs·daylog 는 건드리지 않는다)
     · 카드 큰 워터마크: 발송요청 ON → 청록 `발송` · OFF(킵) → 앰버 `킵요청` (실시간 교체)
     · 하단 버튼: ✅ 포장완료(토글) | 📦 킵(발송요청 체크 해제)
     ═══════════════════════════════════════════════════════════════════════ */
  var P30 = { ok: false, loading: false, err: false, day: '', groups: [], at: 0, f: 'all', seq: 0, own: false, aiUndated: 0, aiOtherDay: 0, left: [] };
  var P30_PRE = 'fbcs_p30|';
  /* v34 — sb_ai_tags 항목의 날짜 메타(date · updatedAt · ts · at · day · t) → 'YYYY-MM-DD' (없으면 '') */
  function p30TagDate(e) {
    if (!e || typeof e !== 'object') return '';
    var cands = [e.date, e.day, e.updatedAt, e.ts, e.at, e.t];
    for (var i = 0; i < cands.length; i++) {
      var v = cands[i];
      if (v === null || v === undefined || v === '') continue;
      if (typeof v === 'number' || /^\d{10,}$/.test(String(v))) {
        var n = Number(v); if (n < 1e12) n *= 1000;
        var d = new Date(n);
        if (!isNaN(d.getTime())) return dateStr(d);
      }
      var s = String(v);
      if (/^\d{4}-\d{2}-\d{2}/.test(s)) return s.slice(0, 10);
      var d2 = new Date(s);
      if (!isNaN(d2.getTime())) return dateStr(d2);
    }
    return '';
  }
  /* v35 — 사장·직원 모두 선택한 날짜만(onlyDay) · 이월 없음 */
  function p30Target() {
    return { day: VD || todayStr(), own: true };
  }

  function p30N(v) { var n = Number(v); return isFinite(n) ? n : 0; }
  function p30Won(n) { try { return Number(n || 0).toLocaleString('ko-KR'); } catch (e) { return String(Math.round(Number(n) || 0)); } }
  function p30SaleVal(x) {
    if (!x || x.canceled) return 0;
    return Math.max(0, Math.max(0, p30N(x.amount)) - Math.max(0, p30N(x.refundAmount)));
  }
  function p30Active(x) { return !!x && !x.canceled && (!p30N(x.amount) || p30SaleVal(x) > 0); }
  function p30KeyOf(o) {
    var fb = String((o && o.fb) || '').trim();
    if (fb && fb !== '-') return 'fb:' + fb.toLowerCase();
    var tt = String((o && o.tt) || '').trim();
    return 'tt:' + tt.toLowerCase();
  }
  function p30NormTag(v) {
    var s = String(v === null || v === undefined ? '' : v).trim().toLowerCase().replace(/\s+/g, '');
    if (!s) return '';
    if (s === 'paid' || s === '입금완료' || s === 'deposit_ok' || s === 'deposit' || s === 'ok' || s === '🤖ai입금완료') return 'paid';
    if (s === 'check' || s === 'confirm' || s === 'need_check' || s === '입금확인필요' || s === '확인필요' || s === 'warn' || s === '⚠️ai입금확인필요') return 'check';
    if (s === 'delivery' || s === 'ship' || s === '택배요청' || s === '배송요청' || s === '📦택배요청') return 'delivery';
    if (s === 'none' || s === 'unpaid' || s === '미입금' || s === 'no_deposit' || s === 'nodep' || s === '🤖ai입금없음') return 'none';
    return '';
  }
  function p30AiOf(g, mi) {
    if (!mi || typeof mi !== 'object') return null;
    var fb = String(g.fb || '').trim(), tt = String(g.tt || '').trim();
    var cands = [g.key];
    if (fb && fb !== '-') { cands.push(fb); cands.push(fb.toLowerCase()); cands.push('fb:' + fb.toLowerCase()); }
    if (tt && tt !== '-') { cands.push(tt); cands.push(tt.toLowerCase()); cands.push('tt:' + tt.toLowerCase()); }
    var e = null;
    for (var i = 0; i < cands.length && !e; i++) { if (mi[cands[i]]) e = mi[cands[i]]; }
    if (!e) return null;
    var tag = '', delivery = false, note = '', cs = false, keep = false;
    /* v42 — 선택 필드: 입금 스샷·CS 스샷(장별 배열, 단일 문자열도 호환) · 발송/킵 구분 · 입금자명 · 입금 상태 */
    var payStatus = '', shipIntent = '', depositName = '', payShots = [], csShots = [];
    if (typeof e === 'string') tag = p30NormTag(e);
    else if (typeof e === 'object') {
      tag = p30NormTag(e.tag != null ? e.tag : (e.status != null ? e.status : (e.aiTag != null ? e.aiTag : e.aiStatus)));
      delivery = (e.delivery === true || e.delivery === 'true' || e.delivery === 'ship' || p30NormTag(e.delivery) === 'delivery' || tag === 'delivery');
      cs = (e.cs === true || e.csNeed === true);
      /* v32 — AI 가 `keep:true`(킵 · ฝากถุง · ฝากไว้) 로 읽은 손님은 발송이 아니라 킵요청 */
      keep = (e.keep === true || e.keep === 'true' || e.keep === 1 || e.keep === 'keep' || e.keep === 'yes');
      note = String(e.note != null ? e.note : (e.text != null ? e.text : (e.memo != null ? e.memo : '')) || '').trim();
      payStatus = p30NormPay(e.payStatus != null ? e.payStatus : (e.status != null ? e.status : ''));
      shipIntent = p30NormIntent(e.shipIntent != null ? e.shipIntent : e.intent);
      depositName = String((e.depositName != null ? e.depositName : (e.depositor != null ? e.depositor : '')) || '').trim();
      payShots = p30ShotArr(e.payShots != null ? e.payShots : e.payShot);
      csShots = p30ShotArr(e.csShots != null ? e.csShots : e.csShot);
    }
    if (tag === 'delivery') { delivery = true; tag = ''; }
    return { tag: tag, delivery: delivery, note: note, cs: cs, keep: keep,
             payStatus: payStatus, shipIntent: shipIntent, depositName: depositName, payShots: payShots, csShots: csShots };
  }
  /* v42 — 입금 상태 표기(선택 필드 payStatus · 없으면 기존 tag/status 로 판정) */
  function p30NormPay(v) {
    var s = String(v === null || v === undefined ? '' : v).trim().toLowerCase().replace(/\s+/g, '');
    if (!s) return '';
    if (s === 'paid' || s === '입금완료' || s === 'deposit_ok' || s === 'deposit' || s === 'ok' || s === '🤖ai입금완료') return 'paid';
    if (s === 'baht_check' || s === 'baht' || s === '바트확인' || s === '바트' || s === 'check_baht' || s === 'thb_check' || s === 'เช็กบาท') return 'baht_check';
    if (s === 'claim_check' || s === 'claim' || s === '입금주장확인' || s === '입금주장' || s === 'check_claim' || s === 'check' || s === 'confirm' || s === 'need_check' || s === '입금확인필요' || s === '확인필요' || s === 'warn' || s === 'รอยืนยันโอน') return 'claim_check';
    if (s === 'unpaid' || s === 'none' || s === '미입금' || s === '미확인' || s === 'no_deposit' || s === 'nodep') return 'unpaid';
    return '';
  }
  /* v42 — 발송/킵 구분(선택 필드 shipIntent) */
  function p30NormIntent(v) {
    var s = String(v === null || v === undefined ? '' : v).trim().toLowerCase();
    if (!s) return '';
    if (s === 'ship' || s === 'delivery' || s === 'send' || s === '발송') return 'ship';
    if (s === 'keep' || s === 'hold' || s === '킵' || s === 'ฝากเก็บ') return 'keep';
    return '';
  }
  /* v42 — 스샷 배열(문자열 1장 · 배열 모두 허용) — 빈 값·중복 제거 */
  function p30ShotArr(v) {
    var out = [];
    function add(x) {
      if (typeof x !== 'string') return;
      var s = x.trim();
      if (s && out.indexOf(s) < 0) out.push(s);
    }
    if (Array.isArray(v)) v.forEach(add); else add(v);
    return out;
  }
  /* Firestore 판매·킵·kv 문서 → dream-sales 고객 분류표와 같은 묶음
     v34 opts.onlyDay=true (사장 3535 날짜별): 그 날짜(date === day) 판매·킵만 · 이월 없음.
          sb_ai_tags 도 항목 날짜가 그 날인 것만 기본값에 적용, 날짜 메타 없는 항목은 '보관/미분류'(aiUndated)로 분리(삭제 없음 · 화면에 안 섞음). */
  function p30Build(salesDocs, keepDocs, kvDocs, opts) {
    opts = opts || {};
    var day = opts.day || todayStr();
    var onlyDay = !!opts.onlyDay;
    var aiUndated = 0, aiOtherDay = 0, left = [];
    var kv = {};
    (kvDocs || []).forEach(function (d) {
      if (!d) return;
      var k = (typeof d.k === 'string') ? d.k : d._id;
      var v = d.v;
      if (typeof k !== 'string' || v === undefined) return;
      if (typeof v === 'string') { try { kv[k] = JSON.parse(v); } catch (e) { kv[k] = v; } }
      else kv[k] = v;
    });
    var daylogIdx = Array.isArray(kv['sb_daylog_index']) ? kv['sb_daylog_index'] : [];
    var clsIdx = Array.isArray(kv['sb_cls_index']) ? kv['sb_cls_index'] : [];
    var closedDay = {}, closedId = {};
    daylogIdx.forEach(function (d) { if (d && d < day) closedDay[d] = 1; });
    clsIdx.forEach(function (tok) {
      var p = String(tok || '').split('|');
      if (!p[0]) return;
      closedDay[p[0]] = 1;
      var rec = kv['sb_cls_day_' + p[0] + '_r' + (p[1] || '1')];
      ((rec && rec.ids) || []).forEach(function (i) { closedId[i] = 1; });
    });
    function closedCarry(x, id) {
      if (id && closedId[id]) return true;
      return !!(x && x.date && x.date < day && closedDay[x.date]);
    }
    var sales = [];
    (salesDocs || []).forEach(function (d) {
      if (!d) return;
      var rec = null;
      if (typeof d.d === 'string') { try { rec = JSON.parse(d.d); } catch (e) { rec = null; } }
      if (!rec || typeof rec !== 'object') return;
      if (!rec.id) rec.id = d._id || '';
      if (!rec.date && d.date) rec.date = d.date;
      sales.push(rec);
    });
    var groups = {}, order = [];
    function touch(o) {
      var key = p30KeyOf(o);
      if (!groups[key]) { groups[key] = { key: key, fb: o.fb || '-', tt: o.tt || '-', items: [], sum: 0 }; order.push(key); }
      var g = groups[key];
      if (o.fb && (!g.fb || g.fb === '-')) g.fb = o.fb;
      if (o.tt && (!g.tt || g.tt === '-')) g.tt = o.tt;
      return g;
    }
    function add(o) {
      var g = touch(o);
      g.items.push({ id: o.id || o.saleId || '', no: (o.no === null || o.no === undefined) ? '' : String(o.no), amount: p30N(o.amount), paid: o.paid === 'paid' });
      g.sum += p30SaleVal(o);
    }
    sales.forEach(function (x) { if (p30Active(x) && (x.date || day) === day) add(x); });
    var seen = {};
    sales.forEach(function (x) { if (x.id) seen[x.id] = 1; });
    if (!onlyDay) {
      sales.forEach(function (x) {
        if (!p30Active(x) || x.packed) return;
        if ((x.date || day) === day) return;
        if (closedCarry(x, x.id)) return;
        add(x);
      });
    } else {
      /* 이전 날짜의 미처리 건 — 이 날짜 화면에 섞지 않고 '어느 날짜에 몇 명'인지만 알려 준다 */
      var lm = {};
      sales.forEach(function (x) {
        if (!p30Active(x) || x.packed) return;
        var xd = String(x.date || '');
        if (!xd || xd === day) return;
        if (closedCarry(x, x.id)) return;
        var lk = p30KeyOf(x);
        if (!lm[lk] || xd > lm[lk]) lm[lk] = xd;
      });
      var lc = {};
      Object.keys(lm).forEach(function (lk) { lc[lm[lk]] = (lc[lm[lk]] || 0) + 1; });
      left = Object.keys(lc).sort().reverse().map(function (d) { return { d: d, n: lc[d] }; });
    }
    (keepDocs || []).forEach(function (d) {
      if (!d) return;
      var rec = null;
      if (typeof d.v === 'string') { try { rec = JSON.parse(d.v); } catch (e) { rec = null; } }
      else if (d.v && typeof d.v === 'object') rec = d.v;
      if (!rec) return;
      (rec.items || []).forEach(function (it) {
        if (!p30Active(it) || !it.saleId || seen[it.saleId]) return;
        if (onlyDay && String(it.date || '') !== day) return;     /* v34 — 그 날짜 것만 */
        if (closedCarry(it, it.saleId)) return;
        add(it);
      });
    });
    var aiRaw = (kv['sb_ai_tags'] && typeof kv['sb_ai_tags'] === 'object' && !Array.isArray(kv['sb_ai_tags'])) ? kv['sb_ai_tags'] : {};
    /* v44 — 소급 백필된 187명 중 22명은 키가 대소문자 혼합(fb:Faii Kanokporn) → 소문자 별칭 키도 넣어 매칭 */
    var aiMap = {};
    Object.keys(aiRaw).forEach(function (key) {
      if (onlyDay) {
        var td = p30TagDate(aiRaw[key]);
        if (!td) { aiUndated++; return; }               /* 날짜 메타 없음 → 보관/미분류 */
        if (td !== day) { aiOtherDay++; return; }
      }
      aiMap[key] = aiRaw[key];
      var lk = String(key).toLowerCase().replace(/\s+/g, ' ').trim();
      if (lk && !(lk in aiMap)) aiMap[lk] = aiRaw[key];
    });
    var holdMap = (kv['sb_hold_by_fb'] && typeof kv['sb_hold_by_fb'] === 'object' && !Array.isArray(kv['sb_hold_by_fb'])) ? kv['sb_hold_by_fb'] : {};
    var list = order.map(function (k) {
      var g = groups[k];
      var shipFee = g.sum >= 100000 ? 0 : 5000;
      return { key: k, fb: g.fb, tt: g.tt, items: g.items, sum: g.sum, shipFee: shipFee, total: g.sum + shipFee,
               ai: p30AiOf(g, aiMap), hold: !!holdMap[k] };
    });
    return { day: day, groups: list, own: onlyDay, aiUndated: aiUndated, aiOtherDay: aiOtherDay, left: left };
  }

  /* 드림 정산 저장소 읽기 전용으로 불러오기 (60초 안에 불러온 적이 있으면 그대로) */
  function p30Load(force) {
    if (P30.loading) return;
    var tg = p30Target();
    if (!force && P30.ok && P30.day === tg.day && !!P30.own === tg.own && Date.now() - P30.at < 60000) return;
    var DDC = window.DDCloud;
    if (!DDC || typeof DDC.readShopColl !== 'function') { P30.err = true; try { drRefresh(); } catch (e) {} return; }
    P30.loading = true; P30.err = false;
    var seq = ++P30.seq;
    /* (v35 — 로딩 표시는 drPack35Html/drStaffHubHtml 이 직접 그린다) */
    Promise.all([
      DDC.readShopColl('dream-sales', 'sales'),
      DDC.readShopColl('dream-sales', 'keep'),
      DDC.readShopColl('dream-sales', 'kv')
    ]).then(function (res) {
      if (seq !== P30.seq) return;
      P30.loading = false;
      if (!res || !res[0] || !res[1] || !res[2]) { P30.err = true; }
      else {
        P30.err = false;
        var built = p30Build(res[0], res[1], res[2], { day: tg.day, onlyDay: tg.own });
        P30.day = built.day; P30.groups = built.groups; P30.own = built.own;
        P30.aiUndated = built.aiUndated; P30.aiOtherDay = built.aiOtherDay; P30.left = built.left || [];
        P30.at = Date.now(); P30.ok = true;
      }
      try { drRefresh(); } catch (e) {}
    }).catch(function () {
      if (seq !== P30.seq) return;
      P30.loading = false; P30.err = true;
      try { drRefresh(); } catch (e) {}
    });
  }

  function p30Find(key) {
    for (var i = 0; i < P30.groups.length; i++) if (P30.groups[i].key === key) return P30.groups[i];
    return null;
  }
  function p30SavedKey(day, key) { return P30_PRE + day + '|' + key; }
  function p30ReadSaved(day, key) {
    var raw = null;
    try { raw = localStorage.getItem(p30SavedKey(day, key)); } catch (e) { raw = null; }
    if (!raw) return null;
    try { var o = JSON.parse(raw); return (o && typeof o === 'object') ? o : null; } catch (e) { return null; }
  }
  function p30Save(key, st) {
    var raw = JSON.stringify({ pay: st.pay ? 1 : 0, ship: st.ship ? 1 : 0, cs: st.cs ? 1 : 0, packed: st.packed ? 1 : 0, at: Date.now() });
    try {
      if (typeof window.lsSet === 'function') window.lsSet(p30SavedKey(P30.day, key), raw);
      else localStorage.setItem(p30SavedKey(P30.day, key), raw);
    } catch (e) {}
  }
  /* 드림택배 items(주소·보류) · CS 보드(열린 CS) 를 손님 이름으로 찾기 위한 표 */
  function p30Idx() {
    var by = {}, cs = {};
    try {
      all().forEach(function (c) {
        [c.fb, c.tt].forEach(function (x) {
          var k = String(x || '').trim().toLowerCase();
          if (!k || k === '-') return;
          var e = by[k] || (by[k] = { addr: false, hold: false });
          if (String(c.address || '').trim()) e.addr = true;
          if (c.hold) e.hold = true;
        });
      });
    } catch (e) {}
    try {
      drCs().forEach(function (c) {
        if (c.doneAt) return;
        [c.fb, c.tt].forEach(function (x) {
          var k = String(x || '').trim().toLowerCase();
          if (k && k !== '-') cs[k] = 1;
        });
      });
    } catch (e) {}
    return { by: by, cs: cs };
  }
  function p30Default(g, idx) {
    var fbl = String(g.fb || '').trim().toLowerCase(), ttl = String(g.tt || '').trim().toLowerCase();
    var mi = (fbl && idx.by[fbl]) || (ttl && idx.by[ttl]) || null;
    var ai = g.ai || null;
    var pay = (ai && ai.payStatus) ? (ai.payStatus === 'paid')
      : ((ai && ai.tag) ? (ai.tag === 'paid')
      : (g.items.length > 0 && g.items.every(function (x) { return !!x.paid; })));
    var held = !!g.hold || !!(mi && mi.hold);
    /* v32 — AI 킵요청(ai.keep === true)이면 주소가 있어도 발송이 아니라 킵요청(ship = false) */
    var ship = (ai && ai.keep === true) ? false
      : ((ai && ai.delivery === true) ? true : (held ? false : !!(mi && mi.addr)));
    var cs = !!(idx.cs[fbl] || idx.cs[ttl] || (ai && ai.cs));
    return { pay: !!pay, ship: !!ship, cs: cs };
  }
  function p30StateOf(g, idx) {
    var def = p30Default(g, idx);
    var sv = p30ReadSaved(P30.day, g.key);
    return {
      pay: (sv && sv.pay !== undefined) ? !!sv.pay : def.pay,
      ship: (sv && sv.ship !== undefined) ? !!sv.ship : def.ship,
      cs: (sv && sv.cs !== undefined) ? !!sv.cs : def.cs,
      packed: sv ? !!sv.packed : false,
      manual: !!sv
    };
  }
  /* ═══ v42 (2026-12-30 · 지원님 승인 #58925) — 아침포장 카드 도장 · 하단 1줄 ═══
     ① 입금완료·발송 ② 입금완료·킵 ③ 입금완료(발송/킵 말 없음) ④ 바트 확인·입금주장 확인 ⑤ 미확인
     · 상태는 sb_ai_tags(g.ai) 의 payStatus/shipIntent 우선, 없으면 기존 tag·delivery·keep·note 로 판정
     · 미확인(⑤)은 도장도 하단 1줄도 넣지 않는다(빈칸 그대로) */
  function v42StateOf(g, st) {
    var ai = g.ai || {};
    var ps = ai.payStatus || '';
    if (!ps) {
      if (ai.tag === 'paid') ps = 'paid';
      else if (ai.tag === 'check') ps = /바트|บาท|thb/i.test(String(ai.note || '')) ? 'baht_check' : 'claim_check';
      else if (ai.tag === 'none') ps = 'unpaid';
    }
    var paid = (st && st.manual) ? !!st.pay : ((st && st.pay) || ps === 'paid');
    if (paid) ps = 'paid';
    else if (ps === 'paid') ps = 'claim_check';
    else if (!ps) ps = 'unpaid';
    var intent = '';
    if (ps === 'paid') {
      if (ai.shipIntent === 'ship' || ai.shipIntent === 'keep') intent = ai.shipIntent;
      else if (ai.keep === true) intent = 'keep';
      else if (ai.delivery === true) intent = 'ship';
    }
    var grade = (ps === 'paid') ? (intent === 'ship' ? 1 : (intent === 'keep' ? 2 : 3))
              : ((ps === 'baht_check' || ps === 'claim_check') ? 4 : 5);
    var kind = (ps === 'paid') ? (intent === 'ship' ? 'ship' : (intent === 'keep' ? 'keep' : 'paid'))
             : (ps === 'baht_check' ? 'baht' : (ps === 'claim_check' ? 'claim' : 'none'));
    return { payStatus: ps, intent: intent, grade: grade, kind: kind,
             payShots: ai.payShots || [], csShots: ai.csShots || [], depositName: ai.depositName || '' };
  }

  function p30Chk(g, k, on, title, sub) {
    return '<button type="button" class="p30-chk ' + k + (on ? ' on' : '') + '" data-act="p30chk" data-key="' + drEsc(g.key) + '" data-k="' + k + '" role="checkbox" aria-checked="' + (on ? 'true' : 'false') + '">' +
      '<span class="p30-cb" aria-hidden="true">✓</span>' +
      '<span class="p30-chb"><span class="p30-cht">' + drEsc(title) + '</span><span class="p30-chv">' + drEsc(sub) + '</span></span></button>';
  }
  function p30Card(r) {
    var g = r.g, st = r.st;
    var nm = (g.fb && g.fb !== '-') ? g.fb : ((g.tt && g.tt !== '-') ? g.tt : R('no_name'));
    var hasTt = !!(g.tt && g.tt !== '-');
    var src = hasTt ? (R('p30_src_tt') + ' <b>' + drEsc(g.tt) + '</b>') : (R('p30_src_fb') + ' <b>' + drEsc(g.fb) + '</b>');
    var parts = [st.pay ? R('p30_st_paid') : R('p30_st_need')];
    if (st.cs) parts.push(R('p30_cs_t'));
    if (st.ship) parts.push(R('p30_ship_t'));
    var pill = parts.join(' · ');
    var warnCls = (!st.pay || st.cs) ? ' warn' : '';
    var items = '';
    g.items.forEach(function (x) {
      items += '<div class="p30-item"><span class="p30-no">#' + drEsc(x.no || '-') + '</span><span class="p30-price">' + p30Won(x.amount) + drEsc(R('p30_won')) + '</span></div>';
    });
    var fee = g.shipFee > 0
      ? R('p30_fee').replace('{a}', p30Won(g.sum)).replace('{b}', p30Won(g.shipFee))
      : R('p30_fee_free').replace('{a}', p30Won(g.sum));
    var mode = st.ship ? 'ship' : 'keep';
    var wmTxt = st.ship ? R('p30_wm_ship') : R('p30_wm_keep');
    return '<article class="p30-card" data-key="' + drEsc(g.key) + '" data-mode="' + mode + '">' +
      '<div class="p30-wm" aria-hidden="true"><span>' + drEsc(wmTxt) + '</span></div>' +
      '<div class="p30-chead"><h3 class="p30-name">' + drEsc(nm) + '</h3>' +
        '<div class="p30-amt">' + p30Won(g.total) + '<small>' + drEsc(R('p30_won')) + '</small></div></div>' +
      '<div class="p30-badges"><span class="p30-cnt">' + R('p30_cnt').replace('{n}', g.items.length) + '</span>' +
        '<span class="p30-src' + (hasTt && drHasThai(g.tt) ? ' th' : '') + '">' + src + '</span>' +
        '<span class="p30-state' + warnCls + '">' + drEsc(pill) + '</span></div>' +
      '<div class="p30-items">' + items + '</div>' +
      '<div class="p30-fee">' + fee + '</div>' +
      '<div class="p30-ai"><div class="p30-aih"><span class="p30-ait">' + drEsc(R('p30_ai_head')) + '</span><span class="p30-ais">' + drEsc(R('p30_ai_sub')) + '</span></div>' +
        p30Chk(g, 'pay', st.pay, (st.pay ? R('p30_pay_on') : R('p30_pay_off')), (st.pay ? R('p30_pay_on_s') : R('p30_pay_off_s'))) +
        p30Chk(g, 'ship', st.ship, R('p30_ship_t'), (st.ship ? R('p30_ship_on_s') : R('p30_ship_off_s'))) +
        p30Chk(g, 'cs', st.cs, R('p30_cs_t'), (st.cs ? R('p30_cs_on_s') : R('p30_cs_off_s'))) +
      '</div>' +
      '<div class="p30-actions">' +
        '<button type="button" class="p30-pack' + (st.packed ? ' packed' : '') + '" data-act="p30pack" data-key="' + drEsc(g.key) + '" aria-pressed="' + (st.packed ? 'true' : 'false') + '">' + drEsc(st.packed ? R('p30_packed') : R('p30_pack')) + '</button>' +
        '<button type="button" class="p30-keep' + (!st.ship ? ' on' : '') + '" data-act="p30keep" data-key="' + drEsc(g.key) + '" aria-pressed="' + (!st.ship ? 'true' : 'false') + '">' + drEsc(R('p30_keep')) + '</button>' +
      '</div>' +
    '</article>';
  }
  function p30LoadingHtml() {
    return '<div class="p30-board"><div class="p30-msg">' + drEsc(R('p30_loading')) + '</div></div>';
  }
  function p30ErrHtml() {
    return '<div class="p30-board"><div class="p30-msg">' + drEsc(R('p30_err')) + '</div>' +
      '<button type="button" class="p30-retry" data-act="p30reload">' + drEsc(R('p30_reload')) + '</button></div>';
  }
  function drPackBoard() {
    var cur = VD || todayStr();
    if (ROLE === 'owner') {
      /* v34 — 사장님 ① 택배포장: 선택한 날짜만(이월 없음) · 지난 날짜는 그날 분류표 → 없으면 daylog 보관본 */
      var forCur = !!(P30.ok && P30.own && P30.day === cur);
      if (!VD) {
        if (forCur) return p30BoardHtml();
        return P30.err ? p30ErrHtml() : p30LoadingHtml();
      }
      if (forCur && P30.groups.length) return p30BoardHtml();
      if (!forCur && !P30.err && !P30.loading) return p30LoadingHtml();
      return drPastBoard(VD);
    }
    if (VD) return drPastBoard(VD);      /* v33 — 직원: 지난 날짜 보관본 = 그날 daylog.items (읽기 전용) */
    if (P30.err) return p30ErrHtml();
    if (!P30.ok) return p30LoadingHtml();
    return p30BoardHtml();
  }
  function p30BoardHtml() {
    var idx = p30Idx();
    var rows = P30.groups.map(function (g) {
      var st = p30StateOf(g, idx);
      return { g: g, st: st, done: st.pay && st.ship && !st.cs, warn: (!st.pay || st.cs) };
    });
    var counts = { all: rows.length, done: 0, warn: 0, ship: 0, cs: 0 };
    var totItems = 0, totAmt = 0;
    rows.forEach(function (r) {
      if (r.done) counts.done++;
      if (r.warn) counts.warn++;
      if (r.st.ship) counts.ship++;
      if (r.st.cs) counts.cs++;
      totItems += r.g.items.length;
      totAmt += r.g.total;
    });
    var f = P30.f || 'all';
    var show = rows.filter(function (r) {
      if (f === 'done') return r.done;
      if (f === 'warn') return r.warn;
      if (f === 'ship') return r.st.ship;
      if (f === 'cs') return r.st.cs;
      return true;
    });
    function chip(key, lab) {
      return '<button type="button" class="p30-chip' + (f === key ? ' on' : '') + '" data-act="p30f" data-f="' + key + '" role="tab" aria-selected="' + (f === key ? 'true' : 'false') + '">' + lab + ' <b>' + counts[key] + '</b></button>';
    }
    /* v34 — 사장님 택배포장: 날짜 표기 + 날짜별 분리 안내 (레이아웃·워터마크는 기존 그대로) */
    var ownNote = '';
    if (ROLE === 'owner' && P30.own) {
      var isT = (P30.day === todayStr());
      ownNote += '<div class="p30-ownnote">📅 <b>' + drEsc(drDayLabel(P30.day)) + '</b> · ' + drEsc(R(isT ? 'day_pack_only_t' : 'day_pack_list_t')) + '</div>';
      if (P30.aiUndated > 0) ownNote += '<div class="p30-undated">' + drEsc(R('p30_undated').replace('{n}', String(P30.aiUndated))) + '</div>';
      var ln = 0; (P30.left || []).forEach(function (x) { ln += x.n; });
      if (isT && ln > 0) ownNote += '<div class="p30-leftnote">' + drEsc(R('p30_prev_left').replace('{n}', String(ln))) + '</div>';
    }
    var h = '<div class="p30-board' + (ROLE === 'owner' && P30.own ? ' p30-own' : '') + '">' + ownNote +
      '<header class="p30-top" id="p30Top">' +
        '<div class="p30-sum">' + R('p30_sum').replace('{n}', counts.all).replace('{m}', totItems).replace('{w}', p30Won(totAmt)) + '</div>' +
        '<div class="p30-chips">' +
          '<div class="p30-chipsrow">' + chip('all', R('p30_f_all')) + chip('done', R('p30_f_done')) + chip('warn', R('p30_f_warn')) + '</div>' +
          '<div class="p30-chipsrow">' + chip('ship', R('p30_f_ship')) + chip('cs', R('p30_f_cs')) + '</div>' +
        '</div>' +
      '</header>' +
      '<div class="p30-guide"><span class="g-ico" aria-hidden="true">📝</span><span>' + R('p30_guide') + '</span></div>' +
      '<div class="p30-cards">';
    if (!rows.length) h += '<div class="p30-empty">' + drEsc(P30.own ? R('p30_day_empty').replace('{d}', drVdLabel(P30.day)) : R('p30_none')) + '</div>';
    else if (!show.length) h += '<div class="p30-empty">' + drEsc(R('p30_empty')) + '</div>';
    else show.forEach(function (r) { h += p30Card(r); });
    h += '</div>' +
      '<div class="p30-foot">' + R('p30_foot') + '</div>' +
      '</div>';
    return h;
  }

  /* ═══════════════════════════════════════════════════════════════════
     v32 (2026-12-23 · 지원님 승인 #39418) — 📦 아침 포장 🖨️ A4 출력 · 공유
     · 아래 바 `🖨️ A4 출력 · 공유` → 아침 포장 보드를 15명씩 `묶음 1/N` 으로 나눈 A4 미리보기
     · 열: 고객 | 상품번호 | 합계 | 입금 | 발송/킵요청  (드림 정산 A4 형식 그대로)
     · `📥 PNG 저장·공유` = 장마다 1240×1754 PNG 저장(폰은 공유 시트) · `🖨️ 인쇄 (PC)` = window.print()
     ═══════════════════════════════════════════════════════════════════ */
  var A4P = false;                   /* A4 미리보기 열림 */
  var A4C = { key: '', pages: [], stamp: '' };   /* 마지막으로 만든 묶음 PNG (같은 내용이면 다시 안 만든다) */
  var A4W = 1240, A4H = 1754, A4M = 56;
  var A4_FONT = '"Pretendard Variable","Pretendard","Malgun Gothic","Apple SD Gothic Neo","Noto Sans Thai",sans-serif';

  function a4Font(ctx, size, weight) { ctx.font = (weight || 500) + ' ' + Math.round(size) + 'px ' + A4_FONT; }
  /* 한 칸에 들어가게 글자를 잘라 줄로 나눔 (마지막 줄은 …) — 드림 정산 A4 와 같은 규칙 */
  function a4Cut(ctx, text, maxW, maxLines) {
    var str = String(text == null ? '' : text);
    var out = [], line = '', i = 0;
    for (; i < str.length; i++) {
      var ch = str[i];
      if (line && ctx.measureText(line + ch).width > maxW) {
        if (out.length === maxLines - 1) break;
        out.push(line);
        line = ch;
      } else line += ch;
    }
    if (i >= str.length) out.push(line);
    else {
      var tail = line;
      while (tail && ctx.measureText(tail + '…').width > maxW) tail = tail.slice(0, -1);
      out.push(tail + '…');
    }
    return out.length ? out : [''];
  }
  /* 표 하나: 들어가는 가장 큰 글자 크기를 고르고, 넘치면 아랫줄부터 자름 */
  function a4Table(ctx, cols, rows, footCells, x, top, w, bottom) {
    var PAD = 12;
    var space = bottom - top;
    function layout(fs) {
      var lineH = Math.round(fs * 1.34);
      var padY = Math.round(fs * 0.42);
      var widths = cols.map(function (c) { return Math.round(w * c.f); });
      widths[widths.length - 1] += w - widths.reduce(function (s, v) { return s + v; }, 0);
      a4Font(ctx, fs * 0.9, 800);
      var headH = lineH + padY * 2;
      a4Font(ctx, fs, 500);
      var laid = rows.map(function (r) {
        var lines = 1;
        var cells = r.map(function (val, i) {
          var ls = a4Cut(ctx, val, widths[i] - PAD * 2, 2);
          if (ls.length > lines) lines = ls.length;
          return ls;
        });
        return { cells: cells, h: Math.max(lineH * lines + padY * 2, Math.round(fs * 2.1)) };
      });
      a4Font(ctx, fs * 0.95, 800);
      var footH = footCells ? lineH + padY * 2 : 0;
      if (laid.length && laid.length <= 40) {
        var target = Math.min(Math.floor((space - headH - footH) / laid.length), Math.round(fs * 3.4), 130);
        if (target > 0) laid.forEach(function (r) { if (target > r.h) r.h = target; });
      }
      var totalH = headH + footH + laid.reduce(function (s, r) { return s + r.h; }, 0);
      return { fs: fs, lineH: lineH, padY: padY, widths: widths, headH: headH, footH: footH, rows: laid, totalH: totalH };
    }
    var sizes = [30, 27, 24, 22, 20, 18, 16, 14, 13];
    var L = layout(sizes[0]);
    for (var i = 0; i < sizes.length; i++) {
      L = layout(sizes[i]);
      if (top + L.totalH <= bottom) break;
    }
    var shown = L.rows, omitted = 0;
    if (top + L.totalH > bottom) {
      var avail = bottom - top - L.headH - L.footH;
      var acc = 0, n = 0;
      while (n < L.rows.length && acc + L.rows[n].h <= avail - L.lineH * 2) { acc += L.rows[n].h; n++; }
      shown = L.rows.slice(0, n);
      omitted = L.rows.length - n;
    }
    var xs = [], cx = x;
    L.widths.forEach(function (wd) { xs.push(cx); cx += wd; });
    var y = top;
    function hline(y0, color) {
      ctx.strokeStyle = color;
      ctx.beginPath();
      ctx.moveTo(x, y0 + 0.5);
      ctx.lineTo(x + w, y0 + 0.5);
      ctx.stroke();
    }
    function txOf(c, i2) { return (c.al === 'right') ? (xs[i2] + L.widths[i2] - PAD) : (xs[i2] + PAD); }
    ctx.fillStyle = '#eeeeee';
    ctx.fillRect(x, y, w, L.headH);
    a4Font(ctx, L.fs * 0.9, 800);
    ctx.fillStyle = '#111111';
    cols.forEach(function (c, i3) {
      ctx.textAlign = c.al === 'right' ? 'right' : 'left';
      ctx.fillText(c.k, txOf(c, i3), y + L.headH / 2);
    });
    y += L.headH;
    ctx.lineWidth = 2;
    hline(y, '#111111');
    a4Font(ctx, L.fs, 500);
    shown.forEach(function (r) {
      cols.forEach(function (c, i4) {
        ctx.textAlign = c.al === 'right' ? 'right' : 'left';
        var tx = txOf(c, i4);
        var lines = r.cells[i4];
        var blockTop = y + (r.h - lines.length * L.lineH) / 2;
        lines.forEach(function (ln, k2) { ctx.fillText(ln, tx, blockTop + L.lineH * (k2 + 0.5)); });
      });
      y += r.h;
      ctx.lineWidth = 1;
      hline(y, '#d5d5d5');
    });
    if (footCells) {
      ctx.fillStyle = '#f4f4f4';
      ctx.fillRect(x, y, w, L.footH);
      a4Font(ctx, L.fs * 0.95, 800);
      ctx.fillStyle = '#111111';
      footCells.forEach(function (val, i5) {
        if (i5 >= cols.length) return;
        ctx.textAlign = cols[i5].al === 'right' ? 'right' : 'left';
        var ls = a4Cut(ctx, val, L.widths[i5] - PAD * 2, 1);
        ctx.fillText(ls[0], txOf(cols[i5], i5), y + L.footH / 2);
      });
      y += L.footH;
      ctx.lineWidth = 2;
      hline(y, '#111111');
    }
    ctx.lineWidth = 2;
    ctx.strokeStyle = '#111111';
    ctx.strokeRect(x + 1, top + 1, w - 2, y - top - 2);
    return { y: y, omitted: omitted };
  }

  function a4Stamp() {
    var d = new Date();
    var hh = (d.getHours() < 10 ? '0' : '') + d.getHours();
    var mm = (d.getMinutes() < 10 ? '0' : '') + d.getMinutes();
    return (P30.day || todayStr()) + ' ' + hh + ':' + mm;
  }
  /* 지금 아침 포장 보드(필터 상관없이 전체) → A4 줄 · 15명씩 묶음
     v33 — 지난 날짜 보관본을 보고 있으면 그날 daylog.items 로 만든다(입금·발송 상태는 보관본에 없어 — / 📦 보관) */
  function a4PastModel(d) {
    var rec = getDaylog(d);
    var items = (rec && Array.isArray(rec.items)) ? rec.items : [];
    var rows = items.filter(function (it) {
      return it && (String(it.name || '').trim() || String(it.fb || '').trim() || String(it.phone || '').trim());
    }).map(function (it) {
      var amt = Number(it.amount);
      if (!isFinite(amt)) amt = 0;
      var nm = String(it.fb || '').trim(), tt = String(it.name || '').trim();
      var g = { key: 'p:' + String(it.id || ''), fb: nm || tt || R('no_name'), tt: (nm && tt && nm !== tt) ? tt : '-',
                items: [{ no: '', amount: amt }], sum: amt, shipFee: 0, total: amt };
      return { g: g, st: { pay: false, ship: false }, past: true };
    });
    var m = { day: d, rows: rows, n: rows.length, items: rows.length, ship: 0, keep: 0, unpaid: 0, total: 0, pages: [], past: true };
    rows.forEach(function (r) { m.total += r.g.total; });
    var pagesN = Math.max(1, Math.ceil(m.n / 15));
    var size = Math.max(1, Math.ceil(m.n / pagesN));
    for (var i = 0; i < pagesN; i++) m.pages.push(rows.slice(i * size, (i + 1) * size));
    return m;
  }
  function a4Model() {
    if (VD) return a4PastModel(VD);
    var idx = p30Idx();
    var rows = P30.groups.map(function (g) { return { g: g, st: p30StateOf(g, idx) }; });
    var m = { day: P30.day || todayStr(), rows: rows, n: rows.length, items: 0, ship: 0, keep: 0, unpaid: 0, total: 0, pages: [] };
    rows.forEach(function (r) {
      m.items += r.g.items.length;
      if (r.st.ship) m.ship++; else m.keep++;
      if (!r.st.pay) m.unpaid++;
      m.total += r.g.total;
    });
    var pagesN = Math.max(1, Math.ceil(m.n / 15));
    var size = Math.max(1, Math.ceil(m.n / pagesN));
    for (var i = 0; i < pagesN; i++) m.pages.push(rows.slice(i * size, (i + 1) * size));
    return m;
  }
  function a4Nm(g) { return (g.fb && g.fb !== '-') ? g.fb : ((g.tt && g.tt !== '-') ? g.tt : R('no_name')); }
  function a4No(g) {
    var a = g.items.map(function (x) { return x.no; }).filter(function (x) { return x !== '' && x !== null && x !== undefined; });
    return a.length ? a.join(' · ') : '-';
  }
  function a4Sum(m) {
    if (m && m.past) return R('a4_sum_past').replace('{n}', m.n).replace('{m}', m.items).replace('{w}', p30Won(m.total)).replace('{d}', mmdd(m.day));
    return R('a4_sum').replace('{n}', m.n).replace('{m}', m.items).replace('{s}', m.ship)
      .replace('{k}', m.keep).replace('{u}', m.unpaid).replace('{w}', p30Won(m.total));
  }
  function a4PayCell(r) { return r.past ? R('a4_none') : (r.st.pay ? R('a4_paid') : R('a4_unpaid')); }
  function a4StCell(r) { return r.past ? R('a4_st_arch') : (r.st.ship ? R('a4_st_ship') : R('a4_st_keep')); }
  function a4Title(m, pi, pagesN) {
    var t = L3('드림택배', 'ดรีม พัสดุ', 'Dream Delivery') + ' · ' + R('a4_title');
    if (pagesN > 1) t += ' · ' + R('a4_bundle').replace('{i}', pi + 1).replace('{n}', pagesN);
    return t;
  }
  function a4FileName(m, pi) {
    var ymd = String(m.day || '').replace(/-/g, '');
    var n = m.pages.length;
    return '드림택배_아침포장_A4_' + ymd + (n > 1 ? '_' + (pi + 1) + 'of' + n : '') + '.png';
  }
  /* A4 한 장(묶음)을 1240×1754 PNG 로 — 드림 정산 A4 와 같은 그림 */
  function a4CanvasPage(m, rows, pi, stamp) {
    var pagesN = m.pages.length;
    var cv = document.createElement('canvas');
    cv.width = A4W; cv.height = A4H;
    var ctx = cv.getContext('2d');
    ctx.fillStyle = '#ffffff';
    ctx.fillRect(0, 0, A4W, A4H);
    ctx.textBaseline = 'middle';
    var M = A4M, W = A4W - M * 2;
    var y = M;
    a4Font(ctx, 38, 800);
    ctx.fillStyle = '#111111';
    ctx.textAlign = 'left';
    ctx.fillText(a4Title(m, pi, pagesN), M, y + 18);
    a4Font(ctx, 19, 500);
    ctx.fillStyle = '#333333';
    ctx.textAlign = 'right';
    ctx.fillText(R('a4_today').replace('{d}', m.day), A4W - M, y + 4);
    ctx.fillText(R('a4_printed').replace('{t}', stamp), A4W - M, y + 30);
    y += 54;
    ctx.strokeStyle = '#111111';
    ctx.lineWidth = 3;
    ctx.beginPath();
    ctx.moveTo(M, y);
    ctx.lineTo(M + W, y);
    ctx.stroke();
    y += 18;
    a4Font(ctx, 20, 700);
    ctx.fillStyle = '#111111';
    ctx.textAlign = 'left';
    var sumLines = a4Cut(ctx, a4Sum(m), W, 3);
    sumLines.forEach(function (ln, k) { ctx.fillText(ln, M, y + 12 + k * 29); });
    y += sumLines.length * 29 + 14;
    var cols = [
      { k: R('a4_h_cust'), f: 0.34, al: 'left' },
      { k: R('a4_h_no'), f: 0.25, al: 'left' },
      { k: R('a4_h_sum'), f: 0.15, al: 'right' },
      { k: R('a4_h_pay'), f: 0.11, al: 'left' },
      { k: R('a4_h_st'), f: 0.15, al: 'left' }
    ];
    var trows = rows.map(function (r) {
      return [a4Nm(r.g), a4No(r.g), p30Won(r.g.total), a4PayCell(r), a4StCell(r)];
    });
    var pSum = 0;
    rows.forEach(function (r) { pSum += r.g.total; });
    var foot = [
      R('a4_tot').replace('{n}', rows.length).replace('{i}', pi + 1).replace('{p}', pagesN),
      R('a4_all').replace('{n}', m.n).replace('{w}', p30Won(m.total)),
      p30Won(pSum) + R('p30_won'), '', ''
    ];
    var bottom = A4H - M - 44;
    var res = a4Table(ctx, cols, trows, foot, M, y, W, bottom);
    if (res.omitted > 0) {
      a4Font(ctx, 14, 700);
      ctx.fillStyle = '#b42318';
      ctx.textAlign = 'right';
      ctx.fillText('+' + res.omitted, M + W, res.y + 12);
    }
    a4Font(ctx, 17, 500);
    ctx.fillStyle = '#444444';
    ctx.textAlign = 'left';
    ctx.fillText(R('a4_brand'), M, A4H - M - 10);
    ctx.textAlign = 'right';
    ctx.fillText(stamp, A4W - M, A4H - M - 10);
    return cv;
  }
  function a4Pages(m) {
    var key = [m.day, m.n, m.items, m.ship, m.total, LANG].join('|');
    if (A4C.key === key && A4C.pages.length) return A4C.pages;
    a4Revoke();
    var stamp = a4Stamp();
    var out = [];
    m.pages.forEach(function (rows, i) {
      var url = '', blob = null;
      try {
        var durl = a4CanvasPage(m, rows, i, stamp).toDataURL('image/png');
        var bin = atob(durl.split(',')[1] || '');
        var u8 = new Uint8Array(bin.length);
        for (var j = 0; j < bin.length; j++) u8[j] = bin.charCodeAt(j);
        blob = new Blob([u8], { type: 'image/png' });
        url = URL.createObjectURL(blob);
      } catch (e) { blob = null; url = ''; }
      out.push({ url: url, blob: blob, name: a4FileName(m, i), label: (i + 1) + '/' + m.pages.length });
    });
    A4C = { key: key, pages: out, stamp: stamp };
    return out;
  }
  function a4Revoke() {
    try {
      (A4C.pages || []).forEach(function (pg) {
        if (pg.url && pg.url.indexOf('blob:') === 0) { try { URL.revokeObjectURL(pg.url); } catch (e) {} }
      });
    } catch (e2) {}
  }
  /* 미리보기 종이(화면) — 승인 시안 그대로 (고객 | 상품번호 | 합계 | 입금 | 발송/킵요청) */
  function a4Sheet(m, rows, pi, stamp) {
    var pagesN = m.pages.length;
    var h = '<div class="a4sheet">' +
      '<div class="a4sh-head"><div class="a4sh-title">' + drEsc(a4Title(m, pi, pagesN)) + '</div>' +
      '<div class="a4sh-meta">' + drEsc(R('a4_today').replace('{d}', m.day)) + '<br />' + drEsc(R('a4_printed').replace('{t}', stamp)) + '</div></div>' +
      '<div class="a4sh-rule"></div>' +
      '<div class="a4sh-sum">' + drEsc(a4Sum(m)) + '</div>' +
      '<table class="a4sh-tbl"><colgroup><col /><col style="width:22%" /><col style="width:13%" /><col style="width:12%" /><col style="width:16%" /></colgroup>' +
      '<thead><tr><th>' + drEsc(R('a4_h_cust')) + '</th><th>' + drEsc(R('a4_h_no')) + '</th><th class="r">' + drEsc(R('a4_h_sum')) + '</th><th>' + drEsc(R('a4_h_pay')) + '</th><th>' + drEsc(R('a4_h_st')) + '</th></tr></thead><tbody>';
    var pSum = 0;
    rows.forEach(function (r) {
      pSum += r.g.total;
      var nm = a4Nm(r.g);
      h += '<tr><td class="c-nm' + (drHasThai(nm) ? ' th' : '') + '">' + drEsc(nm) + '</td>' +
        '<td class="c-no">' + drEsc(a4No(r.g)) + '</td>' +
        '<td class="c-amt">' + p30Won(r.g.total) + '</td>' +
        '<td class="c-pay">' + drEsc(a4PayCell(r)) + '</td>' +
        '<td class="c-st ' + (r.past ? 'past' : (r.st.ship ? 'ship' : 'keep')) + '">' + drEsc(a4StCell(r)) + '</td></tr>';
    });
    h += '</tbody><tfoot><tr><td colspan="5"><div class="a4-tot"><span>' +
      drEsc(R('a4_tot').replace('{n}', rows.length).replace('{i}', pi + 1).replace('{p}', pagesN)) + '</span>' +
      '<span class="s">' + drEsc(R('a4_all').replace('{n}', m.n).replace('{w}', p30Won(m.total))) + '</span>' +
      '<span>' + p30Won(pSum) + drEsc(R('p30_won')) + '</span></div></td></tr></tfoot></table>' +
      '<div class="a4sh-foot"><span>' + drEsc(R('a4_brand')) + '</span><span>' + drEsc(stamp) + '</span></div>' +
      '</div>';
    return h;
  }
  /* 미리보기 위치: 탭 바로 아래 ~ 아래 고정 바 위 (탭·아래 바는 그대로 보이고 누를 수 있다) */
  function a4Place() {
    var sc = $('dA4Scrim');
    if (!sc) return;
    var root = $('ddRole');
    var nav = root ? root.querySelector(ROLE === 'owner' ? '#dModes' : '#dStaffTabs') : null;
    var top = 8, bh = 76;
    try {
      if (nav) { var r = nav.getBoundingClientRect(); if (r.height) top = Math.max(8, Math.round(r.bottom + 4)); }
      var pb = document.getElementById('dPastBar');
      if (pb && pb.offsetHeight) { var pr2 = pb.getBoundingClientRect(); if (pr2.bottom) top = Math.max(top, Math.round(pr2.bottom + 4)); }
    } catch (e) {}
    try {
      var bar = root ? root.querySelector('.d-bar') : null;
      if (bar) { var b = bar.getBoundingClientRect(); if (b.height) bh = Math.round(b.height); }
    } catch (e2) {}
    try { sc.style.top = top + 'px'; sc.style.bottom = bh + 'px'; } catch (e3) {}
  }
  function drA4Paint() {
    var root = $('ddRole');
    if (!root) return;
    var cur = $('dA4Scrim');
    var on = !!(A4P && ROLE && ((ROLE === 'staff' && (STAB || 'pack') === 'pack') || (ROLE === 'owner' && OVIEW === 'pack')));
    if (!on) {
      if (cur && cur.parentNode) cur.parentNode.removeChild(cur);
      A4P = false;
      return;
    }
    var fresh = false;
    if (!cur || cur.parentNode !== root) {
      cur = document.createElement('div');
      cur.className = 'd-scrim a4-scrim';
      cur.id = 'dA4Scrim';
      cur.addEventListener('click', function (ev) { if (ev.target === cur) { A4P = false; drRefresh(); } });
      root.appendChild(cur);
      fresh = true;
    }
    var prevTop = 0;
    var prevBody = cur.querySelector('.a4-body');
    if (prevBody) prevTop = prevBody.scrollTop || 0;
    var h = '<section class="a4-modal" role="dialog" aria-modal="true" aria-label="' + drEsc(R('bar_a4')) + '">' +
      '<div class="a4-body" id="dA4Body">';
    if (!VD && !P30.ok) {
      h += '<div class="a4-msg">' + drEsc(R('a4_loading')) + '</div>';
    } else {
      var m = a4Model();
      if (!m.n) h += '<div class="a4-msg">' + drEsc(VD ? R('dd_past_empty').replace('{d}', drVdLabel(VD)) : R('a4_empty')) + '</div>';
      else {
        var pages = a4Pages(m);
        var stamp = A4C.stamp || a4Stamp();
        m.pages.forEach(function (rows, i) {
          var pg = pages[i] || { url: '', name: '' };
          var cap = R('a4_cap').replace('{i}', i + 1).replace('{n}', m.pages.length).replace('{d}', m.day);
          h += '<figure class="a4-fig">' +
            '<figcaption class="a4-cap"><span class="a4-cap-t">' + drEsc(cap) + '</span>' +
            '<a class="a4-dl" href="' + drEsc(pg.url) + '" download="' + drEsc(pg.name) + '">📥 ' + (i + 1) + '/' + m.pages.length + '</a></figcaption>' +
            a4Sheet(m, rows, i, stamp) + '</figure>';
        });
      }
    }
    h += '</div>' +
      '<div class="a4-acts">' +
      '<button type="button" class="btn primary" data-act="a4save">' + drEsc(R('a4_save')) + '</button>' +
      '<button type="button" class="btn second" data-act="a4print">' + drEsc(R('a4_print')) + '</button>' +
      '</div></section>';
    cur.innerHTML = h;
    var nb2 = $('dA4Body');
    if (nb2 && (fresh || prevTop)) nb2.scrollTop = fresh ? 0 : prevTop;
    a4Place();
  }
  function a4Download(pg) {
    try {
      var a = document.createElement('a');
      a.href = pg.url;
      a.download = pg.name;
      a.rel = 'noopener';
      a.style.display = 'none';
      document.body.appendChild(a);
      a.click();
      setTimeout(function () { try { a.parentNode && a.parentNode.removeChild(a); } catch (e) {} }, 5000);
    } catch (e) {}
  }
  function a4FileOf(pg) {
    try {
      if (pg && pg.blob) return new File([pg.blob], pg.name, { type: 'image/png' });
      var bin = atob(String(pg.url || '').split(',')[1] || '');
      var u8 = new Uint8Array(bin.length);
      for (var i = 0; i < bin.length; i++) u8[i] = bin.charCodeAt(i);
      return new File([u8], pg.name, { type: 'image/png' });
    } catch (e) { return null; }
  }
  /* 📥 PNG 저장·공유 — 실제 PNG 파일 (폰은 공유 시트 · PC 는 내려받기 폴더) */
  function drA4Save() {
    if (!P30.ok) { toast(R('a4_loading')); return; }
    var m = a4Model();
    if (!m.n) { toast(R('a4_empty')); return; }
    var pages = a4Pages(m);
    if (!pages.length) { toast(R('a4_empty')); return; }
    var files = [], canShare = false;
    try {
      pages.forEach(function (pg) { var f = a4FileOf(pg); if (f) files.push(f); });
      canShare = !!(files.length === pages.length && navigator.share && navigator.canShare && navigator.canShare({ files: files }));
    } catch (e) { canShare = false; }
    if (canShare) {
      try {
        navigator.share({ files: files, title: pages.length > 1 ? (a4Title(m, 0, pages.length)) : pages[0].name }).then(function () {
          toast(R('a4_saved').replace('{n}', pages.length));
        }, function (err) {
          if (err && (err.name === 'AbortError' || err.code === 20)) return;
          pages.forEach(function (pg, i) { setTimeout(function () { a4Download(pg); }, i * 450); });
        });
        return;
      } catch (e2) {}
    }
    pages.forEach(function (pg, i) { setTimeout(function () { a4Download(pg); }, i * 450); });
    toast(R('a4_saved').replace('{n}', pages.length));
  }
  /* 🖨️ 인쇄 (PC) — 만든 PNG 를 A4 한 장씩 인쇄 영역에 넣고 window.print() */
  function drA4Print() {
    if (!P30.ok) { toast(R('a4_loading')); return; }
    var m = a4Model();
    if (!m.n) { toast(R('a4_empty')); return; }
    var pages = a4Pages(m);
    if (!pages.length) { toast(R('a4_empty')); return; }
    var area = $('dA4PrintArea');
    if (!area) {
      area = document.createElement('div');
      area.id = 'dA4PrintArea';
      document.body.appendChild(area);
    }
    area.innerHTML = pages.map(function (pg) { return '<img src="' + drEsc(pg.url) + '" alt="" />'; }).join('');
    try { document.body.classList.add('dd-a4-print'); } catch (e) {}
    var done = false;
    function fin() {
      if (done) return;
      done = true;
      try { document.body.classList.remove('dd-a4-print'); } catch (e2) {}
      setTimeout(function () { try { area.innerHTML = ''; } catch (e3) {} }, 600);
    }
    try { window.addEventListener('afterprint', fin, { once: true }); } catch (e4) {}
    try {
      window.print();
      toast(R('a4_printing'));
    } catch (e5) {}
    fin();
  }

  /* ── 처음 ─────────────────────────────────────────────── */
  function drInit() {
    aiNode = $('mode-ai');
    aiParent = aiNode ? aiNode.parentNode : null;
    cloudBar = $('cloudBar');
    drWireSettings();
    /* 기존 화면(.wrap)은 새 화면만 쓰므로 처음부터 숨긴다 (잠금 화면 뒤로도 안 보이게) */
    document.body.classList.add('dd-role-on');
    var ok = '', role = '';
    try { ok = localStorage.getItem('dd_pin_ok') || ''; role = localStorage.getItem('dd_role') || ''; } catch (e) {}
    /* 2026-12-16 역할 화면으로 바꾸기 전에 잠금을 풀어 둔 기기는 **한 번 더 번호를 넣게** 한다
       (사장 폰이 '직원용'으로 바로 열리면 헷갈리므로 — 1515 / 3535 중에 고르게) */
    if (ok && role !== 'owner' && role !== 'staff') {
      try { localStorage.removeItem('dd_pin_ok'); } catch (e2) {}
      ok = '';
    }
    /* v38 — PIN 이 이미 통과된 기기도 열 때는 항상 직원 3버튼 허브로 시작 */
    if (ok) drEnter('staff', { startHub: true });
  }
  if (document.readyState === 'loading') document.addEventListener('DOMContentLoaded', drInit);
  else drInit();

  /* 앱이 다시 그릴 때(다른 기기 저장 반영 · 언어 변경 · 내 저장) 새 화면도 같이 */
  var __ddRefresh0 = window.DD_REFRESH;
  window.DD_REFRESH = function () {
    if (__ddRefresh0) { try { __ddRefresh0(); } catch (e) {} }
    try { drRefresh(); } catch (e) { console.warn('[dd] role refresh', e); }
  };
  var __ddRenderAllRole = renderAll;
  renderAll = function () {
    __ddRenderAllRole();
    try { drRefresh(); } catch (e) { console.warn('[dd] role refresh', e); }
  };

  /* 송장 대상 = **사장이 확인한 건**만 (직원이 '송장 대상'으로 표시만 한 건은 사장 확인에 남긴다).
     CJ 송장 엑셀·오늘 마감·보관함이 모두 이 목록을 쓴다. */
  var __ddShipList = shipList;
  shipList = function () {
    return __ddShipList().filter(function (c) { return drOwnerOk(c); });
  };

  /* v29 — AI 테스트 큰 화면(cs_review, extra.js)에서 쓰는 복사·새 창·페북 주소 도구를 바깥에 연결 */
  window.__ddCopyText = drCopyText;
  window.__ddOpenUrl = drOpenUrl;
  window.__ddFbUrl = drFbUrl;
})();
