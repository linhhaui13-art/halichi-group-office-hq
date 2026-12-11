// language: JavaScript ES2022, file: public/v2-studio.js, target: Browser
// Silent Realtime WebSocket, Session Role & Render Queue Bridge (Zero Admin Clutter on UI)
(function () {
  const esc = (s) =>
    String(s ?? '').replace(/[&<>"']/g, (c) =>
      ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;' }[c])
    );

  const isStaticHost = () =>
    location.protocol === 'file:' || location.hostname.endsWith('.github.io');

  const state = {
    ws: null,
    wsConnected: false,
    sessionHumanRole: 'local_console',
    sessionRoleLabel: 'Ghế 1 · Chủ Tịch (Máy Chủ Trung Tâm)',
    isRootArchitect: true,
    serverAccess: {
      tailscaleUrls: [],
      lanUrls: [],
      autoPublishOutboxDir: '',
      autoAdvanceStage4To5: false,
    },
    renderQueue: {
      runningCount: 0,
      queuedCount: 0,
      maxConcurrent: 1,
      jobs: [],
    },
  };

  async function ensureSession() {
    if (isStaticHost()) return '';
    if (window.halichiSessionToken) return window.halichiSessionToken;
    try {
      const res = await fetch('./api/state');
      if (!res.ok) return '';
      const st = await res.json();
      if (st && st.sessionToken) {
        window.halichiSessionToken = st.sessionToken;
        if (st.sessionHumanRole) {
          state.sessionHumanRole = st.sessionHumanRole;
          window.halichiHumanRole = st.sessionHumanRole;
        }
        if (st.sessionRoleLabel) state.sessionRoleLabel = st.sessionRoleLabel;
        if (typeof st.isRootArchitect === 'boolean') {
          state.isRootArchitect = st.isRootArchitect;
          window.halichiIsRootArchitect = st.isRootArchitect;
        }
        if (st.serverAccess) state.serverAccess = st.serverAccess;
        if (st.renderQueue) state.renderQueue = st.renderQueue;
        if (st.sessionActor) window.halichiSessionActor = st.sessionActor;
      }
    } catch {}
    return window.halichiSessionToken || '';
  }

  async function bridgeFetch(urlPath, body) {
    if (isStaticHost()) return { ok: false, staticMode: true };
    const tok = await ensureSession();
    const headers = {};
    if (body) headers['Content-Type'] = 'application/json';
    if (tok) headers['X-Halichi-Token'] = tok;
    const res = await fetch(urlPath, {
      method: body ? 'POST' : 'GET',
      headers,
      body: body ? JSON.stringify(body) : undefined,
    });
    const raw = await res.text();
    let parsed;
    try {
      parsed = JSON.parse(raw);
    } catch {
      parsed = { ok: false, error: raw.slice(0, 200) };
    }
    if (!res.ok) {
      throw new Error(parsed.error || `HTTP ${res.status}`);
    }
    return parsed;
  }

  async function syncBackgroundMeta() {
    if (isStaticHost()) return;
    try {
      const [accRes, rqRes] = await Promise.all([
        bridgeFetch('./api/server-access').catch(() => null),
        bridgeFetch('./api/render-queue').catch(() => null),
      ]);
      if (accRes && accRes.ok) state.serverAccess = accRes;
      if (rqRes && rqRes.ok) state.renderQueue = rqRes;
    } catch {}
  }

  async function enqueueRender(recordId, allowFallback = false) {
    const res = await bridgeFetch('./api/render-queue', {
      action: 'enqueue',
      id: recordId,
      allowFallback: Boolean(allowFallback),
    });
    if (res && Array.isArray(res.jobs)) {
      state.renderQueue = res;
    }
    return res;
  }

  async function cancelRender(jobId) {
    const res = await bridgeFetch('./api/render-queue', {
      action: 'cancel',
      jobId,
    });
    if (res && Array.isArray(res.jobs)) {
      state.renderQueue = res;
    }
    return res;
  }

  function outboxHintForPage(pageSlug) {
    const cleanSlug = String(pageSlug || 'ten-page').trim() || 'ten-page';
    return `01-pages/${cleanSlug}/03-noi-dung/san-sang-dang/`;
  }

  function showChipBubble(staffKey, author, text) {
    if (!staffKey || !text) return;
    const chip = document.querySelector(`.ai-chip[data-staff-key="${CSS.escape(String(staffKey))}"]`);
    if (!chip) return;
    chip.querySelectorAll('.v2-live-speech-bubble').forEach((n) => n.remove());
    chip.classList.add('v2-speaking');
    const bub = document.createElement('div');
    bub.className = 'v2-live-speech-bubble';
    const shortTxt = String(text).length > 82 ? String(text).slice(0, 80).trim() + '…' : String(text);
    bub.innerHTML = `<strong>${esc(author || staffKey)}</strong>${esc(shortTxt)}`;
    chip.appendChild(bub);
    setTimeout(() => {
      bub.remove();
      chip.classList.remove('v2-speaking');
    }, 5200);
  }

  function handleHandoffPulse(data) {
    if (!data) return;
    if (data.fromKey && data.text) {
      showChipBubble(data.fromKey, data.fromName || data.fromKey, data.text);
    }
    if (data.toKey) {
      const dst = document.querySelector(`.ai-chip[data-staff-key="${CSS.escape(String(data.toKey))}"]`);
      if (dst) {
        dst.classList.add('v2-handoff-target');
        showChipBubble(data.toKey, data.toName || data.toKey, `Nhận bàn giao: ${data.label || data.recordId || 'Tập phim'}`);
        setTimeout(() => dst.classList.remove('v2-handoff-target'), 2400);
      }
    }
  }

  function connectWebSocket() {
    if (isStaticHost()) return;
    try {
      const proto = location.protocol === 'https:' ? 'wss:' : 'ws:';
      const ws = new WebSocket(`${proto}//${location.host}/ws`);
      state.ws = ws;
      ws.onopen = () => {
        state.wsConnected = true;
      };
      ws.onmessage = (ev) => {
        try {
          const msg = JSON.parse(ev.data);
          if (msg.type === 'server_access_updated' && msg.data) {
            state.serverAccess = { ...state.serverAccess, ...msg.data };
          } else if (msg.type === 'render_queue_updated' && msg.data) {
            state.renderQueue = msg.data;
            if (typeof window.halichiRefreshFromWs === 'function') {
              window.halichiRefreshFromWs(msg);
            }
          } else if (msg.type === 'room_chat' && msg.data) {
            showChipBubble(msg.data.staffKey, msg.data.by, msg.data.text);
            if (typeof window.halichiAppendLiveChat === 'function') {
              window.halichiAppendLiveChat(msg.data);
            }
          } else if (msg.type === 'radar_progress' && msg.data) {
            if (typeof window.halichiOnRadarProgress === 'function') {
              window.halichiOnRadarProgress(msg.data);
            }
          } else if (msg.type === 'incident_updated' && msg.data) {
            if (typeof window.halichiOnIncidentUpdate === 'function') {
              window.halichiOnIncidentUpdate(msg.data);
            }
          } else if (msg.type === 'station4_profiles_updated' && msg.data) {
            if (typeof window.halichiOnStation4Profiles === 'function') {
              window.halichiOnStation4Profiles(msg.data);
            }
          } else if (msg.type === 'script_review_ready' && msg.data) {
            if (typeof window.halichiOnScriptReviewReady === 'function') {
              window.halichiOnScriptReviewReady(msg.data);
            }
          } else if (msg.type === 'staff_handoff' && msg.data) {
            handleHandoffPulse(msg.data);
          } else if (
            ['state_updated', 'staff_pulse', 'ai_staff_ran', 'film_progress'].includes(msg.type)
          ) {
            if (typeof window.halichiRefreshFromWs === 'function') {
              window.halichiRefreshFromWs(msg);
            }
          }
        } catch {}
      };
      ws.onclose = () => {
        state.wsConnected = false;
        setTimeout(connectWebSocket, 4000);
      };
    } catch {}
  }

  window.HalichiBridge = {
    state,
    ensureSession,
    syncBackgroundMeta,
    enqueueRender,
    cancelRender,
    outboxHintForPage,
  };

  connectWebSocket();
  setTimeout(() => {
    syncBackgroundMeta().catch(() => {});
  }, 300);
})();
