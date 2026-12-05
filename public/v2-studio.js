// language: JavaScript ES2022, file: public/v2-studio.js, target: Browser
// Modular Seam: 3-Tier Memory Studio, Subscription AI Router, Live Sync & Shift Scheduler
(function () {
  const STAFF_NAMES = {
    owner: 'Chủ dự án',
    linh: 'Linh CEO',
    minh: 'Minh Xu hướng Việt',
    van: 'Vân Xu hướng Ngoại',
    hanh: 'Hạnh Biên kịch Việt',
    khoi: 'Khôi Biên kịch Mỹ',
    vu: 'Vũ Đạo diễn',
    nhi: 'Nhi Mỹ thuật',
    tuan: 'Tuân Quay AI',
    chi: 'Chi Hậu kỳ',
    an: 'An Kiểm duyệt Kỹ thuật',
    linhcute: 'Linh Cute Kiểm duyệt BKT',
    thuy: 'Thủy Page Việt',
    lan: 'Lan Page Ngoại',
    thao: 'Thảo Số liệu',
    viewer: 'Khách xem',
  };

  const SVG_BOLT = `<svg class="ico" viewBox="0 0 24 24" aria-hidden="true"><path d="M13 2L3 14h9l-1 8 10-12h-9l1-8z"/></svg>`;
  const SVG_DOWNLOAD = `<svg class="ico" viewBox="0 0 24 24" aria-hidden="true"><path d="M21 15v4a2 2 0 0 1-2 2H5a2 2 0 0 1-2-2v-4 M7 10l5 5 5-5 M12 15V3"/></svg>`;
  const SVG_BRAIN = `<svg class="ico" viewBox="0 0 24 24" aria-hidden="true"><path d="M12 3a6 6 0 0 0-6 6v3a4 4 0 0 0 4 4h4a4 4 0 0 0 4-4V9a6 6 0 0 0-6-6z M9 19h6 M10 22h4"/></svg>`;

  function staffDisplayName(key) {
    const k = String(key || '').trim().toLowerCase();
    return STAFF_NAMES[k] || key || 'Nhân sự';
  }

  function prefersReducedMotion() {
    return Boolean(window.matchMedia && window.matchMedia('(prefers-reduced-motion: reduce)').matches);
  }

  function friendlyEngineReason(engine, model, reason) {
    if (engine === 'agy_cli' && model) {
      return `AI Thuê bao Trực tiếp · ${model}`;
    }
    const r = String(reason || '');
    if (r.includes('invalid_json')) return 'Chế độ quy tắc nội bộ (AI trả văn bản tự do)';
    if (r.includes('timeout')) return 'Chế độ quy tắc nội bộ (quá thời gian chờ AI)';
    if (r.includes('offline_mode')) return 'Chế độ quy tắc nội bộ (đang đặt ngoại tuyến)';
    if (r.includes('not_found')) return 'Chế độ quy tắc nội bộ (chưa cài công cụ AI)';
    return model ? `AI Thuê bao · ${model}` : 'Chế độ quy tắc nội bộ';
  }

  function friendlyEventKind(kind) {
    const map = {
      qa_return_learned: 'Kiểm duyệt trả sửa',
      '72h_outcome_learned': 'Đúc kết sau 72h',
      append_rule: 'Ghi thêm quy tắc',
      edit_markdown: 'Sửa sổ tay',
      compact: 'Gộp trùng lặp',
    };
    return map[kind] || 'Cập nhật sổ tay';
  }

  const V2 = {
    ws: null,
    wsConnected: false,
    wsEverConnected: false,
    engineVersion: '2.0',
    memorySummary: { totalDocs: null, totalRules: null, recentEvents: [], isDemoStub: false },
    wikiSummary: { totalNotes: null, totalLinks: null, orphanCount: 0 },
    wikiOverview: null,
    selectedWikiSlug: 'MOC-Bien-Kich-Phim-Ngan',
    selectedWikiNote: null,
    wikiRawEditMode: false,
    wikiRecallResult: null,
    wikiDistillBusy: false,
    memoryOverview: null,
    memoryLoadError: '',
    selectedTier: 'chung',
    selectedTarget: 'chi-dao-chu-du-an',
    selectedDoc: null,
    rawEditMode: false,
    ftsQuery: '',
    ftsStaff: 'hanh',
    ftsPage: 'VN Rạp Phim Hào Môn',
    ftsResult: null,
    ftsBusy: false,
    learnedBanner: null,
    momentShowcase: null,
    sandboxPreviewRule: null,
    justFlashed: false,
    aiEngine: {
      mode: 'agy_cli',
      agyAvailable: false,
      zeroApiCost: true,
      models: [],
      staffModels: {},
      honestLimit: '',
    },
    scheduler: { enabled: false, intervalMinutes: 30, autoCeo: false, nextRunAt: null, lastError: '' },
    cloudSync: { enabled: true, pendingPush: false, busy: false, lastPullAt: null, lastPushAt: null, lastCommit: '', lastError: '' },
    tunnel: { running: false, binaryInstalled: false, publicUrl: '', shareUrlWithPin: '', requirePin: true, accessPin: '', lastError: '' },
    serverAccess: { tailscaleUrls: [], lanUrls: [], ceoPin: '***', producerPin: '***', qaPin: '***', autoPublishOutboxDir: '', autoAdvanceStage4To5: false },
    renderQueue: { runningCount: 0, queuedCount: 0, maxConcurrent: 1, jobs: [] },
    sessionHumanRole: 'local_console',
    sessionRoleLabel: 'Máy Chủ Tại Chỗ',
    telegram: { enabled: false, configured: false, maskedToken: '', chatId: '', notifyStage1: true, notifyStage3: true, notifyStage6: true, lastError: '' },
  };

  document.body.dataset.look = 'emerald';

  function formatCountdown(nextRunAt) {
    if (!nextRunAt) return 'đang tính…';
    const targetMs = Date.parse(nextRunAt);
    if (!Number.isFinite(targetMs)) return 'đang tính…';
    const diffSec = Math.max(0, Math.floor((targetMs - Date.now()) / 1000));
    if (diffSec <= 0) return 'đang kích hoạt…';
    const hrs = Math.floor(diffSec / 3600);
    const mins = Math.floor((diffSec % 3600) / 60);
    const secs = diffSec % 60;
    const mm = String(mins).padStart(2, '0');
    const ss = String(secs).padStart(2, '0');
    return hrs > 0 ? `${hrs}:${mm}:${ss}` : `${mm}:${ss}`;
  }

  function updateSchedulerCountdownUi() {
    const schedOn = Boolean(V2.scheduler?.enabled);
    const cd = schedOn ? formatCountdown(V2.scheduler.nextRunAt) : '';
    const hdrRight = document.querySelector('.header-right');
    if (hdrRight) {
      let chip = document.getElementById('hdrSchedBtn');
      if (!chip) {
        chip = document.createElement('button');
        chip.type = 'button';
        chip.id = 'hdrSchedBtn';
        chip.className = 'hdr-btn v2-hdr-sched';
        chip.dataset.v2Sched = '1';
        chip.title = 'Lịch trực tự động 14 Nhân sự AI đang bật — bấm để cấu hình';
        hdrRight.insertBefore(chip, hdrRight.firstElementChild);
      }
      chip.hidden = !schedOn;
      if (schedOn) {
        chip.textContent = `Ca kế: ${cd}`;
      }
    }
    const teleBtn = document.getElementById('v2TeleSchedBtn');
    if (teleBtn && !V2.scheduler?.lastError) {
      teleBtn.textContent = schedOn ? `Lịch trực nền: Ca kế tiếp sau ${cd}` : 'Lịch trực nền: Đang tắt';
    }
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
    if (nm.startsWith('minh')) return 'minh';
    if (nm.includes('vân') || nm.includes('van')) return 'van';
    if (nm.startsWith('khôi') || nm === 'khoi') return 'khoi';
    if (nm.startsWith('hạnh') || nm.startsWith('hành') || nm === 'hanh') return 'hanh';
    if (nm.startsWith('nhi')) return 'nhi';
    if (nm.startsWith('chi')) return 'chi';
    if (nm.startsWith('an ') || nm === 'an') return 'an';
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
    if (tier === 'chung') return ['linh', 'linhcute', 'an'].includes(ak);
    if (tier === 'pages') return ['linh', 'thuy', 'lan', 'thao'].includes(ak);
    if (tier === 'rieng') return ak === target;
    return false;
  }

  async function ensureSessionToken() {
    if (window.halichiSessionToken) return window.halichiSessionToken;
    const st = await fetch('./api/state').then((r) => (r.ok ? r.json() : null)).catch(() => null);
    if (st && st.sessionToken) {
      window.halichiSessionToken = st.sessionToken;
      if (st.sessionHumanRole) V2.sessionHumanRole = st.sessionHumanRole;
      if (st.sessionRoleLabel) V2.sessionRoleLabel = st.sessionRoleLabel;
      if (st.serverAccess) V2.serverAccess = st.serverAccess;
      if (st.renderQueue) V2.renderQueue = st.renderQueue;
      if (st.sessionActor === 'viewer' && (!st.sessionHumanRole || st.sessionHumanRole === 'local_console')) {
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
      return v2StaticDemoData(path);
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
    const raw = await res.text();
    let data;
    try {
      data = JSON.parse(raw);
    } catch {
      data = { ok: false, error: raw.slice(0, 180) };
    }
    if (!res.ok) {
      throw new Error(data.error || `Lỗi máy chủ (${res.status})`);
    }
    return data;
  }

  function v2StaticDemoData(path) {
    if (path === 'memory/overview') {
      return {
        ok: true,
        isDemoStub: true,
        totalDocs: null,
        totalRules: null,
        tiers: {
          chung: [
            { tier: 'chung', target: 'chi-dao-chu-du-an', title: 'Chỉ đạo Chiến lược Dài hạn', ruleCount: 'mẫu' },
            { tier: 'chung', target: 'luat-an-toan-bkt', title: 'Luật An toàn Bật Kiếm Tiền', ruleCount: 'mẫu' },
            { tier: 'chung', target: 'cong-thuc-thang-lon', title: 'Công thức Mở màn Giữ chân', ruleCount: 'mẫu' },
          ],
          pages: [
            { tier: 'pages', target: 'vn-rap-phim-hao-mon', title: 'VN Rạp Phim Hào Môn', ruleCount: 'mẫu' },
            { tier: 'pages', target: 'vn-phim-gia-dinh', title: 'VN Phim Gia Đình', ruleCount: 'mẫu' },
            { tier: 'pages', target: 'us-family-drama-shorts', title: 'US Family Drama Shorts', ruleCount: 'mẫu' },
          ],
          rieng: ['linh', 'minh', 'van', 'hanh', 'khoi', 'vu', 'nhi', 'tuan', 'chi', 'an', 'linhcute', 'thuy', 'lan', 'thao'].map((k) => ({
            tier: 'rieng',
            target: k,
            title: 'Sổ tay riêng: ' + staffDisplayName(k),
            displayName: staffDisplayName(k),
            ruleCount: 'mẫu',
          })),
        },
        recentEvents: [],
      };
    }
    if (path === 'wiki/overview') {
      return {
        ok: true,
        isDemoStub: true,
        totalNotes: 16,
        totalLinks: 28,
        orphanCount: 0,
        folders: {
          '00-ban-do-chu-de': [{ slug: 'MOC-Bien-Kich-Phim-Ngan', title: 'Bản đồ Chủ đề — Biên kịch Phim Ngắn', category: 'moc', outboundCount: 6, backlinkCount: 2 }],
          '02-wiki-chuyen-mon': [{ slug: 'Ky-Thuat-Hook-Dao-Cu-0-1s', title: 'Kỹ thuật Mở màn Đạo cụ 0.1s', category: 'bien-kich', outboundCount: 2, backlinkCount: 4 }],
          '03-kho-mau-no-view': [{ slug: 'Mau-Mo-Man-Thu-Long-Nang-Dau', title: 'Mẫu Kịch bản — Mẹ Chồng Thử Lòng Nàng Dâu', category: 'mau-no-view', outboundCount: 4, backlinkCount: 1 }],
          '01-hop-thu-nap-tho': [],
        },
        graph: {
          nodes: [
            { slug: 'MOC-Bien-Kich-Phim-Ngan', title: 'MOC Biên kịch', category: 'moc', x: 50, y: 34, degree: 8 },
            { slug: 'Ky-Thuat-Hook-Dao-Cu-0-1s', title: 'Hook Đạo cụ 0.1s', category: 'bien-kich', x: 26, y: 68, degree: 6 },
            { slug: 'Mau-Mo-Man-Thu-Long-Nang-Dau', title: 'Mẫu Thử Lòng Nàng Dâu', category: 'mau-no-view', x: 74, y: 68, degree: 5 },
          ],
          edges: [
            { from: 'MOC-Bien-Kich-Phim-Ngan', to: 'Ky-Thuat-Hook-Dao-Cu-0-1s' },
            { from: 'MOC-Bien-Kich-Phim-Ngan', to: 'Mau-Mo-Man-Thu-Long-Nang-Dau' },
            { from: 'Mau-Mo-Man-Thu-Long-Nang-Dau', to: 'Ky-Thuat-Hook-Dao-Cu-0-1s' },
          ],
        },
      };
    }
    if (path.startsWith('wiki/note')) {
      return {
        ok: true,
        slug: 'MOC-Bien-Kich-Phim-Ngan',
        title: 'Bản đồ Chủ đề — Biên kịch Phim Ngắn (Bản xem trước tĩnh)',
        relPath: 'tri-thuc/00-ban-do-chu-de/MOC-Bien-Kich-Phim-Ngan.md',
        category: 'moc',
        roles: ['all'],
        pages: ['all'],
        body: '## Bản xem trước tĩnh\n- Chạy Chay-Van-Phong-Ao.bat để mở Kho Tri thức Obsidian trực tiếp.\n- Liên kết mẫu: [[Ky-Thuat-Hook-Dao-Cu-0-1s]]',
        rawMarkdown: '# Bản xem trước tĩnh',
        outboundLinks: [{ slug: 'Ky-Thuat-Hook-Dao-Cu-0-1s', title: 'Kỹ thuật Mở màn Đạo cụ 0.1s', category: 'bien-kich' }],
        backlinks: [],
      };
    }
    if (path === 'memory/simulate-qa') {
      const demoNote = 'Cảnh 01 đạo cụ hộp gỗ chưa sát mép bàn 0.1s & phụ đề dòng 2 dài 24 chữ';
      const demoRule = '[2026-12-02] [QA Trả sửa · Tập 01 Hào Môn] Lỗi cần tránh: ' + demoNote;
      return {
        ok: true,
        sandbox: true,
        qaNote: demoNote,
        rejectorActor: 'linhcute',
        learnedRule: demoRule,
        count: 1,
        agentPromptPreview: {
          promptBlock: `=== [TẦNG 3 · SỔ TAY RIÊNG CỦA HÀNH (ƯU TIÊN TRÁNH LẶP LỖI)] ===\n- ${demoRule}`,
        },
      };
    }
    return {
      ok: true,
      isDemoStub: true,
      tier: V2.selectedTier,
      target: V2.selectedTarget,
      title: 'Bản xem trước tĩnh',
      relPath: `bo-nho/${V2.selectedTier}/${V2.selectedTarget}.md`,
      rules: ['Mở Chay-Van-Phong-Ao.bat trên máy cá nhân để đọc và lưu trực tiếp sổ tay nhân sự AI.'],
      rawMarkdown: '# Bản xem trước tĩnh\n\n- Mở máy chủ trên máy cá nhân để đồng bộ trực tiếp.',
    };
  }

  function extractTier3PromptSection(promptBlock, fallbackRule) {
    const raw = String(promptBlock || '').trim();
    if (!raw) return fallbackRule ? `- ${fallbackRule}` : '';
    const idx = raw.indexOf('=== [TẦNG 3');
    const sliced = idx >= 0 ? raw.slice(idx) : raw;
    const lines = sliced.split('\n').filter((ln) => ln.trim().length > 0);
    if (lines.length <= 4) return lines.join('\n');
    return [lines[0], ...lines.slice(-3)].join('\n');
  }

  function recordLearnedLesson(payload, isSandbox = false) {
    if (!payload || !payload.rule) return;
    const who = payload.producerName || staffDisplayName(payload.target);
    const rejName = staffDisplayName(payload.actor || 'linhcute');
    V2.learnedBanner = {
      tier: payload.tier || 'rieng',
      target: payload.target || 'hanh',
      producerName: who,
      rule: payload.rule,
      sandbox: isSandbox,
    };
    if (!isSandbox) {
      V2.sandboxPreviewRule = null;
      V2.momentShowcase = {
        isSandbox: false,
        rejectorName: rejName,
        producerName: who,
        qaNote: payload.feedback || payload.rule,
        savedLine: payload.rule,
        promptLine: extractTier3PromptSection(payload.promptBlock, payload.rule),
      };
      if (!payload.promptBlock && payload.target) {
        v2Api(`memory/search?staff=${encodeURIComponent(payload.target)}&query=${encodeURIComponent(payload.feedback || '')}`)
          .then((res) => {
            if (V2.momentShowcase && res?.agentPromptPreview?.promptBlock) {
              V2.momentShowcase.promptLine = extractTier3PromptSection(res.agentPromptPreview.promptBlock, payload.rule);
              if (typeof view !== 'undefined' && view === 'memory') renderMemoryWorkspace();
            }
          })
          .catch(() => {});
      }
    }
    renderLearnedBanner();
    injectModalLearnedCallout();
  }

  function injectModalLearnedCallout() {
    if (!V2.learnedBanner) return;
    const modal = document.getElementById('modal');
    if (!modal || !modal.open) return;
    const art = modal.querySelector('article');
    if (!art) return;
    let box = art.querySelector('.v2-learned-callout');
    if (!box) {
      box = document.createElement('div');
      box.className = 'mem-perm-banner v2-learned-callout';
      box.style.margin = '10px 0 14px';
      art.insertBefore(box, art.firstElementChild?.nextSibling || art.firstChild);
    }
    box.innerHTML = `
      <div class="v2-callout-row">
        <div>
          <strong>${V2.learnedBanner.sandbox ? '[Hộp cát mẫu] ' : ''}${esc(V2.learnedBanner.producerName)} vừa tự ghi bài học mới vào Sổ tay riêng:</strong>
          <div style="margin-top:4px">${esc(V2.learnedBanner.rule)}</div>
        </div>
        <button type="button" class="primary" data-v2-jump-learned="1">Mở sổ tay của ${esc(V2.learnedBanner.producerName)} →</button>
      </div>
    `;
  }

  window.addEventListener('halichi:lesson-learned', (ev) => {
    recordLearnedLesson(ev.detail, false);
  });

  function connectWebSocket() {
    if (typeof staticHostMode !== 'undefined' && staticHostMode) return;
    try {
      const proto = location.protocol === 'https:' ? 'wss:' : 'ws:';
      const ws = new WebSocket(`${proto}//${location.host}/ws`);
      V2.ws = ws;
      ws.onopen = () => {
        V2.wsConnected = true;
        V2.wsEverConnected = true;
        renderTelemetryStrip();
      };
      ws.onmessage = (ev) => {
        try {
          const msg = JSON.parse(ev.data);
          if (msg.type === 'memory_learned') {
            if (msg.data?.rule) {
              recordLearnedLesson(msg.data, false);
            }
            const isTyping = document.activeElement?.matches('input,select,textarea');
            if (typeof view !== 'undefined' && view === 'memory' && !isTyping) {
              loadMemoryStudioData().then(() => renderMemoryWorkspace());
            } else if (typeof view !== 'undefined' && view === 'memory') {
              loadMemoryStudioData().then(() => renderTelemetryStrip());
            }
          }
          if (msg.type === 'cloud_synced') {
            if (msg.data) V2.cloudSync = msg.data;
            loadMemoryStudioData().then(() => {
              renderTelemetryStrip();
              if (typeof view !== 'undefined' && view === 'memory' && !document.activeElement?.matches('input,select,textarea')) renderMemoryWorkspace();
            });
          }
          if (msg.type === 'wiki_updated') {
            loadMemoryStudioData().then(() => {
              renderTelemetryStrip();
              if (typeof view !== 'undefined' && view === 'memory' && !document.activeElement?.matches('input,select,textarea')) {
                renderMemoryWorkspace();
              }
            });
          }
          if (msg.type === 'room_chat') {
            handleLiveRoomChatEvent(msg.data || {});
          }
          if (msg.type === 'staff_handoff') {
            handleLiveStaffHandoffEvent(msg.data || {});
          }
          if (msg.type === 'tunnel_updated') {
            if (msg.data) V2.tunnel = { ...V2.tunnel, ...msg.data };
            renderTelemetryStrip();
          }
          if (msg.type === 'server_access_updated') {
            if (msg.data) V2.serverAccess = { ...V2.serverAccess, ...msg.data };
            renderTelemetryStrip();
          }
          if (msg.type === 'render_queue_updated') {
            if (msg.data) V2.renderQueue = msg.data;
            renderTelemetryStrip();
          }
          if (msg.type === 'telegram_updated') {
            if (msg.data) V2.telegram = { ...V2.telegram, ...msg.data };
            renderTelemetryStrip();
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

  function ensureTelemetryMounts() {
    const statsEl = document.getElementById('stats');
    if (!statsEl || !statsEl.parentNode) return { bannerEl: null, stripEl: null };
    let bannerEl = document.getElementById('v2LearnedMount');
    if (!bannerEl) {
      bannerEl = document.createElement('div');
      bannerEl.id = 'v2LearnedMount';
      statsEl.parentNode.insertBefore(bannerEl, statsEl);
    }
    let stripEl = document.getElementById('v2Telemetry');
    if (!stripEl) {
      stripEl = document.createElement('div');
      stripEl.id = 'v2Telemetry';
      stripEl.className = 'v2-telemetry-strip';
      statsEl.parentNode.insertBefore(stripEl, statsEl);
    }
    return { bannerEl, stripEl };
  }

  function renderLearnedBanner() {
    const { bannerEl } = ensureTelemetryMounts();
    if (!bannerEl) return;
    const schedErrHtml = V2.scheduler?.lastError
      ? `<div class="mem-perm-banner locked" style="margin-bottom:8px;display:flex;justify-content:space-between;align-items:center;flex-wrap:wrap;gap:8px">
          <span>Lỗi ca trực nền gần nhất (đã tự giãn chu kỳ): ${esc(V2.scheduler.lastError)}</span>
          <button type="button" data-v2-sched="1" style="min-height:40px">Kiểm tra lịch trực</button>
        </div>`
      : '';

    const inMemShowcase = typeof view !== 'undefined' && view === 'memory' && Boolean(V2.momentShowcase);
    const learnedHtml =
      V2.learnedBanner && !inMemShowcase
        ? `<div class="v2-learned-strip">
            <div style="min-width:0">
              <strong>${V2.learnedBanner.sandbox ? '[Hộp cát an toàn] ' : ''}${esc(V2.learnedBanner.producerName)} vừa ghi nhớ bài học:</strong>
              <span style="margin-left:6px">${esc(V2.learnedBanner.rule)}</span>
            </div>
            <div style="display:flex;gap:8px;align-items:center;flex-wrap:wrap">
              <button type="button" class="primary" data-v2-jump-learned="1" style="min-height:44px">Mở sổ tay của ${esc(V2.learnedBanner.producerName)} →</button>
              <button type="button" data-v2-dismiss-learned="1" style="min-height:44px">Đóng</button>
            </div>
          </div>`
        : '';

    bannerEl.innerHTML = schedErrHtml + learnedHtml;
  }

  function renderTelemetryStrip() {
    const { stripEl } = ensureTelemetryMounts();
    renderLearnedBanner();
    updateSchedulerCountdownUi();
    if (!stripEl) return;
    const isStatic = typeof staticHostMode !== 'undefined' && staticHostMode;
    const wsLive = V2.wsConnected && !isStatic;
    const agyLive = V2.aiEngine?.agyAvailable;
    const rulesCnt = V2.memorySummary?.totalRules;
    const docsCnt = V2.memorySummary?.totalDocs;
    const modelCnt = Array.isArray(V2.aiEngine?.models) ? V2.aiEngine.models.length : 0;
    const schedOn = V2.scheduler?.enabled;
    const cd = schedOn ? formatCountdown(V2.scheduler.nextRunAt) : '';

    const syncLabel = wsLive
      ? 'Đồng bộ trực tiếp'
      : isStatic
        ? 'Bản mẫu tĩnh'
        : V2.wsEverConnected
          ? 'Đang kết nối lại…'
          : 'Đang kết nối…';

    const memCountLabel = isStatic
      ? 'Dữ liệu mẫu tĩnh'
      : docsCnt != null
        ? `${docsCnt} sổ tay · ${rulesCnt} quy tắc`
        : '—';

    stripEl.innerHTML = `
      <div class="v2-tele-left">
        <span class="v2-pill ${wsLive ? 'live' : 'warn'}">
          <i class="v2-dot ${wsLive ? '' : 'off'}"></i>
          ${syncLabel}
        </span>
        <button type="button" class="v2-pill live" data-v2-open-memory="1" style="min-height:44px">
          Bộ nhớ 3 Tầng: ${memCountLabel}
        </button>
        <button type="button" class="v2-pill live" data-v2-open-memory="wiki" style="min-height:44px">
          Wiki Obsidian: ${isStatic ? 'Mẫu tĩnh' : V2.wikiSummary?.totalNotes != null ? `${V2.wikiSummary.totalNotes} thẻ · ${V2.wikiSummary.totalLinks} liên kết` : '—'}
        </button>
        <button type="button" class="v2-pill ${agyLive ? 'live' : 'warn'}" data-v2-open-memory="agy" style="min-height:44px">
          Mô hình AI Thuê bao: ${agyLive ? (modelCnt ? `${modelCnt} mô hình sẵn sàng` : 'chưa quét') : 'Chế độ nội bộ'}
        </button>
      </div>
      <div class="v2-tele-right v2-desktop-only" style="display:flex;gap:8px;align-items:center;flex-wrap:wrap">
        <button type="button" id="v2TeleClusterBtn" class="v2-pill live" data-v2-server-cluster="1" style="min-height:44px" title="Quản lý Máy Chủ Trung Tâm, 3 Thẻ PIN Máy Con, Hàng đợi Quay Video & Ngăn san-sang-dang/">
          🖥 ${esc(V2.sessionRoleLabel || '3 Máy Con')}${(V2.renderQueue?.runningCount || V2.renderQueue?.queuedCount) ? ` · 🎬 Quay ${V2.renderQueue.runningCount}/${V2.renderQueue.queuedCount} chờ` : ''}
        </button>
        <button type="button" id="v2TeleTunnelBtn" class="v2-pill ${V2.tunnel?.running ? 'live' : ''}" data-v2-tunnel="1" style="min-height:44px" title="Mở đường truyền Cloudflare Tunnel dùng chung 1 văn phòng thời gian thực">
          🌐 Team Live: ${isStatic ? 'Mẫu tĩnh' : V2.tunnel?.installing ? 'Đang tải…' : V2.tunnel?.running ? 'Đang mở cửa' : 'Cục bộ'}
        </button>
        <button type="button" id="v2TeleTgBtn" class="v2-pill ${V2.telegram?.lastError ? 'warn' : V2.telegram?.enabled && V2.telegram?.configured ? 'live' : ''}" data-v2-telegram="1" style="min-height:44px" title="Cấu hình Bot Telegram báo tin & duyệt bài 1 chạm">
          ✈ Telegram: ${isStatic ? 'Mẫu tĩnh' : V2.telegram?.enabled && V2.telegram?.configured ? '1-Chạm Bật' : 'Chưa bật'}
        </button>
        <button type="button" id="v2TeleCloudBtn" class="v2-pill ${V2.cloudSync?.lastError ? 'warn' : V2.cloudSync?.enabled ? 'live' : ''}" data-v2-cloud="1" style="min-height:44px">
          ☁ Git Brain: ${isStatic ? 'Mẫu tĩnh' : V2.cloudSync?.busy ? 'Đang đồng bộ…' : V2.cloudSync?.pendingPush ? 'Chờ tự đẩy (30s)…' : V2.cloudSync?.enabled ? 'Tự động bật' : 'Đang tạm dừng'}
        </button>
        <button type="button" id="v2TeleSchedBtn" class="v2-pill ${V2.scheduler?.lastError ? 'warn' : schedOn ? 'live' : ''}" data-v2-sched="1" style="min-height:44px">
          Lịch trực nền: ${V2.scheduler?.lastError ? 'Có lỗi ca trực' : schedOn ? `Ca kế tiếp sau ${cd}` : 'Đang tắt'}
        </button>
      </div>
    `;
  }

  async function loadMemoryStudioData() {
    try {
      const [ov, doc, agy, wOv, wNote, tun, tg, srvAcc, rq] = await Promise.all([
        v2Api('memory/overview'),
        v2Api(`memory/doc?tier=${encodeURIComponent(V2.selectedTier)}&target=${encodeURIComponent(V2.selectedTarget)}`),
        v2Api('ai-engine/status'),
        v2Api('wiki/overview').catch(() => null),
        v2Api(`wiki/note?slug=${encodeURIComponent(V2.selectedWikiSlug)}`).catch(() => null),
        v2Api('tunnel').catch(() => null),
        v2Api('telegram').catch(() => null),
        v2Api('server-access').catch(() => null),
        v2Api('render-queue').catch(() => null),
      ]);
      if (tun && tun.ok) V2.tunnel = tun;
      if (tg && tg.ok) V2.telegram = tg;
      if (srvAcc && srvAcc.ok) V2.serverAccess = srvAcc;
      if (rq && rq.ok) V2.renderQueue = rq;
      V2.memoryLoadError = '';
      if (ov && ov.ok) {
        V2.memoryOverview = ov;
        V2.memorySummary = {
          totalDocs: ov.totalDocs,
          totalRules: ov.totalRules,
          recentEvents: ov.recentEvents || [],
          isDemoStub: Boolean(ov.isDemoStub),
        };
      }
      if (doc && doc.ok) V2.selectedDoc = doc;
      if (agy && agy.ok) V2.aiEngine = agy;
      if (wOv && wOv.ok) {
        V2.wikiOverview = wOv;
        V2.wikiSummary = {
          totalNotes: wOv.totalNotes,
          totalLinks: wOv.totalLinks,
          orphanCount: wOv.orphanCount || 0,
        };
      }
      if (wNote && wNote.ok) {
        V2.selectedWikiNote = wNote;
      }
    } catch (err) {
      V2.memoryLoadError = err.message || 'Không kết nối được máy chủ cục bộ.';
    }
  }

  function renderWikiBodyHtml(bodyMd) {
    const lines = String(bodyMd || '').split('\n');
    const out = [];
    for (const rawLn of lines) {
      const ln = rawLn.trim();
      if (!ln) continue;
      const escaped = esc(ln).replace(/\[\[([^\]|#]+)(?:\|([^\]]+))?\]\]/g, (_m, slug, lbl) => {
        const cleanSlug = slug.trim();
        const disp = (lbl || cleanSlug).trim();
        return `<button type="button" class="wiki-inline-link" data-wiki-open="${cleanSlug}">[[${disp}]]</button>`;
      });
      if (ln.startsWith('## ')) {
        out.push(`<h4 class="wiki-sec-h4">${escaped.replace(/^##\s+/, '')}</h4>`);
      } else if (ln.startsWith('- ') || ln.startsWith('* ')) {
        out.push(`<div class="wiki-bullet-row">• ${escaped.slice(2)}</div>`);
      } else if (/^\d+\.\s/.test(ln)) {
        out.push(`<div class="wiki-bullet-row">${escaped}</div>`);
      } else {
        out.push(`<p class="wiki-para">${escaped}</p>`);
      }
    }
    return out.join('') || '<p class="muted">Chưa có nội dung.</p>';
  }

  function renderWikiGraphSvg(graph, selectedSlug, noteObj) {
    if (!graph || !Array.isArray(graph.nodes) || !graph.nodes.length) return '';
    const nodeMap = {};
    graph.nodes.forEach((n) => {
      nodeMap[n.slug] = n;
    });
    const neighborSet = new Set();
    (noteObj?.outboundLinks || []).forEach((x) => neighborSet.add(x.slug));
    (noteObj?.backlinks || []).forEach((x) => neighborSet.add(x.slug));

    const catColor = (cat) => {
      if (cat === 'moc') return '#f59e0b';
      if (cat === 'kiem-duyet') return '#fb7185';
      if (cat === 'van-hanh') return '#38bdf8';
      if (cat === 'mau-no-view') return '#c084fc';
      if (cat === 'hop-thu') return '#94a3b8';
      return '#34d399';
    };

    const edgesSvg = (graph.edges || [])
      .map((ed) => {
        const a = nodeMap[ed.from];
        const b = nodeMap[ed.to];
        if (!a || !b) return '';
        const hot = ed.from === selectedSlug || ed.to === selectedSlug;
        return `<line x1="${a.x * 8}" y1="${a.y * 3.4}" x2="${b.x * 8}" y2="${b.y * 3.4}" stroke="${hot ? '#6ee7b7' : 'rgba(148,163,184,0.24)'}" stroke-width="${hot ? '2.2' : '1.1'}" />`;
      })
      .join('');

    const nodesSvg = graph.nodes
      .map((n) => {
        const cx = n.x * 8;
        const cy = n.y * 3.4;
        const isSel = n.slug === selectedSlug;
        const isNb = neighborSet.has(n.slug);
        const r = n.category === 'moc' ? 11 : isSel ? 10 : 7.5;
        const fill = catColor(n.category);
        const shortLbl = n.slug.replace(/^MOC-/, 'MOC: ').slice(0, 22);
        return `<g class="wiki-graph-node" data-wiki-svg-slug="${esc(n.slug)}" style="cursor:pointer">
          ${isSel ? `<circle cx="${cx}" cy="${cy}" r="${r + 5}" fill="none" stroke="#6ee7b7" stroke-width="2" stroke-dasharray="3 2"/>` : ''}
          <circle cx="${cx}" cy="${cy}" r="${r}" fill="${fill}" opacity="${isSel || isNb || n.category === 'moc' ? '1' : '0.78'}" stroke="#0d1317" stroke-width="1.5"/>
          <text x="${cx}" y="${cy + r + 12}" text-anchor="middle" fill="${isSel ? '#a7f3d0' : isNb ? '#f1f8f6' : '#9db5bd'}" font-size="${isSel ? '11.5' : '10.2'}" font-weight="${isSel || n.category === 'moc' ? '700' : '500'}">${esc(shortLbl)}</text>
        </g>`;
      })
      .join('');

    return `<svg class="wiki-graph-svg" viewBox="0 0 800 340" role="img" aria-label="Bản đồ Nơ-ron Tri thức Obsidian">
      ${edgesSvg}
      ${nodesSvg}
    </svg>`;
  }

  function openWikiIngestModal() {
    openModal(`
      <div class="kicker">PHỄU TIÊU HOÁ TRI THỨC OBSIDIAN</div>
      <h2>Nạp Giáo trình / Tài liệu Mới vào Thư viện Wiki</h2>
      <p class="muted">Dán bất kỳ bài viết, công thức làm phim hoặc phân tích kênh dài vào dưới đây. Hệ thống sẽ giữ nguyên bản gốc ở Hộp thư và dùng <code>agy.exe</code> (0đ API) chưng cất thành các Thẻ Wiki có gắn <code>[[Wikilinks]]</code>.</p>
      <form id="wikiIngestForm" style="margin-top:12px">
        <label>Tiêu đề tài liệu hoặc chủ đề tri thức
          <input name="title" placeholder="VD: Giáo trình 7 kiểu mở màn giữ chân khán giả nữ Hào Môn" required>
        </label>
        <div class="pair">
          <label>Nhóm nhân sự cần học tri thức này
            <select name="roles">
              <option value="all">Cả 14 nhân sự AI (Toàn công ty)</option>
              <option value="hanh,khoi,vu">Tổ Biên kịch & Đạo diễn Phân cảnh (Hạnh, Khôi, Vũ)</option>
              <option value="nhi,tuan,chi">Tổ Mỹ thuật DNA, Quay Muse & Hậu kỳ (Nhi, Tuân, Chi)</option>
              <option value="an,linhcute">Tổ Kiểm duyệt 4 Cổng & BKT (An, Linh Cute)</option>
              <option value="linh,minh,van">Tổ Showrunner & Săn Xu hướng (Linh, Minh, Vân)</option>
              <option value="thuy,lan,thao">Tổ Phát hành Page & Retention (Thủy, Lan, Thảo)</option>
            </select>
          </label>
          <label>Phân loại thẻ chính
            <select name="category">
              <option value="bien-kich">Biên kịch & Đạo diễn</option>
              <option value="kiem-duyet">Kiểm duyệt & An toàn BKT</option>
              <option value="van-hanh">Tâm lý Khán giả & Giờ vàng</option>
              <option value="mau-no-view">Mẫu Kịch bản Nổ View</option>
            </select>
          </label>
        </div>
        <label>Nội dung tài liệu / giáo trình muốn nạp
          <textarea name="rawText" rows="9" placeholder="Dán toàn bộ nội dung giáo trình, bí kíp nghề, mẫu câu thoại hoặc phân tích đối thủ tại đây…" required></textarea>
        </label>
        <div class="actions">
          <button type="button" data-close-modal="1">Huỷ</button>
          <button type="submit" name="ingestMode" value="direct">Lưu nguyên 1 thẻ Wiki</button>
          <button type="submit" name="ingestMode" value="distill" class="primary" id="wikiDistillSubmitBtn">Nhờ AI Chưng cất & Nối [[Wikilinks]]</button>
        </div>
      </form>
    `);
  }

  async function runSandboxMomentDemo() {
    const scrollBehavior = prefersReducedMotion() ? 'auto' : 'smooth';
    const simRes = await v2Api('memory/simulate-qa', {});
    if (typeof room !== 'undefined') room = -1;
    V2.selectedTier = 'rieng';
    V2.selectedTarget = 'hanh';
    V2.rawEditMode = false;
    const learnedLine = simRes.learnedRule || '';
    const realPrompt = simRes.agentPromptPreview?.promptBlock || '';
    V2.sandboxPreviewRule = learnedLine;
    V2.momentShowcase = {
      isSandbox: true,
      rejectorName: staffDisplayName(simRes.rejectorActor || 'linhcute'),
      producerName: 'Hành',
      qaNote: simRes.qaNote || 'Cảnh 01 đạo cụ hộp gỗ chưa sát mép bàn 0.1s & phụ đề dòng 2 dài 24 chữ',
      savedLine: learnedLine,
      promptLine: extractTier3PromptSection(realPrompt, learnedLine),
    };
    V2.justFlashed = !prefersReducedMotion();
    view = 'memory';
    await loadMemoryStudioData();
    recordLearnedLesson(
      {
        tier: 'rieng',
        target: 'hanh',
        producerName: 'Hành',
        rule: learnedLine,
      },
      true
    );
    V2.ftsStaff = 'hanh';
    V2.ftsQuery = 'hộp gỗ sát mép bàn 0.1s';
    V2.ftsResult = {
      engineLabel: `Hộp cát an toàn — Đã tự nạp bài học mới vào ngữ cảnh kế tiếp của Hành (${simRes.count || 1} dòng khớp)`,
      text: simRes.agentPromptPreview?.promptBlock || '',
    };
    draw();
    window.scrollTo({ top: 0, behavior: scrollBehavior });
    setTimeout(() => {
      V2.justFlashed = false;
    }, 900);
  }

  function renderMemoryWorkspace() {
    const w = document.getElementById('workspace');
    if (!w) return;
    const isStatic = typeof staticHostMode !== 'undefined' && staticHostMode;

    if (!isStatic && (!V2.memoryOverview || !V2.selectedDoc)) {
      w.innerHTML = `
        <div class="panel">
          <div class="head">
            <div>
              <h2>Danh mục ${V2.memoryOverview?.totalDocs || 20} Sổ tay Quy tắc & Bài học</h2>
              <p class="muted">${esc(V2.memoryLoadError || 'Đang tải dữ liệu sổ tay từ máy chủ…')}</p>
            </div>
            <button type="button" class="primary" data-v2-retry-memory="1">Thử tải lại</button>
          </div>
        </div>
      `;
      return;
    }

    const ov = V2.memoryOverview || v2StaticDemoData('memory/overview');
    const doc = V2.selectedDoc || v2StaticDemoData('memory/doc');
    const actorName = typeof currentProfile !== 'undefined' ? currentProfile.name : 'Linh';
    const writable = canCurrentActorWrite(doc.tier, doc.target);
    const targetPersonLabel = staffDisplayName(doc.target);

    const renderDocButtons = (list) =>
      (list || [])
        .map((item) => {
          const isSel = V2.selectedTier === item.tier && V2.selectedTarget === item.target;
          const label = item.displayName || item.title.replace(/^(Bộ nhớ Page — |Sổ tay Bài học Cá nhân — )/, '');
          return `<button type="button" class="mem-doc-btn ${isSel ? 'active' : ''}" data-mem-pick="${esc(item.tier)}:${esc(item.target)}">
            <span>${esc(label)}</span>
            <span class="chip">${esc(item.ruleCount)}</span>
          </button>`;
        })
        .join('');

    const permExplain =
      doc.tier === 'chung'
        ? 'Tầng 1 (Quy tắc Chung Công ty): Cả 14 nhân sự luôn đọc trước khi làm. Chỉ Chủ dự án, Linh CEO, An Kiểm duyệt Kỹ thuật và Linh Cute được sửa.'
        : doc.tier === 'pages'
          ? 'Tầng 2 (Sổ tay Theo Fanpage): Tự động nạp khi làm phim thuộc kênh này. Quyền ghi: Chủ dự án, CEO Linh, Thủy, Lan, Thảo.'
          : `Tầng 3 (Sổ tay Riêng của ${targetPersonLabel}): Lưu các lỗi cần tránh và kinh nghiệm riêng. Chỉ chính ${targetPersonLabel} hoặc Chủ dự án được sửa.`;

    const rosterLabels = [
      ['linh', 'Linh CEO · Showrunner', 'Điều phối'],
      ['minh', 'Minh Xu hướng Việt · Săn Trend VN', 'Nghiên cứu'],
      ['van', 'Vân Xu hướng Ngoại · Săn Trend US', 'Nghiên cứu'],
      ['hanh', 'Hạnh Biên kịch Việt · Kịch bản 5 nhịp', 'Biên kịch sâu'],
      ['khoi', 'Khôi Biên kịch Mỹ · Kịch bản US', 'Tiếng Anh Mỹ'],
      ['vu', 'Vũ Đạo diễn · Shotlist 20 cảnh 180°', 'Đạo diễn sâu'],
      ['nhi', 'Nhi Mỹ thuật · DNA & Keyframe SafeZone', 'Thị giác AI'],
      ['tuan', 'Tuân Quay AI · Muse I2V & Giọng Hz', 'Vận hành Muse'],
      ['chi', 'Chi Hậu kỳ · 15-30CPM & -14 LUFS', 'Âm thanh/Dựng'],
      ['an', 'An Kiểm duyệt Kỹ thuật · SafeZone/ASR', 'QA Kỹ thuật'],
      ['linhcute', 'Linh Cute Kiểm duyệt BKT · Luật xanh', 'QA Chính sách'],
      ['thuy', 'Thủy Page Việt · Giờ vàng VN', 'Phát hành'],
      ['lan', 'Lan Page Ngoại · Giờ vàng US', 'Phát hành'],
      ['thao', 'Thảo Số liệu · Retention 24h/72h', 'Phân tích'],
    ];

    const modelsList = V2.aiEngine.models || [];
    const hasRecentEvent = Boolean((ov.recentEvents || []).length);
    const showSandboxRow = Boolean(V2.sandboxPreviewRule && doc.tier === 'rieng' && doc.target === 'hanh');
    const ms = V2.momentShowcase;
    const permShort =
      doc.tier === 'chung'
        ? 'Quyền sửa: Chủ dự án, Linh CEO, An Kỹ thuật, Linh Cute'
        : doc.tier === 'pages'
          ? 'Quyền sửa: Chủ dự án, CEO Linh, Thủy, Lan, Thảo'
          : `Quyền sửa: ${targetPersonLabel} hoặc Chủ dự án`;

    const showcaseHtml = ms
      ? `<div id="v2MomentShowcase" class="v2-moment-showcase ${V2.justFlashed ? 'moment-flash' : ''}">
          <div class="v2-ms-head">
            <div>
              <span class="kicker">PHẢN XẠ TỰ HỌC SAU KIỂM DUYỆT</span>
              <h2>Trả sửa → Ghi sổ tay → Tự nhắc ở tập phim kế tiếp</h2>
            </div>
            <span class="chip work">${ms.isSandbox ? 'Hộp cát an toàn · không chạm dữ liệu thật' : 'Đã lưu trực tiếp vào sổ'}</span>
          </div>
          <div class="v2-ms-steps">
            <div class="v2-ms-step">
              <div class="v2-ms-num">1. ${esc(ms.rejectorName || 'Linh Cute')} trả sửa ở Phòng Kiểm duyệt</div>
              <p>${esc(ms.qaNote)}</p>
            </div>
            <div class="v2-ms-step">
              <div class="v2-ms-num">2. ${esc(ms.producerName)} tự ghi vào <code>bai-hoc.md</code></div>
              <p class="v2-accent-text">${esc(ms.savedLine)}</p>
            </div>
            <div class="v2-ms-step">
              <div class="v2-ms-num">3. Lần sau ${esc(ms.producerName)} được nhắc tự động</div>
              <pre class="v2-ms-pre">${esc(ms.promptLine)}</pre>
            </div>
          </div>
          <div class="v2-ms-foot">
            <button type="button" class="primary" data-v2-scroll-notebook="1">Xem sổ tay của ${esc(ms.producerName)} ↓</button>
            <button type="button" data-v2-dismiss-learned="1">Đóng minh hoạ</button>
          </div>
        </div>`
      : '';

    w.innerHTML = `
      ${showcaseHtml}
      <div class="panel" style="margin-bottom:18px">
        <div class="head">
          <div>
            <h2>Danh mục ${V2.memoryOverview?.totalDocs || 20} Sổ tay Quy tắc & Bài học</h2>
            <p class="muted">Lưu trực tiếp thành file chữ <code>.md</code> dễ đọc trên máy, tự động tra cứu bài học liên quan trước mỗi tập phim.</p>
          </div>
          <div class="actions" style="margin-top:0">
            <a href="./api/memory/export" download="HALICHI-Bo-Nho-3-Tang.md" class="v2-pill live" style="text-decoration:none;min-height:44px">
              ${SVG_DOWNLOAD}
              Tải bản sao lưu (.md)
            </a>
            <span class="chip work">Vai đang chọn: ${esc(actorName)}</span>
          </div>
        </div>

        <div class="mem-live-ticker ${V2.justFlashed ? 'moment-flash' : ''}">
          ${
            V2.sandboxPreviewRule
              ? `<div>
                  <strong class="v2-accent-text">Hộp cát vừa chạy:</strong>
                  <span style="margin-left:6px">[Hành] Đã mô phỏng ghi bài học Kiểm duyệt và nạp vào ngữ cảnh tập phim kế tiếp.</span>
                </div>
                <span class="chip work">Hộp cát an toàn</span>`
              : hasRecentEvent
                ? `<div>
                    <strong class="v2-accent-text">Bài học mới nhất đã ghi:</strong>
                    <span style="margin-left:6px">[${esc(staffDisplayName(ov.recentEvents[0].target))}] ${esc(ov.recentEvents[0].detail)}</span>
                  </div>
                  <span class="chip">${ov.recentEvents.length} sự kiện</span>`
                : `<div>
                    <strong class="v2-accent-text">Chưa có bài học phát sinh mới:</strong>
                    <span style="margin-left:6px">Bấm "Thử ngay" để xem cách Linh Cute trả sửa và Hành tự ghi nhớ bài học.</span>
                  </div>
                  <button type="button" class="primary" data-v2-demo-moment="1">${SVG_BOLT}Thử ngay (Hộp cát)</button>`
          }
        </div>

        <div class="mem-studio-grid">
          <div class="mem-sidebar">
            <div class="mem-tier-group">
              <div class="mem-tier-label"><span>1. Quy tắc Chung Công ty</span><span>${(ov.tiers?.chung || []).length} sổ</span></div>
              ${renderDocButtons(ov.tiers?.chung)}
            </div>
            <div class="mem-tier-group">
              <div class="mem-tier-label"><span>2. Sổ tay Theo Fanpage</span><span>${(ov.tiers?.pages || []).length} kênh</span></div>
              ${renderDocButtons(ov.tiers?.pages)}
            </div>
            <div class="mem-tier-group">
              <div class="mem-tier-label"><span>3. Sổ tay Riêng ${(ov.tiers?.rieng || []).length || 14} Nhân sự</span><span>${(ov.tiers?.rieng || []).length || 14} người</span></div>
              ${renderDocButtons(ov.tiers?.rieng)}
            </div>
          </div>

          <div class="mem-editor-card ${V2.justFlashed ? 'moment-flash' : ''}" id="memEditorCard">
            <div style="display:flex;justify-content:space-between;align-items:flex-start;flex-wrap:wrap;gap:10px">
              <div>
                <div class="kicker">FILE TRÊN Ổ CỨNG: ${esc(doc.relPath || '')}</div>
                <h3 style="font-size:19px;margin-top:4px">${esc(doc.title || '')}</h3>
              </div>
              ${
                writable
                  ? `<div class="actions" style="margin-top:0">
                      <button type="button" data-mem-raw-toggle="1">${V2.rawEditMode ? 'Xem dạng danh sách' : 'Mở sửa văn bản gốc (.md)'}</button>
                      <button type="button" data-mem-compact="1">Gộp dòng trùng lặp</button>
                    </div>`
                  : `<div class="mem-perm-inline">
                      <span class="chip">Chỉ xem (${esc(actorName)}) · ${esc(permShort)}</span>
                      <button type="button" data-v2-switch-role="1">Đổi vai thao tác</button>
                    </div>`
              }
            </div>

            ${
              writable
                ? `<div class="mem-perm-banner">
                    <span>${esc(permExplain)} — Bạn có quyền sửa sổ tay này.</span>
                  </div>`
                : ''
            }

            ${
              writable && V2.rawEditMode
                ? `<form id="memRawForm">
                    <label>Nội dung văn bản gốc (<code>${esc(doc.relPath)}</code>)
                      <textarea name="rawMarkdown" rows="12" style="font-family:Consolas,monospace;font-size:13px">${esc(doc.rawMarkdown || '')}</textarea>
                    </label>
                    <div class="actions">
                      <button type="submit" class="primary">Lưu sổ tay (.md)</button>
                    </div>
                  </form>`
                : `<ul class="mem-rule-list">
                    ${
                      (doc.rules || [])
                        .map(
                          (r, rIdx) => `<li class="mem-rule-item" style="display:flex;justify-content:space-between;align-items:flex-start;gap:8px">
                            <span>${esc(r)}</span>
                            ${
                              ['owner', 'linh', 'linhcute', 'an'].includes(actorKeyFromProfile())
                                ? `<button type="button" class="wiki-promote-mini" data-wiki-promote-idx="${rIdx}" title="Đúc kết kinh nghiệm này lên Thư viện Wiki Obsidian để cả đội cùng học">↑ Đúc kết Wiki</button>`
                                : ''
                            }
                          </li>`
                        )
                        .join('') ||
                      '<li class="empty">Chưa có quy tắc nào trong sổ tay này.</li>'
                    }
                    ${
                      showSandboxRow
                        ? `<li class="mem-rule-item sandbox-highlight"><span class="chip work" style="margin-right:6px">Mới ghi (Hộp cát)</span>${esc(V2.sandboxPreviewRule)}</li>`
                        : ''
                    }
                  </ul>`
            }
            ${
              writable && !V2.rawEditMode
                ? `<form id="memAppendForm" class="mem-append-form">
                    <label>Dạy thêm quy tắc hoặc kinh nghiệm mới (tự gắn ngày hôm nay)
                      <input name="rule" placeholder="VD: Cảnh mở màn phim Hào Môn không để nhân vật đứng im quá 0.5 giây…" required>
                    </label>
                    <div class="actions">
                      <button type="submit" class="primary">Lưu vào sổ tay</button>
                    </div>
                  </form>`
                : ''
            }
          </div>
        </div>
      </div>

      <div class="panel" id="wikiSection" style="margin-bottom:18px">
        <div class="head">
          <div>
            <div class="kicker">VÙNG TRÍ NHỚ THỨ 3 · SECOND BRAIN CHUẨN OBSIDIAN</div>
            <h2>Thư viện Tri thức Wiki & Bản đồ Nơ-ron (<code>tri-thuc/</code>)</h2>
            <p class="muted">Lưu bằng tệp <code>.md</code> chuẩn Obsidian Vault: các thẻ nối nhau qua <code>[[Wikilinks]]</code> để nhân sự AI tự nhảy liên tưởng 1 nhịp khi làm phim.</p>
          </div>
          <div class="actions" style="margin-top:0">
            <button type="button" class="primary" data-wiki-open-ingest="1">＋ Nạp & Chưng cất Giáo trình Mới</button>
            <span class="chip work">${V2.wikiOverview?.totalNotes || 16} thẻ · ${V2.wikiOverview?.totalLinks || 28} liên kết</span>
          </div>
        </div>

        <div class="wiki-graph-wrap">
          <div class="wiki-graph-legend">
            <span><i style="background:#f59e0b"></i>Bản đồ gốc (MOC)</span>
            <span><i style="background:#34d399"></i>Biên kịch & Đạo diễn</span>
            <span><i style="background:#fb7185"></i>Kiểm duyệt BKT</span>
            <span><i style="background:#38bdf8"></i>Khán giả & 72h</span>
            <span><i style="background:#c084fc"></i>Mẫu Nổ View</span>
            <small class="muted">Bấm vào bất kỳ nút tròn nào để mở đọc thẻ Wiki đó</small>
          </div>
          ${renderWikiGraphSvg(V2.wikiOverview?.graph, V2.selectedWikiNote?.slug || V2.selectedWikiSlug, V2.selectedWikiNote)}
        </div>

        <div class="mem-studio-grid">
          <div class="mem-sidebar">
            ${[
              ['00-ban-do-chu-de', '00. Bản đồ Chủ đề (MOC)'],
              ['02-wiki-chuyen-mon', '02. Wiki Chuyên môn'],
              ['03-kho-mau-no-view', '03. Kho Mẫu Nổ View'],
              ['01-hop-thu-nap-tho', '01. Hộp thư Nạp thô'],
            ]
              .map(([folderKey, folderTitle]) => {
                const list = V2.wikiOverview?.folders?.[folderKey] || [];
                return `<div class="mem-tier-group">
                  <div class="mem-tier-label"><span>${folderTitle}</span><span>${list.length} thẻ</span></div>
                  ${
                    list
                      .map((wItem) => {
                        const isSel = (V2.selectedWikiNote?.slug || V2.selectedWikiSlug) === wItem.slug;
                        return `<button type="button" class="mem-doc-btn ${isSel ? 'active' : ''}" data-wiki-open="${esc(wItem.slug)}">
                          <span>${esc(wItem.title.replace(/^(Bản đồ Chủ đề — |Mẫu Kịch bản Nổ View — )/, ''))}</span>
                          <span class="chip">${(wItem.outboundCount || 0) + (wItem.backlinkCount || 0)} nối</span>
                        </button>`;
                      })
                      .join('') || '<div class="muted" style="font-size:12px;padding:4px 6px">Trống</div>'
                  }
                </div>`;
              })
              .join('')}
          </div>

          <div class="mem-editor-card" id="wikiNoteCard">
            ${(() => {
              const wn = V2.selectedWikiNote || v2StaticDemoData('wiki/note');
              const canEditWiki = actorKeyFromProfile() !== 'viewer';
              return `
                <div style="display:flex;justify-content:space-between;align-items:flex-start;flex-wrap:wrap;gap:10px">
                  <div>
                    <div class="kicker">OBSIDIAN NOTE · ${esc(wn.relPath || '')}</div>
                    <h3 style="font-size:19px;margin-top:4px">${esc(wn.title || '')}</h3>
                  </div>
                  ${
                    canEditWiki
                      ? `<button type="button" data-wiki-raw-toggle="1">${V2.wikiRawEditMode ? 'Xem chế độ đọc Wiki' : 'Sửa Markdown (.md)'}</button>`
                      : ''
                  }
                </div>
                <div class="wiki-prop-bar">
                  <span class="chip work">Nhóm: ${esc(wn.category || 'wiki')}</span>
                  <span class="chip">Nhân sự đọc: ${esc((wn.roles || ['all']).join(', '))}</span>
                  <span class="chip">Page: ${esc((wn.pages || ['all']).join(', '))}</span>
                </div>
                ${
                  V2.wikiRawEditMode && canEditWiki
                    ? `<form id="wikiRawForm" data-slug="${esc(wn.slug)}">
                        <label>Chỉnh sửa trực tiếp Markdown chuẩn Obsidian (hỗ trợ <code>--- YAML ---</code> và <code>[[Wikilinks]]</code>)
                          <textarea name="rawMarkdown" rows="13" style="font-family:Consolas,monospace;font-size:13px">${esc(wn.rawMarkdown || '')}</textarea>
                        </label>
                        <div class="actions">
                          <button type="submit" class="primary">Lưu thẻ Wiki (.md)</button>
                        </div>
                      </form>`
                    : `<div class="wiki-rendered-body">${renderWikiBodyHtml(wn.body)}</div>
                       <div class="wiki-links-footer">
                         <div>
                           <strong>Liên kết đi ra (${(wn.outboundLinks || []).length}):</strong>
                           <div class="wiki-chip-row">
                             ${
                               (wn.outboundLinks || [])
                                 .map((lk) => `<button type="button" class="wiki-inline-link" data-wiki-open="${esc(lk.slug)}">[[${esc(lk.slug)}]]</button>`)
                                 .join('') || '<span class="muted">Chưa trỏ ra thẻ khác</span>'
                             }
                           </div>
                         </div>
                         <div>
                           <strong>Liên kết ngược trỏ tới bài này · Backlinks (${(wn.backlinks || []).length}):</strong>
                           <div class="wiki-chip-row">
                             ${
                               (wn.backlinks || [])
                                 .map((lk) => `<button type="button" class="wiki-inline-link backlink" data-wiki-open="${esc(lk.slug)}">← [[${esc(lk.slug)}]]</button>`)
                                 .join('') || '<span class="muted">Chưa có thẻ trỏ tới</span>'
                             }
                           </div>
                         </div>
                       </div>`
                }
              `;
            })()}
          </div>
        </div>

        <div style="padding:0 18px 18px">
          <form id="wikiRecallForm" class="note" style="margin-top:4px">
            <strong>Kiểm thử Liên tưởng Nơ-ron 1-Hop (Xem nhân sự tự bắt cầu <code>[[Wikilinks]]</code> ra sao):</strong>
            <div class="pair" style="margin-top:8px">
              <label>Nhân sự thực thi
                <select name="staff">
                  ${rosterLabels.map(([k, lbl]) => `<option value="${k}" ${k === 'hanh' ? 'selected' : ''}>${esc(lbl)}</option>`).join('')}
                </select>
              </label>
              <label>Tình huống tập phim
                <input name="query" value="Mẹ chồng thử lòng nàng dâu bằng chiếc vòng ngọc gia truyền" required>
              </label>
            </div>
            <div class="actions">
              <button type="submit" class="primary">Chạy thử Liên tưởng 1-Hop</button>
            </div>
            ${
              V2.wikiRecallResult
                ? `<div class="wiki-recall-result">
                    <div><strong>Bước 1 · Khớp trực tiếp FTS5 (${V2.wikiRecallResult.primaryHits.length}):</strong>
                      ${V2.wikiRecallResult.primaryHits.map((h) => `<button type="button" class="wiki-inline-link" data-wiki-open="${esc(h.slug)}">[[${esc(h.slug)}]]</button>`).join(' ')}
                    </div>
                    <div style="margin-top:6px"><strong>Bước 2 · Tự động nhảy 1 nhịp qua <code>[[Wikilink]]</code> (${V2.wikiRecallResult.hopHits.length}):</strong>
                      ${V2.wikiRecallResult.hopHits.map((h) => `<button type="button" class="wiki-inline-link backlink" data-wiki-open="${esc(h.slug)}">[[${esc(h.slug)}]] (${esc(h.via)})</button>`).join(' ') || '<span class="muted">Không có</span>'}
                    </div>
                  </div>`
                : ''
            }
          </form>
        </div>
      </div>

      <div class="panel" style="margin-bottom:18px">
        <div class="head">
          <div>
            <h2>Tra cứu Nhanh Ký ức Tổng hợp (4 Vùng) & Giao việc Thử cho Nhân sự AI</h2>
            <p class="muted">Xem chính xác những nguyên tắc nào được nhắc cho nhân sự trước khi bắt tay viết kịch bản.</p>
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
            <label>Chủ đề tập phim hoặc câu hỏi cần kiểm tra
              <input name="query" value="${esc(V2.ftsQuery)}" placeholder="VD: Mẹ chồng thử lòng nàng dâu bằng hợp đồng giả, cần lưu ý gì về khẩu hình và phụ đề?">
            </label>
            <div class="actions">
              <button type="submit" name="runMode" value="preview" class="primary" ${V2.ftsBusy ? 'disabled' : ''}>Xem Bộ nhớ 3 Tầng sẽ nhắc nhân sự</button>
              <button type="submit" name="runMode" value="ask_agy" id="askAgyBtn" ${V2.ftsBusy ? 'disabled' : ''}>${V2.ftsBusy ? 'Đang hỏi AI…' : 'Giao thử cho AI trả lời trực tiếp'}</button>
            </div>
          </form>
          <div id="ftsPreviewBox" style="margin-top:14px">
            ${
              V2.ftsResult
                ? `<div class="note v2-preview-note">
                    <strong>Kết quả ngữ cảnh (${esc(V2.ftsResult.engineLabel || 'Tra cứu tức thì')}):</strong>
                    <pre class="v2-preview-pre">${esc(V2.ftsResult.text)}</pre>
                  </div>`
                : ''
            }
          </div>
        </div>
      </div>

      <div class="panel" style="margin-bottom:18px">
        <div class="head">
          <div>
            <h2>Nhật ký Bài học Tự động Gần đây</h2>
            <p class="muted">Tự động ghi lại mỗi khi Phòng Kiểm duyệt trả sửa hoặc CEO đúc kết kết quả sau 72h đăng bài.</p>
          </div>
        </div>
        <div style="padding:0 18px 16px">
          ${
            hasRecentEvent
              ? ov.recentEvents
                  .slice(0, 6)
                  .map(
                    (ev) => `<div class="row" style="padding:10px 0;border-bottom:1px solid rgba(148,163,184,0.14)">
                      <div>
                        <strong>[${esc(staffDisplayName(ev.target))}] do ${esc(staffDisplayName(ev.actor))} thực hiện</strong>
                        <p class="muted" style="margin-top:3px">${esc(ev.detail)}</p>
                      </div>
                      <span class="chip">${esc(friendlyEventKind(ev.event_kind))}</span>
                    </div>`
                  )
                  .join('')
              : `<div class="mem-perm-banner" style="display:flex;justify-content:space-between;align-items:center;flex-wrap:wrap;gap:10px">
                  <span>Khi mở một hồ sơ ở Phòng Kiểm duyệt và bấm "Trả người sản xuất sửa" kèm lý do lỗi, bài học sẽ tự lưu vào sổ riêng của Đạo diễn.</span>
                  <button type="button" class="primary" data-v2-demo-moment="1">Thử khoảnh khắc học bài (Hộp cát)</button>
                </div>`
          }
        </div>
      </div>

      <div class="panel" id="agySection">
        <div class="head">
          <div>
            <h2>Cấu hình Mô hình AI Thuê bao cho 14 Nhân sự (0đ Phí API Lẻ)</h2>
            <p class="muted">${esc(
              V2.aiEngine.honestLimit ||
                'Sử dụng trực tiếp gói thuê bao Antigravity đã đăng nhập trên máy chủ; tự động chuyển về chế độ quy tắc nội bộ khi mất mạng.'
            )}</p>
          </div>
          <button type="button" data-agy-refresh="1">Làm mới danh sách mô hình</button>
        </div>
        ${
          modelsList.length === 0
            ? `<div style="padding:0 18px 18px"><div class="mem-perm-banner locked">Chưa phát hiện danh sách mô hình từ công cụ Antigravity trên máy này. Hãy kiểm tra đăng nhập <code>agy.exe</code> rồi bấm "Làm mới danh sách mô hình" (trong lúc đó 14 nhân sự vẫn hoạt động bình thường ở chế độ quy tắc nội bộ).</div></div>`
            : `<div class="agy-roster-grid">
                ${rosterLabels
                  .map(([sk, title, badge]) => {
                    const currentModel = V2.aiEngine.staffModels?.[sk] || '';
                    return `<div class="agy-card">
                      <div style="display:flex;justify-content:space-between;align-items:center;gap:6px">
                        <strong>${esc(title)}</strong>
                        <span class="chip">${esc(badge)}</span>
                      </div>
                      <label style="margin:0;font-size:12.5px">Mô hình đảm nhiệm:
                        <select data-agy-staff="${sk}">
                          ${modelsList
                            .map(
                              (m) =>
                                `<option value="${esc(m.id)}" ${m.id === currentModel ? 'selected' : ''}>${esc(m.label)}</option>`
                            )
                            .join('')}
                        </select>
                      </label>
                    </div>`;
                  })
                  .join('')}
              </div>`
        }
      </div>
    `;
  }

  function openCloudSyncModal() {
    const cs = V2.cloudSync || {};
    const fmtTime = (iso) => (iso ? new Date(iso).toLocaleString('vi-VN') : 'Chưa phát sinh trong phiên này');
    openModal(`
      <div class="kicker">ĐỒNG BỘ ĐÁM MÂY GITHUB (BỘ NHỚ & WIKI)</div>
      <h2>Tự động Đồng bộ <code>bo-nho/</code> & <code>tri-thuc/</code></h2>
      <p class="muted">Mọi bài học mới hoặc thẻ Wiki mới đều được gom sau 30 giây và đẩy thẳng lên GitHub (chỉ đẩy thư mục chữ <code>.md</code>, không bao giờ đụng vào code đang sửa dở hay SQLite cục bộ).</p>
      <div class="note" style="margin:12px 0">
        <div><strong>Trạng thái hiện tại:</strong> ${cs.busy ? 'Đang chạy git pull/push…' : cs.pendingPush ? 'Có thay đổi mới — đang đếm ngược 30s tự đẩy' : cs.enabled ? 'Đang trực tự động (Kéo mỗi 5 phút · Đẩy sau 30s)' : 'Đang tạm dừng'}</div>
        <div style="margin-top:4px"><strong>Lần kéo (Pull) gần nhất:</strong> ${esc(fmtTime(cs.lastPullAt))}</div>
        <div style="margin-top:4px"><strong>Lần đẩy (Push) gần nhất:</strong> ${esc(fmtTime(cs.lastPushAt))}${cs.lastCommit ? ` · Commit <code>${esc(cs.lastCommit)}</code>` : ''}</div>
        ${cs.lastError ? `<div style="margin-top:6px;color:#fca5a5"><strong>Cảnh báo Git:</strong> ${esc(cs.lastError)}</div>` : ''}
      </div>
      <form id="v2CloudSyncForm">
        <label style="display:flex;align-items:center;gap:8px;cursor:pointer;margin:10px 0">
          <input type="checkbox" name="enabled" ${cs.enabled !== false ? 'checked' : ''}>
          <span>Bật tự động kéo (5 phút) & tự động đẩy lên GitHub (sau 30 giây có bài học mới)</span>
        </label>
        <div class="actions">
          <button type="button" data-close-modal="1">Đóng</button>
          <button type="submit" name="mode" value="save">Lưu cấu hình</button>
          <button type="submit" name="mode" value="sync_now" class="primary">↻ Đồng bộ Lên / Xuống GitHub Ngay</button>
        </div>
      </form>
    `);
  }

  function openSchedulerModal() {
    const s = V2.scheduler || { enabled: false, intervalMinutes: 30, autoCeo: false, lastError: '' };
    openModal(`
      <div class="kicker">TỰ ĐỘNG HOÁ CA TRỰC NỀN</div>
      <h2>Lịch trực tự động 14 Nhân sự AI</h2>
      <p class="muted">Máy chủ tự động đánh thức các phòng ban theo chu kỳ cố định mà không cần mở trình duyệt.</p>
      ${
        s.lastError
          ? `<div class="mem-perm-banner locked" style="margin-top:12px">Ca trực gần nhất gặp lỗi (đã tự giãn chu kỳ chống lặp): ${esc(s.lastError)}</div>`
          : ''
      }
      <form id="v2SchedForm" style="margin-top:14px">
        <label class="v2-switch-row v2-toggle-pill">
          <input type="checkbox" name="enabled" id="v2SchedEnabledChk" value="true" ${s.enabled ? 'checked' : ''}>
          <span class="v2-switch-track" aria-hidden="true"><span class="v2-switch-knob"></span></span>
          <span><strong>Chạy ca trực nền tự động:</strong> <em id="v2SchedStateText">${s.enabled ? 'Đang bật' : 'Đang tắt'}</em></span>
        </label>
        <label>Chu kỳ quét việc (phút / lần)
          <input name="intervalMinutes" type="number" min="5" max="240" value="${Number(s.intervalMinutes || 30)}" required>
        </label>
        <div style="margin-top:10px">
          <div style="font-size:13px;font-weight:600;margin-bottom:6px">Chế độ cổng CEO Linh (Duyệt Key & Sau 72h)</div>
          <label class="v2-radio-card">
            <input type="radio" name="autoCeo" value="false" ${!s.autoCeo ? 'checked' : ''}>
            <div>
              <strong>Trợ lý an toàn</strong>
              <small>Chuẩn bị sẵn tờ trình chờ Chủ dự án / CEO bấm duyệt trước khi chạy xưởng phim.</small>
            </div>
          </label>
          <label class="v2-radio-card">
            <input type="radio" name="autoCeo" value="true" ${s.autoCeo ? 'checked' : ''}>
            <div>
              <strong>Tự trị 100%</strong>
              <small>CEO Linh tự động duyệt chuyển các Key đạt chuẩn sang Phòng Sản xuất.</small>
            </div>
          </label>
        </div>
        <div id="v2AutoCeoWarn" class="mem-perm-banner locked" style="display:${s.autoCeo ? 'block' : 'none'};margin-top:10px">
          <div><strong>Lưu ý quan trọng:</strong> Chế độ Tự trị 100% sẽ cho phép CEO Linh tự động đẩy các hồ sơ đạt chuẩn sang Phòng Sản xuất mà không dừng chờ hỏi lại.</div>
          <label class="v2-switch-row" style="margin-top:8px">
            <input type="checkbox" name="confirmAutoCeo" id="v2ConfirmAutoCeo" ${s.autoCeo ? 'checked' : ''}>
            <span>Tôi hiểu và đồng ý bật chế độ tự động duyệt</span>
          </label>
        </div>
        <div class="actions">
          <button type="button" data-close-modal="1">Huỷ</button>
          <button type="submit" class="primary">Lưu cấu hình lịch trực</button>
        </div>
      </form>
    `);
  }

  const origSync = window.sync;
  if (typeof origSync === 'function') {
    window.sync = async function () {
      const res = await origSync.apply(this, arguments);
      try {
        const st = window.lastStatePayload;
        if (st) {
          if (st.memorySummary) V2.memorySummary = st.memorySummary;
          if (st.wikiSummary) V2.wikiSummary = st.wikiSummary;
          if (st.aiEngine) V2.aiEngine = st.aiEngine;
          if (st.scheduler) V2.scheduler = st.scheduler;
          if (st.cloudSync) V2.cloudSync = st.cloudSync;
        }
      } catch {}
      renderTelemetryStrip();
      return res;
    };
  }

  const origDraw = window.draw;
  if (typeof origDraw === 'function') {
    window.draw = function () {
      const curView = typeof view !== 'undefined' ? view : 'map';
      const inRoom = typeof room !== 'undefined' && room >= 0;
      document.body.dataset.activeView = inRoom ? 'room' : curView;
      origDraw.apply(this, arguments);
      const nav = document.getElementById('nav');
      if (nav && !nav.querySelector('[data-view="memory"]')) {
        const memBtn = document.createElement('button');
        memBtn.type = 'button';
        memBtn.dataset.view = 'memory';
        memBtn.className = curView === 'memory' && !inRoom ? 'active' : '';
        memBtn.innerHTML = `${SVG_BRAIN}Bộ nhớ 3 Tầng & AI`;
        const firstBtn = nav.firstElementChild;
        if (firstBtn && firstBtn.nextSibling) nav.insertBefore(memBtn, firstBtn.nextSibling);
        else nav.appendChild(memBtn);
      }
      renderTelemetryStrip();
      const kickerEl = document.querySelector('.titleline .kicker');
      if (curView === 'memory' && !inRoom) {
        if (kickerEl) kickerEl.innerHTML = '<u></u> BỘ NHỚ NHÂN SỰ';
        document.getElementById('title').textContent = 'Bộ nhớ 3 Tầng & Mô hình AI';
        document.getElementById('crumb').textContent = 'Không gian ký ức nhân sự';
        if (!V2.memoryOverview) {
          loadMemoryStudioData().then(() => renderMemoryWorkspace());
        } else {
          renderMemoryWorkspace();
        }
      } else if (curView === 'map' && !inRoom) {
        if (kickerEl) kickerEl.innerHTML = '<u></u> TRUNG TÂM ĐIỀU HÀNH';
        const cr = document.getElementById('crumb');
        if (cr) cr.textContent = 'Tổng quan 6 phòng ban';
      }
    };
  }

  const origDetail = window.detail;
  if (typeof origDetail === 'function') {
    window.detail = function () {
      const r = origDetail.apply(this, arguments);
      injectModalLearnedCallout();
      return r;
    };
  }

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

      const assignedModel = V2.aiEngine?.staffModels?.[sk] || 'Chưa gán mô hình';
      const box = document.createElement('div');
      box.className = 'note v2-person-mem';
      box.innerHTML = `
        <div style="display:flex;justify-content:space-between;align-items:center;flex-wrap:wrap;gap:8px;margin-bottom:8px">
          <strong>Sổ tay Ký ức Riêng & Mô hình của ${esc(p.name)}</strong>
          <span class="chip work">Mô hình: ${esc(assignedModel)}</span>
        </div>
        <div id="personLiveRules" class="muted" style="font-size:13px;margin-bottom:10px">Đang tải sổ tay của ${esc(p.name)}…</div>
        <form id="personTeachForm" data-sk="${esc(sk)}" data-room="${roomIdx}" data-pid="${esc(personId)}" class="chat-form">
          <input name="rule" placeholder="Dạy nhanh 1 kinh nghiệm riêng cho ${esc(p.name)}…" required>
          <button type="submit" class="primary">Lưu nhớ</button>
        </form>
        <div class="actions" style="margin-top:8px">
          <button type="button" data-person-open-mem="${esc(sk)}">Mở đầy đủ Sổ tay của ${esc(p.name)} →</button>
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
            .map((r) => `<div class="v2-person-rule-row">• ${esc(r)}</div>`)
            .join('');
        })
        .catch((err) => {
          const holder = document.getElementById('personLiveRules');
          if (holder) holder.textContent = err.message;
        });
    };
  }

  document.addEventListener('click', async (e) => {
    const svgNode = e.target.closest('[data-wiki-svg-slug]');
    if (svgNode) {
      const slug = svgNode.getAttribute('data-wiki-svg-slug');
      if (slug) {
        V2.selectedWikiSlug = slug;
        V2.wikiRawEditMode = false;
        try {
          V2.selectedWikiNote = await v2Api(`wiki/note?slug=${encodeURIComponent(slug)}`);
          renderMemoryWorkspace();
        } catch (err) {
          toast('Lỗi mở thẻ Wiki: ' + err.message, { sticky: true });
        }
      }
      return;
    }
    const b = e.target.closest('button');
    if (!b) return;
    const d = b.dataset;
    const scrollBehavior = prefersReducedMotion() ? 'auto' : 'smooth';

    if (d.v2OpenMemory) {
      if (typeof room !== 'undefined') room = -1;
      view = 'memory';
      await loadMemoryStudioData();
      draw();
      if (d.v2OpenMemory === 'agy') {
        document.getElementById('agySection')?.scrollIntoView({ behavior: scrollBehavior });
      } else if (d.v2OpenMemory === 'wiki') {
        document.getElementById('wikiSection')?.scrollIntoView({ behavior: scrollBehavior });
      }
    } else if (d.v2SwitchRole) {
      if (typeof openAccountModal === 'function') openAccountModal();
    } else if (d.v2RetryMemory) {
      await loadMemoryStudioData();
      renderMemoryWorkspace();
    } else if (d.v2DemoMoment) {
      b.disabled = true;
      try {
        await runSandboxMomentDemo();
      } catch (err) {
        toast('Lỗi hộp cát: ' + err.message, { sticky: true });
      } finally {
        b.disabled = false;
      }
    } else if (d.v2JumpLearned && V2.learnedBanner) {
      $('#modal')?.close();
      if (typeof room !== 'undefined') room = -1;
      V2.selectedTier = V2.learnedBanner.tier || 'rieng';
      V2.selectedTarget = V2.learnedBanner.target || 'hanh';
      V2.rawEditMode = false;
      V2.justFlashed = !prefersReducedMotion();
      view = 'memory';
      await loadMemoryStudioData();
      draw();
      document.getElementById('memEditorCard')?.scrollIntoView({ behavior: scrollBehavior, block: 'start' });
      setTimeout(() => {
        V2.justFlashed = false;
      }, 900);
    } else if (d.v2ScrollNotebook) {
      document.getElementById('memEditorCard')?.scrollIntoView({ behavior: scrollBehavior, block: 'start' });
    } else if (d.v2DismissLearned) {
      V2.learnedBanner = null;
      V2.momentShowcase = null;
      V2.sandboxPreviewRule = null;
      renderLearnedBanner();
      if (typeof view !== 'undefined' && view === 'memory') renderMemoryWorkspace();
    } else if (d.personOpenMem) {
      $('#modal')?.close();
      if (typeof room !== 'undefined') room = -1;
      V2.selectedTier = 'rieng';
      V2.selectedTarget = d.personOpenMem;
      V2.rawEditMode = false;
      view = 'memory';
      await loadMemoryStudioData();
      draw();
      if (window.innerWidth <= 980) {
        document.getElementById('memEditorCard')?.scrollIntoView({ behavior: scrollBehavior, block: 'start' });
      }
    } else if (d.memPick) {
      const [tr, tg] = d.memPick.split(':');
      V2.selectedTier = tr;
      V2.selectedTarget = tg;
      V2.rawEditMode = false;
      await loadMemoryStudioData();
      renderMemoryWorkspace();
      if (window.innerWidth <= 980) {
        document.getElementById('memEditorCard')?.scrollIntoView({ behavior: scrollBehavior, block: 'start' });
      }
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
        toast(`Đã gộp sổ tay (dọn ${res.removedDuplicates || 0} dòng trùng lặp)`);
      } catch (err) {
        toast('Lỗi gộp sổ tay: ' + err.message, { sticky: true });
      }
    } else if (d.agyRefresh) {
      b.disabled = true;
      try {
        V2.aiEngine = await v2Api('ai-engine/status?refresh=1');
        renderMemoryWorkspace();
        toast(`Đã làm mới danh sách (${V2.aiEngine.models?.length || 0} mô hình)`);
      } catch (err) {
        toast('Lỗi quét mô hình: ' + err.message, { sticky: true });
      } finally {
        b.disabled = false;
      }
    } else if (d.wikiOpen) {
      V2.selectedWikiSlug = d.wikiOpen;
      V2.wikiRawEditMode = false;
      try {
        V2.selectedWikiNote = await v2Api(`wiki/note?slug=${encodeURIComponent(d.wikiOpen)}`);
        renderMemoryWorkspace();
        if (window.innerWidth <= 980) {
          document.getElementById('wikiNoteCard')?.scrollIntoView({ behavior: scrollBehavior, block: 'start' });
        }
      } catch (err) {
        toast('Không mở được thẻ Wiki: ' + err.message, { sticky: true });
      }
    } else if (d.wikiRawToggle) {
      V2.wikiRawEditMode = !V2.wikiRawEditMode;
      renderMemoryWorkspace();
    } else if (d.wikiOpenIngest) {
      openWikiIngestModal();
    } else if (d.wikiPromoteIdx != null) {
      const idx = Number(d.wikiPromoteIdx);
      const ruleTxt = V2.selectedDoc?.rules?.[idx];
      if (!ruleTxt) return;
      b.disabled = true;
      try {
        const promoted = await v2Api('wiki/promote', {
          rule: ruleTxt,
          category: V2.selectedTier === 'pages' ? 'van-hanh' : 'bien-kich',
          roles: ['all'],
        });
        V2.selectedWikiSlug = promoted.slug;
        V2.selectedWikiNote = promoted;
        await loadMemoryStudioData();
        renderMemoryWorkspace();
        document.getElementById('wikiNoteCard')?.scrollIntoView({ behavior: scrollBehavior, block: 'start' });
        toast(`Đã đúc kết thành thẻ Wiki [[${promoted.slug}]] cho cả công ty cùng học!`);
      } catch (err) {
        toast('Từ chối đúc kết Wiki: ' + err.message, { sticky: true });
      } finally {
        b.disabled = false;
      }
    } else if (d.v2Sched) {
      openSchedulerModal();
    } else if (d.v2Cloud) {
      openCloudSyncModal();
    } else if (d.v2ServerCluster) {
      await openServerClusterModal();
    } else if (d.rqCancelJob) {
      try {
        V2.renderQueue = await v2Api('render-queue', { action: 'cancel', jobId: d.rqCancelJob });
        renderTelemetryStrip();
        await openServerClusterModal();
        toast('Đã hủy lượt chờ quay trong Hàng đợi Máy Chủ.');
      } catch (err) {
        toast('Không hủy được lượt quay: ' + err.message, { sticky: true });
      }
    } else if (d.v2Tunnel) {
      await openTunnelModal();
    } else if (d.v2Telegram) {
      await openTelegramModal();
    } else if (d.mentionTag) {
      const chatForm = b.closest('.chat-box')?.querySelector('#roomChatForm');
      const inp = chatForm?.querySelector('input[name="text"]');
      if (inp) {
        const prefix = d.mentionTag;
        if (!inp.value.includes(prefix.trim())) {
          inp.value = (inp.value ? inp.value.trimEnd() + ' ' : '') + prefix;
        }
        inp.focus();
      }
    } else if (d.copyTunnelUrl) {
      try {
        await navigator.clipboard.writeText(d.copyTunnelUrl);
        toast('Đã chép link Văn phòng Realtime vào bộ nhớ tạm!');
      } catch {
        toast('Không tự chép được, vui lòng bôi đen để sao chép.');
      }
    }
  });

  document.addEventListener('change', async (e) => {
    const sel = e.target;
    if (sel.id === 'v2SchedEnabledChk') {
      const txt = document.getElementById('v2SchedStateText');
      if (txt) txt.textContent = sel.checked ? 'Đang bật' : 'Đang tắt';
      return;
    }
    if (sel.name === 'autoCeo') {
      const warn = document.getElementById('v2AutoCeoWarn');
      if (warn) warn.style.display = sel.value === 'true' ? 'block' : 'none';
      return;
    }
    if (sel.dataset?.agyStaff) {
      const sk = sel.dataset.agyStaff;
      try {
        V2.aiEngine = await v2Api('ai-engine/config', { staffModels: { [sk]: sel.value } });
        toast(`Đã gán mô hình ${sel.value} cho ${staffDisplayName(sk)}`);
      } catch (err) {
        toast('Lỗi gán mô hình: ' + err.message, { sticky: true });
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
        V2.sandboxPreviewRule = null;
        await loadMemoryStudioData();
        renderMemoryWorkspace();
        toast(`Đã lưu quy tắc mới vào sổ tay của ${staffDisplayName(V2.selectedTarget)}`);
      } catch (err) {
        toast('Từ chối lưu sổ tay: ' + err.message, { sticky: true });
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
        toast('Đã lưu sổ tay văn bản gốc');
      } catch (err) {
        toast('Từ chối lưu sổ tay: ' + err.message, { sticky: true });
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
        toast(`Đã lưu vào sổ tay riêng của ${staffDisplayName(sk)}`);
      } catch (err) {
        toast('Từ chối lưu sổ tay: ' + err.message, { sticky: true });
      }
    } else if (f.id === 'v2CloudSyncForm') {
      e.preventDefault();
      const fd = new FormData(f);
      const enabled = fd.get('enabled') === 'on';
      const syncNow = (e.submitter?.value || '') === 'sync_now';
      const btn = e.submitter;
      if (btn) btn.disabled = true;
      try {
        V2.cloudSync = await v2Api('cloud-sync', { enabled, syncNow });
        renderTelemetryStrip();
        $('#modal')?.close();
        toast(syncNow ? 'Đã đồng bộ Bộ nhớ & Wiki với GitHub thành công!' : 'Đã lưu cấu hình đồng bộ đám mây');
      } catch (err) {
        toast('Lỗi đồng bộ GitHub: ' + err.message, { sticky: true });
      } finally {
        if (btn) btn.disabled = false;
      }
    } else if (f.id === 'v2TunnelForm') {
      e.preventDefault();
      const fd = new FormData(f);
      const act = e.submitter?.value || 'save';
      const btn = e.submitter;
      if (btn) {
        btn.disabled = true;
        if (act === 'start') btn.textContent = 'Đang mở đường truyền Cloudflare…';
      }
      try {
        V2.tunnel = await v2Api('tunnel', {
          action: act,
          requirePin: fd.get('requirePin') === 'on',
          accessPin: String(fd.get('accessPin') || '').trim(),
          customDomain: String(fd.get('customDomain') || '').trim(),
          namedTunnelToken: String(fd.get('namedTunnelToken') || '').trim(),
          autoInstall: true,
        });
        renderTelemetryStrip();
        await openTunnelModal();
        toast(
          act === 'start'
            ? '🌐 Đã mở Đường truyền Team Realtime thành công!'
            : act === 'stop'
              ? 'Đã đóng đường truyền công khai.'
              : 'Đã lưu cấu hình bảo mật Mã PIN.'
        );
      } catch (err) {
        toast('Lỗi Đường truyền Team: ' + err.message, { sticky: true });
      } finally {
        if (btn) btn.disabled = false;
      }
    } else if (f.id === 'v2TelegramForm') {
      e.preventDefault();
      const fd = new FormData(f);
      const act = e.submitter?.value || 'save';
      const btn = e.submitter;
      if (btn) btn.disabled = true;
      try {
        V2.telegram = await v2Api('telegram', {
          action: act,
          enabled: fd.get('enabled') === 'on',
          botToken: String(fd.get('botToken') || '').trim(),
          chatId: String(fd.get('chatId') || '').trim(),
          notifyStage1: fd.get('notifyStage1') === 'on',
          notifyStage3: fd.get('notifyStage3') === 'on',
          notifyStage6: fd.get('notifyStage6') === 'on',
        });
        renderTelemetryStrip();
        if (act === 'test') {
          toast('✈ Đã gửi tin nhắn thử tới Telegram của Chủ dự án!');
        } else {
          $('#modal')?.close();
          toast('Đã lưu cấu hình Bot Telegram duyệt 1 chạm!');
        }
      } catch (err) {
        toast('Lỗi Bot Telegram: ' + err.message, { sticky: true });
      } finally {
        if (btn) btn.disabled = false;
      }
    } else if (f.id === 'ftsTestForm') {
      e.preventDefault();
      if (V2.ftsBusy) return;
      const fd = new FormData(f);
      const runMode = e.submitter?.value || 'preview';
      V2.ftsStaff = fd.get('staff') || 'hanh';
      V2.ftsPage = fd.get('page') || '';
      V2.ftsQuery = fd.get('query') || '';
      let timerId = null;
      try {
        if (runMode === 'ask_agy') {
          V2.ftsBusy = true;
          const t0 = Date.now();
          V2.ftsResult = { engineLabel: 'Đang hỏi nhân sự AI (0.0s)…', text: 'Đang gửi ngữ cảnh 3 tầng để nhân sự xử lý…' };
          renderMemoryWorkspace();
          timerId = setInterval(() => {
            const btnEl = document.getElementById('askAgyBtn');
            if (btnEl) btnEl.textContent = `Đang hỏi AI (${((Date.now() - t0) / 1000).toFixed(1)}s)…`;
          }, 250);
          const ans = await v2Api('ai-engine/ask', {
            staff: V2.ftsStaff,
            page: V2.ftsPage,
            prompt: V2.ftsQuery || 'Tóm tắt các nguyên tắc quan trọng nhất bạn đang nhớ.',
          });
          V2.ftsResult = {
            engineLabel: `${friendlyEngineReason(ans.engine, ans.model, ans.reason)} (${ans.elapsedMs}ms)`,
            text: ans.text,
          };
        } else {
          const res = await v2Api('memory/search', {
            staff: V2.ftsStaff,
            page: V2.ftsPage,
            query: V2.ftsQuery,
          });
          V2.ftsResult = {
            engineLabel: `Tìm thấy ${res.count} dòng quy tắc liên quan cho ${staffDisplayName(V2.ftsStaff)}`,
            text: res.agentPromptPreview?.promptBlock || 'Không có dữ liệu.',
          };
        }
      } catch (err) {
        toast('Lỗi truy xuất: ' + err.message, { sticky: true });
      } finally {
        if (timerId) clearInterval(timerId);
        V2.ftsBusy = false;
        renderMemoryWorkspace();
      }
    } else if (f.id === 'wikiRawForm') {
      e.preventDefault();
      const slug = f.dataset.slug;
      const rawMarkdown = new FormData(f).get('rawMarkdown');
      try {
        V2.selectedWikiNote = await v2Api('wiki/write', { slug, rawMode: true, rawMarkdown });
        V2.wikiRawEditMode = false;
        await loadMemoryStudioData();
        renderMemoryWorkspace();
        toast(`Đã cập nhật thẻ Wiki [[${slug}]]`);
      } catch (err) {
        toast('Lỗi lưu Wiki: ' + err.message, { sticky: true });
      }
    } else if (f.id === 'wikiIngestForm') {
      e.preventDefault();
      if (V2.wikiDistillBusy) return;
      const fd = new FormData(f);
      const mode = e.submitter?.value || 'distill';
      const title = String(fd.get('title') || '').trim();
      const rawText = String(fd.get('rawText') || '').trim();
      const roles = String(fd.get('roles') || 'all').split(',').map((s) => s.trim());
      const category = String(fd.get('category') || 'bien-kich');
      const btnEl = document.getElementById('wikiDistillSubmitBtn');
      V2.wikiDistillBusy = true;
      if (btnEl) {
        btnEl.disabled = true;
        btnEl.textContent = mode === 'distill' ? 'AI đang đọc & chưng cất thẻ Wiki…' : 'Đang lưu…';
      }
      try {
        if (mode === 'direct') {
          const saved = await v2Api('wiki/write', { title, body: rawText, category, roles, pages: ['all'] });
          V2.selectedWikiSlug = saved.slug;
          V2.selectedWikiNote = saved;
          $('#modal')?.close();
          await loadMemoryStudioData();
          renderMemoryWorkspace();
          toast(`Đã lưu thẻ Wiki [[${saved.slug}]]`);
        } else {
          const res = await v2Api('wiki/distill', { title, rawText, roles, pages: ['all'] });
          if (res.createdNotes?.length) {
            V2.selectedWikiSlug = res.createdNotes[0].slug;
          }
          $('#modal')?.close();
          await loadMemoryStudioData();
          renderMemoryWorkspace();
          toast(`AI đã chưng cất ${res.createdCount} thẻ Wiki mới và tự nối [[Wikilinks]]!`);
        }
      } catch (err) {
        toast('Lỗi nạp tri thức: ' + err.message, { sticky: true });
      } finally {
        V2.wikiDistillBusy = false;
        if (btnEl) {
          btnEl.disabled = false;
          btnEl.textContent = 'Nhờ AI Chưng cất & Nối [[Wikilinks]]';
        }
      }
    } else if (f.id === 'wikiRecallForm') {
      e.preventDefault();
      const fd = new FormData(f);
      try {
        V2.wikiRecallResult = await v2Api('wiki/recall', {
          staff: fd.get('staff') || 'hanh',
          query: fd.get('query') || '',
        });
        renderMemoryWorkspace();
      } catch (err) {
        toast('Lỗi kiểm thử liên tưởng: ' + err.message, { sticky: true });
      }
    } else if (f.id === 'v2ServerAccessForm') {
      e.preventDefault();
      const fd = new FormData(f);
      try {
        const res = await fetch('./api/server-access', {
          method: 'POST',
          headers: { 'Content-Type': 'application/json', 'X-Halichi-Token': await ensureSessionToken() },
          body: JSON.stringify({
            ceoPin: String(fd.get('ceoPin') || '').trim(),
            producerPin: String(fd.get('producerPin') || '').trim(),
            qaPin: String(fd.get('qaPin') || '').trim(),
            autoPublishOutboxDir: String(fd.get('autoPublishOutboxDir') || '').trim(),
            autoAdvanceStage4To5: fd.get('autoAdvanceStage4To5') === 'on',
          }),
        });
        const data = await res.json();
        if (!res.ok) throw new Error(data.error || `HTTP ${res.status}`);
        V2.serverAccess = data;
        await openServerClusterModal();
        toast('Đã lưu 3 Mã PIN Máy Con & cấu hình Ngăn Tự Động Đăng!');
      } catch (err) {
        toast('Lỗi lưu cấu hình Máy Chủ: ' + err.message, { sticky: true });
      }
    } else if (f.id === 'v2SchedForm') {
      e.preventDefault();
      const fd = new FormData(f);
      const autoCeoOn = fd.get('autoCeo') === 'true';
      if (autoCeoOn && !fd.get('confirmAutoCeo')) {
        toast('Lỗi: Vui lòng tích xác nhận trước khi bật chế độ Tự trị 100%', { sticky: true });
        return;
      }
      try {
        const res = await v2Api('scheduler', {
          enabled: Boolean(fd.get('enabled')),
          intervalMinutes: Number(fd.get('intervalMinutes') || 30),
          autoCeo: autoCeoOn,
          confirmAutoCeo: Boolean(fd.get('confirmAutoCeo')),
        });
        V2.scheduler = res.scheduler;
        $('#modal')?.close();
        renderTelemetryStrip();
        toast(V2.scheduler.enabled ? 'Đã bật lịch trực tự động chạy nền!' : 'Đã tắt lịch trực tự động');
      } catch (err) {
        toast('Lỗi lưu lịch trực: ' + err.message, { sticky: true });
      }
    }
  });

  const SEAT_BY_STAFF_KEY = {
    linh: 's-ceo-linh',
    minh: 's-nc-minh',
    van: 's-nc-van',
    hanh: 's-sx-hanh',
    khoi: 's-sx-khoi',
    vu: 's-sx-vu',
    nhi: 's-sx-nhi',
    tuan: 's-sx-tuan',
    chi: 's-sx-chi',
    an: 's-kd-an',
    linhcute: 's-kd-linhcute',
    thuy: 's-vh-thuy',
    lan: 's-vh-lan',
    thao: 's-dl-thao',
  };

  function findPersonUnitEl(seatId, staffKey, roomIdx) {
    const sid = seatId || SEAT_BY_STAFF_KEY[staffKey] || '';
    if (sid) {
      const exact = document.querySelector(`.person-unit[data-person$=":${sid}"]`);
      if (exact) return exact;
    }
    if (roomIdx != null) {
      const zone = document.querySelector(`.room-head[data-room="${roomIdx}"]`)?.closest('.room-zone');
      return zone?.querySelector('.person-unit') || zone || null;
    }
    return null;
  }

  function showLiveSeatBubble(unitEl, author, text) {
    if (!unitEl || !text) return;
    unitEl.querySelectorAll('.v2-live-speech-bubble').forEach((n) => n.remove());
    unitEl.classList.add('v2-speaking');
    const bub = document.createElement('div');
    bub.className = 'v2-live-speech-bubble';
    const cleanTxt = String(text).length > 76 ? String(text).slice(0, 74).trim() + '…' : String(text);
    bub.innerHTML = `<strong>${esc(author)}</strong>${esc(cleanTxt)}`;
    unitEl.appendChild(bub);
    setTimeout(() => {
      bub.remove();
      unitEl.classList.remove('v2-speaking');
    }, 6500);
  }

  function handleLiveRoomChatEvent(data) {
    const rmStr = String(data.room ?? '0');
    const by = String(data.by || 'Nhân sự');
    const txt = String(data.text || '');
    const nowIso = new Date().toISOString();
    if (typeof roomChats !== 'undefined' && roomChats) {
      roomChats[rmStr] = [...(roomChats[rmStr] || []), { by, text: txt, t: nowIso, aiGenerated: Boolean(data.aiGenerated) }].slice(-40);
    }
    const chatBox = document.querySelector(`.chat-box[data-room-chat-box="${rmStr}"]`);
    const feed = chatBox?.querySelector('#roomChatFeed');
    if (feed && txt) {
      const emptyP = feed.querySelector('p.muted');
      if (emptyP) emptyP.remove();
      const row = document.createElement('div');
      row.className = `chat-msg ${data.aiGenerated ? 'is-ai-msg' : ''}`;
      const timeStr = typeof fmt === 'function' ? fmt(nowIso) : 'Vừa xong';
      row.innerHTML = `<b>${esc(by)}${data.aiGenerated ? ' <span class="v2-ai-tag">AI</span>' : ''}:</b> ${esc(txt)}<small>${esc(timeStr)}</small>`;
      feed.appendChild(row);
      feed.scrollTop = feed.scrollHeight;
    }
    const unitEl = findPersonUnitEl(data.seatId, data.staffKey, Number(rmStr));
    if (unitEl) {
      showLiveSeatBubble(unitEl, by, txt);
    }
  }

  function handleLiveStaffHandoffEvent(data) {
    const sceneEl = document.querySelector('.scene');
    const srcEl = findPersonUnitEl(data.fromSeatId, data.fromKey, data.fromRoom);
    const dstEl = findPersonUnitEl(data.toSeatId, data.toKey, data.toRoom);

    if (srcEl && data.text) {
      showLiveSeatBubble(srcEl, data.fromName || staffDisplayName(data.fromKey), data.text);
    }
    if (!sceneEl || !srcEl || !dstEl) return;

    const sceneRect = sceneEl.getBoundingClientRect();
    if (!sceneRect.width || !sceneRect.height) return;
    const r1 = srcEl.getBoundingClientRect();
    const r2 = dstEl.getBoundingClientRect();
    const x1 = ((r1.left + r1.width / 2 - sceneRect.left) / sceneRect.width) * 100;
    const y1 = ((r1.top + r1.height / 2 - sceneRect.top) / sceneRect.height) * 100;
    const x2 = ((r2.left + r2.width / 2 - sceneRect.left) / sceneRect.width) * 100;
    const y2 = ((r2.top + r2.height / 2 - sceneRect.top) / sceneRect.height) * 100;

    const courier = document.createElement('div');
    courier.className = 'v2-handoff-courier';
    courier.textContent = `📋 ${data.label || `${data.fromName || ''} → ${data.toName || ''}`}`;
    courier.style.left = `${x1}%`;
    courier.style.top = `${y1}%`;
    sceneEl.appendChild(courier);

    if (prefersReducedMotion()) {
      courier.style.left = `${x2}%`;
      courier.style.top = `${y2}%`;
    } else {
      requestAnimationFrame(() => {
        requestAnimationFrame(() => {
          courier.style.left = `${x2}%`;
          courier.style.top = `${y2}%`;
        });
      });
    }

    setTimeout(() => {
      dstEl.classList.add('v2-handoff-target');
      if (data.toName) {
        showLiveSeatBubble(dstEl, data.toName, `Đã nhận bàn giao: ${data.label || data.recordId || 'Hồ sơ mới'}`);
      }
    }, prefersReducedMotion() ? 100 : 1120);

    setTimeout(() => {
      courier.style.opacity = '0';
      setTimeout(() => courier.remove(), 300);
      dstEl.classList.remove('v2-handoff-target');
    }, prefersReducedMotion() ? 900 : 2100);
  }

  async function openServerClusterModal() {
    const modal = $('#modal');
    if (!modal) return;
    try {
      const [accRes, rqRes] = await Promise.all([
        fetch('./api/server-access', { headers: { 'X-Halichi-Token': await ensureSessionToken() } }).then((r) => r.json()).catch(() => null),
        fetch('./api/render-queue', { headers: { 'X-Halichi-Token': await ensureSessionToken() } }).then((r) => r.json()).catch(() => null),
      ]);
      if (accRes && accRes.ok) V2.serverAccess = accRes;
      if (rqRes && rqRes.ok) V2.renderQueue = rqRes;
    } catch {}

    const acc = V2.serverAccess || {};
    const rq = V2.renderQueue || { runningCount: 0, queuedCount: 0, jobs: [] };
    const tsUrls = acc.tailscaleUrls || [];
    const lanUrls = acc.lanUrls || [];
    const primaryUrl = tsUrls[0] || lanUrls[0] || location.origin;
    const isCeo = acc.ceoPin && acc.ceoPin !== '***';
    const activeJobs = (rq.jobs || []).filter((j) => ['running', 'queued'].includes(j.status));

    modal.querySelector('article').innerHTML = `
      <h2>🖥 Trung Tâm Máy Chủ 24/7 & Phân Vai 3 Máy Con</h2>
      <p class="muted" style="margin-bottom:12px">
        Phiên hiện tại của máy bạn: <strong class="v2-role-chip">${esc(V2.sessionRoleLabel || 'Máy Chủ Tại Chỗ')}</strong>.
        Mọi dữ liệu, AI và Render Video chạy tập trung trên PC Chủ; 3 Máy Con ra lệnh từ xa qua Tailscale/Wi-Fi trên cả Web lẫn cửa sổ Antigravity.
      </p>
      <div class="mem-perm-banner" style="margin-bottom:12px">
        <strong>1. Địa chỉ nối Máy Con (dùng chung cho cả Web & <code>Ket-Noi-May-Con.bat</code>):</strong>
        <div class="v2-share-box" style="margin-top:8px">
          <span style="flex:1">${esc(primaryUrl)}</span>
          <button type="button" class="primary" data-copy-tunnel-url="${esc(primaryUrl)}">Sao chép Địa chỉ</button>
        </div>
        <small style="display:block;margin-top:6px;color:#94a3b8">
          ${tsUrls.length ? `Tailscale xuyên mạng: ${esc(tsUrls.join(', '))}` : 'Mẹo: Bật phần mềm Tailscale miễn phí trên PC Chủ để làm việc từ nhà không cần mở port modem.'}
          ${lanUrls.length ? ` · Wi-Fi nội bộ: ${esc(lanUrls.join(', '))}` : ''}
        </small>
      </div>

      <div class="mem-perm-banner" style="margin-bottom:12px">
        <strong>2. Hàng Đợi Quay Video Tuần Tự Trên PC Chủ (Đang quay: ${rq.runningCount || 0} · Đang chờ: ${rq.queuedCount || 0}):</strong>
        ${
          activeJobs.length
            ? `<div class="v2-rq-list" style="margin-top:8px">${activeJobs
                .map(
                  (j) => `<div class="v2-rq-row">
                    <span><strong>${esc(j.recordId)}</strong> · ${j.status === 'running' ? '🎬 Đang quay trên Muse/FFmpeg' : `⏳ Xếp hàng vị trí #${j.position}`} (bởi ${esc(j.requestedBy)})</span>
                    ${j.status === 'queued' ? `<button type="button" data-rq-cancel-job="${esc(j.jobId)}">Hủy chờ</button>` : ''}
                  </div>`
                )
                .join('')}</div>`
            : `<div style="margin-top:6px;color:#a7f3d0;font-size:13px">Hàng đợi đang rảnh — sẵn sàng nhận lệnh quay mới từ Máy Con 2.</div>`
        }
      </div>

      <div class="mem-perm-banner" style="margin-bottom:12px">
        <strong>3. Ngăn Quét Bài Tự Động Từng Page (Sau khi Máy Con 3 duyệt Cổng 2):</strong>
        <div style="margin-top:4px;font-size:13px;color:#cbd5e1">
          Tool đăng bài tự động chỉ quét thư mục: <code>01-pages/&lt;tên-page&gt;/03-noi-dung/san-sang-dang/</code> (chứa sẵn <code>video-chinh.mp4</code> + <code>caption.txt</code>). Đăng xong dời sang <code>da-dang/</code> là hệ thống tự chuyển sang Phòng 5!
        </div>
      </div>

      ${
        isCeo
          ? `<form id="v2ServerAccessForm" class="stack">
              <div class="v2-pin-grid">
                <label>
                  <span>🔑 Mã PIN Máy Con 1 (Tổng Chỉ Huy · Cổng 1 & 3):</span>
                  <input name="ceoPin" value="${esc(acc.ceoPin)}" required>
                </label>
                <label>
                  <span>🎬 Mã PIN Máy Con 2 (Điều Phối Sản Xuất · Phòng 1–2):</span>
                  <input name="producerPin" value="${esc(acc.producerPin)}" required>
                </label>
                <label>
                  <span>🔍 Mã PIN Máy Con 3 (Kiểm Duyệt Video · Cổng 2 & Số liệu):</span>
                  <input name="qaPin" value="${esc(acc.qaPin)}" required>
                </label>
              </div>
              <label>
                <span>Thư mục sao lưu phụ cho Tool Đăng Bài ngoài (để trống nếu quét trực tiếp <code>01-pages/&lt;page&gt;/03-noi-dung/san-sang-dang/</code>):</span>
                <input name="autoPublishOutboxDir" value="${esc(acc.autoPublishOutboxDir || '')}" placeholder="Ví dụ: D:\\ToolDangBai\\HangDoi">
              </label>
              <label style="display:flex;align-items:center;gap:8px;cursor:pointer">
                <input type="checkbox" name="autoAdvanceStage4To5" ${acc.autoAdvanceStage4To5 ? 'checked' : ''} style="width:auto">
                <span>Chuyển thẳng sang Phòng 5 ngay khi xuất ra <code>san-sang-dang/</code> (không chờ dời sang <code>da-dang/</code>)</span>
              </label>
              <div class="actions" style="margin-top:10px">
                <button type="submit" class="primary">Lưu 3 Mã PIN & Cấu hình Máy Chủ</button>
              </div>
            </form>`
          : `<div class="mem-perm-banner locked">Chỉ tài khoản <strong>Máy Con 1 (Tổng Chỉ Huy / Chủ dự án)</strong> mới xem và đổi được 3 Mã PIN của Team.</div>`
      }
    `;
    modal.showModal();
  }

  async function openTunnelModal() {
    const modal = $('#modal');
    if (!modal) return;
    try {
      V2.tunnel = await v2Api('tunnel');
    } catch {}
    const t = V2.tunnel || {};
    const shareLink = t.shareUrlWithPin || t.publicUrl || '';
    modal.querySelector('article').innerHTML = `
      <h2>🌐 Đường truyền Team Realtime (Cloudflare Tunnel)</h2>
      <p class="muted" style="margin-bottom:12px">
        Mở đường dẫn HTTPS trực tiếp vào đúng kho SQLite & WebSocket của máy chủ này để cả Team cùng làm việc trên <strong>1 Văn phòng sống duy nhất</strong> mà không cần thuê VPS.
      </p>
      ${
        t.running && shareLink
          ? `<div class="mem-perm-banner" style="margin-bottom:14px">
              <strong>✅ Đang phát trực tuyến cho Team:</strong>
              <div class="v2-share-box" style="margin-top:8px">
                <span style="flex:1">${esc(shareLink)}</span>
                <button type="button" class="primary" data-copy-tunnel-url="${esc(shareLink)}">Sao chép Link mời</button>
              </div>
              <small style="display:block;margin-top:6px;color:#a7f3d0">Gửi link trên cho thành viên: đã đính kèm sẵn Mã PIN nên mở trình duyệt là vào thẳng văn phòng.</small>
            </div>`
          : `<div class="mem-perm-banner" style="margin-bottom:14px">
              Trạng thái: <strong>${t.binaryInstalled ? 'Đã có sẵn cloudflared.exe — sẵn sàng bật 1 chạm' : 'Chưa có cloudflared.exe — bấm Bật hệ thống sẽ tự tải bản chính chủ Cloudflare (~35MB)'}</strong>
            </div>`
      }
      ${t.lastError ? `<div class="mem-perm-banner locked" style="margin-bottom:12px">Chi tiết lỗi: ${esc(t.lastError)}</div>` : ''}
      <form id="v2TunnelForm" class="stack">
        <label style="display:flex;align-items:center;gap:8px;cursor:pointer">
          <input type="checkbox" name="requirePin" ${t.requirePin !== false ? 'checked' : ''} style="width:auto">
          <span>Bắt buộc nhập <strong>Mã PIN Văn phòng</strong> đối với mọi kết nối từ ngoài Internet (Khuyên bật)</span>
        </label>
        <label>
          <span>Mã PIN bảo vệ văn phòng (4–16 ký tự chữ/số):</span>
          <input name="accessPin" value="${esc(t.accessPin && t.accessPin !== '***' ? t.accessPin : '')}" placeholder="${t.accessPin === '***' ? 'Chuyển sang tài khoản Chủ dự án / Linh CEO để xem PIN' : 'Ví dụ: 868686'}">
        </label>
        <details style="margin-top:4px">
          <summary style="cursor:pointer;font-size:13px;color:#94a3b8">Cấu hình nâng cao (Tên miền riêng / Named Tunnel Token — không bắt buộc)</summary>
          <div class="stack" style="margin-top:10px">
            <label>
              <span>Tên miền cố định (nếu dùng Named Tunnel):</span>
              <input name="customDomain" value="${esc(t.customDomain || '')}" placeholder="Ví dụ: office.tenmien.com">
            </label>
            <label>
              <span>Cloudflare Tunnel Token (để trống nếu dùng Quick Tunnel miễn phí):</span>
              <input type="password" name="namedTunnelToken" placeholder="${t.hasNamedToken ? 'Đã lưu Token (nhập mới nếu muốn thay)' : 'eyJhIjoi...'}">
            </label>
          </div>
        </details>
        <div class="actions" style="margin-top:14px">
          ${
            t.running
              ? `<button type="submit" name="act" value="stop" style="border-color:#f87171;color:#fca5a5">⏹ Đóng đường truyền công khai</button>`
              : `<button type="submit" name="act" value="start" class="primary">🚀 Bật Đường truyền Team ngay</button>`
          }
          <button type="submit" name="act" value="save">Lưu Mã PIN</button>
        </div>
      </form>
    `;
    modal.showModal();
  }

  async function openTelegramModal() {
    const modal = $('#modal');
    if (!modal) return;
    try {
      V2.telegram = await v2Api('telegram');
    } catch {}
    const tg = V2.telegram || {};
    modal.querySelector('article').innerHTML = `
      <h2>✈ Bot Telegram Báo tin & Duyệt 1 chạm</h2>
      <p class="muted" style="margin-bottom:12px">
        Nhận thông báo tức thì trên điện thoại kèm nút bấm <strong>[✅ Duyệt Sản xuất]</strong> · <strong>[↩ Trả sửa]</strong> · <strong>[🔥 Mở Tập Tiếp]</strong> ngay trong Telegram. Khóa mật chỉ lưu cục bộ trong <code>config.local.json</code> (không đẩy lên GitHub).
      </p>
      ${tg.lastError ? `<div class="mem-perm-banner locked" style="margin-bottom:12px">Lưu ý gần nhất: ${esc(tg.lastError)}</div>` : ''}
      <form id="v2TelegramForm" class="stack">
        <label style="display:flex;align-items:center;gap:8px;cursor:pointer">
          <input type="checkbox" name="enabled" ${tg.enabled ? 'checked' : ''} style="width:auto">
          <span><strong>Kích hoạt Bot Telegram lắng nghe & bắn thông báo tự động</strong></span>
        </label>
        <label>
          <span>Telegram Bot Token (tạo từ <code>@BotFather</code>):</span>
          <input type="password" name="botToken" value="${esc(tg.maskedToken || '')}" placeholder="Ví dụ: 7123456789:AAF...">
        </label>
        <label>
          <span>Chat ID của Chủ dự án (lấy từ <code>@userinfobot</code>):</span>
          <input name="chatId" value="${esc(tg.chatId || '')}" placeholder="Ví dụ: 123456789">
        </label>
        <div class="mem-perm-banner" style="display:grid;gap:6px">
          <strong>Các cổng tự động bắn nút duyệt về điện thoại:</strong>
          <label style="display:flex;align-items:center;gap:8px;margin:0"><input type="checkbox" name="notifyStage1" ${tg.notifyStage1 !== false ? 'checked' : ''} style="width:auto"> Cổng 1 (Stage 1): Minh/Vân trình Concept mới chờ duyệt sản xuất</label>
          <label style="display:flex;align-items:center;gap:8px;margin:0"><input type="checkbox" name="notifyStage3" ${tg.notifyStage3 !== false ? 'checked' : ''} style="width:auto"> Cổng 3 (Stage 3): Phim dựng xong chờ QA / cảnh báo trả sửa</label>
          <label style="display:flex;align-items:center;gap:8px;margin:0"><input type="checkbox" name="notifyStage6" ${tg.notifyStage6 !== false ? 'checked' : ''} style="width:auto"> Cổng 6 (Stage 6): Báo cáo 72h của Thảo chờ chốt mở Series</label>
        </div>
        <div class="actions" style="margin-top:14px">
          <button type="submit" value="save" class="primary">Lưu cấu hình Bot</button>
          <button type="submit" value="test">📲 Lưu & Gửi tin nhắn thử</button>
        </div>
      </form>
    `;
    modal.showModal();
  }

  connectWebSocket();
  setInterval(updateSchedulerCountdownUi, 1000);
  setTimeout(() => {
    loadMemoryStudioData().then(() => renderTelemetryStrip()).catch(() => {});
  }, 400);
})();
