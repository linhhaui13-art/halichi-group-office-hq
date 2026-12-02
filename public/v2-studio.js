// language: JavaScript ES2022, file: public/v2-studio.js, target: Browser
// Modular Seam: 3-Tier Memory Studio, Subscription AI Router, Live Sync & Shift Scheduler
(function () {
  const STAFF_NAMES = {
    owner: 'Chủ dự án',
    linh: 'Linh',
    van: 'Vân',
    hanh: 'Hành',
    tuan: 'Tuân',
    vu: 'Vũ',
    linhcute: 'Linh Cute',
    thuy: 'Thủy',
    lan: 'Lan',
    thao: 'Thảo',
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
        chip.title = 'Lịch trực tự động 9 Nhân sự AI đang bật — bấm để cấu hình';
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
          rieng: ['linh', 'van', 'hanh', 'tuan', 'vu', 'linhcute', 'thuy', 'lan', 'thao'].map((k) => ({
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
        <button type="button" class="v2-pill ${agyLive ? 'live' : 'warn'}" data-v2-open-memory="agy" style="min-height:44px">
          Mô hình AI Thuê bao: ${agyLive ? (modelCnt ? `${modelCnt} mô hình sẵn sàng` : 'chưa quét') : 'Chế độ nội bộ'}
        </button>
      </div>
      <div class="v2-tele-right v2-desktop-only">
        <button type="button" id="v2TeleSchedBtn" class="v2-pill ${V2.scheduler?.lastError ? 'warn' : schedOn ? 'live' : ''}" data-v2-sched="1" style="min-height:44px">
          Lịch trực nền: ${V2.scheduler?.lastError ? 'Có lỗi ca trực' : schedOn ? `Ca kế tiếp sau ${cd}` : 'Đang tắt'}
        </button>
      </div>
    `;
  }

  async function loadMemoryStudioData() {
    try {
      const [ov, doc, agy] = await Promise.all([
        v2Api('memory/overview'),
        v2Api(`memory/doc?tier=${encodeURIComponent(V2.selectedTier)}&target=${encodeURIComponent(V2.selectedTarget)}`),
        v2Api('ai-engine/status'),
      ]);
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
    } catch (err) {
      V2.memoryLoadError = err.message || 'Không kết nối được máy chủ cục bộ.';
    }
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
              <h2>Danh mục 15 Sổ tay Quy tắc & Bài học</h2>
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
        ? 'Tầng 1 (Quy tắc Chung Công ty): Cả 9 nhân sự luôn đọc trước khi làm. Chỉ Chủ dự án, CEO Linh và Linh Cute được sửa.'
        : doc.tier === 'pages'
          ? 'Tầng 2 (Sổ tay Theo Fanpage): Tự động nạp khi làm phim thuộc kênh này. Quyền ghi: Chủ dự án, CEO Linh, Thủy, Lan, Thảo.'
          : `Tầng 3 (Sổ tay Riêng của ${targetPersonLabel}): Lưu các lỗi cần tránh và kinh nghiệm riêng. Chỉ chính ${targetPersonLabel} hoặc Chủ dự án được sửa.`;

    const rosterLabels = [
      ['linh', 'Linh · CEO & Key Việt', 'Điều phối'],
      ['van', 'Vân · Nghiên cứu Key Ngoại', 'Tốc độ cao'],
      ['hanh', 'Hành · Tổng Đạo diễn Hào môn', 'Biên kịch sâu'],
      ['tuan', 'Tuân · Đạo diễn Gia đình Việt', 'Biên kịch sâu'],
      ['vu', 'Vũ · Đạo diễn Phim Mỹ US', 'Tiếng Anh Mỹ'],
      ['linhcute', 'Linh Cute · Thanh tra Kiểm duyệt', 'Kiểm định'],
      ['thuy', 'Thủy · Vận hành Page Việt', 'Tốc độ cao'],
      ['lan', 'Lan · Vận hành Page Ngoại', 'Tốc độ cao'],
      ['thao', 'Thảo · Số liệu 24h / 72h', 'Phân tích'],
    ];

    const modelsList = V2.aiEngine.models || [];
    const hasRecentEvent = Boolean((ov.recentEvents || []).length);
    const showSandboxRow = Boolean(V2.sandboxPreviewRule && doc.tier === 'rieng' && doc.target === 'hanh');
    const ms = V2.momentShowcase;
    const permShort =
      doc.tier === 'chung'
        ? 'Quyền sửa: Chủ dự án, CEO Linh, Linh Cute'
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
            <h2>Danh mục 15 Sổ tay Quy tắc & Bài học</h2>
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
              <div class="mem-tier-label"><span>3. Sổ tay Riêng 9 Nhân sự</span><span>9 người</span></div>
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
                      (doc.rules || []).map((r) => `<li class="mem-rule-item">${esc(r)}</li>`).join('') ||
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

      <div class="panel" style="margin-bottom:18px">
        <div class="head">
          <div>
            <h2>Tra cứu Nhanh Ký ức & Giao việc Thử cho Nhân sự AI</h2>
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
            <h2>Cấu hình Mô hình AI Thuê bao cho 9 Nhân sự (0đ Phí API Lẻ)</h2>
            <p class="muted">${esc(
              V2.aiEngine.honestLimit ||
                'Sử dụng trực tiếp gói thuê bao Antigravity đã đăng nhập trên máy chủ; tự động chuyển về chế độ quy tắc nội bộ khi mất mạng.'
            )}</p>
          </div>
          <button type="button" data-agy-refresh="1">Làm mới danh sách mô hình</button>
        </div>
        ${
          modelsList.length === 0
            ? `<div style="padding:0 18px 18px"><div class="mem-perm-banner locked">Chưa phát hiện danh sách mô hình từ công cụ Antigravity trên máy này. Hãy kiểm tra đăng nhập <code>agy.exe</code> rồi bấm "Làm mới danh sách mô hình" (trong lúc đó 9 nhân sự vẫn hoạt động bình thường ở chế độ quy tắc nội bộ).</div></div>`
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

  function openSchedulerModal() {
    const s = V2.scheduler || { enabled: false, intervalMinutes: 30, autoCeo: false, lastError: '' };
    openModal(`
      <div class="kicker">TỰ ĐỘNG HOÁ CA TRỰC NỀN</div>
      <h2>Lịch trực tự động 9 Nhân sự AI</h2>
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
    } else if (d.v2Sched) {
      openSchedulerModal();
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

  connectWebSocket();
  setInterval(updateSchedulerCountdownUi, 1000);
  setTimeout(() => {
    loadMemoryStudioData().then(() => renderTelemetryStrip()).catch(() => {});
  }, 400);
})();
