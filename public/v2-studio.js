// language: JavaScript ES2022, file: public/v2-studio.js, target: Browser
// Modular Seam: 3-Tier Markdown/FTS5 Memory Studio, AGY CLI Subscription Router, Live WebSocket & Scheduler
(function () {
  const V2 = {
    ws: null,
    wsConnected: false,
    engineVersion: '2.0',
    memorySummary: { totalDocs: null, totalRules: null, recentEvents: [] },
    memoryOverview: null,
    selectedTier: 'chung',
    selectedTarget: 'chi-dao-chu-du-an',
    selectedDoc: null,
    rawEditMode: false,
    ftsQuery: '',
    ftsStaff: 'hanh',
    ftsPage: 'VN Rạp Phim Hào Môn',
    ftsResult: null,
    aiEngine: {
      mode: 'agy_cli',
      agyAvailable: true,
      zeroApiCost: true,
      models: [],
      staffModels: {},
      honestLimit: '',
    },
    scheduler: { enabled: false, intervalMinutes: 30, autoCeo: false, nextRunAt: null },
    look: localStorage.getItem('halichi_look') || 'emerald',
  };

  function applyLook(lookName) {
    V2.look = lookName === 'plum' ? 'plum' : 'emerald';
    document.body.dataset.look = V2.look;
    try {
      localStorage.setItem('halichi_look', V2.look);
    } catch {}
  }

  function actorKeyFromProfile() {
    if (window.halichiSessionActor && window.halichiSessionActor !== 'viewer') {
      return window.halichiSessionActor;
    }
    if (typeof currentProfile === 'undefined' || !currentProfile?.name) return 'linh';
    if (currentProfile.username) return String(currentProfile.username).toLowerCase();
    const nm = String(currentProfile.name).trim().toLowerCase();
    if (nm.includes('chủ dự án') || nm === 'owner') return 'owner';
    if (nm.includes('linh cute')) return 'linhcute';
    if (nm.startsWith('linh')) return 'linh';
    if (nm.includes('vân') || nm.includes('van')) return 'van';
    if (nm.includes('hành') || nm.includes('hanh')) return 'hanh';
    if (nm.includes('tuân') || nm.includes('tuan')) return 'tuan';
    if (nm.includes('vũ') || nm.includes('vu')) return 'vu';
    if (nm.includes('thủy') || nm.includes('thuy')) return 'thuy';
    if (nm.includes('lan')) return 'lan';
    if (nm.includes('thảo') || nm.includes('thao')) return 'thao';
    return 'viewer';
  }

  function canCurrentActorWrite(tier, target) {
    const ak = actorKeyFromProfile();
    if (ak === 'owner') return true;
    if (tier === 'chung') return ['linh', 'linhcute'].includes(ak);
    if (tier === 'pages') return ['linh', 'thuy', 'lan', 'thao'].includes(ak);
    if (tier === 'rieng') return ak === target;
    return false;
  }

  async function ensureSessionToken() {
    if (window.halichiSessionToken) return window.halichiSessionToken;
    const st = await fetch('./api/state').then((r) => (r.ok ? r.json() : null)).catch(() => null);
    if (st && st.sessionToken) {
      window.halichiSessionToken = st.sessionToken;
      if (st.sessionActor === 'viewer') {
        const ak = actorKeyFromProfile() || 'linh';
        await fetch('./api/session', {
          method: 'POST',
          headers: { 'Content-Type': 'application/json', 'X-Halichi-Token': st.sessionToken },
          body: JSON.stringify({ actor: ak }),
        }).catch(() => {});
        window.halichiSessionActor = ak;
      } else if (st.sessionActor) {
        window.halichiSessionActor = st.sessionActor;
      }
    }
    return window.halichiSessionToken || '';
  }

  async function v2Api(path, body) {
    if (typeof staticHostMode !== 'undefined' && staticHostMode) {
      return v2OfflineFallback(path, body);
    }
    const tok = await ensureSessionToken();
    const hdrs = {};
    if (body) hdrs['Content-Type'] = 'application/json';
    if (tok) hdrs['X-Halichi-Token'] = tok;
    const res = await fetch('./api/' + path, {
      method: body ? 'POST' : 'GET',
      headers: hdrs,
      body: body ? JSON.stringify(body) : undefined,
    });
    const data = await res.json().catch(async () => ({ ok: false, error: await res.text() }));
    if (!res.ok) {
      throw new Error(data.error || `HTTP ${res.status}`);
    }
    return data;
  }

  function v2OfflineFallback(path) {
    if (path === 'memory/overview') {
      return {
        ok: true,
        totalDocs: 15,
        totalRules: 28,
        tiers: {
          chung: [
            { tier: 'chung', target: 'chi-dao-chu-du-an', title: 'Chỉ đạo Chiến lược Dài hạn', ruleCount: 3 },
            { tier: 'chung', target: 'luat-an-toan-bkt', title: 'Luật An toàn Bật Kiếm Tiền', ruleCount: 4 },
            { tier: 'chung', target: 'cong-thuc-thang-lon', title: 'Công thức Hook Nổ View', ruleCount: 3 },
          ],
          pages: [
            { tier: 'pages', target: 'vn-rap-phim-hao-mon', title: 'VN Rạp Phim Hào Môn', ruleCount: 3 },
            { tier: 'pages', target: 'vn-phim-gia-dinh', title: 'VN Phim Gia Đình', ruleCount: 3 },
            { tier: 'pages', target: 'us-family-drama-shorts', title: 'US Family Drama Shorts', ruleCount: 3 },
          ],
          rieng: ['linh', 'van', 'hanh', 'tuan', 'vu', 'linhcute', 'thuy', 'lan', 'thao'].map((k) => ({
            tier: 'rieng',
            target: k,
            title: 'Sổ tay riêng: ' + k.toUpperCase(),
            displayName: k.toUpperCase(),
            ruleCount: 1,
          })),
        },
        recentEvents: [],
      };
    }
    return {
      ok: true,
      tier: V2.selectedTier,
      target: V2.selectedTarget,
      title: 'Chế độ xem tĩnh (GitHub Pages)',
      relPath: `bo-nho/${V2.selectedTier}/${V2.selectedTarget}.md`,
      rules: ['Chạy Chay-Van-Phong-Ao.bat trên máy để ghi/đọc trực tiếp SQLite FTS5 & agy.exe.'],
      rawMarkdown: '# Chế độ Tĩnh\n\n- Khởi động backend/app.py để đồng bộ trực tiếp.',
    };
  }

  function connectWebSocket() {
    if (typeof staticHostMode !== 'undefined' && staticHostMode) return;
    try {
      const proto = location.protocol === 'https:' ? 'wss:' : 'ws:';
      const ws = new WebSocket(`${proto}//${location.host}/ws`);
      V2.ws = ws;
      ws.onopen = () => {
        V2.wsConnected = true;
        renderTelemetryStrip();
      };
      ws.onmessage = (ev) => {
        try {
          const msg = JSON.parse(ev.data);
          if (msg.type === 'memory_learned') {
            const rulePreview = msg.data?.rule ? `: ${msg.data.rule.slice(0, 75)}…` : '';
            toast(`Đã cập nhật Bộ nhớ (${msg.data?.tier}/${msg.data?.target})${rulePreview}`);
            if (typeof view !== 'undefined' && view === 'memory') {
              loadMemoryStudioData().then(() => renderMemoryWorkspace());
            }
          }
          if (['state_updated', 'staff_pulse', 'ai_staff_ran', 'film_progress', 'scheduler_updated'].includes(msg.type)) {
            if (!document.activeElement?.matches('input,select,textarea') && !$('#modal')?.open) {
              sync().catch(() => {});
            } else {
              renderTelemetryStrip();
            }
          }
        } catch {}
      };
      ws.onclose = () => {
        V2.wsConnected = false;
        renderTelemetryStrip();
        setTimeout(connectWebSocket, 4000);
      };
    } catch {}
  }

  function ensureTelemetryMount() {
    let el = document.getElementById('v2Telemetry');
    if (!el) {
      const statsEl = document.getElementById('stats');
      if (!statsEl || !statsEl.parentNode) return null;
      el = document.createElement('div');
      el.id = 'v2Telemetry';
      el.className = 'v2-telemetry-strip';
      statsEl.parentNode.insertBefore(el, statsEl);
    }
    return el;
  }

  function renderTelemetryStrip() {
    const el = ensureTelemetryMount();
    if (!el) return;
    const wsLive = V2.wsConnected && !(typeof staticHostMode !== 'undefined' && staticHostMode);
    const agyLive = V2.aiEngine?.agyAvailable;
    const rulesCnt = V2.memorySummary?.totalRules;
    const docsCnt = V2.memorySummary?.totalDocs;
    const modelCnt = Array.isArray(V2.aiEngine?.models) ? V2.aiEngine.models.length : 0;
    const schedOn = V2.scheduler?.enabled;

    el.innerHTML = `
      <div class="v2-tele-left">
        <span class="v2-pill ${wsLive ? 'live' : 'warn'}">
          <i class="v2-dot ${wsLive ? '' : 'off'}"></i>
          ${wsLive ? 'SQLite WAL + WebSocket Trực tuyến' : 'Chưa kết nối WebSocket'}
        </span>
        <button type="button" class="v2-pill live" data-v2-open-memory="1" style="min-height:44px">
          Bộ nhớ 3 Tầng: ${docsCnt != null ? `${docsCnt} sổ tay · ${rulesCnt} quy tắc` : '—'}
        </button>
        <button type="button" class="v2-pill ${agyLive ? 'live' : 'warn'}" data-v2-open-memory="agy" style="min-height:44px">
          Não thuê bao AGY CLI: ${agyLive ? (modelCnt ? `${modelCnt} model (0đ API)` : 'chưa quét') : 'Dự phòng nội bộ'}
        </button>
      </div>
      <div class="v2-tele-right">
        <button type="button" class="v2-pill ${V2.scheduler?.lastError ? 'warn' : schedOn ? 'live' : ''}" data-v2-sched="1" style="min-height:44px" title="${esc(V2.scheduler?.lastError || '')}">
          Lịch trực nền: ${
            V2.scheduler?.lastError
              ? 'Lỗi ca trực (xem chi tiết)'
              : schedOn
                ? `Mỗi ${V2.scheduler.intervalMinutes} phút`
                : 'Đang tắt'
          }
        </button>
        <button type="button" class="v2-pill" data-v2-toggle-look="1" style="min-height:44px" title="Đổi giao diện màu Ngọc Lục Bảo hoặc Tím Hoàng Gia">
          Giao diện: ${V2.look === 'emerald' ? 'Ngọc Lục Bảo' : 'Tím Hoàng Gia'}
        </button>
      </div>
    `;
  }

  async function loadMemoryStudioData() {
    const [ov, doc, agy] = await Promise.all([
      v2Api('memory/overview').catch(() => null),
      v2Api(`memory/doc?tier=${encodeURIComponent(V2.selectedTier)}&target=${encodeURIComponent(V2.selectedTarget)}`).catch(() => null),
      v2Api('ai-engine/status').catch(() => null),
    ]);
    if (ov && ov.ok) {
      V2.memoryOverview = ov;
      V2.memorySummary = { totalDocs: ov.totalDocs, totalRules: ov.totalRules, recentEvents: ov.recentEvents || [] };
    }
    if (doc && doc.ok) V2.selectedDoc = doc;
    if (agy && agy.ok) V2.aiEngine = agy;
  }

  function renderMemoryWorkspace() {
    const w = document.getElementById('workspace');
    if (!w) return;
    const ov = V2.memoryOverview || v2OfflineFallback('memory/overview');
    const doc = V2.selectedDoc || v2OfflineFallback('memory/doc');
    const actorName = typeof currentProfile !== 'undefined' ? currentProfile.name : 'Linh';
    const actorRole = typeof currentProfile !== 'undefined' && currentProfile.role ? currentProfile.role : 'CEO · Điều phối';
    const writable = canCurrentActorWrite(doc.tier, doc.target);

    const renderDocButtons = (list) =>
      (list || [])
        .map((item) => {
          const isSel = V2.selectedTier === item.tier && V2.selectedTarget === item.target;
          const label = item.displayName || item.title.replace(/^(Bộ nhớ Page — |Sổ tay Bài học Cá nhân — )/, '');
          return `<button type="button" class="mem-doc-btn ${isSel ? 'active' : ''}" data-mem-pick="${esc(item.tier)}:${esc(item.target)}">
            <span>${esc(label)}</span>
            <span class="chip">${item.ruleCount}</span>
          </button>`;
        })
        .join('');

    const permExplain =
      doc.tier === 'chung'
        ? 'Tầng 1 (Bộ nhớ Chung Công ty): Cả 9 nhân sự bắt buộc đọc. Chỉ Chủ dự án, CEO Linh và Linh Cute (QA) được quyền ghi để chống nhiễm độc bộ nhớ.'
        : doc.tier === 'pages'
          ? 'Tầng 2 (Bộ nhớ Theo Page): Chỉ nạp khi làm phim thuộc Page này. Quyền ghi: Chủ dự án, CEO Linh, Thủy, Lan, Thảo.'
          : `Tầng 3 (Bộ nhớ Riêng của ${doc.target.toUpperCase()}): Sổ tay lỗi cá nhân & nháp công việc. Chỉ chính ${doc.target.toUpperCase()} hoặc Chủ dự án được sửa.`;

    const modelOptions = (V2.aiEngine.models || [])
      .map((m) => `<option value="${esc(m.id)}">${esc(m.label)} — ${esc(m.vendor)}</option>`)
      .join('');

    const rosterLabels = [
      ['linh', 'Linh · CEO & Key Việt', 'Sáng tạo & Điều phối'],
      ['van', 'Vân · Nghiên cứu Key Ngoại', 'Tốc độ cao'],
      ['hanh', 'Hành · Tổng Đạo diễn Hào môn', 'Biên kịch sâu'],
      ['tuan', 'Tuân · Đạo diễn Gia đình Việt', 'Biên kịch sâu'],
      ['vu', 'Vũ · Đạo diễn Phim Mỹ US', 'Biên kịch tiếng Anh'],
      ['linhcute', 'Linh Cute · Thanh tra QA BKT', 'Kiểm định chuẩn'],
      ['thuy', 'Thủy · Vận hành Page Việt', 'Tốc độ cao'],
      ['lan', 'Lan · Vận hành Page Ngoại', 'Tốc độ cao'],
      ['thao', 'Thảo · Số liệu 24h / 72h', 'Phân tích số liệu'],
    ];

    w.innerHTML = `
      <div class="panel" style="margin-bottom:18px">
        <div class="head">
          <div>
            <h2>Trung tâm Bộ nhớ Sống 3 Tầng (Markdown + SQLite FTS5)</h2>
            <p class="muted">Mọi bài học lưu gốc bằng file <code>.md</code> mở đọc được trực tiếp, tự động đánh chỉ mục tìm kiếm siêu tốc.</p>
          </div>
          <div class="actions" style="margin-top:0">
            <button type="button" class="primary" data-v2-demo-moment="1" title="Chạy hộp cát cô lập (không ghi đè dữ liệu thật, không bật worker) kiểm chứng QA trả sửa Stage 3 → FTS5">
              <svg class="ico" viewBox="0 0 24 24" aria-hidden="true"><path d="M13 2L3 14h9l-1 8 10-12h-9l1-8z"/></svg>
              Hộp cát: QA Trả sửa → FTS5
            </button>
            <a href="./api/memory/export" download="HALICHI-Bo-Nho-3-Tang.md" class="v2-pill live" style="text-decoration:none;min-height:44px">
              <svg class="ico" viewBox="0 0 24 24" aria-hidden="true"><path d="M21 15v4a2 2 0 0 1-2 2H5a2 2 0 0 1-2-2v-4 M7 10l5 5 5-5 M12 15V3"/></svg>
              Xuất toàn bộ Bộ nhớ (.md)
            </a>
            <span class="chip work">Vai đang chọn: ${esc(actorName)} · Phân quyền 3 tầng</span>
          </div>
        </div>

        <div class="mem-live-ticker ${V2.justFlashed ? 'moment-flash' : ''}">
          <div>
            <strong style="color:#a7f3d0">Xung nhịp Tự học Trực tiếp:</strong>
            <span style="margin-left:6px;color:#e2e8f0">${
              (ov.recentEvents || [])[0]
                ? `[${esc(ov.recentEvents[0].tier)}/${esc(ov.recentEvents[0].target)}] ${esc(ov.recentEvents[0].detail)}`
                : 'Sẵn sàng lắng nghe sự kiện trả sửa QA (Stage 3 → 2) & chốt số liệu 72h (Stage 6) qua WebSocket.'
            }</span>
          </div>
          <span class="chip">${(ov.recentEvents || []).length} sự kiện đã ghi</span>
        </div>

        <div class="mem-studio-grid">
          <div class="mem-sidebar">
            <div class="mem-tier-group">
              <div class="mem-tier-label"><span>1. Bộ nhớ Chung Công ty</span><span>${(ov.tiers?.chung || []).length} file</span></div>
              ${renderDocButtons(ov.tiers?.chung)}
            </div>
            <div class="mem-tier-group">
              <div class="mem-tier-label"><span>2. Bộ nhớ Theo Fanpage</span><span>${(ov.tiers?.pages || []).length} page</span></div>
              ${renderDocButtons(ov.tiers?.pages)}
            </div>
            <div class="mem-tier-group">
              <div class="mem-tier-label"><span>3. Sổ tay Riêng 9 Nhân sự</span><span>9 người</span></div>
              ${renderDocButtons(ov.tiers?.rieng)}
            </div>
          </div>

          <div class="mem-editor-card ${V2.justFlashed ? 'moment-flash' : ''}">
            <div style="display:flex;justify-content:space-between;align-items:flex-start;flex-wrap:wrap;gap:10px">
              <div>
                <div class="kicker">ĐƯỜNG DẪN FILE GỐC: ${esc(doc.relPath || '')}</div>
                <h3 style="font-size:19px;margin-top:4px">${esc(doc.title || '')}</h3>
              </div>
              <div class="actions" style="margin-top:0">
                <button type="button" data-mem-raw-toggle="1">${V2.rawEditMode ? 'Xem dạng Danh sách quy tắc' : 'Sửa trực tiếp Markdown (.md)'}</button>
                <button type="button" data-mem-compact="1">Cô đọng trùng lặp</button>
              </div>
            </div>

            <div class="mem-perm-banner ${writable ? '' : 'locked'}">
              ${esc(permExplain)}
              ${writable ? ' — Bạn có quyền ghi vào sổ tay này.' : ` — Tài khoản '${esc(actorName)}' chỉ có quyền ĐỌC ở tầng này.`}
            </div>

            ${
              V2.rawEditMode
                ? `<form id="memRawForm">
                    <label>Nội dung gốc file Markdown (<code>${esc(doc.relPath)}</code>)
                      <textarea name="rawMarkdown" rows="12" style="font-family:Consolas,monospace;font-size:13px">${esc(doc.rawMarkdown || '')}</textarea>
                    </label>
                    <div class="actions">
                      <button type="submit" class="primary">Lưu thẳng vào file .md & Đồng bộ FTS5</button>
                    </div>
                  </form>`
                : `<ul class="mem-rule-list">
                    ${
                      (doc.rules || []).map((r) => `<li class="mem-rule-item">${esc(r)}</li>`).join('') ||
                      '<li class="empty">Chưa có quy tắc nào trong sổ tay này.</li>'
                    }
                  </ul>
                  <form id="memAppendForm" style="border-top:1px solid #283747;padding-top:12px">
                    <label>Ghi thêm quy tắc hoặc bài học mới (tự gắn ngày hôm nay)
                      <input name="rule" placeholder="VD: Cảnh mở màn phim Hào Môn không để nhân vật đứng im quá 0.5 giây…" required>
                    </label>
                    <div class="actions">
                      <button type="submit" class="primary">＋ Ghi vào ${esc(doc.target)}</button>
                    </div>
                  </form>`
            }
          </div>
        </div>
      </div>

      <div class="panel" style="margin-bottom:18px">
        <div class="head">
          <div>
            <h2>Kiểm tra Truy xuất Trí nhớ FTS5 & Chạy thử Não Thuê bao AGY CLI</h2>
            <p class="muted">Xem chính xác những dòng ký ức nào được rút ra bơm vào đầu nhân sự trước khi làm tập phim mới.</p>
          </div>
        </div>
        <div style="padding:0 18px 18px">
          <form id="ftsTestForm">
            <div class="pair">
              <label>Chọn Nhân sự AI thực thi
                <select name="staff">
                  ${rosterLabels
                    .map(([k, lbl]) => `<option value="${k}" ${V2.ftsStaff === k ? 'selected' : ''}>${esc(lbl)}</option>`)
                    .join('')}
                </select>
              </label>
              <label>Chọn Fanpage đích
                <input name="page" value="${esc(V2.ftsPage)}" placeholder="VD: VN Rạp Phim Hào Môn">
              </label>
            </div>
            <label>Chủ đề tập phim hoặc câu lệnh cần hỏi thử
              <input name="query" value="${esc(V2.ftsQuery)}" placeholder="VD: Mẹ chồng giàu thử lòng nàng dâu bằng hợp đồng giả, cần lưu ý gì về khẩu hình và phụ đề?">
            </label>
            <div class="actions">
              <button type="submit" name="runMode" value="preview" class="primary">Xem Bộ nhớ 3 Tầng sẽ nạp vào AI (0.01s)</button>
              <button type="submit" name="runMode" value="ask_agy">Gọi thử agy.exe trả lời trực tiếp</button>
            </div>
          </form>
          <div id="ftsPreviewBox" style="margin-top:14px">
            ${
              V2.ftsResult
                ? `<div class="note" style="border:1px solid #34d39966;background:#0c1d1a">
                    <strong>Kết quả nạp Ngữ cảnh 3 Tầng (${esc(V2.ftsResult.engineLabel || 'FTS5 Instant')}):</strong>
                    <pre style="white-space:pre-wrap;font-size:12.8px;line-height:1.5;margin-top:8px;color:#d1fae5">${esc(V2.ftsResult.text)}</pre>
                  </div>`
                : ''
            }
          </div>
        </div>
      </div>

      <div class="panel" style="margin-bottom:18px">
        <div class="head">
          <div>
            <h2>Nhật ký Tự học Gần đây (QA Trả sửa & Vòng lặp 72h)</h2>
            <p class="muted">Chỉ ghi nhận khi có sự kiện kiểm chứng thực tế để chống nhiễu rác bộ nhớ.</p>
          </div>
        </div>
        <div style="padding:0 18px 16px">
          ${
            (ov.recentEvents || []).length
              ? (ov.recentEvents || [])
                  .slice(0, 6)
                  .map(
                    (ev) => `<div class="row" style="padding:10px 0;border-bottom:1px solid rgba(148,163,184,0.14)">
                      <div>
                        <strong>[${esc(ev.tier)}/${esc(ev.target)}] ${esc(ev.actor.toUpperCase())}</strong>
                        <p class="muted" style="margin-top:3px">${esc(ev.detail)}</p>
                      </div>
                      <span class="chip">${esc(ev.event_kind)}</span>
                    </div>`
                  )
                  .join('')
              : '<div class="mem-perm-banner" style="background:rgba(15,23,32,0.55)">Sẵn sàng tự học: Mỗi khi Linh Cute trả sửa ở Phòng Kiểm duyệt (Stage 3 → 2) hoặc CEO chốt vòng 72h (Stage 6), bài học mới sẽ xuất hiện tức thì tại đây.</div>'
          }
        </div>
      </div>

      <div class="panel" id="agySection">
        <div class="head">
          <div>
            <h2>Phân bổ Model Thuê bao Antigravity CLI (0đ Phí API Lẻ)</h2>
            <p class="muted">${esc(
              V2.aiEngine.honestLimit ||
                'Sử dụng trực tiếp phiên đăng nhập agy.exe trên máy chủ; tự động chuyển về chế độ tổng hợp quy tắc nội bộ khi ngoại tuyến.'
            )}</p>
          </div>
          <button type="button" data-agy-refresh="1">Quét lại danh sách agy.exe models</button>
        </div>
        <div class="agy-roster-grid">
          ${rosterLabels
            .map(([sk, title, badge]) => {
              const currentModel = V2.aiEngine.staffModels?.[sk] || '';
              return `<div class="agy-card">
                <div style="display:flex;justify-content:space-between;align-items:center;gap:6px">
                  <strong>${esc(title)}</strong>
                  <span class="chip">${esc(badge)}</span>
                </div>
                <label style="margin:0;font-size:12.5px;color:#9db5bd">Model trong gói thuê bao:
                  <select data-agy-staff="${sk}">
                    ${(V2.aiEngine.models || [])
                      .map(
                        (m) =>
                          `<option value="${esc(m.id)}" ${m.id === currentModel ? 'selected' : ''}>${esc(m.label)}</option>`
                      )
                      .join('') || modelOptions}
                  </select>
                </label>
              </div>`;
            })
            .join('')}
        </div>
      </div>
    `;
  }

  function openSchedulerModal() {
    const s = V2.scheduler || { enabled: false, intervalMinutes: 30, autoCeo: false, lastError: '' };
    openModal(`
      <div class="kicker">TỰ ĐỘNG HOÁ CA TRỰC NỀN</div>
      <h2>Lịch trực tự động 9 Nhân sự AI</h2>
      <p class="muted">Máy chủ Python tự động đánh thức các phòng ban theo chu kỳ cố định mà không cần mở trình duyệt.</p>
      ${
        s.lastError
          ? `<div class="mem-perm-banner locked" style="margin-top:12px">⚠ Ca trực gần nhất gặp lỗi (đã tự giãn chu kỳ chống lặp): ${esc(s.lastError)}</div>`
          : ''
      }
      <form id="v2SchedForm" style="margin-top:14px">
        <div class="pair">
          <label>Trạng thái lịch chạy nền
            <select name="enabled">
              <option value="true" ${s.enabled ? 'selected' : ''}>Đang BẬT chạy tự động</option>
              <option value="false" ${!s.enabled ? 'selected' : ''}>TẮT (Chỉ chạy khi bấm nút)</option>
            </select>
          </label>
          <label>Chu kỳ quét việc (phút / lần)
            <input name="intervalMinutes" type="number" min="5" max="240" value="${Number(s.intervalMinutes || 30)}" required>
          </label>
        </div>
        <label>Chế độ cổng CEO Linh (Stage 1 & Vòng 72h)
          <select name="autoCeo">
            <option value="false" ${!s.autoCeo ? 'selected' : ''}>Co-Pilot an toàn (Chuẩn bị sẵn tờ trình chờ duyệt)</option>
            <option value="true" ${s.autoCeo ? 'selected' : ''}>Tự trị 100% (CEO Linh tự duyệt chuyển Sản xuất)</option>
          </select>
        </label>
        <div class="actions">
          <button type="submit" class="primary">Lưu cấu hình lịch trực</button>
        </div>
      </form>
    `);
  }

  // Hook into global sync() and draw() cleanly without minting duplicate sessions
  const origSync = window.sync;
  if (typeof origSync === 'function') {
    window.sync = async function () {
      const res = await origSync.apply(this, arguments);
      try {
        const st = window.lastStatePayload;
        if (st) {
          if (st.memorySummary) V2.memorySummary = st.memorySummary;
          if (st.aiEngine) V2.aiEngine = st.aiEngine;
          if (st.scheduler) V2.scheduler = st.scheduler;
        }
      } catch {}
      renderTelemetryStrip();
      return res;
    };
  }

  const origDraw = window.draw;
  if (typeof origDraw === 'function') {
    window.draw = function () {
      document.body.dataset.activeView = typeof view !== 'undefined' ? view : 'map';
      origDraw.apply(this, arguments);
      // Inject "Bộ nhớ 3 Tầng & AI" button into #nav right after Văn phòng ảo
      const nav = document.getElementById('nav');
      if (nav && !nav.querySelector('[data-view="memory"]')) {
        const memBtn = document.createElement('button');
        memBtn.type = 'button';
        memBtn.dataset.view = 'memory';
        memBtn.className = view === 'memory' ? 'active' : '';
        memBtn.innerHTML = `<svg class="ico" viewBox="0 0 24 24" aria-hidden="true"><path d="M12 3a6 6 0 0 0-6 6v3a4 4 0 0 0 4 4h4a4 4 0 0 0 4-4V9a6 6 0 0 0-6-6z M9 19h6 M10 22h4"/></svg>Bộ nhớ 3 Tầng & AI`;
        const firstBtn = nav.firstElementChild;
        if (firstBtn && firstBtn.nextSibling) nav.insertBefore(memBtn, firstBtn.nextSibling);
        else nav.appendChild(memBtn);
      }
      renderTelemetryStrip();
      if (typeof view !== 'undefined' && view === 'memory') {
        document.getElementById('title').textContent = 'Bộ nhớ 3 Tầng & Não Thuê bao AGY';
        document.getElementById('crumb').textContent = 'Bộ nhớ 3 Tầng & AI';
        if (!V2.memoryOverview) {
          loadMemoryStudioData().then(() => renderMemoryWorkspace());
        } else {
          renderMemoryWorkspace();
        }
      }
    };
  }

  // Upgrade openPersonModal to append live Private Memory & Assigned AGY Model box
  const origOpenPerson = window.openPersonModal;
  if (typeof origOpenPerson === 'function') {
    window.openPersonModal = function (roomIdx, personId) {
      origOpenPerson.apply(this, arguments);
      const p = (staff[roomIdx] || []).find((x) => x.id === personId);
      if (!p) return;
      const sk = staffKeyFromName(p.name);
      if (!sk) return;
      const art = document.querySelector('#modal article');
      if (!art || art.querySelector('.v2-person-mem')) return;

      const assignedModel = V2.aiEngine?.staffModels?.[sk] || 'gemini-4-hydrogen-medium';
      const box = document.createElement('div');
      box.className = 'note v2-person-mem';
      box.style.cssText = 'margin:12px 0;border:1px solid #34d39966;background:#0e201d';
      box.innerHTML = `
        <div style="display:flex;justify-content:space-between;align-items:center;flex-wrap:wrap;gap:8px;margin-bottom:8px">
          <strong>Sổ tay Trí nhớ Riêng & Model AGY của ${esc(p.name)}</strong>
          <span class="chip work">Model: ${esc(assignedModel)}</span>
        </div>
        <div id="personLiveRules" class="muted" style="font-size:13px;margin-bottom:10px">Đang tải sổ tay <code>bo-nho/rieng/${esc(sk)}/bai-hoc.md</code>…</div>
        <form id="personTeachForm" data-sk="${esc(sk)}" data-room="${roomIdx}" data-pid="${esc(personId)}" class="chat-form">
          <input name="rule" placeholder="Dạy nhanh 1 kinh nghiệm riêng cho ${esc(p.name)}…" required>
          <button type="submit" class="primary">Ghi nhớ</button>
        </form>
        <div class="actions" style="margin-top:8px">
          <button type="button" data-person-open-mem="${esc(sk)}">Mở toàn bộ Sổ tay trong Phòng Bộ nhớ 3 Tầng →</button>
        </div>
      `;
      const h3 = art.querySelector('h3');
      if (h3) art.insertBefore(box, h3);
      else art.appendChild(box);

      v2Api(`memory/doc?tier=rieng&target=${encodeURIComponent(sk)}`)
        .then((d) => {
          const holder = document.getElementById('personLiveRules');
          if (!holder || !d.rules) return;
          holder.innerHTML = d.rules
            .slice(-4)
            .map((r) => `<div style="padding:5px 0;border-bottom:1px dashed #23453f">• ${esc(r)}</div>`)
            .join('');
        })
        .catch(() => {});
    };
  }

  document.addEventListener('click', async (e) => {
    const b = e.target.closest('button');
    if (!b) return;
    const d = b.dataset;

    if (d.v2OpenMemory) {
      view = 'memory';
      await loadMemoryStudioData();
      draw();
      if (d.v2OpenMemory === 'agy') {
        document.getElementById('agySection')?.scrollIntoView({ behavior: 'smooth' });
      }
    } else if (d.personOpenMem) {
      $('#modal')?.close();
      V2.selectedTier = 'rieng';
      V2.selectedTarget = d.personOpenMem;
      V2.rawEditMode = false;
      view = 'memory';
      await loadMemoryStudioData();
      draw();
    } else if (d.memPick) {
      const [tr, tg] = d.memPick.split(':');
      V2.selectedTier = tr;
      V2.selectedTarget = tg;
      V2.rawEditMode = false;
      await loadMemoryStudioData();
      renderMemoryWorkspace();
    } else if (d.memRawToggle) {
      V2.rawEditMode = !V2.rawEditMode;
      renderMemoryWorkspace();
    } else if (d.memCompact) {
      try {
        const res = await v2Api('memory/compact', {
          tier: V2.selectedTier,
          target: V2.selectedTarget,
        });
        V2.selectedDoc = res;
        await loadMemoryStudioData();
        renderMemoryWorkspace();
        toast(`Đã cô đọng sổ tay (dọn ${res.removedDuplicates || 0} dòng trùng lặp)`);
      } catch (err) {
        toast(err.message);
      }
    } else if (d.agyRefresh) {
      b.disabled = true;
      try {
        V2.aiEngine = await v2Api('ai-engine/status?refresh=1');
        renderMemoryWorkspace();
        toast(`Đã quét ${V2.aiEngine.models?.length || 0} model từ agy.exe`);
      } catch (err) {
        toast(err.message);
      } finally {
        b.disabled = false;
      }
    } else if (d.v2DemoMoment) {
      b.disabled = true;
      try {
        const simRes = await v2Api('memory/simulate-qa', {});
        V2.selectedTier = 'rieng';
        V2.selectedTarget = 'hanh';
        V2.rawEditMode = false;
        V2.justFlashed = true;
        await loadMemoryStudioData();
        V2.ftsStaff = 'hanh';
        V2.ftsQuery = 'hộp gỗ sát mép bàn 0.1s';
        V2.ftsResult = {
          engineLabel: `Hộp cát cô lập — Không ghi đè dữ liệu thật (${simRes.count} dòng khớp FTS5)`,
          text: simRes.agentPromptPreview?.promptBlock || '',
        };
        renderMemoryWorkspace();
        document.getElementById('ftsPreviewBox')?.scrollIntoView({ behavior: 'smooth', block: 'nearest' });
        setTimeout(() => {
          V2.justFlashed = false;
        }, 900);
        toast('Đã kiểm thử QA Trả sửa → FTS5 trong hộp cát sạch (0 rác ghi vào sổ thật)!');
      } catch (err) {
        toast(err.message);
      } finally {
        b.disabled = false;
      }
    } else if (d.v2Sched) {
      openSchedulerModal();
    } else if (d.v2ToggleLook) {
      applyLook(V2.look === 'emerald' ? 'plum' : 'emerald');
      renderTelemetryStrip();
      toast(`Đã chuyển sang tông màu ${V2.look === 'emerald' ? 'Ngọc Lục Bảo' : 'Tím Hoàng Gia'}`);
    }
  });

  document.addEventListener('change', async (e) => {
    const sel = e.target;
    if (sel.dataset?.agyStaff) {
      const sk = sel.dataset.agyStaff;
      try {
        V2.aiEngine = await v2Api('ai-engine/config', { staffModels: { [sk]: sel.value } });
        toast(`Đã gán model ${sel.value} cho ${sk.toUpperCase()}`);
      } catch (err) {
        toast(err.message);
      }
    }
  });

  document.addEventListener('submit', async (e) => {
    const f = e.target;
    if (f.id === 'memAppendForm') {
      e.preventDefault();
      const rule = new FormData(f).get('rule');
      try {
        V2.selectedDoc = await v2Api('memory/write', {
          tier: V2.selectedTier,
          target: V2.selectedTarget,
          mode: 'append',
          rule,
        });
        await loadMemoryStudioData();
        renderMemoryWorkspace();
        toast('Đã ghi quy tắc mới & cập nhật chỉ mục FTS5');
      } catch (err) {
        toast(err.message);
      }
    } else if (f.id === 'memRawForm') {
      e.preventDefault();
      const rawMarkdown = new FormData(f).get('rawMarkdown');
      try {
        V2.selectedDoc = await v2Api('memory/write', {
          tier: V2.selectedTier,
          target: V2.selectedTarget,
          mode: 'raw',
          rawMarkdown,
        });
        V2.rawEditMode = false;
        await loadMemoryStudioData();
        renderMemoryWorkspace();
        toast('Đã lưu trực tiếp file Markdown & đánh chỉ mục lại');
      } catch (err) {
        toast(err.message);
      }
    } else if (f.id === 'personTeachForm') {
      e.preventDefault();
      const sk = f.dataset.sk;
      const rule = new FormData(f).get('rule');
      try {
        await v2Api('memory/write', {
          tier: 'rieng',
          target: sk,
          mode: 'append',
          rule,
        });
        await loadMemoryStudioData();
        openPersonModal(+f.dataset.room, f.dataset.pid);
        toast(`Đã ghi nhớ vào sổ tay riêng của ${sk.toUpperCase()}`);
      } catch (err) {
        toast(err.message);
      }
    } else if (f.id === 'ftsTestForm') {
      e.preventDefault();
      const fd = new FormData(f);
      const runMode = e.submitter?.value || 'preview';
      V2.ftsStaff = fd.get('staff') || 'hanh';
      V2.ftsPage = fd.get('page') || '';
      V2.ftsQuery = fd.get('query') || '';
      try {
        if (runMode === 'ask_agy') {
          V2.ftsResult = { engineLabel: 'Đang gọi agy.exe…', text: 'Đang gửi ngữ cảnh 3 tầng vào Antigravity CLI…' };
          renderMemoryWorkspace();
          const ans = await v2Api('ai-engine/ask', {
            staff: V2.ftsStaff,
            page: V2.ftsPage,
            prompt: V2.ftsQuery || 'Tóm tắt các nguyên tắc quan trọng nhất bạn đang nhớ.',
          });
          const modelLabel = ans.model || ans.reason || 'tổng hợp nội bộ';
          V2.ftsResult = {
            engineLabel: `${ans.engine} · ${modelLabel} (${ans.elapsedMs}ms)`,
            text: ans.text,
          };
        } else {
          const res = await v2Api('memory/search', {
            staff: V2.ftsStaff,
            page: V2.ftsPage,
            query: V2.ftsQuery,
          });
          V2.ftsResult = {
            engineLabel: `SQLite FTS5 (${res.count} dòng khớp)`,
            text: res.agentPromptPreview?.promptBlock || 'Không có dữ liệu.',
          };
        }
        renderMemoryWorkspace();
      } catch (err) {
        toast(err.message);
      }
    } else if (f.id === 'v2SchedForm') {
      e.preventDefault();
      const fd = new FormData(f);
      try {
        const res = await v2Api('scheduler', {
          enabled: fd.get('enabled') === 'true',
          intervalMinutes: Number(fd.get('intervalMinutes') || 30),
          autoCeo: fd.get('autoCeo') === 'true',
        });
        V2.scheduler = res.scheduler;
        $('#modal')?.close();
        renderTelemetryStrip();
        toast(V2.scheduler.enabled ? 'Đã bật lịch trực tự động chạy nền!' : 'Đã tắt lịch trực tự động');
      } catch (err) {
        toast(err.message);
      }
    }
  });

  applyLook(V2.look);
  connectWebSocket();
  setTimeout(() => {
    loadMemoryStudioData().then(() => renderTelemetryStrip()).catch(() => {});
  }, 400);
})();
