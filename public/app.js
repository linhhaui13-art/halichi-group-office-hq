// language: JavaScript ES2022, file: public/app.js, target: Browser
// HALICHI STUDIO UI v3.0 — Shared Workspace Between Human Operators & 14 AI Staff

const $ = (sel) => document.querySelector(sel);
const esc = (s) =>
  String(s ?? '').replace(/[&<>"']/g, (c) =>
    ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;' }[c])
  );

function safeUrl(raw) {
  const u = String(raw ?? '').trim();
  if (!u) return '';
  if (/^https?:\/\//i.test(u)) return u;
  if ((u.startsWith('/') && !u.startsWith('//')) || u.startsWith('./')) return u;
  return '#';
}

const instant = (t) => (typeof t === 'string' && t.length === 16 ? t + ':00+07:00' : t);
const fmt = (t) =>
  t
    ? new Date(instant(t)).toLocaleString('vi-VN', {
        timeZone: 'Asia/Ho_Chi_Minh',
        dateStyle: 'short',
        timeStyle: 'short',
      })
    : 'Chưa đặt';

const sameName = (a, b) =>
  String(a || '').trim().toLocaleLowerCase('vi') === String(b || '').trim().toLocaleLowerCase('vi');

const isExcludedNewsText = (raw) =>
  /tin-nay-nghia-la-gi|tinnaynghialagi|tin\s*này\s*nghĩa\s*là\s*gì/i.test(String(raw || ''));

const isExcludedRecord = (r) =>
  !r ||
  r.kind !== 'key' ||
  isExcludedNewsText(`${r.page || ''} ${r.pageSlug || ''} ${r.title || ''}`);

const STAFF_DIRECTORY = {
  linh: { key: 'linh', short: 'Trợ lý AI', name: 'Trợ lý Điều phối AI', role: 'Thư ký tổng hợp & Nhắc cổng duyệt', room: 0 },
  minh: { key: 'minh', short: 'Minh VN', name: 'Minh Xu hướng Việt', role: 'Săn Trend & 3 Hook VN', room: 1 },
  van: { key: 'van', short: 'Vân US', name: 'Vân Xu hướng Ngoại', role: 'Săn Trend & 3 Hook Mỹ', room: 1 },
  hanh: { key: 'hanh', short: 'Hạnh VN', name: 'Hạnh Biên kịch Việt', role: 'Khâu 1 · Kịch bản 5 nhịp VN', room: 2 },
  khoi: { key: 'khoi', short: 'Khôi US', name: 'Khôi Biên kịch Mỹ', role: 'Khâu 1 · Kịch bản 5 nhịp US', room: 2 },
  vu: { key: 'vu', short: 'Đức 180°', name: 'Đức Đạo diễn 180°', role: 'Khâu 2 · Shotlist 20 cảnh 180°', room: 2 },
  nhi: { key: 'nhi', short: 'Nhi DNA', name: 'Nhi Mỹ thuật DNA', role: 'Khâu 3 · Khóa DNA & Keyframe', room: 2 },
  tuan: { key: 'tuan', short: 'Kiên Quay', name: 'Kiên Quay AI', role: 'Khâu 4 · Quay Muse I2V & Giọng', room: 2 },
  chi: { key: 'chi', short: 'Chi Mix', name: 'Chi Hậu kỳ Mix', role: 'Khâu 5 · Dựng & Âm thanh -14 LUFS', room: 2 },
  an: { key: 'an', short: 'An QA', name: 'An Kiểm duyệt Kỹ thuật', role: 'Đo FFprobe, SafeZone & LipSync', room: 3 },
  linhcute: { key: 'linhcute', short: 'Linh Cute', name: 'Linh Cute Kiểm duyệt BKT', role: 'Luật xanh BKT & Giữ chân 3s', room: 3 },
  thuy: { key: 'thuy', short: 'Thủy VN', name: 'Thủy Page Việt', role: 'Đóng gói & Giờ vàng Page VN', room: 4 },
  lan: { key: 'lan', short: 'Lan US', name: 'Lan Page Ngoại', role: 'Đóng gói & Giờ vàng Page US', room: 4 },
  thao: { key: 'thao', short: 'Thảo 72h', name: 'Thảo Số liệu 72h', role: 'Đo Retention 24h / 72h', room: 5 },
  khang: { key: 'khang', short: 'Khang KT', name: 'Khang Kỹ Thuật', role: 'Bác sĩ Hệ thống AI · Superpowers', room: 6 },
};

const ROLE_ALLOWED_ACTORS = {
  local_console: ['owner', ...Object.keys(STAFF_DIRECTORY)],
  human_cto: ['owner', ...Object.keys(STAFF_DIRECTORY)],
  human_ceo: ['owner', ...Object.keys(STAFF_DIRECTORY)],
  human_producer: ['minh', 'van', 'hanh', 'khoi', 'vu', 'nhi', 'tuan', 'chi', 'khang'],
  human_qa: ['an', 'linhcute', 'thuy', 'lan', 'thao'],
  viewer: ['viewer'],
};

const HUMAN_ROLE_LABELS = {
  local_console: 'Ghế 1 · Chủ Tịch (Máy Chủ Trung Tâm)',
  human_ceo: 'Ghế 2 · Linh CEO (Tổng Giám Đốc)',
  human_cto: 'Ghế 3 · Vũ CTO (Giám Đốc Công Nghệ & Kiến Trúc)',
  human_producer: 'Ghế 4 · Anh Tuân (Giám Đốc Sản Xuất)',
  human_qa: 'Kiểm Duyệt & Số Liệu',
  viewer: 'Khách Xem · Chỉ đọc',
};

const HUMAN_SEAT_BADGE = {
  local_console: { label: 'Chủ tịch', initials: 'CT' },
  human_ceo: { label: 'Linh CEO', initials: 'LC' },
  human_cto: { label: 'Vũ CTO', initials: 'VT' },
  human_producer: { label: 'GĐSX Tuân', initials: 'GT' },
  human_qa: { label: 'Kiểm duyệt', initials: 'QA' },
  viewer: { label: 'Khách xem', initials: 'KX' },
};

const ZALO_GROUP_CHANNELS = [
  { key: 'hq', code: 'HQ', title: 'Sảnh Điều Hành Chung', sub: 'Chủ tịch · Linh CEO · Vũ CTO · GĐSX Tuân + Đội AI', isHq: true },
  { key: '1', code: 'T1', title: 'Tổ Săn Xu Hướng', sub: 'Minh VN · Vân US', room: 1 },
  { key: '2', code: 'SX', title: 'Xưởng Sản Xuất 5 Khâu', sub: 'Hạnh · Khôi · Đức 180° · Nhi · Kiên · Chi', room: 2 },
  { key: '3', code: 'QA', title: 'Tổ Kiểm Duyệt QA & BKT', sub: 'An QA · Linh Cute BKT', room: 3 },
  { key: '4', code: 'PG', title: 'Tổ Đăng Page Giờ Vàng', sub: 'Thủy VN · Lan US', room: 4 },
  { key: '5', code: '72', title: 'Tổ Số Liệu 24h / 72h', sub: 'Thảo Số liệu 72h', room: 5 },
  { key: '6', code: 'KT', title: 'Phòng Kỹ Thuật · Khang AI', sub: 'Bác sĩ Hệ thống · Tự cứu & Sổ Vắc-xin', room: 6, isTech: true },
];

// 5 Sequential Production Stations (Merged Trend + Concept Approval into Station 1)
const STATIONS = [
  {
    idx: 0,
    stepLabel: 'Trạm 1 · Cổng Người 1',
    title: 'Săn Trend & Duyệt Ý Tưởng',
    sub: 'Radar săn nguồn, lập 3 Hook & Sếp chốt trước khi quay',
    room: 1,
    isHumanGate: true,
    gateNeed: 'ceo',
    staffKeys: ['minh', 'van', 'linh'],
    substeps: ['1. Săn nguồn', '2. Bóc tín hiệu', '3. Góc nguyên gốc', '4. Chờ Sếp chốt'],
  },
  {
    idx: 1,
    stepLabel: 'Trạm 2',
    title: 'Sản Xuất 5 Khâu',
    sub: 'Kịch bản → Chia cảnh → Tạo hình → Sản xuất → Dựng phim',
    room: 2,
    isHumanGate: false,
    staffKeys: ['hanh', 'khoi', 'vu', 'nhi', 'tuan', 'chi'],
    substeps: [
      '1. Viết kịch bản',
      '2. Chia cảnh quay',
      '3. Tạo hình nhân vật',
      '4. Sản xuất video & giọng',
      '5. Dựng phim hoàn chỉnh',
    ],
  },
  {
    idx: 2,
    stepLabel: 'Trạm 3 · Cổng Người 2',
    title: 'Kiểm Duyệt QA',
    sub: 'AI đo kỹ thuật → Người xem MP4 & duyệt',
    room: 3,
    isHumanGate: true,
    gateNeed: 'reviewer',
    staffKeys: ['an', 'linhcute'],
    substeps: ['1. Kỹ thuật 9:16', '2. Phụ đề & Âm thanh', '3. Luật xanh BKT', '4. Chờ Người chốt'],
  },
  {
    idx: 3,
    stepLabel: 'Trạm 4',
    title: 'Đăng Page Giờ Vàng',
    sub: 'Xuất gói san-sang-dang/ & lên sóng',
    room: 4,
    isHumanGate: false,
    staffKeys: ['thuy', 'lan'],
    substeps: ['1. Chọn Page', '2. Tối ưu Caption', '3. Xuất san-sang-dang/', '4. Đã lên sóng'],
  },
  {
    idx: 4,
    stepLabel: 'Trạm 5 · Cổng Người 3',
    title: 'Số Liệu 72h & Series',
    sub: 'Đo 24h/72h & chốt mở tập kế tiếp',
    room: 5,
    isHumanGate: true,
    gateNeed: 'ceo',
    staffKeys: ['thao'],
    substeps: ['1. Đợi mốc 24h', '2. Đợi mốc 72h', '3. Thảo kết luận', '4. Chờ chốt Series'],
  },
];

const FILM_DURATION_OPTS = [
  ['full_20', 'Chuẩn (~120s · 20 cảnh)'],
  ['medium_10', 'Vừa (~60s · 10 cảnh)'],
  ['short_6', 'Ngắn (~30s · 6 cảnh)'],
];

const SCRIPT_MODE_OPTS = [
  ['antigravity_ai', 'AI Đạo diễn chuẩn 4 Skill (Khuyên dùng)'],
  ['instant_auto', 'Tự sinh kịch bản nhanh & chạy thẳng Xưởng'],
];

const QA_REWORK_CHIPS = [
  ['[Lỗi Biên kịch] ', '1. Lời thoại (Hạnh/Khôi)'],
  ['[Lỗi Phân cảnh] ', '2. Góc máy 180° (Đức)'],
  ['[Lỗi Mỹ thuật] ', '3. Mặt & bối cảnh (Nhi)'],
  ['[Lỗi Quay AI] ', '4. Quay & giọng nói (Kiên)'],
  ['[Lỗi Hậu kỳ] ', '5. Nhạc & phụ đề (Chi)'],
];

const OWNER_ACCOUNT = {
  username: 'owner',
  name: 'Chủ dự án',
  role: 'Tổng Chỉ Huy · Toàn quyền 3 Cổng',
  roleType: 'ceo',
  homeRoom: 0,
};

let accounts = [
  OWNER_ACCOUNT,
  ...Object.values(STAFF_DIRECTORY).map((s) => ({
    username: s.key,
    name: s.name,
    role: s.role,
    roleType: s.key === 'linh' ? 'ceo' : ['an', 'linhcute'].includes(s.key) ? 'reviewer' : 'member',
    homeRoom: s.room,
  })),
];

const DEFAULT_FALLBACK_RECORDS = [
  {
    id: 'HL-DEMO-01',
    kind: 'key',
    rev: 1,
    stage: 1,
    substep: 0,
    title: 'Việt | Bữa cơm ngày giỗ và tờ di chúc bị tráo | Tập 01',
    market: 'Việt Nam',
    page: 'VN Phim Gia Đình',
    researcher: 'Minh Xu hướng Việt',
    producer: 'Hạnh Biên kịch Việt',
    observed: '2026-12-06',
    notes: 'Mở màn 0.2s ly trà rơi sát mép bàn tiệc, mẹ chồng lật mặt ngay câu đầu tiên.',
    versions: [],
    history: [{ t: '2026-12-06T09:00:00Z', msg: 'Minh trình 3 phương án Hook lên Cổng 1' }],
  },
];

let items = [];
let pages = [];
let roomChats = {};
let incidents = [];
let station4Profiles = [];
let station4Meta = { chromeReady: true, chromeLabel: '', devicePresets: [], extensions: {} };
let station4Filter = 'all'; // 'all' | 'unpublished' | 'published'
let station4EditId = null;
let station4PrefillPage = '';
let _station4LoadedOnce = false;
let zaloTypingState = { active: false, channel: '', staffKey: '', staffName: '' };
let liveLoginState = {
  open: false,
  incidentId: '',
  profileKey: 'room1',
  width: 1120,
  height: 700,
  activeTab: 'muse',
  fbLogged: false,
  museLogged: false,
  statusMsg: '',
  maskInput: false,
  _timer: null,
  _blobUrl: '',
};
let radarLiveScan = null;
let alertMode = localStorage.getItem('halichi_alert_mode') || 'awaiting_only'; // 'awaiting_only' | 'all' | 'silent'
let _lastChimeAt = 0;
let aiProfiles = {};
let aiProfilesLoaded = false;
let strictAuth = false;
let busy = false;

window.halichiSessionToken = '';
window.halichiSessionActor = 'owner';
window.halichiHumanRole = 'local_console';
window.halichiIsRootArchitect = true;

let isRootArchitect = true;
const _urlInitChannel = new URLSearchParams(window.location.search).get('channel') || '';
let activeMainView = 'zalo'; // 'zalo' | 'board'
let activeZaloChannel = _urlInitChannel || 'hq';
let zaloDraftText = '';
let ctoDiagnostics = null;
let guideManualCache = null;

let currentProfile = {
  username: 'owner',
  name: 'Chủ dự án',
  role: 'Tổng Chỉ Huy · Toàn quyền 3 Cổng',
  initials: 'CP',
  roleType: 'ceo',
};

let pipeFilter = 'active'; // 'active' | 'mine' | 'done'
let marketFilter = '';
let pageFilter = '';
let searchQuery = '';

let drawerState = {
  open: false,
  mode: '', // 'record' | 'staff' | 'new_film' | 'pages' | 'radar' | 'actor'
  recordId: '',
  staffKey: '',
  roomIdx: 0,
  radarMarket: 'vn',
  radarMode: 'both',
};
let drawerDirty = false;

const LS_KEY = 'halichi_studio_ui_v3';
let staticHostMode = location.protocol === 'file:' || location.hostname.endsWith('.github.io');

function normStaffKey(raw) {
  const s = String(raw || '').trim().toLocaleLowerCase('vi');
  if (!s) return '';
  if (s === 'owner' || s.includes('chủ dự án') || s.includes('chủ tịch')) return 'owner';
  if (s.includes('trợ lý')) return 'linh';
  if (s.includes('đức') || s.startsWith('duc')) return 'vu';
  if (s.includes('kiên') || s.startsWith('kien')) return 'tuan';
  if (s.includes('linh cute') || s === 'linhcute') return 'linhcute';
  if (s.startsWith('khôi') || s.startsWith('khoi')) return 'khoi';
  if (s.startsWith('hạnh') || s.startsWith('hành') || s === 'hanh') return 'hanh';
  if (s.startsWith('minh')) return 'minh';
  if (s.startsWith('vân') || s.startsWith('van')) return 'van';
  if (s.startsWith('vũ') || s.startsWith('vu')) return 'vu';
  if (s.startsWith('nhi')) return 'nhi';
  if (s.startsWith('tuân') || s.startsWith('tuan')) return 'tuan';
  if (s.startsWith('chi')) return 'chi';
  if (s === 'an' || s.startsWith('an ')) return 'an';
  if (s.startsWith('thủy') || s.startsWith('thuy')) return 'thuy';
  if (s.startsWith('lan')) return 'lan';
  if (s.startsWith('thảo') || s.startsWith('thao')) return 'thao';
  if (s.startsWith('linh')) return 'linh';
  return s;
}

function makeInitials(name) {
  const cleaned = String(name || 'H')
    .replace(/\([^)]*\)/g, ' ')
    .replace(/[^\p{L}\p{N}\s]/gu, ' ')
    .trim();
  const parts = (cleaned || 'HL').split(/\s+/);
  return parts.length > 1
    ? (parts[0][0] + parts[parts.length - 1][0]).toUpperCase()
    : (cleaned || 'HL').slice(0, 2).toUpperCase();
}

function isCeoAdmin() {
  const sessionHumanRole = window.halichiHumanRole || 'local_console';
  if (sessionHumanRole === 'human_cto' || sessionHumanRole === 'human_ceo') {
    return !strictAuth || sessionHumanRole === 'human_cto' || ['owner', 'linh'].includes(currentProfile.username);
  }
  if (sessionHumanRole === 'local_console') {
    return !strictAuth || ['owner', 'linh'].includes(currentProfile.username);
  }
  return false;
}

function canCreateFilm() {
  const sessionHumanRole = window.halichiHumanRole || 'local_console';
  return !['viewer', 'human_qa'].includes(sessionHumanRole);
}

function canOperateRoom(rmIdx) {
  const sessionHumanRole = window.halichiHumanRole || 'local_console';
  const rm = Number(rmIdx);
  if (sessionHumanRole === 'viewer') return false;
  if (['human_cto', 'human_ceo', 'local_console'].includes(sessionHumanRole)) {
    return rm === 0 ? isCeoAdmin() : true;
  }
  if (sessionHumanRole === 'human_producer') return rm === 1 || rm === 2;
  if (sessionHumanRole === 'human_qa') return rm === 3 || rm === 4 || rm === 5;
  return false;
}

function checkPermission(need) {
  const sessionHumanRole = window.halichiHumanRole || 'local_console';
  if (sessionHumanRole === 'viewer') return false;
  if (sessionHumanRole === 'human_cto') return true;
  if (need === 'ceo') {
    if (!['human_ceo', 'local_console'].includes(sessionHumanRole)) return false;
    return !strictAuth || ['owner', 'linh'].includes(currentProfile.username);
  }
  if (need === 'reviewer') {
    if (!['human_ceo', 'human_qa', 'local_console'].includes(sessionHumanRole)) return false;
    return !strictAuth || ['owner', 'linh', 'an', 'linhcute'].includes(currentProfile.username);
  }
  return true;
}

function canControlRenderQueue() {
  return canOperateRoom(2);
}

function isCompletedFilm(r) {
  return Number(r.stage) === 6 && Boolean(r.decision);
}

function isPublishedVideo(r) {
  if (!r) return false;
  const hasLink = Boolean(String(r.link || '').trim());
  const hasActual = Boolean(String(r.actual || '').trim());
  return hasLink || hasActual || Number(r.stage) >= 5;
}

function findStation4ProfileForPage(pageName, pageSlug = '') {
  const norm = (v) =>
    String(v || '')
      .trim()
      .toLocaleLowerCase('vi')
      .normalize('NFD')
      .replace(/[\u0300-\u036f]/g, '')
      .replace(/đ/g, 'd')
      .replace(/[^a-z0-9]+/g, '-')
      .replace(/^-+|-+$/g, '');
  const targetA = norm(pageName);
  const targetB = norm(pageSlug);
  if (!targetA && !targetB) return null;
  return (
    station4Profiles.find((p) => {
      const pa = norm(p.pageName);
      const pb = norm(p.pageSlug);
      return (targetA && (pa === targetA || pb === targetA)) || (targetB && (pa === targetB || pb === targetB));
    }) || null
  );
}

async function loadStation4Profiles() {
  if (staticHostMode) return;
  try {
    const res = await api('station4/profiles');
    if (res && Array.isArray(res.profiles)) {
      station4Profiles = res.profiles;
      station4Meta = {
        chromeReady: Boolean(res.chromeReady),
        chromeLabel: res.chromeLabel || '',
        devicePresets: Array.isArray(res.devicePresets) ? res.devicePresets : [],
        extensions: res.extensions || {},
      };
      _station4LoadedOnce = true;
    }
  } catch {}
}

function isHiddenInProductionStation(r) {
  if (!r || Number(r.stage) !== 2) return false;
  // Returned from Station 3 (QA error) MUST reappear in Station 2
  if (r.returned) return false;
  const st = String(r.autoJobStatus || '').toLowerCase();
  const rqJobs = window.HalichiBridge?.state?.renderQueue?.jobs || [];
  const isActivelyRunningOrQueued =
    st === 'running' ||
    st === 'queued' ||
    rqJobs.some((j) => j.recordId === r.id && ['running', 'queued'].includes(j.status));
  if (isActivelyRunningOrQueued) return false;
  // Hide videos already finished producing or parked idle at final step 5/5
  if (st === 'done') return true;
  if (Number(r.autoJobPct || 0) >= 100 && Boolean(r.draft)) return true;
  if (effectiveSubstep(r) >= 4) return true;
  return false;
}

function needsScriptApproval(r) {
  if (!r || isExcludedRecord(r) || Number(r.stage) !== 2) return false;
  if (r.scriptApproved) return false;
  const st = String(r.autoJobStatus || '').toLowerCase();
  if (st === 'awaiting_script_approval' || st === 'script_ready') return true;
  return false;
}

function isProducingInStation2(r) {
  if (!r || Number(r.stage) !== 2) return false;
  if (needsScriptApproval(r)) return false;
  const st = String(r.autoJobStatus || '').toLowerCase();
  const rqJobs = window.HalichiBridge?.state?.renderQueue?.jobs || [];
  const active =
    st === 'running' ||
    st === 'queued' ||
    rqJobs.some((j) => j.recordId === r.id && ['running', 'queued'].includes(j.status));
  return active || Boolean(r.scriptApproved) || st === 'writing_script';
}

function station2SortRank(r) {
  const st = String(r?.autoJobStatus || '').toLowerCase();
  const rqJobs = window.HalichiBridge?.state?.renderQueue?.jobs || [];
  const job = rqJobs.find((j) => j.recordId === r?.id && ['running', 'queued'].includes(j.status));
  // 0: Actively running video production (highest % first)
  if (job?.status === 'running' || st === 'running') {
    return [0, -(Number(r?.autoJobPct || 0))];
  }
  // 1: Queued in render queue (#1 -> #2 -> #3 exact order)
  if (job?.status === 'queued' || st === 'queued') {
    const pos = Number(job?.position || 0);
    return [1, pos > 0 ? pos : 999];
  }
  // 2: Waiting for Captain's script approval (yellow card)
  if (needsScriptApproval(r)) {
    return [2, 0];
  }
  // 3: AI currently drafting script
  if (st === 'writing_script') {
    return [3, 0];
  }
  // 4: Returned from QA (Station 3)
  if (r?.returned) {
    return [4, 0];
  }
  // 5: Other idle/ready records in Station 2
  return [5, -(Number(r?.substep || 0))];
}

function compareStation2Records(a, b) {
  const ra = station2SortRank(a);
  const rb = station2SortRank(b);
  if (ra[0] !== rb[0]) return ra[0] - rb[0];
  if (ra[1] !== rb[1]) return ra[1] - rb[1];
  return String(a?.title || '').localeCompare(String(b?.title || ''), 'vi');
}

function needsHumanApproval(r) {
  if (isExcludedRecord(r) || isCompletedFilm(r)) return false;
  const stg = Number(r.stage || 0);
  const sub = Number(r.substep || 0);
  if (stg === 1) return true; // Gate 1: Concept approval
  if (needsScriptApproval(r)) return true; // Station 2: Script approval before production
  if (stg === 3 && sub >= 3) return true; // Gate 2: AI passed, waiting human video QA
  if (stg === 6 && !r.decision) return true; // Gate 3: 72h Series decision
  return false;
}

function stationIndexForRecord(r) {
  const stg = Number(r.stage || 0);
  if (stg <= 1) return 0; // stage 0 & 1 merged into Station 1 (Săn Trend & Duyệt Ý Tưởng)
  if (stg === 2) return 1;
  if (stg === 3) return 2;
  if (stg === 4) return 3;
  return 4; // stage 5 & 6 both sit in Station 5 (72h & Series)
}

function chatRoomForRecord(r) {
  const stg = Number(r?.stage || 0);
  if (stg <= 1) return '1';
  if (stg === 2) return '2';
  if (stg === 3) return '3';
  if (stg === 4) return '4';
  return '5';
}

async function jumpToRecordChat(recId) {
  const rec = cleanFilmRecords().find((r) => r.id === recId);
  const rm = rec ? chatRoomForRecord(rec) : '1';
  if (drawerState.open) closeDrawer();
  activeMainView = 'zalo';
  activeZaloChannel = rm;
  _lastZaloStreamSig = '';
  renderTopbar();
  renderZaloWorkspace();

  // If no AI review card exists yet in this room for this record at its current stage, ask the team AI to post it now
  if (rec && !staticHostMode) {
    const msgs = roomChats[rm] || [];
    const hasReview = msgs.some(
      (m) =>
        m.actionCard?.kind === 'record_card' &&
        m.actionCard?.recordId === recId &&
        Number(m.actionCard?.stage ?? -1) === Number(rec.stage || 0)
    );
    if (!hasReview) {
      toast(`Đang gọi nhân sự AI gửi nhận xét cho "${cleanIdeaTitle(rec.title)}" vào nhóm chat…`);
      try {
        await api('review-to-chat', { id: recId });
        _lastZaloStreamSig = '';
        await sync({ background: true });
      } catch {}
    }
  }
  setTimeout(() => {
    const cardEl = document.querySelector(`.zalo-action-card[data-card-rec="${CSS.escape(String(recId))}"]`);
    if (cardEl) {
      cardEl.scrollIntoView({ behavior: 'smooth', block: 'center' });
      cardEl.style.boxShadow = '0 0 0 2px #38bdf8';
      setTimeout(() => {
        cardEl.style.boxShadow = '';
      }, 2400);
    }
  }, 180);
}

function effectiveSubstep(r) {
  const stg = Number(r.stage || 0);
  const manual = Number(r.substep ?? -1);
  if (stg === 0) {
    const auto = r.source && r.notes ? 2 : r.source ? 1 : 0;
    return Math.min(3, Math.max(manual >= 0 ? manual : 0, auto));
  }
  if (stg === 2) {
    const pctNow = Number(r.autoJobPct || 0);
    const isRunningNow = r.autoJobStatus === 'running';
    let auto = 0;
    if (r.draft && !isRunningNow) auto = 4;
    else if (pctNow >= 85) auto = 4;
    else if (pctNow >= 45 || r.draft) auto = 3;
    else if (pctNow >= 12 || r.thumb) auto = 2;
    else if (pctNow >= 5 || r.filmPlan || r.script) auto = 1;
    if (isRunningNow && pctNow > 0) return auto;
    return Math.min(4, Math.max(manual >= 0 ? manual : 0, auto));
  }
  if (stg === 3) {
    return Math.min(3, Math.max(manual >= 0 ? manual : 0, 0));
  }
  if (stg === 4) {
    const auto = r.link ? 3 : r.scheduled ? 2 : r.page ? 1 : 0;
    return Math.min(3, Math.max(manual >= 0 ? manual : 0, auto));
  }
  if (stg >= 5) {
    if (stg === 6) return 3;
    const auto = r.v72 != null ? 2 : r.v24 != null ? 1 : 0;
    return Math.min(3, Math.max(manual >= 0 ? manual : 0, auto));
  }
  return 0;
}

function activeStaffKeyForRecord(r) {
  const stg = Number(r.stage || 0);
  const isUs = r.market === 'Nước ngoài';
  if (stg === 0) {
    const rk = normStaffKey(r.researcher);
    if (rk === 'minh' || rk === 'van') return rk;
    return isUs ? 'van' : 'minh';
  }
  if (stg === 1) return 'linh';
  if (stg === 2) {
    const sub = effectiveSubstep(r);
    if (sub === 0) return isUs ? 'khoi' : 'hanh';
    if (sub === 1) return 'vu';
    if (sub === 2) return 'nhi';
    if (sub === 3) return 'tuan';
    return 'chi';
  }
  if (stg === 3) {
    return effectiveSubstep(r) === 0 ? 'an' : 'linhcute';
  }
  if (stg === 4) return isUs ? 'lan' : 'thuy';
  if (stg === 5) return 'thao';
  return r.decision ? 'thao' : 'linh';
}

function ownerDisplayName(r) {
  const sk = activeStaffKeyForRecord(r);
  return STAFF_DIRECTORY[sk]?.short || STAFF_DIRECTORY[sk]?.name || r.producer || 'Nhân sự AI';
}

function staffHoldingRecords(staffKey) {
  return cleanFilmRecords().filter(
    (r) => !isCompletedFilm(r) && !isHiddenInProductionStation(r) && activeStaffKeyForRecord(r) === staffKey
  );
}

function cleanFilmRecords() {
  return items.filter((r) => !isExcludedRecord(r));
}

function cleanPagesList() {
  return (pages || []).filter((pg) => !isExcludedNewsText(`${pg.slug || ''} ${pg.name || ''}`));
}

function filteredBoardRecords() {
  const q = searchQuery.trim().toLocaleLowerCase('vi');
  return cleanFilmRecords().filter((r) => {
    if (pipeFilter === 'active' && isCompletedFilm(r)) return false;
    if (pipeFilter === 'mine' && !needsHumanApproval(r)) return false;
    if (pipeFilter === 'done' && !isCompletedFilm(r)) return false;
    if (marketFilter && r.market !== marketFilter) return false;
    if (pageFilter && !sameName(r.page, pageFilter)) return false;
    if (q) {
      const hay = `${r.id} ${r.title || ''} ${r.page || ''} ${ownerDisplayName(r)}`.toLocaleLowerCase('vi');
      if (!hay.includes(q)) return false;
    }
    return true;
  });
}

function isDrawerBusyWithInputOrVideo() {
  const drawerEl = $('#drawer');
  if (!drawerEl || drawerEl.hidden) return false;
  if (drawerState.mode === 'guide') return true;
  if (drawerDirty) return true;
  const actEl = document.activeElement;
  if (actEl && drawerEl.contains(actEl) && actEl.matches('input, textarea, select')) {
    return true;
  }
  const vid = drawerEl.querySelector('video');
  if (vid && (!vid.paused || vid.seeking || vid.currentTime > 0)) {
    return true;
  }
  const radarOut = drawerEl.querySelector('#radarOutputBox');
  if (radarOut && radarOut.innerHTML.trim() !== '') {
    return true;
  }
  return false;
}

const STAGE2_FLOW_STEPS = [
  { short: 'Kịch bản', desc: 'Viết truyện & 5 nhịp thoại' },
  { short: 'Chia 20 cảnh', desc: 'Khóa góc máy trục 180°' },
  { short: 'Khung hình gốc', desc: 'Khóa mặt & vẽ ảnh mở cảnh' },
  { short: 'Quay & Giọng', desc: 'Quay AI giữ giọng nhân vật' },
  { short: 'Dựng thành phẩm', desc: 'Nhạc nền, cắt cận & phụ đề' },
];

function computeStage2FlowState(r, activeJob) {
  const isQueued = activeJob?.status === 'queued';
  const isRunning = activeJob?.status === 'running' || r.autoJobStatus === 'running';
  const isError = !isRunning && !isQueued && r.autoJobStatus === 'error';
  const hasDraft = Boolean(r.draft) && !isRunning;
  const hasPlanOrScript = Boolean(r.filmPlan || (r.script && String(r.script).trim()));
  const rawPct = Number(r.autoJobPct || 0);
  const pct = hasDraft
    ? 100
    : rawPct > 0
      ? Math.max(4, Math.min(100, rawPct))
      : hasPlanOrScript
        ? 20
        : 6;

  const activeIdx = hasDraft ? 4 : effectiveSubstep(r);
  const allDone = hasDraft;
  const railPct = allDone ? 100 : Math.min(100, Math.max(0, activeIdx * 25 + (isRunning ? 10 : 0)));
  const curStep = STAGE2_FLOW_STEPS[activeIdx] || STAGE2_FLOW_STEPS[0];

  let stateTone = 'idle';
  let badgeText = 'Sẵn sàng chạy dây chuyền';
  if (isRunning) {
    stateTone = 'running';
    badgeText = 'Đang chạy dây chuyền tự động';
  } else if (isQueued) {
    stateTone = 'queued';
    badgeText = `Đang xếp hàng chờ #${activeJob.position || 1}`;
  } else if (isError) {
    stateTone = 'error';
    badgeText = 'Tạm dừng — bấm chạy tiếp để nối lại';
  } else if (allDone) {
    stateTone = 'done';
    badgeText = 'Đã hoàn tất cả 5 khâu sản xuất';
  }

  let btnLabel = hasPlanOrScript ? '▶ Bắt đầu Quay & Dựng Phim' : '✨ Tự viết kịch bản & Quay Phim';
  if (isRunning) btnLabel = '● Máy Chủ đang quay dựng tự động…';
  else if (isQueued) btnLabel = `⏳ Đang chờ tới lượt (#${activeJob.position || 1})…`;
  else if (isError) btnLabel = '↻ Chạy tiếp từ khâu đang dở';
  else if (allDone) btnLabel = '↻ Quay & Dựng lại bản mới';

  const stepHeadline = allDone
    ? 'Hoàn tất 5/5 khâu · Bản phim đã sẵn sàng gửi duyệt'
    : `Khâu ${activeIdx + 1}/5 · ${curStep.short} — ${curStep.desc}`;

  const defaultMsg = hasDraft
    ? 'Đã xuất xong video và phụ đề chuẩn. Bạn có thể xem trước hoặc gửi sang Trạm Duyệt Phim.'
    : hasPlanOrScript
      ? 'Đã có kịch bản phân cảnh — bấm nút bên dưới để Máy Chủ tự động vẽ ảnh, quay giữ giọng và dựng phim.'
      : 'Bấm 1 chạm để hệ thống tự lên kịch bản 20 cảnh, vẽ khung hình, quay AI và dựng thành phẩm.';

  return {
    isQueued,
    isRunning,
    isError,
    allDone,
    pct,
    rawPct,
    activeIdx,
    railPct,
    stateTone,
    badgeText,
    stepHeadline,
    btnLabel,
    jobMsg: r.autoJobMsg || defaultMsg,
  };
}

function patchOpenRecordProgressInPlace() {
  if (!drawerState.open || drawerState.mode !== 'record' || !drawerState.recordId) return;
  const r = cleanFilmRecords().find((x) => x.id === drawerState.recordId);
  if (!r || Number(r.stage) !== 2) return;
  const rqJobs = window.HalichiBridge?.state?.renderQueue?.jobs || [];
  const activeJob = rqJobs.find((j) => j.recordId === r.id && ['running', 'queued'].includes(j.status));
  const st = computeStage2FlowState(r, activeJob);

  const cardEl = $('#drawerStage2FlowCard');
  if (cardEl) {
    cardEl.dataset.tone = st.stateTone;
    cardEl.classList.toggle('is-flowing', st.isRunning);
  }
  const badgeEl = $('#drawerS2LiveBadgeText');
  if (badgeEl) badgeEl.textContent = st.badgeText;
  const headEl = $('#drawerS2StepHeadline');
  if (headEl) headEl.textContent = st.stepHeadline;
  const statusEl = $('#drawerRenderStatusLabel');
  if (statusEl) {
    statusEl.textContent = st.isQueued ? `Chờ #${activeJob.position || 1}` : `${st.rawPct > 0 || st.allDone ? st.pct : 0}%`;
  }
  const railEl = $('#drawerS2RailFill');
  if (railEl) railEl.style.width = `${st.railPct}%`;
  const fillEl = $('#drawerRenderBarFill');
  if (fillEl) {
    fillEl.style.width = `${st.pct}%`;
    fillEl.classList.toggle('is-flowing', st.isRunning);
  }
  const msgEl = $('#drawerRenderMsg');
  if (msgEl) msgEl.textContent = st.jobMsg;

  document.querySelectorAll('#drawerStage2FlowCard [data-s2-step-idx]').forEach((nodeEl) => {
    const idx = Number(nodeEl.getAttribute('data-s2-step-idx'));
    const isDone = st.allDone || idx < st.activeIdx;
    const isCur = !st.allDone && idx === st.activeIdx;
    nodeEl.classList.toggle('is-done', isDone);
    nodeEl.classList.toggle('is-active', isCur);
    nodeEl.classList.toggle('is-pending', !isDone && !isCur);
    const numEl = nodeEl.querySelector('.s2-node-dot');
    if (numEl) numEl.textContent = isDone ? '✓' : String(idx + 1);
  });
  document.querySelectorAll('#drawerStage2FlowCard [data-s2-arrow-idx]').forEach((arrEl) => {
    const idx = Number(arrEl.getAttribute('data-s2-arrow-idx'));
    arrEl.classList.toggle('is-passed', st.allDone || idx < st.activeIdx);
    arrEl.classList.toggle('is-streaming', st.isRunning && idx === Math.max(0, st.activeIdx - 1));
  });

  const btnEl = $('#drawerRenderPrimaryBtn');
  if (btnEl) {
    btnEl.textContent = st.btnLabel;
    btnEl.disabled = !canControlRenderQueue() || st.isRunning || st.isQueued;
  }
}

// ============================================================================
// API & LOCAL STATIC FALLBACK
// ============================================================================
function loadLocalFallback() {
  try {
    const raw = localStorage.getItem(LS_KEY);
    if (raw) return JSON.parse(raw);
  } catch {}
  return {
    records: structuredClone(DEFAULT_FALLBACK_RECORDS),
    pages: [
      { id: 'pg-vn-1', name: 'VN Phim Gia Đình', slug: 'vn-phim-gia-dinh', kind: 'Page BKT', market: 'Việt Nam', owner: 'Thủy', status: 'Đang bật kiếm tiền', url: 'https://facebook.com' },
      { id: 'pg-us-1', name: 'US Family Drama Shorts', slug: 'us-family-drama-shorts', kind: 'Page BKT', market: 'Nước ngoài', owner: 'Lan', status: 'Đang bật kiếm tiền', url: 'https://facebook.com' },
    ],
    roomChats: {},
  };
}

function saveLocalFallback(st) {
  try {
    localStorage.setItem(LS_KEY, JSON.stringify(st));
  } catch {}
}

async function api(path, body) {
  if (staticHostMode) return localApiFallback(path, body);
  let res;
  try {
    const hdrs = {};
    if (body) hdrs['Content-Type'] = 'application/json';
    if (window.halichiSessionToken) hdrs['X-Halichi-Token'] = window.halichiSessionToken;
    res = await fetch('./api/' + path, {
      method: body ? 'POST' : 'GET',
      headers: hdrs,
      body: body ? JSON.stringify(body) : undefined,
    });
  } catch {
    throw new Error('Mất kết nối tới Máy Chủ — hãy kiểm tra cửa sổ máy chủ Python cổng 8787.');
  }
  if ((res.status === 404 || res.status === 405) && (path === 'state' || path === 'records')) {
    staticHostMode = true;
    return localApiFallback(path, body);
  }
  const rawTxt = await res.text();
  let parsed = null;
  try {
    parsed = JSON.parse(rawTxt);
  } catch {}
  if (!res.ok) {
    throw new Error(String(parsed?.error || rawTxt || `HTTP ${res.status}`).slice(0, 240));
  }
  return parsed ?? {};
}

function localApiFallback(path, body) {
  const st = loadLocalFallback();
  const now = new Date().toISOString();
  if (path === 'state') return st;
  if (path === 'records') return st.records;
  if (path === 'ai-staff/profiles') return { ok: true, profiles: {} };
  if (path === 'ai-staff/run' || path === 'radar-scan' || path === 'radar-status' || path === 'film-trigger') {
    throw new Error('Cần chạy Máy Chủ Trung Tâm (http://localhost:8787) để kích hoạt Nhân sự AI thực thi.');
  }
  if (path === 'hub') {
    if (body.action === 'add_chat') {
      st.roomChats = st.roomChats || {};
      st.roomChats[body.room] = [...(st.roomChats[body.room] || []), { by: body.by, text: body.text, t: now }];
    } else if (body.action === 'add_comment') {
      const rec = st.records.find((x) => x.id === body.recordId);
      if (rec) rec.comments = [...(rec.comments || []), { by: body.by, text: body.text, t: now }];
    } else if (body.action === 'add_page') {
      st.pages = [{ id: 'pg-' + Date.now(), ...body }, ...(st.pages || [])];
    } else if (body.action === 'del_page') {
      st.pages = (st.pages || []).filter((x) => x.id !== body.id);
    }
    saveLocalFallback(st);
    return { ok: true };
  }
  if (path === 'write') {
    if (body.action === 'delete') {
      st.records = st.records.filter((x) => x.id !== body.id);
      saveLocalFallback(st);
      return { ok: true, deleted: body.id };
    }
    if (!body.id) {
      const id = 'HL-' + Math.random().toString(36).slice(2, 8).toUpperCase();
      st.records.unshift({
        id,
        kind: 'key',
        rev: 1,
        stage: 0,
        substep: 0,
        producer: body.data?.market === 'Nước ngoài' ? 'Khôi Biên kịch Mỹ' : 'Hạnh Biên kịch Việt',
        ...body.data,
        versions: [],
        history: [{ t: now, msg: 'Giao đề bài phim mới' }],
      });
      saveLocalFallback(st);
      return { id, ok: true };
    }
    const r = st.records.find((x) => x.id === body.id);
    if (r && body.data) {
      for (const [k, v] of Object.entries(body.data)) {
        r[k] = ['v24', 'e24', 'v72', 'e72', 'substep'].includes(k) ? (v === '' ? null : Number(v)) : v;
      }
    }
    if (r) {
      if (body.action === 'forward') {
        r.substep = 0;
        r.returned = false;
        r.stage = Math.min(6, Number(r.stage || 0) + 1);
      } else if (body.action === 'back') {
        r.substep = 0;
        r.returned = true;
        r.stage = Number(r.stage) === 3 ? 2 : 0;
      }
      r.rev = Number(r.rev || 1) + 1;
      r.history = [...(r.history || []), { t: now, msg: `Cập nhật trạng thái Trạm ${stationIndexForRecord(r) + 1}` }];
    }
    saveLocalFallback(st);
    return { id: body.id, ok: true };
  }
  if (path === 'decision') {
    const r = st.records.find((x) => x.id === body.id);
    if (r) {
      r.decision = body.data.decision;
      r.direction = body.data.direction;
      if (['Làm tiếp', 'Đổi góc'].includes(r.decision) && !r.childId) {
        const cid = 'HL-' + Math.random().toString(36).slice(2, 8).toUpperCase();
        r.childId = cid;
        st.records.unshift({
          id: cid,
          parentId: r.id,
          kind: 'key',
          rev: 1,
          stage: 0,
          substep: 0,
          title: body.data.title,
          market: r.market,
          page: r.page,
          researcher: r.market === 'Nước ngoài' ? 'Vân Xu hướng Ngoại' : 'Minh Xu hướng Việt',
          producer: r.producer || 'Hạnh Biên kịch Việt',
          notes: body.data.direction,
          observed: now.slice(0, 10),
          versions: [],
          history: [{ t: now, msg: `Mở tập tiếp theo từ quyết định 72h (${r.decision})` }],
        });
      }
      saveLocalFallback(st);
    }
    return { id: body.id, ok: true };
  }
  if (path === 'chat/send') {
    const ch = String(body?.channel || 'hq');
    const txt = String(body?.text || '').trim();
    st.roomChats = st.roomChats || {};
    const hMsg = { id: 'm-' + Date.now(), channel: ch, by: currentProfile.name, text: txt, t: now, aiGenerated: false };
    const replyMsg = {
      id: 'm-' + (Date.now() + 1),
      channel: ch,
      by: 'Trợ lý Điều phối AI',
      staffKey: 'linh',
      text: `Chế độ xem tĩnh: đã ghi nhận "${txt}". Hãy mở trên Máy Chủ http://localhost:8787 để AI thực thi công cụ thật.`,
      t: now,
      aiGenerated: true,
    };
    st.roomChats[ch] = [...(st.roomChats[ch] || []), hMsg, replyMsg].slice(-80);
    saveLocalFallback(st);
    return { ok: true, humanMessage: hMsg, replies: [replyMsg], toolResult: { tool: 'static_demo', executed: false } };
  }
  return { ok: true };
}

async function sync(opts = {}) {
  try {
    const st = await api('state');
    if (st && st.sessionToken) {
      window.halichiSessionToken = st.sessionToken;
      if (st.sessionActor) window.halichiSessionActor = st.sessionActor;
      if (st.sessionHumanRole) window.halichiHumanRole = st.sessionHumanRole;
      if (typeof st.isRootArchitect === 'boolean') {
        isRootArchitect = st.isRootArchitect;
        window.halichiIsRootArchitect = st.isRootArchitect;
      }
      if (window.HalichiBridge?.state) {
        if (st.sessionHumanRole) window.HalichiBridge.state.sessionHumanRole = st.sessionHumanRole;
        if (st.sessionRoleLabel) window.HalichiBridge.state.sessionRoleLabel = st.sessionRoleLabel;
        if (typeof st.isRootArchitect === 'boolean') window.HalichiBridge.state.isRootArchitect = st.isRootArchitect;
        if (st.renderQueue) window.HalichiBridge.state.renderQueue = st.renderQueue;
      }
    }
    if (st && Array.isArray(st.records)) {
      items = st.records;
      if (typeof st.strictAuth === 'boolean') strictAuth = st.strictAuth;
      if (Array.isArray(st.pages)) pages = st.pages;
      if (st.roomChats) roomChats = st.roomChats;
      if (Array.isArray(st.incidents)) incidents = st.incidents;
      if (!_station4LoadedOnce && !staticHostMode) {
        loadStation4Profiles().then(() => {
          if (activeMainView === 'board') renderPipelineBoard();
          if (drawerState.open && (drawerState.mode === 'station4_profiles' || drawerState.mode === 'record')) {
            renderDrawer();
          }
        });
      }
      if (Array.isArray(st.accounts) && st.accounts.length) {
        accounts = st.accounts.some((a) => a.username === 'owner')
          ? st.accounts
          : [OWNER_ACCOUNT, ...st.accounts];
      }

      const sessionHumanRole = st.sessionHumanRole || window.halichiHumanRole || 'local_console';
      if (typeof st.isRootArchitect !== 'boolean') {
        isRootArchitect =
          sessionHumanRole === 'human_cto' ||
          (sessionHumanRole === 'local_console' && ['owner', 'linh'].includes(st.sessionActor || currentProfile.username));
      }
      if (['human_cto', 'human_ceo', 'human_producer', 'human_qa', 'viewer'].includes(sessionHumanRole)) {
        const badge = HUMAN_SEAT_BADGE[sessionHumanRole] || HUMAN_SEAT_BADGE.local_console;
        const matched = st.sessionActor ? accounts.find((a) => a.username === st.sessionActor) : null;
        if (sessionHumanRole === 'human_cto') {
          currentProfile = {
            username: matched?.username || 'owner',
            name: 'GĐ Công nghệ Vũ (CTO)',
            role: HUMAN_ROLE_LABELS.human_cto,
            initials: badge.initials,
            roleType: 'ceo',
          };
        } else if (sessionHumanRole === 'human_ceo') {
          currentProfile = {
            username: matched?.username || 'owner',
            name: 'Linh CEO',
            role: HUMAN_ROLE_LABELS.human_ceo,
            initials: badge.initials,
            roleType: 'ceo',
          };
        } else if (sessionHumanRole === 'human_producer') {
          currentProfile = {
            username: matched?.username || 'hanh',
            name: 'GĐ Sản xuất Tuân',
            role: HUMAN_ROLE_LABELS.human_producer,
            initials: badge.initials,
            roleType: 'member',
          };
        } else if (matched) {
          currentProfile = {
            username: matched.username,
            name: matched.name,
            role: matched.role,
            initials: makeInitials(matched.name),
            roleType: matched.roleType || 'member',
          };
        } else if (sessionHumanRole === 'viewer') {
          currentProfile = {
            username: 'viewer',
            name: 'Khách xem',
            role: 'Chỉ xem tiến độ',
            initials: 'KX',
            roleType: 'viewer',
          };
        }
      } else if (!staticHostMode && window.halichiSessionToken && st.sessionActor === 'viewer' && sessionHumanRole === 'local_console') {
        const initActor = currentProfile.username || 'owner';
        const sRes = await api('session', { actor: initActor }).catch(() => null);
        if (sRes && sRes.actor) {
          window.halichiSessionActor = sRes.actor;
          isRootArchitect = ['owner', 'linh'].includes(sRes.actor);
          window.halichiIsRootArchitect = isRootArchitect;
        }
      }
    }
    if (!aiProfilesLoaded && !staticHostMode) {
      const profRes = await api('ai-staff/profiles').catch(() => null);
      if (profRes && profRes.profiles) {
        aiProfiles = profRes.profiles;
        aiProfilesLoaded = true;
      }
    }
  } catch (err) {
    if (!opts.background) toast(err.message, { sticky: true });
  }
  renderApp({ background: Boolean(opts.background) });
}

window.halichiRefreshFromWs = () => {
  sync({ background: true }).catch(() => {});
};

function playZaloChime(kind = 'awaiting') {
  if (alertMode === 'silent') return;
  if (alertMode === 'awaiting_only' && kind !== 'awaiting') return;
  const now = Date.now();
  if (now - _lastChimeAt < 1200) return;
  _lastChimeAt = now;
  try {
    const AudioCtx = window.AudioContext || window.webkitAudioContext;
    if (!AudioCtx) return;
    const ctx = new AudioCtx();
    const notes = kind === 'awaiting' ? [880, 1174.66] : [659.25];
    notes.forEach((freq, i) => {
      const osc = ctx.createOscillator();
      const gain = ctx.createGain();
      osc.type = 'sine';
      osc.frequency.setValueAtTime(freq, ctx.currentTime + i * 0.13);
      gain.gain.setValueAtTime(0.001, ctx.currentTime + i * 0.13);
      gain.gain.exponentialRampToValueAtTime(0.18, ctx.currentTime + i * 0.13 + 0.02);
      gain.gain.exponentialRampToValueAtTime(0.001, ctx.currentTime + i * 0.13 + 0.32);
      osc.connect(gain);
      gain.connect(ctx.destination);
      osc.start(ctx.currentTime + i * 0.13);
      osc.stop(ctx.currentTime + i * 0.13 + 0.34);
    });
    setTimeout(() => ctx.close().catch(() => {}), 900);
  } catch {}
}

function showIncidentPopup(inc) {
  // Desktop notifications now appear natively above the Windows taskbar via HALICHI Tray Notifier (Telegram/Zalo style).
  const el = $('#zaloIncidentPopup');
  if (el) el.hidden = true;
}

window.halichiOnRadarProgress = (data) => {
  if (!data) return;
  radarLiveScan = data;
  const out = $('#radarOutputBox');
  if (out) {
    const pct = Number(data.pct || 0);
    const isRun = Boolean(data.running);
    const cls = isRun ? 'border-color:#38bdf8;background:rgba(56,189,248,0.12);color:#e0f2fe' : data.ok ? 'border-color:#10b981;background:rgba(16,185,129,0.14);color:#d1fae5' : 'border-color:#ef4444;background:rgba(239,68,68,0.14);color:#fecaca';
    out.innerHTML = `
      <div class="note-box" style="${cls}">
        <div style="display:flex;justify-content:space-between;align-items:center;gap:8px;margin-bottom:6px">
          <strong>${isRun ? '📡 Đang quét Radar trực tiếp trên Máy Chủ…' : data.ok ? '✅ Quét Radar hoàn tất!' : '⚠️ Lượt quét gặp sự cố — Khang đang xử lý'}</strong>
          <span style="font-weight:800">${pct}%</span>
        </div>
        <div style="height:6px;border-radius:99px;background:rgba(15,23,42,0.7);overflow:hidden;margin-bottom:6px">
          <div style="height:100%;width:${pct}%;background:${isRun ? '#38bdf8' : data.ok ? '#10b981' : '#ef4444'};transition:width 0.3s ease"></div>
        </div>
        <div style="font-size:12px">${esc(data.step || '')}</div>
      </div>
    `;
  }
  const logBox = $('#radarLogBox');
  if (logBox && Array.isArray(data.lines) && data.lines.length) {
    logBox.innerHTML = `
      <div style="border:1px solid rgba(56,189,248,0.3);border-radius:10px;padding:10px;background:rgba(15,23,42,0.65)">
        <div style="display:flex;justify-content:space-between;align-items:center;gap:8px;margin-bottom:6px">
          <div style="font-size:12px;color:#7dd3fc"><strong>📡 Tiến độ trực tiếp từ Máy Chủ (${Number(data.pct || 0)}%)</strong></div>
          <button type="button" data-radar-refresh-logs="1" style="padding:3px 8px;font-size:11px">Làm mới</button>
        </div>
        <pre style="margin:0;max-height:180px;overflow:auto;font-size:11px;line-height:1.45;white-space:pre-wrap;color:#cbd5e1">${esc(data.lines.join('\n'))}</pre>
      </div>
    `;
  }
  renderZaloWorkspace({ preserveComposer: true });
};

window.halichiOnIncidentUpdate = (data) => {
  if (!data || !data.incident) return;
  const inc = data.incident;
  const idx = incidents.findIndex((x) => x.id === inc.id);
  if (idx >= 0) incidents[idx] = inc;
  else incidents.unshift(inc);
  incidents = incidents.slice(0, 60);

  if (inc.status === 'awaiting_human' && data.notifySound) {
    playZaloChime('awaiting');
    showIncidentPopup(inc);
  } else if (inc.status === 'auto_healing' && alertMode === 'all') {
    playZaloChime('healing');
    showIncidentPopup(inc);
  } else if (inc.status === 'resolved' || inc.status === 'dismissed') {
    const pop = $('#zaloIncidentPopup');
    if (pop && !pop.hidden) pop.hidden = true;
  }
  renderTopbar();
  renderZaloWorkspace({ preserveComposer: true });
};

window.halichiOnScriptReviewReady = (data) => {
  if (!data) return;
  // Native Windows taskbar notification handles the popup; here we refresh room badges & chat live
  sync({ background: true }).catch(() => {});
};

window.halichiOnStation4Profiles = (data) => {
  if (!data || !Array.isArray(data.profiles)) return;
  station4Profiles = data.profiles;
  if (typeof data.chromeReady === 'boolean') {
    station4Meta = {
      chromeReady: Boolean(data.chromeReady),
      chromeLabel: data.chromeLabel || station4Meta.chromeLabel,
      devicePresets: Array.isArray(data.devicePresets) ? data.devicePresets : station4Meta.devicePresets,
      extensions: data.extensions || station4Meta.extensions,
    };
  }
  _station4LoadedOnce = true;
  if (activeMainView === 'board') renderPipelineBoard();
  if (drawerState.open && (drawerState.mode === 'station4_profiles' || drawerState.mode === 'record')) {
    if (!isDrawerBusyWithInputOrVideo()) renderDrawer();
  }
};

window.halichiAppendLiveChat = (data) => {
  if (!data) return;
  const rmStr = String(data.room ?? data.channel ?? 'hq');
  const existing = roomChats[rmStr] || [];
  if (data.id && existing.some((m) => m.id === data.id)) {
    renderZaloWorkspace({ preserveComposer: true });
    return;
  }
  const msgObj = {
    id: data.id || 'm-' + Date.now(),
    channel: rmStr,
    by: String(data.by || 'Nhân sự AI'),
    staffKey: data.staffKey || '',
    text: String(data.text || ''),
    t: data.t || new Date().toISOString(),
    aiGenerated: Boolean(data.aiGenerated),
    actionCard: data.actionCard || null,
  };
  roomChats[rmStr] = [...existing, msgObj].slice(-80);
  renderZaloWorkspace({ preserveComposer: true });
  if (drawerState.open && drawerState.mode === 'staff' && String(drawerState.roomIdx) === rmStr) {
    const feed = $('#drawerChatFeed');
    if (feed && msgObj.text) {
      const emptyEl = feed.querySelector('.station-empty');
      if (emptyEl) emptyEl.remove();
      const div = document.createElement('div');
      div.className = `chat-msg ${msgObj.aiGenerated ? 'is-ai' : ''}`;
      div.innerHTML = `<strong>${esc(msgObj.by)}:</strong> ${esc(msgObj.text)}<small>${esc(fmt(msgObj.t))}</small>`;
      feed.appendChild(div);
      feed.scrollTop = feed.scrollHeight;
    }
  }
};

// ============================================================================
// RENDERING: TOPBAR + ZALO 3-COLUMN WORKSPACE + 6-STATION BOARD + DRAWER
// ============================================================================
function renderTopbar() {
  const allFilms = cleanFilmRecords();
  const activeCnt = allFilms.filter((r) => !isCompletedFilm(r)).length;
  const humanCnt = allFilms.filter(needsHumanApproval).length;
  const doneCnt = allFilms.filter(isCompletedFilm).length;
  const sessionHumanRole = window.halichiHumanRole || 'local_console';

  const viewSeg = $('#viewSwitchSeg');
  if (viewSeg) {
    viewSeg.querySelectorAll('button[data-main-view]').forEach((btn) => {
      btn.classList.toggle('active', btn.dataset.mainView === activeMainView);
    });
  }

  const zaloWrap = $('#zaloWorkspace');
  const boardWrap = $('#boardWrap');
  const pipeSeg = $('#pipeFilterTabs');
  if (zaloWrap) zaloWrap.hidden = activeMainView !== 'zalo';
  if (boardWrap) boardWrap.hidden = activeMainView !== 'board';

  if (pipeSeg) {
    pipeSeg.innerHTML = [
      ['active', 'Đang chạy', activeCnt, false],
      ['mine', 'Cần người duyệt', humanCnt, humanCnt > 0],
      ['done', 'Đã xong', doneCnt, false],
    ]
      .map(
        ([key, lbl, cntVal, urgent]) =>
          `<button type="button" data-pipe-filter="${key}" class="${pipeFilter === key ? 'active' : ''}">
            <span>${esc(lbl)}</span>
            <span class="seg-badge ${urgent ? 'urgent' : ''}">${cntVal}</span>
          </button>`
      )
      .join('');
  }

  const pageSel = $('#pageFilter');
  if (pageSel) {
    const names = new Set();
    cleanPagesList().forEach((pg) => {
      if (pg.name) names.add(pg.name);
    });
    allFilms.forEach((r) => {
      if (r.page && !isExcludedNewsText(r.page)) names.add(r.page);
    });
    const sorted = Array.from(names).sort((a, b) => a.localeCompare(b, 'vi'));
    pageSel.innerHTML =
      `<option value="">Tất cả Page (${sorted.length})</option>` +
      sorted
        .map((nm) => `<option value="${esc(nm)}" ${sameName(nm, pageFilter) ? 'selected' : ''}>${esc(nm)}</option>`)
        .join('');
  }

  const seatSub = $('#seatRoleSub');
  if (seatSub) {
    seatSub.textContent = HUMAN_ROLE_LABELS[sessionHumanRole] || '4 Ghế Chỉ Huy & Đội AI';
  }

  // Strictly show CTO System Console ONLY to Seat 1 (Chairman) & Seat 3 (CTO Vu)
  const ctoBtn = $('#ctoConsoleBtn');
  if (ctoBtn) {
    ctoBtn.hidden = !isRootArchitect;
  }

  const iniEl = $('#actorInitials');
  const lblEl = $('#actorLabel');
  const seatBadge = HUMAN_SEAT_BADGE[sessionHumanRole];
  if (iniEl) iniEl.textContent = seatBadge?.initials || currentProfile.initials || makeInitials(currentProfile.name);
  if (lblEl) {
    lblEl.textContent =
      sessionHumanRole === 'local_console' && currentProfile.username === 'owner'
        ? 'Chủ tịch (Máy Chủ)'
        : currentProfile.name;
  }

  const newBtn = $('#newFilmBtn');
  if (newBtn) newBtn.disabled = !canCreateFilm();
  const shiftBtn = $('#runShiftBtn');
  if (shiftBtn) shiftBtn.disabled = sessionHumanRole === 'viewer';

  const alertBtn = $('#alertModeBtn');
  if (alertBtn) {
    const waitCnt = incidents.filter((x) => x.status === 'awaiting_human').length;
    const modeMeta = {
      awaiting_only: { icon: '🔔', tip: 'Chuông báo Zalo: Chỉ báo khi cần Sếp xác nhận (bấm để đổi)' },
      all: { icon: '🔊', tip: 'Chuông báo Zalo: Báo mọi sự cố kể cả AI tự sơ cứu (bấm để đổi)' },
      silent: { icon: '🔕', tip: 'Chuông báo Zalo: Đang tắt tiếng, chỉ hiện chấm đỏ (bấm để bật lại)' },
    };
    const m = modeMeta[alertMode] || modeMeta.awaiting_only;
    alertBtn.title = m.tip;
    alertBtn.innerHTML = waitCnt > 0 ? `${m.icon} <span class="inc-badge-red">${waitCnt}</span>` : m.icon;
    alertBtn.classList.toggle('has-alert', waitCnt > 0);
  }
}

let _lastZaloStreamSig = '';
let _lastZaloComposerKey = '';

function resolveChannelMeta(chKey) {
  const grp = ZALO_GROUP_CHANNELS.find((g) => g.key === chKey);
  if (grp) return grp;
  if (chKey.startsWith('dm:')) {
    const sk = chKey.slice(3);
    const stf = STAFF_DIRECTORY[sk] || STAFF_DIRECTORY.linh;
    return {
      key: chKey,
      code: makeInitials(stf.short),
      title: stf.name,
      sub: `${stf.role} · Trò chuyện & giao việc 1-1`,
      staffKey: sk,
      room: stf.room,
    };
  }
  return ZALO_GROUP_CHANNELS[0];
}

function cleanIdeaTitle(rawTitle) {
  let s = String(rawTitle || '').trim();
  if (s.includes('|')) {
    const parts = s.split('|').map((p) => p.trim()).filter(Boolean);
    if (parts.length) s = parts[parts.length - 1];
  }
  return s || 'Ý tưởng phim mới';
}

function humanizeStaffChatText(raw) {
  let s = String(raw || '');
  if (!s) return s;
  // Replace [HL-XXXXXX] / [M-102] / [THU-XX] codes with the real film's Vietnamese title
  const recMap = new Map();
  (items || []).forEach((r) => {
    if (r && r.id) recMap.set(String(r.id).toUpperCase(), cleanIdeaTitle(r.title));
  });
  s = s.replace(/\[((?:HL|M|THU)-[A-Za-z0-9_-]{2,20})\]/gi, (_, code) => {
    const nm = recMap.get(String(code).toUpperCase());
    return nm ? `"${nm}"` : 'tập phim này';
  });
  // Translate legacy coded QA / Post-production lines into natural everyday Vietnamese
  s = s.replace(
    /\[Cổng 1 Kỹ thuật\s*[·-]\s*An PASS\]\s*Khung\s*\d+x\d+\s*\(([\d.]+)s,\s*RMS=\d+\),\s*ảnh bìa chuẩn\./gi,
    (_, sec) => {
      const secs = Math.round(Number(sec) || 0);
      const durTxt = secs >= 60 ? `${Math.floor(secs / 60)} phút ${secs % 60 ? (secs % 60) + ' giây' : ''}`.trim() : `${secs} giây`;
      return `Em đã kiểm tra xong phần kỹ thuật (video dài ${durTxt}, hình ảnh, âm thanh và ảnh bìa đều đạt chuẩn).`;
    }
  );
  s = s.replace(/hoàn tất bản Master 9:16\s*\(-14 LUFS,\s*phụ đề Y<=1200px\)\s*cho/gi, 'dựng xong bản hoàn chỉnh (hình dọc, âm thanh và phụ đề rõ nét) cho');
  s = s.replace(/Đã duyệt PASS hồ sơ\s+(.+?)\s*\(([\d.]+)s\)\s*chuyển sang Phòng Vận hành Page\.?/gi, (_, name, sec) => {
    return `Đã duyệt đạt chuẩn ${name} (dài ${Math.round(Number(sec) || 0)} giây) và chuyển sang tổ đăng bài rồi nhé.`;
  });
  s = s.replace(/\s*\(substep\s*\d+\)/gi, '');
  s = s.replace(/chuyển Phòng 3 kiểm định!?/gi, 'chuyển sang tổ kiểm duyệt xem giúp em nhé!');
  s = s.replace(/Mời Linh Cute kiểm tiếp chính sách BKT\s*&\s*Caption!?/gi, 'Nhờ Linh Cute xem tiếp nội dung và chính sách đăng bài nhé!');
  // Clean legacy coded Khang / Staff chat replies stored before this upgrade
  s = s.replace(/Dạ\s+GĐ\s+Công\s+nghệ\s+Vũ\s*\(CTO\),?/gi, 'Dạ Sếp,');
  s = s.replace(/sự cố\s*\[INC-[A-Za-z0-9_-]+\]:?\s*/gi, 'vướng mắc này: ');
  s = s.replace(/-?\s*\[pid=\d+\]\s*<gracefully\s+close\s+end>/gi, 'Cửa sổ Chrome của Trạm Muse trên Máy Chủ đang mở sẵn phiên cũ nên chặn lượt quét mới');
  s = s.replace(/\s*Sổ Vắc-xin ghi nhận:[\s\S]*$/gi, '');
  return s.replace(/\s{2,}/g, ' ').trim();
}

function cleanHumanChatText(raw) {
  let s = String(raw || '');
  s = s.replace(/\(chi tiết nhật ký:[\s\S]*?\)\.?/gi, '');
  s = s.replace(/Exception ignored in:[\s\S]*$/gi, '');
  s = s.replace(/Traceback\s*\([^)]*\):?[\s\S]*$/gi, '');
  s = s.replace(/<function\s+[^>]+>/gi, '');
  s = s.replace(/\b0x[0-9a-fA-F]{6,}\b/g, '');
  s = s.replace(/\*\*/g, '').replace(/__/g, '').replace(/`/g, '');
  s = s.replace(/(^|\s)\*([^*\n]+)\*(?=\s|[.,;:!?]|$)/g, '$1$2');
  return s.replace(/\s{2,}/g, ' ').trim();
}

function splitLongParagraphs(text, maxChars = 260) {
  const clean = String(text || '').trim();
  if (!clean) return [];
  if (clean.length <= maxChars) return [clean];
  const sentences = clean.split(/(?<=[.!?…])\s+/).filter(Boolean);
  if (sentences.length <= 2) return [clean];
  const paras = [];
  let buf = '';
  for (const sent of sentences) {
    if (buf && (buf.length + sent.length > maxChars)) {
      paras.push(buf.trim());
      buf = sent;
    } else {
      buf = buf ? `${buf} ${sent}` : sent;
    }
  }
  if (buf.trim()) paras.push(buf.trim());
  return paras;
}

function renderStructuredNotesDoc(rawNotes) {
  const text = String(rawNotes || '').trim();
  if (!text) return '';

  const lines = text.split(/\r?\n/).map((l) => l.trim()).filter(Boolean);
  if (!lines.length) return '';

  let headKicker = '';
  const headBadges = [];
  let startIdx = 0;

  // Parse top header line e.g. "[Radar Kép Phòng 1 · Minh Xu hướng Việt] Điểm Radar: 88/100 (Hạng S) · Tập đơn 60–90s"
  if (/^\[/.test(lines[0])) {
    const first = lines[0];
    const mHead = first.match(/^\[([^\]]+)\]\s*(.*)$/);
    if (mHead) {
      const whoRaw = mHead[1].replace(/Radar Kép Phòng \d+\s*[·-]\s*/i, '').trim();
      headKicker = whoRaw ? `Tổng hợp bởi ${whoRaw}` : 'Hồ sơ ý tưởng phim';
      const restParts = mHead[2].split(/\s*[·|]\s*/).map((p) => p.trim()).filter(Boolean);
      restParts.forEach((p) => {
        if (/điểm/i.test(p)) {
          headBadges.push({ text: p.replace(/Điểm Radar:/i, 'Điểm tiềm năng:'), cls: 'is-gold' });
        } else {
          headBadges.push({ text: p, cls: '' });
        }
      });
      startIdx = 1;
    }
  }

  // Group into bullet sections ("• Label: Content" + continuation lines such as 1) 2) 3))
  const sections = [];
  for (let i = startIdx; i < lines.length; i++) {
    const ln = lines[i];
    if (/^[•\-–]\s*/.test(ln)) {
      const stripped = ln.replace(/^[•\-–]\s*/, '').trim();
      const colonIdx = stripped.indexOf(':');
      if (colonIdx > 1 && colonIdx < 80 && !/^https?:\/\//i.test(stripped)) {
        sections.push({
          rawLabel: stripped.slice(0, colonIdx).trim(),
          lines: [stripped.slice(colonIdx + 1).trim()].filter(Boolean),
        });
      } else {
        sections.push({ rawLabel: '', lines: [stripped] });
      }
    } else if (sections.length) {
      sections[sections.length - 1].lines.push(ln);
    } else {
      sections.push({ rawLabel: '', lines: [ln] });
    }
  }

  const friendlyEmotion = (val) =>
    val
      .replace(/Adrenaline\s*(?:->|→)\s*Dopamine/gi, 'Kịch tính, căng thẳng đầu phim → Hả hê, thỏa mãn cuối phim')
      .replace(/Cortisol\s*(?:->|→)\s*Dopamine/gi, 'Ức chế, hồi hộp đầu phim → Giải tỏa, hả hê cuối phim')
      .replace(/Empathy\s*(?:->|→)\s*Dopamine/gi, 'Đồng cảm sâu sắc → Hả hê, ấm lòng cuối phim')
      .replace(/Curiosity\s*(?:->|→)\s*Dopamine/gi, 'Tò mò ngay đầu phim → Bất ngờ, thỏa mãn cuối phim')
      .replace(/->/g, '→');

  const friendlySafetyLabel = (token) => {
    const t = token.replace(/^\[|\]$/g, '').trim();
    if (/originality/i.test(t)) return '✓ Nội dung làm mới 100%';
    if (/zero\s*bait/i.test(t)) return '✓ Không câu tương tác phản cảm';
    if (/copyright|bản quyền/i.test(t)) return '✓ Không vướng bản quyền';
    if (/bkt|monetiz|policy|chính sách|safe/i.test(t)) return '✓ An toàn bật kiếm tiền';
    return '✓ ' + t.replace(/:\s*PASS\b/gi, '').trim();
  };

  const renderSectionHtml = (sec) => {
    const lbl = sec.rawLabel;
    const joined = sec.lines.join('\n').trim();
    if (!lbl && !joined) return '';

    // 1. Nguồn tham khảo & tương tác
    if (/nguồn thật/i.test(lbl)) {
      const parts = joined.split(/\s*\|\s*/).map((p) => p.trim()).filter(Boolean);
      const urls = [];
      const metrics = [];
      const textParts = [];
      parts.forEach((p) => {
        if (/^https?:\/\//i.test(p)) {
          urls.push(p);
        } else if (/bình luận|cảm xúc|lượt xem|chia sẻ/i.test(p)) {
          p.split(/\s*[·]\s*/).forEach((m) => m.trim() && metrics.push(m.trim()));
        } else {
          textParts.push(p.replace(/^Hợp lưu:\s*/i, '').trim());
        }
      });
      return `<div class="doc-brief-sec">
        <div class="doc-brief-label">Nguồn tham khảo &amp; Mức độ quan tâm</div>
        <div class="doc-brief-body">
          ${textParts.length ? `<p>${esc(textParts.join(' · '))}</p>` : ''}
          ${
            urls.length || metrics.length
              ? `<div class="doc-brief-meta">
                  ${metrics.map((m) => `<span class="doc-brief-badge">${esc(m)}</span>`).join('')}
                  ${urls
                    .map(
                      (u) =>
                        `<a class="doc-brief-link" href="${esc(u)}" target="_blank" rel="noopener noreferrer">↗ Xem bài gốc trên Facebook</a>`
                    )
                    .join('')}
                </div>`
              : ''
          }
        </div>
      </div>`;
    }

    // 2. Sức hút & Chủ đề tranh luận
    if (/tín hiệu thắng|hormone/i.test(lbl)) {
      const parts = joined.split(/\s*\|\s*/).map((p) => p.trim()).filter(Boolean);
      return `<div class="doc-brief-sec">
        <div class="doc-brief-label">Sức hút &amp; Chủ đề dễ gây tranh luận</div>
        <div class="doc-brief-body">
          ${parts
            .map((p) => {
              const cleanP = friendlyEmotion(p);
              if (/^Tranh luận/i.test(cleanP)) {
                const q = cleanP.replace(/^Tranh luận[^:]*:\s*/i, '').trim();
                return `<p><strong>Câu hỏi kéo bình luận:</strong> ${esc(q)}</p>`;
              }
              return `<p><strong>Mạch cảm xúc:</strong> ${esc(cleanP)}</p>`;
            })
            .join('')}
        </div>
      </div>`;
    }

    // 3. Khung cốt truyện (Naked Engine)
    if (/naked engine/i.test(lbl)) {
      const arrowSplit = joined.split(/\s*(?:->|→)\s*/);
      const beforeSteps = (arrowSplit[0] || '')
        .split(/\s*\+\s*/)
        .map((s) => s.replace(/^\[|\]$/g, '').trim())
        .filter(Boolean);
      const ending = (arrowSplit.slice(1).join(' → ') || '').replace(/^\[|\]$/g, '').trim();
      return `<div class="doc-brief-sec">
        <div class="doc-brief-label">Diễn biến chính của tập phim</div>
        <div class="doc-brief-steps">
          ${beforeSteps
            .map(
              (st, idx) =>
                `<div class="doc-brief-step"><b>${idx + 1}</b><span>${esc(st)}</span></div>`
            )
            .join('')}
          ${
            ending
              ? `<div class="doc-brief-step is-end"><b>Kết</b><span>${esc(ending)}</span></div>`
              : ''
          }
        </div>
      </div>`;
    }

    // 4. Chi tiết mở màn giây đầu
    if (/đạo cụ mỏ neo/i.test(lbl)) {
      const cleaned = joined.replace(/,?\s*mở ra ở 0\.0s/i, ' (xuất hiện ngay giây đầu tiên)');
      return `<div class="doc-brief-sec">
        <div class="doc-brief-label">Hình ảnh gây chú ý ngay giây đầu tiên</div>
        <div class="doc-brief-body"><p>${esc(cleaned)}</p></div>
      </div>`;
    }

    // 5. 3 gợi ý câu mở đầu (Hook)
    if (/phương án hook/i.test(lbl)) {
      const opts = sec.lines
        .map((l) => l.replace(/^\d+\s*[).:-]\s*/, '').trim())
        .filter(Boolean);
      return `<div class="doc-brief-sec">
        <div class="doc-brief-label">3 gợi ý câu mở đầu (3 giây đầu phim)</div>
        <ol class="doc-brief-list">
          ${opts.map((o) => `<li>${esc(o)}</li>`).join('')}
        </ol>
      </div>`;
    }

    // 6. Nội dung kịch bản làm mới
    if (/góc tái tạo|original/i.test(lbl)) {
      const cleanedText = joined
        .replace(/^Hợp lưu Page x Nhóm,\s*/i, '')
        .replace(/^Hợp lưu[^,]*,\s*/i, '');
      const capText = cleanedText ? cleanedText[0].toUpperCase() + cleanedText.slice(1) : '';
      const paras = splitLongParagraphs(capText, 240);
      return `<div class="doc-brief-sec">
        <div class="doc-brief-label">Nội dung kịch bản làm mới 100%</div>
        <div class="doc-brief-story">
          ${paras.map((p) => `<p>${esc(p)}</p>`).join('')}
        </div>
      </div>`;
    }

    // 7. Kiểm tra an toàn đăng bài
    if (/chốt 4 lớp|xanh bkt/i.test(lbl)) {
      const tokens = joined.split(/\s*[·|]\s*/).map((t) => t.trim()).filter(Boolean);
      return `<div class="doc-brief-sec">
        <div class="doc-brief-label">Kiểm tra an toàn trước khi sản xuất</div>
        <div class="doc-brief-badges">
          ${tokens.map((t) => `<span class="doc-brief-badge is-green">${esc(friendlySafetyLabel(t))}</span>`).join('')}
        </div>
      </div>`;
    }

    // Fallback for any other section / plain manual notes
    const paras = sec.lines.flatMap((l) => splitLongParagraphs(l, 260));
    return `<div class="doc-brief-sec">
      ${lbl ? `<div class="doc-brief-label">${esc(lbl)}</div>` : ''}
      <div class="doc-brief-body">
        ${paras.map((p) => `<p>${esc(p)}</p>`).join('')}
      </div>
    </div>`;
  };

  const sectionsHtml = sections.map(renderSectionHtml).filter(Boolean).join('');
  return `<div class="doc-brief">
    ${
      headKicker || headBadges.length
        ? `<div class="doc-brief-head">
            ${headKicker ? `<div class="doc-brief-kicker">${esc(headKicker)}</div>` : ''}
            ${
              headBadges.length
                ? `<div class="doc-brief-badges">${headBadges
                    .map((b) => `<span class="doc-brief-badge ${b.cls}">${esc(b.text)}</span>`)
                    .join('')}</div>`
                : ''
            }
          </div>`
        : ''
    }
    ${sectionsHtml}
  </div>`;
}

function humanizeIncidentText(raw, isCause = false) {
  let s = humanizeStaffChatText(cleanHumanChatText(raw || ''));
  const low = s.toLowerCase();
  if (low.includes('[pid=') || low.includes('<gracefully') || low.includes('opening in existing browser') || low.includes('singletonlock')) {
    return 'Cửa sổ Chrome của Trạm Muse trên Máy Chủ đang mở sẵn phiên cũ nên chặn lượt quét mới.';
  }
  if (low.includes('closed pipe') || low.includes('exit_code') || low.includes('exitcode')) {
    return 'Tiến trình sản xuất video trên Máy Chủ bị gián đoạn giữa chừng.';
  }
  s = s.replace(/\bHL-[A-Za-z0-9_-]{4,16}\b/gi, 'tập phim này');
  if (isCause && !s) return 'Phát sinh gián đoạn kết nối tạm thời trên Máy Chủ.';
  return s;
}

async function pollLiveLoginFrame() {
  if (!liveLoginState.open) return;
  try {
    const hdrs = {};
    if (window.halichiSessionToken) hdrs['X-Halichi-Token'] = window.halichiSessionToken;
    const res = await fetch('./api/live-login/frame?t=' + Date.now(), { headers: hdrs });
    if (res.status === 200) {
      const blob = await res.blob();
      const nextUrl = URL.createObjectURL(blob);
      const oldUrl = liveLoginState._blobUrl;
      liveLoginState._blobUrl = nextUrl;
      liveLoginState.activeTab = res.headers.get('X-Live-Tab') || liveLoginState.activeTab;
      liveLoginState.fbLogged = res.headers.get('X-Fb-Logged') === '1';
      liveLoginState.museLogged = res.headers.get('X-Muse-Logged') === '1';
      const msgHdr = res.headers.get('X-Live-Msg');
      if (msgHdr) {
        try {
          liveLoginState.statusMsg = decodeURIComponent(msgHdr);
        } catch {}
      }
      const img = $('#liveLoginImg');
      if (img) img.src = nextUrl;
      if (oldUrl) URL.revokeObjectURL(oldUrl);
      const fbBadge = $('#liveLoginFbPill');
      const msBadge = $('#liveLoginMusePill');
      if (fbBadge) {
        fbBadge.className = `s4-toggle-pill ${liveLoginState.fbLogged ? 'is-ok' : ''}`;
        fbBadge.textContent = `Facebook: ${liveLoginState.fbLogged ? '✓ Đã vào' : '⏳ Chờ đăng nhập'}`;
      }
      if (msBadge) {
        msBadge.className = `s4-toggle-pill ${liveLoginState.museLogged ? 'is-ok' : ''}`;
        msBadge.textContent = `Muse: ${liveLoginState.museLogged ? '✓ Đã vào' : '⏳ Chờ đăng nhập'}`;
      }
    }
  } catch {}
}

async function startLiveMuseAccountRemote(accountId, accountName = '') {
  try {
    const key = `muse_acc_${accountId}`;
    toast(`Đang mở màn hình điều khiển trực tiếp «${accountName || 'Muse'}» từ Máy Chủ...`);
    const res = await api('live-login/start', {
      museAccountId: Number(accountId),
      profileKey: key,
      incidentId: key,
      tab: 'muse',
    });
    liveLoginState.open = true;
    liveLoginState.incidentId = key;
    liveLoginState.profileKey = key;
    liveLoginState.accountName = res.accountName || accountName || `Muse #${accountId}`;
    liveLoginState.width = Number(res.width || 1120);
    liveLoginState.height = Number(res.height || 700);
    liveLoginState.activeTab = res.activeTab || 'muse';
    liveLoginState.fbLogged = Boolean(res.fbLogged);
    liveLoginState.museLogged = Boolean(res.museLogged);
    liveLoginState.statusMsg = 'Bấm chuột trực tiếp lên màn hình bên dưới để thao tác tài khoản Muse trên Máy Chủ.';
    clearInterval(liveLoginState._timer);
    liveLoginState._timer = setInterval(pollLiveLoginFrame, 550);
    if (drawerState.open && drawerState.mode === 'muse_accounts') {
      renderDrawer();
      const db = $('#drawerBody');
      if (db) db.scrollTop = 0;
      $('#liveLoginPanel')?.scrollIntoView({ behavior: 'smooth', block: 'start' });
    }
    setTimeout(pollLiveLoginFrame, 150);
  } catch (err) {
    toast(err.message, { sticky: true });
  }
}

async function startLiveLoginInChat(incidentId = '', profileKey = 'room1', tab = 'muse') {
  try {
    toast('Đang mở màn hình đăng nhập trực tiếp của Máy Chủ ngay trong ô chat...');
    const res = await api('live-login/start', { incidentId, profileKey, tab });
    liveLoginState.open = true;
    liveLoginState.incidentId = incidentId || '';
    liveLoginState.profileKey = profileKey || 'room1';
    liveLoginState.width = Number(res.width || 1120);
    liveLoginState.height = Number(res.height || 700);
    liveLoginState.activeTab = res.activeTab || tab;
    liveLoginState.fbLogged = Boolean(res.fbLogged);
    liveLoginState.museLogged = Boolean(res.museLogged);
    liveLoginState.statusMsg = res.statusMsg || 'Bấm trực tiếp lên khung hình để đăng nhập trên Máy Chủ.';
    clearInterval(liveLoginState._timer);
    liveLoginState._timer = setInterval(pollLiveLoginFrame, 550);
    _lastZaloStreamSig = '';
    renderZaloWorkspace({ preserveComposer: true });
    setTimeout(pollLiveLoginFrame, 150);
  } catch (err) {
    toast(err.message, { sticky: true });
  }
}

async function stopLiveLoginInChat(retryIncident = false) {
  clearInterval(liveLoginState._timer);
  liveLoginState._timer = null;
  const incId = liveLoginState.incidentId;
  const wasMuseRemote = String(incId || '').startsWith('muse_acc_');
  liveLoginState.open = false;
  liveLoginState.incidentId = '';
  liveLoginState.accountName = '';
  if (liveLoginState._blobUrl) {
    URL.revokeObjectURL(liveLoginState._blobUrl);
    liveLoginState._blobUrl = '';
  }
  _lastZaloStreamSig = '';
  renderZaloWorkspace({ preserveComposer: true });
  if (wasMuseRemote && drawerState.open && drawerState.mode === 'muse_accounts') renderDrawer();
  try {
    const res = await api('live-login/stop', { incidentId: incId, retryIncident: wasMuseRemote ? false : retryIncident });
    toast(
      wasMuseRemote
        ? 'Đã lưu phiên tài khoản Muse và đóng màn hình điều khiển từ xa!'
        : res.retryMessage || (retryIncident ? 'Đã lưu phiên đăng nhập và kích hoạt chạy lại ngay!' : 'Đã đóng màn hình đăng nhập trực tiếp.')
    );
    if (wasMuseRemote && drawerState.open && drawerState.mode === 'muse_accounts') {
      api('muse/accounts', null, 'GET')
        .then((mRes) => {
          window._museAccountsCache = mRes;
          if (drawerState.open && drawerState.mode === 'muse_accounts') {
      renderDrawer();
      const db = $('#drawerBody');
      if (db) db.scrollTop = 0;
      $('#liveLoginPanel')?.scrollIntoView({ behavior: 'smooth', block: 'start' });
    }
        })
        .catch(() => {});
    }
    await sync({ background: true });
  } catch (err) {
    toast(err.message, { sticky: true });
  }
}

function renderLiveLoginBoxHtml(incId, opts = {}) {
  if (!liveLoginState.open || liveLoginState.incidentId !== incId) return '';
  const isMuseAcc = opts.mode === 'muse_account' || String(incId || '').startsWith('muse_acc_');
  const titleBadge = isMuseAcc
    ? `<strong style="font-size:12.5px;color:#86efac">🖥️ Đang điều khiển: ${esc(liveLoginState.accountName || opts.label || 'Muse')}</strong>`
    : '';
  return `<div class="live-login-panel" id="liveLoginPanel">
    <div class="live-login-head">
      <div style="display:flex;align-items:center;gap:5px;flex-wrap:wrap">
        ${titleBadge}
        <button type="button" class="${liveLoginState.activeTab === 'muse' ? 'primary' : ''}" style="padding:3px 8px;font-size:11.5px" data-ll-tab="muse">Tab Muse AI</button>
        <button type="button" class="${liveLoginState.activeTab === 'facebook' ? 'primary' : ''}" style="padding:3px 8px;font-size:11.5px" data-ll-tab="facebook">Tab Facebook</button>
        <span id="liveLoginMusePill" class="s4-toggle-pill ${liveLoginState.museLogged ? 'is-ok' : ''}">Muse: ${liveLoginState.museLogged ? '✓ Đã vào' : '⏳ Chờ đăng nhập'}</span>
        <span id="liveLoginFbPill" class="s4-toggle-pill ${liveLoginState.fbLogged ? 'is-ok' : ''}">Facebook: ${liveLoginState.fbLogged ? '✓ Đã vào' : '⏳ Chờ đăng nhập'}</span>
      </div>
      <div style="display:flex;align-items:center;gap:5px;flex-wrap:wrap">
        ${isMuseAcc ? '' : '<button type="button" style="padding:3px 8px;font-size:11.5px" data-ll-autoconnect="1">🤖 AI tự nối Muse</button>'}
        <button type="button" class="primary" style="padding:3px 9px;font-size:11.5px" data-ll-finish="1">${isMuseAcc ? '✓ Xong — Lưu &amp; Đóng' : '✓ Xong — Lưu &amp; Chạy lại'}</button>
        ${isMuseAcc ? '' : '<button type="button" style="padding:3px 7px;font-size:11.5px" data-ll-close="1">Đóng</button>'}
      </div>
    </div>
    <div class="live-login-viewport" id="liveLoginViewport" title="Bấm trực tiếp vào ô cần nhập trên màn hình này">
      <img id="liveLoginImg" class="live-login-img" src="${liveLoginState._blobUrl || ''}" alt="Màn hình đăng nhập trực tiếp trên Máy Chủ">
    </div>
    <div class="live-login-bar">
      <input id="liveLoginTypeInput" type="${liveLoginState.maskInput ? 'password' : 'text'}" placeholder="Bấm vào ô trên ảnh rồi gõ email / mật khẩu / mã xác minh ở đây...">
      <button type="button" style="padding:5px 8px;font-size:11.5px" data-ll-toggle-mask="1" title="Ẩn/hiện chữ khi gõ mật khẩu">${liveLoginState.maskInput ? '👁 Hiện' : '🙈 Ẩn'}</button>
      <button type="button" class="primary" style="padding:5px 10px;font-size:11.5px" data-ll-send-text="1">Gửi chữ</button>
      <button type="button" style="padding:5px 9px;font-size:11.5px" data-ll-send-enter="1">Gửi &amp; Enter</button>
      <button type="button" style="padding:5px 8px;font-size:11.5px" data-ll-key="Backspace">⌫</button>
      <button type="button" style="padding:5px 8px;font-size:11.5px" data-ll-key="Tab">Tab</button>
    </div>
  </div>`;
}

function renderInlineZaloActionCard(card) {
  if (!card) return '';
  if (card.kind === 'incident_card' && card.incidentId) {
    const live = incidents.find((x) => x.id === card.incidentId) || card;
    const st = live.status || 'awaiting_human';
    const cls =
      st === 'awaiting_human'
        ? 'is-awaiting'
        : st === 'auto_healing'
          ? 'is-healing'
          : st === 'resolved'
            ? 'is-resolved'
            : 'is-dismissed';
    const stLabel =
      st === 'awaiting_human'
        ? '🔔 Cần Sếp xác nhận'
        : st === 'auto_healing'
          ? '⚙️ AI đang tự xử lý…'
          : st === 'resolved'
            ? '✅ Đã xử lý xong'
            : '⏹ Đã tạm dừng';
    const isViewer = (window.halichiHumanRole || 'local_console') === 'viewer';
    const acts = st === 'awaiting_human' && Array.isArray(live.actions) ? live.actions : [];
    const srcShort = STAFF_DIRECTORY[live.sourceStaff]?.short || live.sourceName || 'Nhân sự';
    const asgShort = STAFF_DIRECTORY[live.assignedStaff]?.short || live.assignedName || 'Khang KT';
    const probTxt = humanizeIncidentText(live.problem || card.problem || '');
    const causeTxt = humanizeIncidentText(live.rootCause || card.rootCause || '', true);
    const solTxt = humanizeIncidentText(live.proposedSolution || card.proposedSolution || '');
    const incId = String(live.id || card.incidentId || '');

    return `<div class="zalo-inc-card ${cls}">
      <div class="inc-card-head">
        <span class="inc-status-pill ${cls}">${stLabel}</span>
        <span class="inc-route-tag">${esc(srcShort)} → ${esc(asgShort)}</span>
      </div>
      <div class="inc-summary-list">
        <div><b>1. Xác định vấn đề:</b> ${esc(probTxt)}</div>
        <div><b>2. Nguyên nhân:</b> ${esc(causeTxt)}</div>
        <div><b>3. Giải pháp:</b> ${esc(solTxt)}</div>
      </div>
      ${
        acts.length
          ? `<div class="action-row" style="margin-top:4px;flex-wrap:wrap;gap:6px">
              ${acts
                .map((a) => {
                  const isLoginAct = a.id === 'open_live_login' || a.id === 'open_muse_chrome';
                  const lbl = a.id === 'open_muse_chrome' ? '🔐 Đăng nhập ngay tại đây' : a.label;
                  const btnCls = a.style === 'primary' ? 'primary' : a.style === 'danger' ? 'danger' : '';
                  return `<button type="button" class="${btnCls}" style="padding:6px 11px;font-size:12px" data-inc-id="${esc(incId)}" data-inc-act="${esc(isLoginAct ? 'open_live_login' : a.id)}" ${isViewer ? 'disabled' : ''}>${esc(lbl)}</button>`;
                })
                .join('')}
            </div>`
          : ''
      }
      ${renderLiveLoginBoxHtml(incId)}
    </div>`;
  }
  if (card.kind === 'script_review_card' && card.recordId) {
    const liveRec = cleanFilmRecords().find((r) => r.id === card.recordId);
    const title = cleanIdeaTitle(liveRec?.title || card.title || 'Tập phim mới');
    const page = liveRec?.page || card.page || '';
    const isWait = liveRec ? needsScriptApproval(liveRec) : true;
    const isDone = liveRec && (liveRec.scriptApproved || Number(liveRec.stage) >= 3);
    const canApprove = (window.halichiHumanRole || 'local_console') !== 'viewer';
    const preview = String(card.scriptPreview || '').trim() || String(liveRec?.script || '').split('\n').slice(0, 4).join('\n');
    return `<div class="zalo-action-card ${isWait ? 'needs-gate' : ''}" style="${isWait ? 'border-color:rgba(245,158,11,0.65)' : 'border-color:rgba(16,185,129,0.5)'}" data-card-rec="${esc(card.recordId)}">
      <div style="display:flex;justify-content:space-between;align-items:center;gap:6px;font-size:11.5px">
        <strong style="color:#94a3b8">${esc(page || 'Tổ Sản Xuất')}</strong>
        <span class="s4-status-pill ${isWait ? 'is-unpub' : 'is-pub'}">${isWait ? '📝 Chờ Sếp duyệt kịch bản' : isDone ? '✓ Đã duyệt · Đang sản xuất' : 'Đang xử lý'}</span>
      </div>
      <div style="font-weight:700;font-size:13.5px">${esc(title)}</div>
      ${preview ? `<div style="font-size:12px;color:#cbd5e1;white-space:pre-line;line-height:1.5;background:rgba(15,23,42,0.55);padding:8px 10px;border-radius:8px;border-left:3px solid rgba(245,158,11,0.55)">${esc(preview)}</div>` : ''}
      <div class="action-row" style="margin-top:4px;flex-wrap:wrap;gap:6px">
        ${isWait ? `<button type="button" class="primary" style="padding:5px 11px;font-size:12px" data-s2-approve-chat="${esc(card.recordId)}" ${canApprove ? '' : 'disabled'}>✓ Duyệt kịch bản &amp; Sản xuất ngay</button>` : ''}
        <button type="button" style="padding:5px 10px;font-size:12px" data-open-record="${esc(card.recordId)}">${isWait ? 'Xem & Sửa kịch bản' : 'Xem tiến độ'}</button>
      </div>
    </div>`;
  }
  if (!card.recordId) return '';
  const liveRec = cleanFilmRecords().find((r) => r.id === card.recordId);
  const stg = liveRec ? Number(liveRec.stage || 0) : Number(card.stage || 0);
  const sub = liveRec ? effectiveSubstep(liveRec) : Number(card.substep || 0);
  const title = cleanIdeaTitle(liveRec?.title || card.title || card.recordId);
  const page = liveRec?.page || card.page || '';
  const draftUrl = safeUrl(liveRec?.draft || card.draft || '');
  const hasMp4 = draftUrl && draftUrl !== '#' && (/\.mp4(\?|$)/i.test(draftUrl) || draftUrl.includes('/video-chinh.mp4'));
  const waitingGate = liveRec ? needsHumanApproval(liveRec) : Boolean(card.needsApproval);
  const canApproveHere =
    (stg === 1 && checkPermission('ceo')) ||
    (stg === 3 && checkPermission('reviewer')) ||
    (stg === 6 && !liveRec?.decision && checkPermission('ceo'));

  const approveLbl = stg === 1 ? 'Duyệt vào xưởng ✓' : stg === 3 ? 'Duyệt cho đăng ✓' : 'Duyệt ngay ✓';
  const showSummary = card.summary && !card.aiReviewText;

  return `<div class="zalo-action-card ${waitingGate ? 'needs-gate' : ''}" data-card-rec="${esc(card.recordId)}">
    <div style="display:flex;justify-content:space-between;align-items:center;gap:6px;font-size:11.5px">
      <strong style="color:#94a3b8">${esc(page || 'Ý tưởng phim')}</strong>
      <span class="badge ${waitingGate ? 'gate' : 'vn'}">${esc(liveRec?.decision ? 'Đã chốt: ' + liveRec.decision : waitingGate ? 'Chờ Sếp chốt' : 'Đã chuyển bước tiếp')}</span>
    </div>
    <div style="font-weight:700;font-size:13px">${esc(title)}</div>
    ${showSummary ? `<div style="font-size:12px;color:var(--text-muted);white-space:pre-wrap">${esc(cleanHumanChatText(card.summary).slice(0, 220))}</div>` : ''}
    ${hasMp4 ? `<video controls playsinline preload="metadata" src="${esc(draftUrl)}"></video>` : ''}
    <div class="action-row" style="margin-top:4px;flex-wrap:wrap;gap:6px">
      ${
        waitingGate && stg in { 1: 1, 3: 1 }
          ? `<button type="button" class="gate-cta" style="padding:5px 10px;font-size:12px" data-zalo-quick-approve="${esc(card.recordId)}" ${canApproveHere ? '' : 'disabled'}>${approveLbl}</button>`
          : ''
      }
      ${
        waitingGate && stg === 1
          ? `<button type="button" class="danger" style="padding:5px 10px;font-size:12px" data-zalo-quick-reject="${esc(card.recordId)}" ${canApproveHere ? '' : 'disabled'}>Loại bỏ</button>`
          : ''
      }
      ${
        waitingGate && stg === 3
          ? `<button type="button" class="danger" style="padding:5px 10px;font-size:12px" data-zalo-quick-return="${esc(card.recordId)}" ${canApproveHere ? '' : 'disabled'}>Trả sửa</button>`
          : ''
      }
      ${
        waitingGate && stg === 6
          ? `<button type="button" class="gate-cta" style="padding:5px 9px;font-size:11.5px" data-zalo-dec72h="${esc(card.recordId)}" data-dec-val="Làm tiếp" ${canApproveHere ? '' : 'disabled'}>Làm tiếp Tập sau</button>
             <button type="button" style="padding:5px 9px;font-size:11.5px" data-zalo-dec72h="${esc(card.recordId)}" data-dec-val="Đổi góc" ${canApproveHere ? '' : 'disabled'}>Đổi góc</button>
             <button type="button" class="danger" style="padding:5px 9px;font-size:11.5px" data-zalo-dec72h="${esc(card.recordId)}" data-dec-val="Dừng" ${canApproveHere ? '' : 'disabled'}>Dừng</button>`
          : ''
      }
      ${
        stg === 2
          ? `<button type="button" class="primary" style="padding:5px 10px;font-size:12px" data-rq-enqueue="${esc(card.recordId)}" data-rq-fallback="1" ${canControlRenderQueue() ? '' : 'disabled'}>Sản xuất Video</button>`
          : ''
      }
      <button type="button" style="padding:5px 10px;font-size:12px" data-open-record="${esc(card.recordId)}">Chi tiết</button>
    </div>
  </div>`;
}

function inferReplyingStaffForChannel(chKey, txt) {
  const low = String(txt || '').toLowerCase();
  if (low.includes('@khang') || chKey === '6' || chKey === 'dm:khang' || /máy chủ|hồ sơ muse|lỗi|sự cố/.test(low)) {
    return { key: 'khang', name: 'Khang Kỹ Thuật' };
  }
  if (chKey.startsWith('dm:')) {
    const sk = chKey.slice(3);
    const info = STAFF_DIRECTORY[sk];
    if (info) return { key: sk, name: info.name };
  }
  for (const [k, info] of Object.entries(STAFF_DIRECTORY)) {
    if (low.includes('@' + k) || low.includes('@' + String(info.short || '').toLowerCase().split(' ')[0])) {
      return { key: k, name: info.name };
    }
  }
  const byRoom = {
    '1': { key: 'minh', name: 'Minh Xu hướng Việt' },
    '2': { key: 'hanh', name: 'Hạnh Biên kịch Việt' },
    '3': { key: 'an', name: 'An Kiểm duyệt Kỹ thuật' },
    '4': { key: 'thuy', name: 'Thủy Page Việt' },
    '5': { key: 'thao', name: 'Thảo Số liệu' },
    '6': { key: 'khang', name: 'Khang Kỹ Thuật' },
  };
  return byRoom[String(chKey)] || { key: 'linh', name: 'Trợ lý Điều phối AI' };
}

function renderZaloTypingIndicatorHtml(chKey) {
  if (!zaloTypingState.active || zaloTypingState.channel !== chKey) return '';
  const avCode = makeInitials(STAFF_DIRECTORY[zaloTypingState.staffKey]?.short || zaloTypingState.staffName || 'AI');
  const avCls = zaloTypingState.staffKey === 'khang' ? 'tech' : '';
  return `<div class="zalo-bubble-row is-ai" id="zaloTypingRow">
    <span class="zalo-avatar ${avCls}">${esc(avCode)}</span>
    <div class="zalo-typing-bubble">
      <strong style="color:#e2e8f0">${esc(zaloTypingState.staffName || 'Nhân sự AI')}</strong>
      <span>đang suy nghĩ và gõ</span>
      <span class="zalo-typing-dots" aria-hidden="true"><i></i><i></i><i></i></span>
    </div>
  </div>`;
}

function renderZaloWorkspace(opts = {}) {
  const sidebarEl = $('#zaloSidebar');
  const chatPaneEl = $('#zaloChatPane');
  const pinPaneEl = $('#zaloPinPane');
  if (!sidebarEl || !chatPaneEl || !pinPaneEl) return;

  const allFilms = cleanFilmRecords();
  const urgentFilms = allFilms.filter(needsHumanApproval);
  const runningFilms = allFilms
    .filter((r) => !isCompletedFilm(r) && !needsHumanApproval(r) && !isHiddenInProductionStation(r))
    .sort((a, b) => {
      const a2 = Number(a.stage) === 2;
      const b2 = Number(b.stage) === 2;
      if (a2 && b2) return compareStation2Records(a, b);
      if (a2 !== b2) return a2 ? -1 : 1;
      return 0;
    });

  // 1. Left Column: Zalo Contact & Group Directory (incidents route ONLY to Room 6 · Khang KT)
  const incForChan = (chKey) => {
    if (chKey !== '6') return { awaiting: 0, healing: 0, resolved: 0 };
    return {
      awaiting: incidents.filter((x) => x.status === 'awaiting_human').length,
      healing: incidents.filter((x) => x.status === 'auto_healing').length,
      resolved: incidents.filter((x) => x.status === 'resolved').length,
    };
  };

  const sortedGroups = [...ZALO_GROUP_CHANNELS].sort((a, b) => {
    if (a.isHq) return -1;
    if (b.isHq) return 1;
    const ia = incForChan(a.key);
    const ib = incForChan(b.key);
    return (ib.awaiting * 10 + ib.healing) - (ia.awaiting * 10 + ia.healing);
  });

  const groupBtns = sortedGroups.map((g) => {
    const msgs = roomChats[g.key] || [];
    const last = msgs[msgs.length - 1];
    const lastTxt = last
      ? /^\s*\[BÁO CÁO SỰ CỐ/i.test(String(last.text || ''))
        ? 'Cần Sếp xác nhận hướng xử lý sự cố'
        : humanizeStaffChatText(cleanHumanChatText(last.text))
      : '';
    const preview = last ? `${last.by}: ${lastTxt}` : g.sub;
    const incSt = incForChan(g.key);
    const statusCls = incSt.awaiting > 0 ? 'has-inc-awaiting' : incSt.healing > 0 ? 'has-inc-healing' : '';
    const roomGateCnt = ['1', '2', '3', '5'].includes(g.key)
      ? urgentFilms.filter((r) => chatRoomForRecord(r) === g.key).length
      : 0;
    const incBadge =
      incSt.awaiting > 0
        ? `<span class="inc-badge-red" title="Có ${incSt.awaiting} sự cố chờ Sếp xác nhận">${incSt.awaiting}</span>`
        : incSt.healing > 0
          ? `<span class="inc-dot-amber" title="AI đang tự hội ý & sơ cứu nội bộ"></span>`
          : roomGateCnt > 0
            ? `<span class="seg-badge urgent" title="Có ${roomGateCnt} hồ sơ chờ Sếp xem nhận xét & duyệt tại nhóm này">${roomGateCnt}</span>`
            : incSt.resolved > 0
              ? `<span class="inc-badge-green" title="Đã tự khắc phục sự cố">✓</span>`
              : '';
    return `<button type="button" class="zalo-chan-btn ${activeZaloChannel === g.key ? 'active' : ''} ${statusCls}" data-zalo-chan="${esc(g.key)}">
      <span class="zalo-avatar ${g.isHq ? 'hq' : g.isTech ? 'tech' : ''}">${esc(g.code)}</span>
      <span class="zalo-chan-meta">
        <strong>${esc(g.title)}</strong>
        <small>${esc(preview)}</small>
      </span>
      ${incBadge}
    </button>`;
  }).join('');

  const dmBtns = Object.values(STAFF_DIRECTORY)
    .map((stf) => {
      const chKey = `dm:${stf.key}`;
      const holdingCnt = staffHoldingRecords(stf.key).length;
      const msgs = roomChats[chKey] || [];
      const last = msgs[msgs.length - 1];
      return `<button type="button" class="zalo-chan-btn ${activeZaloChannel === chKey ? 'active' : ''}" data-zalo-chan="${esc(chKey)}">
        <span class="zalo-avatar">${esc(makeInitials(stf.short))}</span>
        <span class="zalo-chan-meta">
          <strong>${esc(stf.name)}</strong>
          <small>${esc(last ? last.text : stf.role)}</small>
        </span>
        ${holdingCnt > 0 ? `<span class="seg-badge">${holdingCnt}</span>` : ''}
      </button>`;
    })
    .join('');

  sidebarEl.innerHTML = `
    <div class="zalo-sec-label">Nhóm Điều Hành Chung &amp; Tổ</div>
    ${groupBtns}
    <div class="zalo-sec-label">Nhắn Riêng 1-1 Với Nhân Sự AI</div>
    ${dmBtns}
  `;

  // 2. Right Column: Pinned Live Radar + Active Incidents + Waiting Approvals + Active Studio Runs
  const radarPinHtml =
    radarLiveScan && radarLiveScan.running
      ? `<div class="pin-group" style="border-color:rgba(56,189,248,0.6);background:rgba(14,165,233,0.08)">
          <div class="pin-group-head">
            <span>📡 Đang Quét Radar (${Number(radarLiveScan.pct || 0)}%)</span>
            <button type="button" class="link-btn" style="font-size:11px" data-open-radar="${esc(radarLiveScan.market || 'vn')}">Xem trực tiếp →</button>
          </div>
          <div style="height:5px;border-radius:99px;background:rgba(15,23,42,0.7);overflow:hidden;margin:4px 0 6px">
            <div style="height:100%;width:${Number(radarLiveScan.pct || 0)}%;background:#38bdf8;transition:width 0.3s ease"></div>
          </div>
          <div style="font-size:11.5px;color:#cbd5e1;line-height:1.4">${esc(radarLiveScan.step || 'Đang xử lý trên Máy Chủ...')}</div>
        </div>`
      : '';
  const activeIncidents = incidents.filter((x) => x.status === 'awaiting_human' || x.status === 'auto_healing');
  const incPinHtml = activeIncidents.length
    ? `<div class="pin-group urgent" style="border-color:rgba(239,68,68,0.55)">
        <div class="pin-group-head">
          <span>🚨 Sự Cố Tự Cứu / Chờ Chốt (${activeIncidents.length})</span>
        </div>
        ${activeIncidents
          .slice(0, 6)
          .map((inc) => {
            const isWait = inc.status === 'awaiting_human';
            return `<button type="button" class="mini-list-row" style="width:100%;text-align:left;flex-direction:column;align-items:flex-start;gap:4px" data-jump-inc-chan="6">
              <div style="width:100%;display:flex;justify-content:space-between;align-items:center;font-size:11px">
                <strong>${esc(inc.id)} · ${esc(inc.assignedName || 'Khang KT')}</strong>
                <span class="inc-status-pill ${isWait ? 'is-awaiting' : 'is-healing'}">${isWait ? 'Chờ chốt' : 'Đang tự cứu'}</span>
              </div>
              <small style="color:#cbd5e1;font-size:11.5px;line-height:1.35">${esc(inc.problem || '')}</small>
            </button>`;
          })
          .join('')}
      </div>`
    : '';

  pinPaneEl.innerHTML = `
    ${radarPinHtml}
    ${incPinHtml}
    <div class="pin-group ${urgentFilms.length ? 'urgent' : ''}">
      <div class="pin-group-head">
        <span>Cần Sếp Duyệt (${urgentFilms.length})</span>
        <button type="button" class="link-btn" style="font-size:11.5px" data-main-view="board">Xem Bảng 5 Trạm →</button>
      </div>
      ${
        urgentFilms.length
          ? urgentFilms
              .slice(0, 8)
              .map(
                (r) => `<div class="mini-list-row" style="align-items:flex-start;flex-direction:column;gap:5px">
                  <div style="width:100%;display:flex;justify-content:space-between;font-size:11px;color:var(--text-muted)">
                    <span>${esc(r.page || STATIONS[stationIndexForRecord(r)].stepLabel)}</span>
                    <span class="badge gate">Chờ chốt</span>
                  </div>
                  <strong style="font-size:12.5px">${esc(cleanIdeaTitle(r.title))}</strong>
                  <div class="action-row" style="width:100%;flex-wrap:wrap">
                    <button type="button" class="primary" style="padding:4px 8px;font-size:11.5px" data-jump-record-chat="${esc(r.id)}">Đọc nhận xét &amp; Duyệt →</button>
                    <button type="button" style="padding:4px 8px;font-size:11.5px" data-open-record="${esc(r.id)}">Chi tiết</button>
                  </div>
                </div>`
              )
              .join('')
          : '<div style="font-size:12px;color:var(--text-dim);padding:6px 2px">Không có tập phim nào đang kẹt chờ duyệt.</div>'
      }
    </div>

    <div class="pin-group">
      <div class="pin-group-head">
        <span>Đang Chạy Trong Xưởng (${runningFilms.length})</span>
      </div>
      ${
        runningFilms.length
          ? runningFilms
              .slice(0, 10)
              .map((r) => {
                const stI = stationIndexForRecord(r);
                const stepMeta = FLOW_STEP_META[stI] || FLOW_STEP_META[0];
                const pctTag =
                  Number(r.stage) === 2 && Number(r.autoJobPct || 0) > 0 && r.autoJobStatus === 'running'
                    ? ` (${Number(r.autoJobPct)}%)`
                    : '';
                return `<button type="button" class="mini-list-row" style="width:100%;text-align:left" data-open-record="${esc(r.id)}">
                  <div style="min-width:0;flex:1">
                    <strong style="display:block;font-size:12.5px;white-space:nowrap;overflow:hidden;text-overflow:ellipsis">${esc(r.title)}</strong>
                    <small style="color:var(--text-muted);font-size:11px">Bước ${stI + 1}/5 · ${esc(stepMeta.short)}${esc(pctTag)} · ${esc(ownerDisplayName(r))}</small>
                  </div>
                  <span style="font-size:11.5px;color:var(--accent-emerald-bright)">Mở →</span>
                </button>`;
              })
              .join('')
          : '<div style="font-size:12px;color:var(--text-dim);padding:6px 2px">Xưởng đang rảnh — hãy nhắn giao phim mới ở khung chat.</div>'
      }
    </div>
  `;

  // 3. Center Column: Persistent Header + Stream + Composer (never clobbers active typing/video)
  let headMount = $('#zaloChatHeadMount');
  let streamEl = $('#zaloMsgStream');
  let compMount = $('#zaloComposerMount');
  if (!headMount || !streamEl || !compMount) {
    chatPaneEl.innerHTML = `
      <div id="zaloChatHeadMount" class="zalo-chat-head"></div>
      <div id="zaloMsgStream" class="zalo-msg-stream"></div>
      <div id="zaloComposerMount" class="zalo-composer"></div>
    `;
    headMount = $('#zaloChatHeadMount');
    streamEl = $('#zaloMsgStream');
    compMount = $('#zaloComposerMount');
  }

  const chMeta = resolveChannelMeta(activeZaloChannel);
  headMount.innerHTML = `
    <div>
      <h2>${esc(chMeta.title)}</h2>
      <p>${esc(chMeta.sub)}</p>
    </div>
    <div class="action-row">
      ${chMeta.room === 1 || chMeta.key === 'hq' ? `<button type="button" data-open-radar="vn" ${canOperateRoom(1) ? '' : 'disabled'}>Quét Radar</button>` : ''}
      ${chMeta.room === 4 ? `<button type="button" data-open-s4-profiles="1">🔐 Hồ sơ Via &amp; Muse (${station4Profiles.length})</button>` : ''}
      ${chMeta.staffKey ? `<button type="button" class="primary" data-ai-run-person="${esc(chMeta.staffKey)}" ${canOperateRoom(chMeta.room) ? '' : 'disabled'}>Giao ${esc(STAFF_DIRECTORY[chMeta.staffKey]?.short || 'AI')} chạy việc</button>` : ''}
    </div>
  `;

  const msgs = roomChats[activeZaloChannel] || [];
  const lastMsg = msgs[msgs.length - 1];
  const streamSig = `${activeZaloChannel}:${msgs.length}:${lastMsg?.id || lastMsg?.t || ''}:${zaloTypingState.active ? zaloTypingState.channel + ':' + zaloTypingState.staffKey : ''}:${liveLoginState.open ? liveLoginState.incidentId + ':' + liveLoginState.activeTab + ':' + liveLoginState.maskInput : ''}:${incidents.map((x) => x.id + x.status + (x.dialogueLog?.length || 0)).join(',')}:${allFilms.map((r) => r.id + r.stage + (r.substep || 0) + (r.decision || '')).join(',')}`;
  const inlineVid = streamEl.querySelector('video');
  const videoActive = inlineVid && (!inlineVid.paused || inlineVid.seeking || inlineVid.currentTime > 0);
  const liveTyping = document.activeElement?.id === 'liveLoginTypeInput';

  if (streamSig !== _lastZaloStreamSig && !videoActive && !liveTyping) {
    _lastZaloStreamSig = streamSig;
    if (!msgs.length) {
      streamEl.innerHTML = `<div class="station-empty" style="margin:auto;max-width:460px">
        <strong>${esc(chMeta.title)}</strong>
        <p style="margin-top:6px">Nhắn tự nhiên như Zalo để điều khiển Nhân sự AI trực tuyến.<br>Ví dụ: <code>@Minh lên ý tưởng mẹ chồng giấu di chúc cho page VN Phim Gia Đình</code></p>
      </div>`;
    } else {
      streamEl.innerHTML = msgs
        .map((m) => {
          const isHuman = !m.aiGenerated;
          const avCode = isHuman ? makeInitials(m.by) : makeInitials(STAFF_DIRECTORY[m.staffKey]?.short || m.by);
          const isIncCard = m.actionCard?.kind === 'incident_card';
          const displayTxt =
            isIncCard && /^\s*\[BÁO CÁO SỰ CỐ/i.test(String(m.text || ''))
              ? 'Sếp ơi, em vừa kiểm tra xong — có chỗ này cần Sếp chốt giúp em:'
              : isIncCard
                ? cleanHumanChatText(m.text)
                : humanizeStaffChatText(m.text);
          return `<div class="zalo-bubble-row ${isHuman ? 'is-human' : 'is-ai'}">
            <span class="zalo-avatar ${isHuman ? 'hq' : m.staffKey === 'khang' ? 'tech' : ''}">${esc(avCode)}</span>
            <div class="zalo-bubble">
              <div class="zalo-sender-line">
                <strong>${esc(m.by)}</strong>
                <time>${esc(fmt(m.t))}</time>
              </div>
              <div style="white-space:pre-wrap;word-break:break-word">${esc(displayTxt)}</div>
              ${m.actionCard ? renderInlineZaloActionCard(m.actionCard) : ''}
            </div>
          </div>`;
        })
        .join('') + renderZaloTypingIndicatorHtml(activeZaloChannel);
      streamEl.scrollTop = streamEl.scrollHeight;
    }
  }

  const compKey = `${activeZaloChannel}:${isRootArchitect}:${window.halichiHumanRole || 'local_console'}`;
  if (compKey !== _lastZaloComposerKey || !opts.preserveComposer && document.activeElement?.id !== 'zaloChatInput') {
    _lastZaloComposerKey = compKey;
    const isViewer = (window.halichiHumanRole || 'local_console') === 'viewer';
    const ctoChips = isRootArchitect
      ? `<button type="button" data-zalo-fill="/status" title="Kiểm tra nhanh nhánh Git, Hàng đợi & Bộ nhớ">/status</button>
         <button type="button" data-zalo-fill="/pull" title="Kéo cập nhật code mới từ GitHub & đồng bộ">/pull</button>`
      : '';
    compMount.innerHTML = `
      <div class="zalo-quick-chips">
        <button type="button" data-zalo-fill="@Minh lên ý tưởng  cho page VN Phim Gia Đình">＋ Giao ý tưởng mới</button>
        <button type="button" data-zalo-fill="@Minh ">@Minh VN</button>
        <button type="button" data-zalo-fill="@Vân ">@Vân US</button>
        <button type="button" data-zalo-fill="@Hạnh ">@Hạnh Biên kịch</button>
        <button type="button" data-zalo-fill="@Đức ">@Đức 180°</button>
        <button type="button" data-zalo-fill="@Kiên ">@Kiên Quay AI</button>
        <button type="button" data-zalo-fill="@An ">@An QA</button>
        <button type="button" data-zalo-fill="@Khang ">@Khang Kỹ thuật</button>
        <button type="button" data-zalo-fill="@Hạnh ghi nhớ ">Dạy quy tắc AI</button>
        ${ctoChips}
      </div>
      <form id="zaloSendForm" class="zalo-send-form">
        <input id="zaloChatInput" name="text" aria-label="Nhập tin nhắn điều hành nhân sự AI" value="${esc(zaloDraftText)}" placeholder="Nhắn giao việc, duyệt bài, dạy quy tắc cho Nhân sự AI tại ${esc(chMeta.title)}…" ${isViewer ? 'disabled' : ''} required>
        <button type="submit" class="primary" ${isViewer ? 'disabled' : ''}>Gửi lệnh</button>
      </form>
    `;
  }
}

function renderCardBodyMeta(r, stationIdx) {
  const stg = Number(r.stage || 0);
  const sub = effectiveSubstep(r);

  if (stationIdx === 0) {
    if (stg === 1) {
      return `<div class="fc-page" style="color:#fcd34d;font-weight:600">Chờ Sếp duyệt Concept → Vào xưởng</div>`;
    }
    const stepName = STATIONS[0].substeps[sub] || '1. Săn nguồn';
    return `<div class="fc-page">${esc(stepName)} · ${r.source ? 'Đã gắn nguồn' : 'Chưa gắn nguồn'}</div>`;
  }

  if (stationIdx === 1) {
    const stepName = STATIONS[1].substeps[sub] || '1. Viết kịch bản';
    const bars = [0, 1, 2, 3, 4]
      .map((i) => `<i class="${i < sub ? 'done' : i === sub ? 'cur' : ''}"></i>`)
      .join('');
    const jobSt = String(r.autoJobStatus || 'idle').toLowerCase();
    const pct = Number(r.autoJobPct || 0);
    const rqJobs = window.HalichiBridge?.state?.renderQueue?.jobs || [];
    const matchedJob = rqJobs.find((j) => j.recordId === r.id && ['running', 'queued'].includes(j.status));
    const waitScript = needsScriptApproval(r);
    const statusPill = waitScript
      ? `<div style="margin:2px 0 4px"><span class="s4-status-pill is-unpub">📝 Chờ Sếp duyệt kịch bản</span></div>`
      : jobSt === 'writing_script'
        ? `<div style="margin:2px 0 4px"><span class="s4-status-pill is-unpub">✍️ Biên kịch AI đang viết kịch bản...</span></div>`
        : `<div style="margin:2px 0 4px"><span class="s4-status-pill is-pub">🎬 Đang sản xuất video</span></div>`;
    const renderLine =
      waitScript
        ? ''
        : jobSt === 'running' || matchedJob?.status === 'running'
          ? `<div class="fc-progress-box">
              <div>Đang sản xuất video: <strong>${pct}%</strong></div>
              <div class="fc-bar-track"><div class="fc-bar-fill" style="width:${Math.max(5, Math.min(100, pct))}%"></div></div>
            </div>`
          : jobSt === 'queued' || matchedJob?.status === 'queued'
            ? `<div class="fc-progress-box">Đang xếp hàng chờ sản xuất${matchedJob?.position ? ` (#${matchedJob.position})` : ''}</div>`
            : '';
    return `${statusPill}
      <div class="fc-page">Khâu ${sub + 1}/5 · ${esc(stepName)}</div>
      <div class="step-meter-5" aria-hidden="true">${bars}</div>
      ${renderLine}`;
  }

  if (stationIdx === 2) {
    if (sub >= 3) {
      return `<div class="fc-page" style="color:#fcd34d;font-weight:600">AI đã đạt chuẩn · Chờ Người xem MP4 &amp; chốt</div>`;
    }
    return `<div class="fc-page">An &amp; Linh Cute AI đang đo kỹ thuật / BKT</div>`;
  }

  if (stationIdx === 3) {
    const pub = isPublishedVideo(r);
    const prof = findStation4ProfileForPage(r.page, r.pageSlug);
    const timeLine = pub
      ? r.actual
        ? `Đã đăng lúc: ${fmt(r.actual)}`
        : 'Đã xác nhận đăng lên Page'
      : r.scheduled
        ? `Giờ hẹn đăng: ${fmt(r.scheduled)}`
        : 'Chưa hẹn giờ đăng';
    const profLine = prof
      ? `<div class="fc-page" style="color:#93c5fd">🔐 ${esc(prof.viaName)} · Muse: ${esc(prof.museAccount)}</div>`
      : '';
    return `<div style="display:flex;align-items:center;gap:6px;flex-wrap:wrap;margin:2px 0 4px">
        <span class="s4-status-pill ${pub ? 'is-pub' : 'is-unpub'}">${pub ? '✓ Đã đăng' : '⏳ Chưa đăng'}</span>
      </div>
      <div class="fc-page">${esc(timeLine)}</div>
      ${profLine}`;
  }

  if (stg === 6 && r.decision) {
    return `<div class="fc-page">Đã chốt 72h: <strong>${esc(r.decision)}</strong></div>`;
  }
  if (stg === 6) {
    return `<div class="fc-page" style="color:#fcd34d;font-weight:600">72h: ${esc(r.v72 ?? '—')} lượt xem · Chờ chốt mở Series</div>`;
  }
  return `<div class="fc-page">24h: ${esc(r.v24 ?? 'chờ đo')} · 72h: ${esc(r.v72 ?? 'chờ đo')}</div>`;
}

function renderFilmCard(r, stationIdx) {
  const isSelected = drawerState.open && drawerState.mode === 'record' && drawerState.recordId === r.id;
  const humanWait = needsHumanApproval(r);
  const isScriptWait = stationIdx === 1 && needsScriptApproval(r);
  const isProducing = stationIdx === 1 && !isScriptWait && isProducingInStation2(r);
  const s2ToneCls = isScriptWait ? 'is-script-wait' : isProducing ? 'is-producing' : '';
  const isUs = r.market === 'Nước ngoài';
  const ctaTxt = isScriptWait ? 'Duyệt kịch bản →' : humanWait ? 'Vào Chat duyệt →' : isCompletedFilm(r) ? 'Xem lại' : 'Chi tiết →';

  if (humanWait) {
    return `<div class="film-card needs-human ${s2ToneCls} ${r.returned ? 'is-returned' : ''} ${isSelected ? 'is-selected' : ''}" data-jump-record-chat="${esc(r.id)}" role="button" tabindex="0" style="cursor:pointer">
      <div class="fc-top">
        <span>${esc(r.page || (isUs ? 'Phim Mỹ' : 'Phim Việt'))}</span>
        <span class="fc-badges">
          ${r.returned ? '<span class="badge ret">Trả sửa</span>' : ''}
          <span class="badge gate">${isScriptWait ? 'Duyệt kịch bản' : 'Chờ duyệt'}</span>
          <span class="badge ${isUs ? 'us' : 'vn'}">${isUs ? 'US' : 'VN'}</span>
        </span>
      </div>
      <div class="fc-title">${esc(cleanIdeaTitle(r.title || 'Tập phim chưa đặt tên'))}</div>
      ${renderCardBodyMeta(r, stationIdx)}
      <div class="fc-foot" style="gap:6px">
        <span class="fc-owner">${esc(ownerDisplayName(r))}</span>
        <span style="display:inline-flex;align-items:center;gap:5px">
          <button type="button" data-open-record="${esc(r.id)}" style="padding:2px 7px;font-size:11px;border-radius:6px">Chi tiết</button>
          <span class="fc-cta-pill">${ctaTxt}</span>
        </span>
      </div>
    </div>`;
  }

  return `<button type="button" class="film-card ${s2ToneCls} ${r.returned ? 'is-returned' : ''} ${isSelected ? 'is-selected' : ''}" data-open-record="${esc(r.id)}">
    <div class="fc-top">
      <span>${esc(r.page || (isUs ? 'Phim Mỹ' : 'Phim Việt'))}</span>
      <span class="fc-badges">
        ${r.returned ? '<span class="badge ret">Trả sửa</span>' : ''}
        ${isCompletedFilm(r) ? '<span class="badge done">Hoàn tất</span>' : ''}
        <span class="badge ${isUs ? 'us' : 'vn'}">${isUs ? 'US' : 'VN'}</span>
      </span>
    </div>
    <div class="fc-title">${esc(cleanIdeaTitle(r.title || 'Tập phim chưa đặt tên'))}</div>
    ${renderCardBodyMeta(r, stationIdx)}
    <div class="fc-foot">
      <span class="fc-owner">${esc(ownerDisplayName(r))}</span>
      <span class="fc-cta-pill">${ctaTxt}</span>
    </div>
  </button>`;
}

function renderPipelineBoard() {
  const boardEl = $('#pipelineBoard');
  if (!boardEl) return;
  const visible = filteredBoardRecords();

  boardEl.innerHTML = STATIONS.map((st) => {
    let colRecs = [];
    let s4FilterHtml = '';
    if (st.idx === 3) {
      const unpubRecs = visible.filter((r) => Number(r.stage) === 4 && !isPublishedVideo(r));
      const pubRecs = visible.filter((r) => (Number(r.stage) === 4 && isPublishedVideo(r)) || Number(r.stage) >= 5);
      if (station4Filter === 'unpublished') colRecs = unpubRecs;
      else if (station4Filter === 'published') colRecs = pubRecs;
      else colRecs = [...unpubRecs, ...pubRecs];
      s4FilterHtml = `<div class="s4-filter-tabs">
        <button type="button" class="s4-tab-btn ${station4Filter === 'all' ? 'active' : ''}" data-s4-filter="all">Tất cả (${unpubRecs.length + pubRecs.length})</button>
        <button type="button" class="s4-tab-btn is-unpub ${station4Filter === 'unpublished' ? 'active' : ''}" data-s4-filter="unpublished">Chưa đăng (${unpubRecs.length})</button>
        <button type="button" class="s4-tab-btn is-pub ${station4Filter === 'published' ? 'active' : ''}" data-s4-filter="published">Đã đăng (${pubRecs.length})</button>
      </div>`;
    } else {
      colRecs = visible.filter((r) => {
        if (stationIndexForRecord(r) !== st.idx) return false;
        if (st.idx === 1 && pipeFilter !== 'done' && isHiddenInProductionStation(r)) return false;
        return true;
      });
      if (st.idx === 1) {
        colRecs = colRecs.slice().sort(compareStation2Records);
      }
    }
    const urgentCnt = colRecs.filter(needsHumanApproval).length;

    const chipsHtml = st.staffKeys
      .map((sk) => {
        const info = STAFF_DIRECTORY[sk];
        const holding = staffHoldingRecords(sk).length;
        const working = holding > 0;
        return `<button type="button" class="ai-chip ${working ? 'working' : ''}" data-staff-key="${esc(sk)}" data-open-staff="${esc(sk)}:${st.room}" title="${esc(info.name)} — ${esc(info.role)} (${working ? holding + ' tập đang xử lý' : 'Đang rảnh'})">
          <i class="ai-chip-dot"></i>
          <span>${esc(info.short)}${working ? ` (${holding})` : ''}</span>
        </button>`;
      })
      .join('');

    const canRunRoom = canOperateRoom(st.room);
    const quickActions =
      st.idx === 0
        ? `<div class="station-quick-bar">
            <button type="button" data-open-radar="vn" ${canRunRoom ? '' : 'disabled'} title="Quét xu hướng Page đối thủ & Hội nhóm">Quét Radar</button>
            <button type="button" data-ai-run-room="1" ${canRunRoom ? '' : 'disabled'}>Gọi AI Trạm 1</button>
          </div>`
        : st.idx === 1
          ? `<div class="station-quick-bar">
              <button type="button" data-open-muse-accounts="1">🎬 Tài khoản Muse</button>
              <button type="button" data-ai-run-room="2" ${canRunRoom ? '' : 'disabled'}>Gọi AI Trạm 2</button>
            </div>`
        : st.idx === 3
          ? `<div class="station-quick-bar">
              <button type="button" class="primary" data-open-s4-profiles="1">🔐 Hồ sơ Via &amp; Muse (${station4Profiles.length})</button>
              <button type="button" data-ai-run-room="4" ${canRunRoom ? '' : 'disabled'}>Gọi AI Trạm 4</button>
            </div>${s4FilterHtml}`
          : `<div class="station-quick-bar">
              <button type="button" data-ai-run-room="${st.room}" ${canRunRoom ? '' : 'disabled'}>Gọi AI Trạm ${st.idx + 1}</button>
              <button type="button" data-open-staff="${esc(st.staffKeys[0])}:${st.room}">Bộ đàm</button>
            </div>`;

    const cardsHtml = colRecs.length
      ? colRecs.map((r) => renderFilmCard(r, st.idx)).join('')
      : `<div class="station-empty">Chưa có tập phim tại ${esc(st.title)}.</div>`;

    return `<section class="station-col ${st.isHumanGate ? 'is-human-gate' : ''}" data-station="${st.idx}">
      <div class="station-head">
        <div class="station-top-row">
          <span class="station-step-num">${esc(st.stepLabel)}</span>
          <span class="station-count ${urgentCnt > 0 ? 'has-urgent' : ''}">${colRecs.length} tập</span>
        </div>
        <div class="station-title-row">
          <h2 class="station-title">${st.idx + 1}. ${esc(st.title)}</h2>
        </div>
        <p class="station-sub">${esc(st.sub)}</p>
        <div class="station-staff-row">${chipsHtml}</div>
        ${quickActions}
      </div>
      <div class="station-cards">${cardsHtml}</div>
    </section>`;
  }).join('');
}

// ============================================================================
// RIGHT WORKSPACE DRAWER MODES
// ============================================================================
function station4LinkedPageField(fieldName, labelTxt, currentVal = '') {
  const cleanPgs = cleanPagesList();
  const seen = new Set();
  const optList = [];

  // 1. Prioritize pages linked with Station 4 Via & Muse profiles
  (station4Profiles || []).forEach((p) => {
    const nm = String(p.pageName || '').trim();
    if (!nm) return;
    const k = nm.toLocaleLowerCase('vi');
    if (seen.has(k)) return;
    seen.add(k);
    optList.push({
      val: nm,
      label: `${nm} · Via: ${p.viaName} · Muse: ${p.museAccount}`,
    });
  });

  // 2. Include remaining system pages not yet linked in Station 4
  cleanPgs.forEach((pg) => {
    const nm = String(pg.name || '').trim();
    if (!nm) return;
    const k = nm.toLocaleLowerCase('vi');
    if (seen.has(k)) return;
    seen.add(k);
    optList.push({
      val: nm,
      label: `${nm} (chưa gắn Via Trạm 4)`,
    });
  });

  const cur = String(currentVal || '').trim();
  if (cur && !seen.has(cur.toLocaleLowerCase('vi'))) {
    optList.unshift({ val: cur, label: `${cur} (chưa gắn Via Trạm 4)` });
  }
  const effectiveVal = cur || optList[0]?.val || 'VN Phim Gia Đình';

  return `<label class="field-label">
    <span style="display:flex;justify-content:space-between;align-items:center;gap:8px">
      <span>${esc(labelTxt)}</span>
      <button type="button" class="link-btn" style="font-size:11.5px;padding:0" data-open-s4-profiles="1">🔐 Quản lý Page &amp; Via Trạm 4</button>
    </span>
    <select name="${esc(fieldName)}">
      ${optList
        .map((o) => `<option value="${esc(o.val)}" ${sameName(o.val, effectiveVal) ? 'selected' : ''}>${esc(o.label)}</option>`)
        .join('')}
    </select>
  </label>`;
}

function pageDatalistField(fieldName, labelTxt, currentVal = '') {
  const cleanPgs = cleanPagesList();
  const defVal = currentVal || cleanPgs[0]?.name || 'VN Phim Gia Đình';
  const opts = cleanPgs
    .map((pg) => `<option value="${esc(pg.name)}">${esc(pg.market || '')} · ${esc(pg.owner || '')}</option>`)
    .join('');
  return `<label class="field-label">
    <span>${esc(labelTxt)}</span>
    <input name="${esc(fieldName)}" list="studioPagesDatalist" value="${esc(defVal)}" placeholder="VD: VN Phim Gia Đình" required>
  </label>
  <datalist id="studioPagesDatalist">${opts}</datalist>`;
}

function selectKvField(name, labelTxt, pairs, val) {
  return `<label class="field-label">
    <span>${esc(labelTxt)}</span>
    <select name="${esc(name)}">
      ${pairs
        .map(([k, lbl]) => `<option value="${esc(k)}" ${k === val ? 'selected' : ''}>${esc(lbl)}</option>`)
        .join('')}
    </select>
  </label>`;
}

function renderRecordVideoSection(r) {
  const cleanDraft = safeUrl(r.draft);
  const cleanSubs = safeUrl(r.subs);
  const cleanThumb = safeUrl(r.thumb);
  if (!cleanDraft || cleanDraft === '#') return '';
  const isMp4 = /\.mp4(\?|$)/i.test(cleanDraft) || cleanDraft.includes('/video-chinh.mp4');
  if (!isMp4) {
    return `<div class="drawer-section">
      <div class="action-row">
        <a href="${esc(cleanDraft)}" target="_blank" rel="noopener">Mở bản dựng ngoài ↗</a>
        ${cleanSubs && cleanSubs !== '#' ? `<a href="${esc(cleanSubs)}" target="_blank" rel="noopener">Mở phụ đề .SRT ↗</a>` : ''}
      </div>
    </div>`;
  }
  return `<div class="drawer-video-box">
    <div style="display:flex;justify-content:space-between;align-items:center;margin-bottom:8px;font-size:12px">
      <strong>Xem trực tiếp Video thành phẩm</strong>
      <div style="display:flex;gap:10px">
        <a href="${esc(cleanDraft)}" download>Tải MP4</a>
        ${cleanSubs && cleanSubs !== '#' ? `<a href="${esc(cleanSubs)}" target="_blank" rel="noopener">Phụ đề .SRT ↗</a>` : ''}
      </div>
    </div>
    <video controls playsinline preload="metadata" ${cleanThumb && cleanThumb !== '#' ? `poster="${esc(cleanThumb)}"` : ''} src="${esc(cleanDraft)}"></video>
  </div>`;
}

const FLOW_STEP_META = [
  { short: 'Trend & Duyệt', goal: 'Radar săn chủ đề & Sếp chốt ý tưởng trước khi quay', gate: true },
  { short: 'Quay dựng', goal: 'AI tự viết thoại, quay 20 cảnh & ghép nhạc', gate: false },
  { short: 'Duyệt phim', goal: 'Xem video thành phẩm & chốt cho đăng', gate: true },
  { short: 'Đăng Page', goal: 'Lên lịch giờ vàng & đăng lên Facebook', gate: false },
  { short: 'Kết quả 72h', goal: 'Xem lượt xem sau 3 ngày & chốt làm tập tiếp', gate: true },
];

function renderAiGateReviewBox(r, gateNum, runRoomIdx, canRunAi) {
  const rev = r.aiGateReview && Number(r.aiGateReview.gate) === gateNum ? r.aiGateReview : null;
  if (!rev) {
    const labelMap = {
      1: 'Trợ lý Điều phối AI',
      2: 'An QA & Linh Cute BKT',
      3: 'Thảo Số liệu & Trợ lý AI',
    };
    const who = labelMap[gateNum] || 'Nhân sự AI';
    return `<div class="ai-r1-card is-warn">
      <div class="ai-r1-head">
        <span>AI DUYỆT VÒNG 1 · ${esc(who)}</span>
        <span class="ai-r1-badge">Đang chờ chấm vòng 1</span>
      </div>
      <div style="color:var(--text-muted)">Bấm nút bên dưới để <strong>${esc(who)}</strong> tự kiểm tra vòng 1 ngay, hoặc bạn tự xem và bấm chốt trực tiếp.</div>
      <div class="action-row">
        <button type="button" class="primary" data-ai-run-room="${runRoomIdx}" ${canRunAi ? '' : 'disabled'}>Cho ${esc(who)} duyệt vòng 1 ngay</button>
      </div>
    </div>`;
  }

  const isPass = rev.status === 'PASS';
  const checks = Array.isArray(rev.checks) ? rev.checks : [];
  return `<div class="ai-r1-card ${isPass ? '' : 'is-warn'}">
    <div class="ai-r1-head">
      <span>AI DUYỆT VÒNG 1 · ${esc(rev.reviewer || 'Nhân sự AI')}</span>
      <span class="ai-r1-badge">${isPass ? 'Đạt chuẩn vòng 1 ✓' : 'Cần Sếp lưu ý'}</span>
    </div>
    <div style="font-weight:700;color:var(--text-main)">${esc(rev.recommendation || '')}</div>
    ${
      checks.length
        ? `<div class="ai-r1-checks">${checks
            .map(
              (c) =>
                `<div class="ai-r1-row ${c.ok ? '' : 'bad'}"><b>${c.ok ? '✓' : '!'}</b><span><strong>${esc(c.label)}:</strong> ${esc(c.note)}</span></div>`
            )
            .join('')}</div>`
        : ''
    }
    ${rev.memoryTip ? `<div style="font-size:11.5px;color:var(--text-muted)">Bài học AI tự nhớ từ lần trước: ${esc(rev.memoryTip)}</div>` : ''}
  </div>`;
}

function renderRecordFlowStepper(r) {
  const curIdx = stationIndexForRecord(r);
  const doneAll = isCompletedFilm(r);
  const curMeta = FLOW_STEP_META[curIdx] || FLOW_STEP_META[0];
  const stepsHtml = FLOW_STEP_META.map((m, idx) => {
    const isDone = doneAll || idx < curIdx;
    const isCur = !doneAll && idx === curIdx;
    const cls = isDone ? 'done' : isCur ? `current ${m.gate ? 'is-gate' : ''}` : '';
    return `<div class="flow-step ${cls}" title="${esc(m.goal)}"><b>${isDone ? '✓' : idx + 1}</b><span>${esc(m.short)}</span></div>`;
  }).join('');

  return `<div class="flow-stepper-card">
    <div class="flow-stepper-head">
      <strong>${doneAll ? 'Hoàn thành cả 6 bước' : `Đang ở Bước ${curIdx + 1}/6 · ${esc(curMeta.short)}`}</strong>
      <span>${esc(ownerDisplayName(r))}</span>
    </div>
    <div class="flow-stepper">${stepsHtml}</div>
    <div style="font-size:12px;color:var(--text-muted)">Mục tiêu bước này: <strong style="color:var(--text-main)">${esc(curMeta.goal)}</strong></div>
  </div>`;
}

function renderRecordStageControls(r) {
  const stg = Number(r.stage || 0);
  const sub = effectiveSubstep(r);
  const stIdx = stationIndexForRecord(r);
  const station = STATIONS[stIdx];
  const canEditStation = canOperateRoom(station.room);
  const baseProducers = ['Hạnh Biên kịch Việt', 'Khôi Biên kịch Mỹ', 'Đức Đạo diễn 180°', 'Kiên Quay AI'];
  const producers = r.producer && !baseProducers.some((p) => sameName(p, r.producer)) ? [r.producer, ...baseProducers] : baseProducers;

  const substepBar =
    station.substeps.length && !isCompletedFilm(r)
      ? `<div class="substep-pills">
          ${station.substeps
            .map(
              (sLbl, idx) =>
                `<button type="button" class="substep-pill ${idx === sub ? 'active' : idx < sub ? 'done' : ''}" data-set-substep="${esc(r.id)}" data-sval="${idx}" data-sname="${esc(sLbl)}" ${canEditStation ? '' : 'disabled'}>${esc(sLbl)}</button>`
            )
            .join('')}
        </div>`
      : '';

  // Bước 1 (Stage 0: Săn ý tưởng)
  if (stg === 0) {
    const canEdit0 = canOperateRoom(1);
    const canDel0 = isCeoAdmin();
    return `<div class="drawer-section">
      <h3>Chuẩn bị đề bài &amp; 3 kiểu mở màn 3 giây đầu</h3>
      ${substepBar}
      <form id="recordEditForm" data-id="${esc(r.id)}" class="drawer-form" style="display:flex;flex-direction:column;gap:10px">
        <div class="field-grid-2">
          <label class="field-label"><span>Thị trường</span>
            <select name="market">
              <option value="Việt Nam" ${r.market !== 'Nước ngoài' ? 'selected' : ''}>Việt Nam (VN)</option>
              <option value="Nước ngoài" ${r.market === 'Nước ngoài' ? 'selected' : ''}>Mỹ / Ngoại (US)</option>
            </select>
          </label>
          ${pageDatalistField('page', 'Page đích nhận phim', r.page)}
        </div>
        <label class="field-label"><span>Ý tưởng chính &amp; 3 kiểu mở màn 3 giây đầu</span>
          <textarea name="notes" rows="4" placeholder="Mô tả ngắn xung đột chính hoặc để Minh/Vân tự viết...">${esc(r.notes || '')}</textarea>
        </label>
        <details class="drawer-disclosure">
          <summary><span>Tùy chỉnh thêm (Người săn nguồn · Thời lượng · Link tham khảo)</span><span>▾</span></summary>
          <div style="display:flex;flex-direction:column;gap:10px">
            <div class="field-grid-2">
              <label class="field-label"><span>Nhân sự săn ý tưởng</span>
                <input name="researcher" value="${esc(r.researcher || 'Minh Xu hướng Việt')}" required>
              </label>
              ${selectKvField('filmDuration', 'Thời lượng phim', FILM_DURATION_OPTS, r.filmDuration || 'full_20')}
            </div>
            <label class="field-label"><span>Link video / bài tham khảo</span>
              <input type="url" name="source" value="${esc(r.source || '')}" placeholder="https://...">
            </label>
          </div>
        </details>
        <div class="action-row">
          <button type="submit" name="action" value="forward" class="primary" ${canEdit0 ? '' : 'disabled'}>Gửi lên cho Sếp duyệt ý tưởng →</button>
          <button type="submit" name="action" value="save" ${canEdit0 ? '' : 'disabled'}>Lưu nháp</button>
          ${canDel0 ? `<button type="submit" name="action" value="delete" class="danger">Xóa</button>` : ''}
        </div>
      </form>
    </div>`;
  }

  // Bước 2 (Stage 1: Cổng Người #1 — AI duyệt vòng 1 → Sếp chốt vòng cuối)
  if (stg === 1) {
    const canApprove1 = checkPermission('ceo');
    const defaultPage1 = r.page || r.aiGateReview?.suggestedPage || '';
    const defaultProducer1 = r.producer || r.aiGateReview?.suggestedProducer || producers[0] || 'Hạnh Biên kịch Việt';
    return `<div class="drawer-section gate-highlight">
      <h3>Cổng Duyệt #1 · AI Thẩm Định Vòng 1 → Sếp Chốt Ý Tưởng</h3>
      ${renderAiGateReviewBox(r, 1, 0, canApprove1)}
      ${r.notes ? renderStructuredNotesDoc(r.notes) : ''}
      ${!canApprove1 ? `<div class="note-box warn">Bước chốt cuối do <strong>Chủ tịch / Linh CEO / Vũ CTO</strong> bấm duyệt.</div>` : ''}
      <form id="recordEditForm" data-id="${esc(r.id)}" style="display:flex;flex-direction:column;gap:10px">
        <input type="hidden" name="page" value="${esc(defaultPage1)}">
        <input type="hidden" name="producer" value="${esc(defaultProducer1)}">
        <input type="hidden" name="scriptMode" value="${esc(r.scriptMode || 'antigravity_ai')}">
        ${selectKvField('filmDuration', 'Độ dài tập phim', FILM_DURATION_OPTS, r.filmDuration || 'full_20')}
        <label class="field-label"><span>Ghi chú dặn dò cho tổ sản xuất (hoặc lý do nếu trả lại)</span>
          <textarea name="feedback" rows="2" placeholder="VD: Làm căng hơn cảnh mở đầu, không để thoại dài dòng...">${esc(r.feedback || '')}</textarea>
        </label>
        <div class="action-row">
          <button type="submit" name="action" value="forward" class="gate-cta" ${canApprove1 ? '' : 'disabled'}>Duyệt Ý Tưởng &amp; Đưa Vào Sản Xuất →</button>
          <button type="submit" name="action" value="back" ${canApprove1 ? '' : 'disabled'}>Trả lại viết thêm</button>
        </div>
      </form>
    </div>`;
  }

  // Bước 3 (Stage 2: Xưởng Sản Xuất 5 Khâu — Bảng Dây Chuyền Động Hợp Nhất)
  if (stg === 2) {
    const canRender = canControlRenderQueue();
    const rqJobs = window.HalichiBridge?.state?.renderQueue?.jobs || [];
    const activeJob = rqJobs.find((j) => j.recordId === r.id && ['running', 'queued'].includes(j.status));
    const st = computeStage2FlowState(r, activeJob);

    const flowNodesHtml = STAGE2_FLOW_STEPS.map((step, idx) => {
      const isDone = st.allDone || idx < st.activeIdx;
      const isCur = !st.allDone && idx === st.activeIdx;
      const stateCls = isDone ? 'is-done' : isCur ? 'is-active' : 'is-pending';
      const arrowCls =
        st.allDone || idx < st.activeIdx
          ? 'is-passed'
          : st.isRunning && idx === Math.max(0, st.activeIdx - 1)
            ? 'is-streaming'
            : '';
      const arrowHtml =
        idx < STAGE2_FLOW_STEPS.length - 1
          ? `<span class="s2-flow-arrow ${arrowCls}" data-s2-arrow-idx="${idx}" aria-hidden="true"><i>›</i><i>›</i></span>`
          : '';
      return `<button type="button" class="s2-node ${stateCls}" data-s2-step-idx="${idx}" data-set-substep="${esc(r.id)}" data-sval="${idx}" data-sname="${esc(`${idx + 1}. ${step.short}`)}" title="${esc(step.desc)}" ${canEditStation && !st.isRunning ? '' : 'disabled'}>
          <span class="s2-node-ring"><span class="s2-node-dot">${isDone ? '✓' : idx + 1}</span></span>
          <span class="s2-node-title">${esc(step.short)}</span>
          <span class="s2-node-sub">${esc(step.desc)}</span>
        </button>${arrowHtml}`;
    }).join('');

    const waitScript = needsScriptApproval(r);
    const isWritingScript = String(r.autoJobStatus || '').toLowerCase() === 'writing_script';
    const canApproveScript = (window.halichiHumanRole || 'local_console') !== 'viewer';
    const matchedS4 = findStation4ProfileForPage(r.page, r.pageSlug);

    const scriptApprovalBlock = `
      <form id="recordEditForm" data-id="${esc(r.id)}" class="s2-script-box ${waitScript ? 'is-waiting' : 'is-approved'}">
        <div style="display:flex;justify-content:space-between;align-items:center;gap:8px;flex-wrap:wrap">
          <strong style="font-size:13.5px;color:#f8fafc">${waitScript ? '📝 Duyệt Kịch Bản Trước Khi Sản Xuất' : '📄 Kịch Bản & Page Đích'}</strong>
          <span class="s4-status-pill ${waitScript ? 'is-unpub' : 'is-pub'}">${waitScript ? '⏳ Chờ Sếp duyệt kịch bản' : isWritingScript ? '✍️ Đang viết kịch bản...' : '✓ Đã duyệt kịch bản'}</span>
        </div>
        ${station4LinkedPageField('page', 'Page đích (tự động liên kết Via & Muse ở Trạm 4)', r.page)}
        ${
          matchedS4
            ? `<div style="font-size:12px;color:#93c5fd">🔐 Đang gắn với <strong>${esc(matchedS4.viaName)}</strong> · Muse: <strong>${esc(matchedS4.museAccount)}</strong></div>`
            : `<div style="font-size:12px;color:#94a3b8">Page này chưa gắn Via riêng ở Trạm 4 — Sếp có thể bấm "Quản lý Page &amp; Via Trạm 4" ở trên để tạo bất cứ lúc nào.</div>`
        }
        <label class="field-label"><span>Kịch bản lời thoại từng cảnh</span>
          <textarea name="script" rows="7" style="line-height:1.6" placeholder="Cảnh 01 (Tên nhân vật): Lời thoại...">${esc(r.script || '')}</textarea>
        </label>
        <label class="field-label"><span>Lời bài đăng kèm theo (Caption)</span>
          <textarea name="caption" rows="2">${esc(r.caption || '')}</textarea>
        </label>
        <input type="hidden" name="rights" value="${esc(r.rights || 'Tư liệu AI nguyên gốc 100% — xanh BKT')}">
        <div class="action-row" style="flex-wrap:wrap">
          ${
            waitScript
              ? `<button type="button" class="gate-cta" data-s2-approve-form="${esc(r.id)}" ${canApproveScript ? '' : 'disabled'}>✓ Duyệt Kịch Bản &amp; Sản Xuất Video →</button>
                 <button type="submit" name="action" value="save" ${canApproveScript ? '' : 'disabled'}>Lưu chỉnh sửa</button>
                 <button type="button" data-s2-rewrite-form="${esc(r.id)}" ${canApproveScript ? '' : 'disabled'}>Nhờ AI viết lại</button>`
              : `<button type="submit" name="action" value="save" ${canRender ? '' : 'disabled'}>Lưu sửa kịch bản</button>
                 <button type="button" data-s2-rewrite-form="${esc(r.id)}" ${canApproveScript ? '' : 'disabled'}>Nhờ AI viết lại</button>
                 <button type="submit" name="action" value="forward" class="primary" ${canRender ? '' : 'disabled'}>Đã xong · Gửi sang Kiểm Duyệt →</button>`
          }
        </div>
      </form>`;

    const progressBlock = `
      <div id="drawerStage2FlowCard" class="s2-pipeline-card ${st.isRunning ? 'is-flowing' : ''}" data-tone="${esc(st.stateTone)}">
        <div class="s2-head">
          <div class="s2-head-left">
            <div class="s2-live-pill"><span class="s2-beacon"></span><span id="drawerS2LiveBadgeText">${esc(st.badgeText)}</span></div>
            <div id="drawerS2StepHeadline" class="s2-step-headline">${esc(st.stepHeadline)}</div>
          </div>
          <div id="drawerRenderStatusLabel" class="s2-pct-badge">${st.isQueued ? `Chờ #${activeJob.position || 1}` : `${st.rawPct > 0 || st.allDone ? st.pct : 0}%`}</div>
        </div>

        <div class="s2-track-wrap">
          <div class="s2-rail-bg"><div id="drawerS2RailFill" class="s2-rail-fill" style="width:${st.railPct}%"></div></div>
          <div class="s2-nodes-row">${flowNodesHtml}</div>
        </div>

        <div class="s2-meter-track">
          <div id="drawerRenderBarFill" class="s2-meter-fill ${st.isRunning ? 'is-flowing' : ''}" style="width:${st.pct}%"></div>
        </div>

        <div id="drawerRenderMsg" class="s2-msg-strip">${esc(st.jobMsg)}</div>

        <div class="action-row s2-cta-row">
          <button type="button" id="drawerRenderPrimaryBtn" class="primary s2-smart-btn" data-rq-enqueue="${esc(r.id)}" data-rq-fallback="1" ${canRender && !st.isRunning && !st.isQueued ? '' : 'disabled'}>${esc(st.btnLabel)}</button>
          ${
            st.isQueued && activeJob
              ? `<button type="button" class="danger" data-rq-cancel="${esc(activeJob.jobId)}" ${canRender ? '' : 'disabled'}>Hủy chờ</button>`
              : ''
          }
        </div>
      </div>`;

    return `<div class="drawer-section" style="display:flex;flex-direction:column;gap:14px">
      <h3>${waitScript ? 'Duyệt Kịch Bản & Quy Trình Sản Xuất Video' : 'Quy Trình Sản Xuất Video Tự Động'}</h3>
      ${waitScript ? scriptApprovalBlock + progressBlock : progressBlock + scriptApprovalBlock}
    </div>`;
  }

  // Bước 4 (Stage 3: Cổng Người #2 — An QA & Linh Cute duyệt vòng 1 → Sếp xem video & chốt cuối)
  if (stg === 3) {
    const canApprove2 = checkPermission('reviewer');
    const canRun3 = canOperateRoom(3);
    const aiPassed = sub >= 3;
    const gate2Box =
      r.aiGateReview && Number(r.aiGateReview.gate) === 2
        ? renderAiGateReviewBox(r, 2, 3, canRun3)
        : !aiPassed
          ? renderAiGateReviewBox(r, 2, 3, canRun3)
          : `<div class="ai-r1-card">
              <div class="ai-r1-head"><span>AI DUYỆT VÒNG 1 · An QA &amp; Linh Cute BKT</span><span class="ai-r1-badge">Đạt chuẩn vòng 1 ✓</span></div>
              <div style="font-weight:700;color:var(--text-main)">An &amp; Linh Cute đã kiểm tra ĐẠT CHUẨN kỹ thuật &amp; luật xanh Facebook. Mời bạn xem video phía trên rồi bấm chốt cuối.</div>
            </div>`;

    return `<div class="drawer-section ${aiPassed ? 'gate-highlight' : ''}">
      <h3>Cổng Duyệt #2 · AI Kiểm Tra Vòng 1 → Sếp Chốt Đăng</h3>
      ${substepBar}
      ${gate2Box}
      ${!canApprove2 ? `<div class="note-box warn">Bước chốt cuối do <strong>Chủ tịch / Linh CEO / Vũ CTO / Kiểm duyệt QA</strong> bấm duyệt.</div>` : ''}
      <form id="recordEditForm" data-id="${esc(r.id)}" style="display:flex;flex-direction:column;gap:10px">
        <div class="action-row">
          <button type="submit" name="action" value="forward" class="gate-cta" style="flex:1" ${canApprove2 ? '' : 'disabled'}>Duyệt Cho Đăng Page →</button>
        </div>
        <details id="qaReworkBox" class="drawer-disclosure rework-disclosure" ${r.returned ? 'open' : ''}>
          <summary><span>Phim có lỗi cần sửa lại? Bấm mở để trả về xưởng</span><span>▾</span></summary>
          <div style="display:flex;flex-direction:column;gap:9px">
            <div style="font-size:12px;color:var(--text-muted)">Bước A — Chọn khâu bị lỗi để gửi về đúng người sửa:</div>
            <div class="rework-chip-row">
              ${QA_REWORK_CHIPS.map(
                ([tag, lbl]) => `<button type="button" data-rework-tag="${esc(tag)}" ${canApprove2 ? '' : 'disabled'}>${esc(lbl)}</button>`
              ).join('')}
            </div>
            <label class="field-label"><span>Bước B — Ghi ngắn gọn chỗ cần sửa (giây mấy / câu nào)</span>
              <textarea name="feedback" rows="3" placeholder="VD: [Lỗi Hậu kỳ] Giây 04 câu thoại hơi nhỏ hoặc hụt chữ cuối…">${esc(r.returned ? r.feedback || '' : '')}</textarea>
            </label>
            <div id="qaFeedbackError" class="note-box warn" hidden></div>
            <div class="action-row">
              <button type="submit" name="action" value="back" class="danger" ${canApprove2 ? '' : 'disabled'}>Gửi Trả Về Xưởng Sửa</button>
            </div>
          </div>
        </details>
      </form>
    </div>`;
  }

  // Bước 5 (Stage 4: Đăng Page Giờ Vàng)
  if (stg === 4) {
    const canEdit4 = canOperateRoom(4);
    const pub = isPublishedVideo(r);
    const cleanPostUrl = safeUrl(r.link);
    const matchedProf = findStation4ProfileForPage(r.page, r.pageSlug);
    const profBoxHtml = matchedProf
      ? `<div class="s4-profile-card ${matchedProf.isRunning ? 'is-running' : ''}" style="margin-bottom:4px">
          <div class="s4-profile-head">
            <strong style="font-size:12.5px">🔐 Hồ sơ đăng bài của Page này (1 Via – 1 Muse – 1 Page)</strong>
            <span class="s4-toggle-pill ${matchedProf.isRunning ? 'is-ok' : ''}">${matchedProf.isRunning ? '🟢 Trình duyệt đang mở' : '⚪ Đang đóng'}</span>
          </div>
          <div style="font-size:12px;color:#cbd5e1">
            Via: <strong>${esc(matchedProf.viaName)}</strong> · Muse: <strong>${esc(matchedProf.museAccount)}</strong> · Thiết bị: ${esc(matchedProf.deviceLabel || 'Chuẩn riêng')}
          </div>
          <div class="action-row" style="flex-wrap:wrap">
            <button type="button" class="primary" data-s4-autoconnect="${esc(matchedProf.id)}" ${canEdit4 ? '' : 'disabled'}>🌐 Mở hồ sơ &amp; AI tự kết nối</button>
            <button type="button" data-open-s4-profiles="1">Quản lý tất cả hồ sơ</button>
          </div>
        </div>`
      : `<div class="s4-shield-banner" style="margin-bottom:4px">
          <div>Page <strong>${esc(r.page || 'này')}</strong> chưa gắn bộ hồ sơ <strong>1 Via – 1 Tài khoản Muse</strong> riêng.</div>
          <div class="action-row">
            <button type="button" class="primary" data-open-s4-profiles="${esc(r.page || '')}">＋ Tạo hồ sơ Via &amp; Muse cho Page này</button>
          </div>
        </div>`;

    return `<div class="drawer-section">
      <div class="s4-banner ${pub ? 'is-pub' : 'is-unpub'}">
        <span>${pub ? '✓ TRẠNG THÁI: ĐÃ ĐĂNG LÊN PAGE' : '⏳ TRẠNG THÁI: CHƯA ĐĂNG LÊN PAGE'}</span>
        ${pub && cleanPostUrl && cleanPostUrl !== '#' ? `<a class="doc-brief-link" href="${esc(cleanPostUrl)}" target="_blank" rel="noopener noreferrer">↗ Xem bài đã đăng</a>` : ''}
      </div>
      ${profBoxHtml}
      <h3>Xếp Lịch Giờ Vàng &amp; Đăng Lên Fanpage</h3>
      <form id="recordEditForm" data-id="${esc(r.id)}" style="display:flex;flex-direction:column;gap:10px">
        <div class="field-grid-2">
          ${pageDatalistField('page', 'Page đăng bài', r.page)}
          <label class="field-label"><span>Giờ hẹn đăng (Giờ vàng)</span>
            <input type="datetime-local" name="scheduled" value="${esc(r.scheduled || '')}">
          </label>
        </div>
        <label class="field-label"><span>Lời bài đăng (Caption)</span>
          <textarea name="caption" rows="3">${esc(r.caption || '')}</textarea>
        </label>
        <div class="field-grid-2">
          <label class="field-label"><span>Đường link sau khi đã đăng</span>
            <input type="url" name="link" value="${esc(r.link || '')}" placeholder="https://facebook.com/...">
          </label>
          <label class="field-label"><span>Giờ đăng thực tế</span>
            <input type="datetime-local" name="actual" value="${esc(r.actual || '')}">
          </label>
        </div>
        <div class="action-row">
          <button type="submit" name="action" value="forward" class="primary" ${canEdit4 ? '' : 'disabled'}>Xác Nhận Đã Đăng (Sang Trạm 5 Đo Số Liệu) →</button>
          <button type="submit" name="action" value="save" ${canEdit4 ? '' : 'disabled'}>Lưu lịch &amp; lời đăng</button>
        </div>
      </form>
    </div>`;
  }

  // Bước 6 (Stage 5 & Stage 6: Đo kết quả 24h/72h & Chốt làm tập tiếp)
  const canApprove3 = checkPermission('ceo');
  const canEdit5 = canOperateRoom(5);
  const metricsFormHtml =
    !r.decision
      ? `<div class="drawer-section">
          <h3>Cập Nhật Lượt Xem Sau 24h &amp; 72h</h3>
          <form id="recordEditForm" data-id="${esc(r.id)}" style="display:flex;flex-direction:column;gap:10px">
            <div class="field-grid-2">
              <label class="field-label"><span>Lượt xem sau 24h</span>
                <input type="number" min="0" name="v24" value="${esc(r.v24 ?? '')}" placeholder="Để trống nếu chưa đủ 24h">
              </label>
              <label class="field-label"><span>Tương tác sau 24h</span>
                <input type="number" min="0" name="e24" value="${esc(r.e24 ?? '')}">
              </label>
            </div>
            <div class="field-grid-2">
              <label class="field-label"><span>Lượt xem sau 72h</span>
                <input type="number" min="0" name="v72" value="${esc(r.v72 ?? '')}" placeholder="Để trống nếu chưa đủ 72h">
              </label>
              <label class="field-label"><span>Tương tác sau 72h</span>
                <input type="number" min="0" name="e72" value="${esc(r.e72 ?? '')}">
              </label>
            </div>
            <label class="field-label"><span>Nhận xét của Thảo Số Liệu</span>
              <textarea name="conclusion" rows="2">${esc(r.conclusion || '')}</textarea>
            </label>
            <div class="action-row">
              <button type="submit" name="action" value="save" ${canEdit5 ? '' : 'disabled'}>Lưu số liệu</button>
              ${stg === 5 ? `<button type="submit" name="action" value="forward" class="primary" ${canEdit5 ? '' : 'disabled'}>Trình Sếp chốt làm tập tiếp →</button>` : ''}
            </div>
          </form>
        </div>`
      : '';

  const nextEpTitle =
    String(r.title || 'Tập phim').replace(/\s*\|\s*(Bài|Tập)\s*\d+$/i, '') +
    ' | Tập ' +
    String(Number(String(r.title || '').match(/\|\s*(?:Bài|Tập)\s*(\d+)$/i)?.[1] || 1) + 1).padStart(2, '0');

  const recDec3 = r.aiGateReview?.gate === 3 ? r.aiGateReview.recommendedDecision : 'Làm tiếp';
  const recDir3 = r.aiGateReview?.gate === 3 ? r.aiGateReview.suggestedDirection || '' : '';
  const gate3Html =
    stg === 6 && !r.decision
      ? `<div class="drawer-section gate-highlight">
          <h3>Cổng Duyệt #3 · AI Chấm Số Liệu Vòng 1 → Sếp Chốt Tập Tiếp</h3>
          ${renderAiGateReviewBox(r, 3, 0, canApprove3)}
          ${!canApprove3 ? `<div class="note-box warn">Bước chốt cuối do <strong>Chủ tịch / Linh CEO / Vũ CTO</strong> quyết định.</div>` : ''}
          <form id="decisionForm" data-id="${esc(r.id)}" style="display:flex;flex-direction:column;gap:10px">
            <label class="field-label"><span>Chọn hướng đi tiếp</span>
              <select name="decision" id="decisionSelect">
                <option value="Làm tiếp" ${recDec3 === 'Làm tiếp' ? 'selected' : ''}>Làm tiếp tập kế tiếp (Tự tạo tập mới ở Bước 1)</option>
                <option value="Đổi góc" ${recDec3 === 'Đổi góc' ? 'selected' : ''}>Đổi góc kể mới (Tự tạo tập mới ở Bước 1)</option>
                <option value="Dừng" ${recDec3 === 'Dừng' ? 'selected' : ''}>Dừng series này</option>
              </select>
            </label>
            <label class="field-label"><span>Tên tập kế tiếp</span>
              <input name="title" id="nextEpisodeTitle" value="${esc(r.aiGateReview?.suggestedNextTitle || nextEpTitle)}" ${recDec3 === 'Dừng' ? 'disabled' : 'required'}>
            </label>
            <label class="field-label"><span>Gợi ý nội dung cho tập tiếp theo</span>
              <textarea name="direction" rows="2" placeholder="Ghi nhanh hướng phát triển câu chuyện...">${esc(recDir3)}</textarea>
            </label>
            <div class="action-row">
              <button type="submit" class="gate-cta" ${canApprove3 ? '' : 'disabled'}>Chốt Quyết Định</button>
            </div>
          </form>
        </div>`
      : r.decision
        ? `<div class="drawer-section">
            <h3>Đã Chốt Kết Quả Sau 72 Giờ</h3>
            <div class="note-box">Quyết định: <strong>${esc(r.decision)}</strong>${r.direction ? `\nGhi chú: ${esc(r.direction)}` : ''}</div>
            ${r.childId ? `<button type="button" class="link-btn" data-open-record="${esc(r.childId)}">Mở tập kế tiếp (${esc(r.childId)}) →</button>` : ''}
          </div>`
        : '';

  return gate3Html + metricsFormHtml;
}

function renderDrawer() {
  const drawerEl = $('#drawer');
  const backdropEl = $('#drawerBackdrop');
  const headEl = $('#drawerHead');
  const bodyEl = $('#drawerBody');
  if (!drawerEl || !headEl || !bodyEl) return;

  if (!drawerState.open) {
    drawerEl.hidden = true;
    drawerEl.classList.remove('is-wide');
    if (backdropEl) backdropEl.hidden = true;
    return;
  }
  drawerEl.hidden = false;
  drawerEl.classList.toggle('is-wide', drawerState.mode === 'guide' || drawerState.mode === 'station4_profiles');
  if (backdropEl) backdropEl.hidden = window.innerWidth > 960;

  // MODE 1: EPISODE DETAIL & HUMAN GATE ACTION
  if (drawerState.mode === 'record') {
    const r = cleanFilmRecords().find((x) => x.id === drawerState.recordId);
    if (!r) {
      closeDrawer();
      return;
    }
    const stIdx = stationIndexForRecord(r);
    const st = STATIONS[stIdx];
    headEl.innerHTML = `<div class="drawer-kicker">${esc(st.stepLabel)} · ${esc(r.market || 'Việt Nam')}</div>
      <h2 class="drawer-title">${esc(cleanIdeaTitle(r.title))}</h2>
      <p class="drawer-sub">Đang phụ trách: <strong>${esc(ownerDisplayName(r))}</strong>${r.page ? ` · Page: ${esc(r.page)}` : ''}</p>`;

    bodyEl.innerHTML = `
      ${renderRecordFlowStepper(r)}
      ${r.returned && r.feedback ? `<div class="note-box warn"><strong>Yêu cầu sửa lại:</strong> ${esc(r.feedback)}</div>` : ''}
      ${renderRecordVideoSection(r)}
      ${renderRecordStageControls(r)}
      ${Number(r.stage || 0) >= 2 && r.notes ? `<details class="drawer-disclosure" open><summary><span>Nội dung ý tưởng &amp; kịch bản gốc</span><span>▾</span></summary>${renderStructuredNotesDoc(r.notes)}</details>` : ''}
    `;
    return;
  }

  // MODE 2: AI STAFF DESK & DIRECT @MENTION STATION CHAT
  if (drawerState.mode === 'staff') {
    const sk = drawerState.staffKey || 'linh';
    const info = STAFF_DIRECTORY[sk] || STAFF_DIRECTORY.linh;
    const rmIdx = drawerState.roomIdx ?? info.room;
    const st = STATIONS.find((s) => s.room === rmIdx) || STATIONS[0];
    const holding = staffHoldingRecords(sk);
    const profSummary = aiProfiles[sk]?.summary || info.role;
    const msgs = roomChats[String(rmIdx)] || [];

    headEl.innerHTML = `<div class="drawer-kicker">NHÂN SỰ AI · ${esc(st.stepLabel)}</div>
      <h2 class="drawer-title">${esc(info.name)}</h2>
      <p class="drawer-sub">${esc(profSummary)}</p>`;

    const mentionChips = [
      ...(st.staffKeys.length > 1
        ? [`<button type="button" class="mention-chip" data-mention-tag="@Cả phòng ">@Cả trạm (${st.staffKeys.length} AI)</button>`]
        : []),
      ...st.staffKeys.map(
        (k) => `<button type="button" class="mention-chip" data-mention-tag="@${esc(STAFF_DIRECTORY[k].name)} ">@${esc(STAFF_DIRECTORY[k].short)}</button>`
      ),
    ].join('');

    const canRunStaff = canOperateRoom(rmIdx);
    bodyEl.innerHTML = `
      <div class="drawer-section">
        <div style="display:flex;justify-content:space-between;align-items:center;gap:8px;flex-wrap:wrap">
          <strong>Tập phim đang phụ trách (${holding.length})</strong>
          <div class="action-row">
            <button type="button" class="primary" data-ai-run-person="${esc(sk)}" ${canRunStaff ? '' : 'disabled'}>Giao ${esc(info.short)} xử lý ngay</button>
            ${
              sk === 'minh' || sk === 'van'
                ? `<button type="button" data-open-radar="${sk === 'van' ? 'us' : 'vn'}" ${canRunStaff ? '' : 'disabled'}>Quét Radar Kép</button>`
                : ''
            }
          </div>
        </div>
        ${
          holding.length
            ? holding
                .map(
                  (r) => `<div class="mini-list-row">
                    <div>
                      <strong>${esc(r.title)}</strong>
                      <div style="font-size:11.5px;color:var(--text-muted)">${esc(r.id)} · ${esc(r.page || r.market)}</div>
                    </div>
                    <button type="button" data-open-record="${esc(r.id)}">Mở →</button>
                  </div>`
                )
                .join('')
            : '<div class="station-empty" style="padding:14px">Nhân sự này hiện đang rảnh tay, sẵn sàng nhận tập mới.</div>'
        }
      </div>

      <div class="drawer-section">
        <h3>Bộ đàm Hội ý Trực tiếp · ${esc(st.title)}</h3>
        <div class="mention-bar">${mentionChips}</div>
        <div id="drawerChatFeed" class="chat-feed">
          ${
            msgs.length
              ? msgs
                  .map(
                    (m) =>
                      `<div class="chat-msg ${m.aiGenerated ? 'is-ai' : ''}"><strong>${esc(m.by)}:</strong> ${esc(m.text)}<small>${esc(fmt(m.t))}</small></div>`
                  )
                  .join('')
              : '<div class="station-empty" style="padding:14px">Bấm @Tên nhân sự ở trên để gọi AI trao đổi trực tiếp.</div>'
          }
        </div>
        <form id="roomChatForm" data-room="${rmIdx}" class="chat-form">
          <input id="roomChatInput" name="text" aria-label="Tin nhắn bộ đàm cho nhân sự AI" placeholder="Gõ @${esc(info.name)} để giao việc hoặc hỏi ý kiến…" required>
          <button type="submit" class="primary">Gửi</button>
        </form>
      </div>
    `;
    const feed = $('#drawerChatFeed');
    if (feed) feed.scrollTop = feed.scrollHeight;
    return;
  }

  // MODE 3: CREATE NEW FILM EPISODE (CLEAN, KEY-ONLY)
  if (drawerState.mode === 'new_film') {
    headEl.innerHTML = `<div class="drawer-kicker">BẮT ĐẦU TẬP PHIM MỚI</div>
      <h2 class="drawer-title">Giao Đề Bài Vào Trạm 1</h2>
      <p class="drawer-sub">Giao cho Minh (VN) hoặc Vân (US) bóc tách tín hiệu &amp; lên 3 phương án Hook.</p>`;

    bodyEl.innerHTML = `
      <form id="newFilmForm" class="drawer-section">
        <label class="field-label"><span>Tên ý tưởng / Tập phim</span>
          <input name="title" placeholder="VD: Việt | Mẹ chồng giấu sổ đỏ và màn lật mặt ở bàn tiệc | Tập 01" required>
        </label>
        <div class="field-grid-2">
          <label class="field-label"><span>Thị trường</span>
            <select name="market" id="newFilmMarket">
              <option value="Việt Nam">Việt Nam (VN)</option>
              <option value="Nước ngoài">Mỹ / Ngoại (US)</option>
            </select>
          </label>
          <label class="field-label"><span>Nhân sự nghiên cứu</span>
            <input name="researcher" id="newFilmResearcher" value="Minh Xu hướng Việt" required>
          </label>
        </div>
        <div class="field-grid-2">
          ${pageDatalistField('page', 'Page đích nhận phim', '')}
          ${selectKvField('filmDuration', 'Thời lượng dự kiến', FILM_DURATION_OPTS, 'full_20')}
        </div>
        <label class="field-label"><span>Link video / bài viết tham chiếu (nếu có)</span>
          <input type="url" name="source" placeholder="https://...">
        </label>
        <label class="field-label"><span>Xung đột mở màn 3 giây đầu / Ghi chú cho AI</span>
          <textarea name="notes" rows="4" placeholder="Mô tả ngắn tình huống kịch tính hoặc để AI tự đề xuất 3 Hook…"></textarea>
        </label>
        <div class="action-row">
          <button type="submit" class="primary">Tạo Tập Phim Mới →</button>
        </div>
      </form>
    `;
    return;
  }

  // MODE 4: TARGET PAGES DIRECTORY
  if (drawerState.mode === 'pages') {
    const cleanPgs = cleanPagesList();
    const canDelPg = isCeoAdmin();
    const canAddPg = (window.halichiHumanRole || 'local_console') !== 'viewer';
    headEl.innerHTML = `<div class="drawer-kicker">KÊNH PHÂN PHỐI</div>
      <h2 class="drawer-title">Hệ Thống Fanpage Phim (${cleanPgs.length})</h2>
      <p class="drawer-sub">Thủy phụ trách chuỗi Page Việt · Lan phụ trách chuỗi Page Ngoại.</p>`;

    bodyEl.innerHTML = `
      <div class="drawer-section">
        <h3>Danh sách Page đang hoạt động</h3>
        ${
          cleanPgs.length
            ? cleanPgs
                .map((pg) => {
                  const epCnt = cleanFilmRecords().filter((r) => sameName(r.page, pg.name)).length;
                  const cWait = pg.choDuyetCount ?? cleanFilmRecords().filter((r) => sameName(r.page, pg.name) && !isCompletedFilm(r)).length;
                  const cDone = pg.daDangCount ?? cleanFilmRecords().filter((r) => sameName(r.page, pg.name) && Number(r.stage) >= 5).length;
                  const cleanPgUrl = safeUrl(pg.url);
                  return `<div class="mini-list-row">
                    <div>
                      <strong>${esc(pg.name)}</strong>
                      <div style="font-size:11.5px;color:var(--text-muted)">${esc(pg.market)} · Phụ trách: ${esc(pg.owner || 'Thủy')} · ${cWait} chờ duyệt · ${cDone} đã đăng (${epCnt} tập)</div>
                    </div>
                    <div class="action-row">
                      ${cleanPgUrl && cleanPgUrl !== '#' ? `<a href="${esc(cleanPgUrl)}" target="_blank" rel="noopener" style="font-size:12px">Mở ↗</a>` : ''}
                      ${canDelPg ? `<button type="button" class="danger" style="padding:4px 8px;font-size:11.5px" data-del-page="${esc(pg.id)}">Xóa</button>` : ''}
                    </div>
                  </div>`;
                })
                .join('')
            : '<div class="station-empty">Chưa có Page nào. Thêm Page mới bên dưới.</div>'
        }
      </div>

      <form id="addPageForm" class="drawer-section">
        <h3>＋ Thêm Fanpage Phim Mới</h3>
        <label class="field-label"><span>Tên Fanpage</span>
          <input name="name" placeholder="VD: VN Rạp Phim Hào Môn" required>
        </label>
        <div class="field-grid-2">
          <label class="field-label"><span>Thị trường</span>
            <select name="market">
              <option value="Việt Nam">Việt Nam</option>
              <option value="Nước ngoài">Nước ngoài</option>
            </select>
          </label>
          <label class="field-label"><span>Nhân sự phụ trách</span>
            <select name="owner">
              <option value="Thủy">Thủy (Page Việt)</option>
              <option value="Lan">Lan (Page Ngoại)</option>
            </select>
          </label>
        </div>
        <input type="hidden" name="kind" value="Page BKT">
        <input type="hidden" name="status" value="Đang bật kiếm tiền">
        <label class="field-label"><span>Link Facebook Page</span>
          <input type="url" name="url" value="https://facebook.com">
        </label>
        <div class="action-row">
          <button type="submit" class="primary" ${canAddPg ? '' : 'disabled'}>Lưu Page Mới</button>
        </div>
      </form>
    `;
    return;
  }

  // MODE 4B: STATION 4 PROFILE MANAGER (1 VIA - 1 MUSE - 1 PAGE, 1-CLICK OPEN & AI AUTO-CONNECT)
  if (drawerState.mode === 'station4_profiles') {
    const canManage4 = (window.halichiHumanRole || 'local_console') !== 'viewer';
    const defPage = station4PrefillPage || '';

    const viaLabel = (st) =>
      st === 'logged_in' ? '✓ Đã đăng nhập' : st === 'checkpoint' ? '⚠ Cần kiểm tra lại' : '⏳ Chưa đăng nhập';
    const viaCls = (st) => (st === 'logged_in' ? 'is-ok' : st === 'checkpoint' ? 'is-warn' : '');
    const museLabel = (st) => (st === 'logged_in' ? '✓ Đã đăng nhập' : '⏳ Chưa đăng nhập');
    const museCls = (st) => (st === 'logged_in' ? 'is-ok' : '');

    headEl.innerHTML = `<div class="drawer-kicker">TRẠM 4 · HỒ SƠ ĐĂNG BÀI</div>
      <h2 class="drawer-title">Hồ Sơ 1 Via – 1 Tài Khoản Muse – 1 Page (${station4Profiles.length})</h2>
      <p class="drawer-sub">Chọn Page rồi bấm mở trình duyệt đăng nhập trực tiếp Via &amp; Muse — AI sẽ tự động gửi lệnh và bấm Kết nối trên Muse.</p>`;

    const aiStatePill = (p) => {
      const st = String(p.autoConnectState || '');
      const msg = String(p.autoConnectMsg || '').trim();
      if (!msg && !p.museConnected) return '';
      const isOk = st === 'connected' || p.museConnected;
      const isErr = st === 'error' || st === 'timeout';
      const toneStyle = isOk
        ? 'border-color:rgba(16,185,129,0.45);background:rgba(16,185,129,0.12);color:#a7f3d0'
        : isErr
          ? 'border-color:rgba(244,63,94,0.45);background:rgba(244,63,94,0.12);color:#fecdd3'
          : 'border-color:rgba(245,158,11,0.5);background:rgba(245,158,11,0.12);color:#fde68a';
      return `<div style="font-size:12px;padding:7px 10px;border-radius:8px;border:1px solid;${toneStyle}">🤖 ${esc(msg || 'Đã kết nối xong Via & Muse cho Page này.')}</div>`;
    };

    const cardsHtml = station4Profiles.length
      ? `<div class="s4-profile-grid">
          ${station4Profiles
            .map(
              (p) => `<div class="s4-profile-card ${p.isRunning ? 'is-running' : ''}">
                <div class="s4-profile-head">
                  <div style="display:flex;align-items:center;gap:7px;flex-wrap:wrap">
                    <strong style="font-size:14px">${esc(p.pageName)}</strong>
                    <span class="badge ${p.market === 'Nước ngoài' ? 'us' : 'vn'}">${p.market === 'Nước ngoài' ? 'US' : 'VN'}</span>
                  </div>
                  <span class="s4-toggle-pill ${p.isRunning ? 'is-ok' : ''}">${p.isRunning ? '🟢 Trình duyệt đang mở' : '⚪ Đang đóng'}</span>
                </div>
                ${aiStatePill(p)}
                <div class="doc-brief-badges">
                  <button type="button" class="s4-toggle-pill ${viaCls(p.viaStatus)}" data-s4-toggle-via="${esc(p.id)}" ${canManage4 ? '' : 'disabled'}>Via Facebook: ${viaLabel(p.viaStatus)}</button>
                  <button type="button" class="s4-toggle-pill ${museCls(p.museStatus)}" data-s4-toggle-muse="${esc(p.id)}" ${canManage4 ? '' : 'disabled'}>Muse: ${museLabel(p.museStatus)}</button>
                  <span class="s4-toggle-pill ${p.museConnected ? 'is-ok' : ''}">Kết nối Muse: ${p.museConnected ? '✓ Đã kết nối' : '⏳ Chờ kết nối'}</span>
                </div>
                <div class="action-row" style="flex-wrap:wrap;margin-top:2px">
                  <button type="button" class="primary" data-s4-autoconnect="${esc(p.id)}" ${canManage4 ? '' : 'disabled'}>🌐 Mở hồ sơ &amp; AI tự kết nối</button>
                  ${p.isRunning ? `<button type="button" class="danger" data-s4-close="${esc(p.id)}" ${canManage4 ? '' : 'disabled'}>Đóng trình duyệt</button>` : ''}
                  <button type="button" class="danger" data-s4-del="${esc(p.id)}" ${canManage4 ? '' : 'disabled'}>Xóa</button>
                </div>
              </div>`
            )
            .join('')}
        </div>`
      : '<div class="station-empty">Chưa có hồ sơ nào. Sếp chọn Page ở khung trên rồi bấm <strong>Mở Hồ Sơ</strong> để đăng nhập trực tiếp Via &amp; Muse nhé.</div>';

    bodyEl.innerHTML = `
      <form id="s4QuickOpenForm" class="drawer-section" style="display:flex;flex-direction:column;gap:10px">
        <h3>🌐 Mở hồ sơ mới để đăng nhập Via &amp; Muse trực tiếp</h3>
        <div class="field-grid-2">
          ${pageDatalistField('pageName', 'Chọn Page (1 Page = 1 trình duyệt riêng)', defPage)}
          <label class="field-label"><span>Thị trường</span>
            <select name="market">
              <option value="Việt Nam" selected>Việt Nam (VN)</option>
              <option value="Nước ngoài">Nước ngoài (US)</option>
            </select>
          </label>
        </div>
        <div class="action-row">
          <button type="submit" class="gate-cta" style="flex:1" ${canManage4 ? '' : 'disabled'}>🌐 Mở Hồ Sơ (Đăng nhập Via &amp; Muse · AI tự kết nối)</button>
        </div>
      </form>

      <div class="drawer-section">
        <h3>Danh sách hồ sơ đang có (${station4Profiles.length})</h3>
        ${cardsHtml}
      </div>
    `;
    return;
  }

  // MODE 4C: 5 PRODUCTION MUSE ACCOUNTS STATUS PANEL (STATION 2)
  if (drawerState.mode === 'muse_accounts') {
    const canOp = (window.halichiHumanRole || 'local_console') !== 'viewer';
    const mData = window._museAccountsCache || { connected: false, worker5: [], allAccounts: [] };
    const list = (mData.worker5 && mData.worker5.length ? mData.worker5 : mData.allAccounts) || [];
    headEl.innerHTML = `<div class="drawer-kicker">TRẠM 2 · XƯỞNG SẢN XUẤT VIDEO</div>
      <h2 class="drawer-title">Tình Trạng Tài Khoản Muse (${list.length})</h2>
      <p class="drawer-sub">Kiểm tra nhanh trạng thái hoạt động và mở trực tiếp từng tài khoản trên Máy Chủ Trung Tâm.</p>`;

    const taskLabelMap = { done: 'Hoàn thành', running: 'Đang chạy', queued: 'Đang chờ', error: 'Lỗi', draft: 'Nháp' };
    const rowsHtml = list.length
      ? list
          .map((a) => {
            const isOk = Boolean(a.loggedIn);
            const tStats = a.recentTasks || {};
            const taskTxt = Object.keys(tStats).length
              ? Object.entries(tStats)
                  .map(([k, v]) => `${taskLabelMap[k] || k}: ${v}`)
                  .join(' · ')
              : 'Chưa có lượt chạy gần đây';
            return `<div class="s4-profile-card ${isOk ? 'is-running' : ''}">
              <div class="s4-profile-head">
                <strong>${esc(a.name)}</strong>
                <span class="s4-toggle-pill ${isOk ? 'is-ok' : 'is-warn'}">${isOk ? `✓ ${esc(a.status || 'Hoạt động tốt')}` : `⚠ ${esc(a.status || 'Cần kiểm tra')}`}</span>
              </div>
              ${a.email ? `<div style="font-size:12px;color:#cbd5e1">Email: ${esc(a.email)}</div>` : ''}
              <div style="font-size:11.5px;color:#94a3b8">Lượt chạy gần đây: ${esc(taskTxt)}</div>
              ${a.error ? `<div style="font-size:12px;color:#fda4af">Lỗi gần nhất: ${esc(a.error)}</div>` : ''}
              <div class="action-row">
                <button type="button" class="primary" data-muse-acc-live="${esc(a.id)}" data-muse-acc-name="${esc(a.name)}" ${canOp ? '' : 'disabled'}>🖥️ Điều khiển trực tiếp tại đây</button>
                <button type="button" data-muse-acc-open="${esc(a.id)}" ${canOp ? '' : 'disabled'}>🌐 Mở trên Máy Chủ</button>
              </div>
            </div>`;
          })
          .join('')
      : '<div class="station-empty">Đang tải danh sách tài khoản Muse từ Máy Chủ Trung Tâm...</div>';

    const liveMuseBox =
      liveLoginState.open && String(liveLoginState.incidentId || '').startsWith('muse_acc_')
        ? `<div class="drawer-section" style="padding:10px">${renderLiveLoginBoxHtml(liveLoginState.incidentId, { mode: 'muse_account', label: liveLoginState.accountName })}</div>`
        : '';

    bodyEl.innerHTML = `
      ${liveMuseBox}
      <div class="drawer-section">
        <div style="display:flex;justify-content:space-between;align-items:center;gap:8px;flex-wrap:wrap;margin-bottom:8px">
          <strong>${mData.connected ? '🟢 Xưởng Phim Muse trên Máy Chủ đang bật' : '🔴 Xưởng Phim Muse trên Máy Chủ chưa bật'}</strong>
          <button type="button" data-open-muse-accounts="1">↻ Làm mới</button>
        </div>
        <div class="s4-profile-grid">${rowsHtml}</div>
      </div>
    `;
    return;
  }

  // MODE 5: MUSE RADAR SCANNER (STATION 1 TOOL)
  if (drawerState.mode === 'radar') {
    const defMkt = drawerState.radarMarket === 'us' ? 'us' : 'vn';
    const defMode = drawerState.radarMode || 'both';
    const canRadar = canOperateRoom(1);
    headEl.innerHTML = `<div class="drawer-kicker">TRẠM 1 · CÔNG CỤ SĂN XU HƯỚNG</div>
      <h2 class="drawer-title">Radar Kép Quét Page Đối Thủ &amp; Hội Nhóm</h2>
      <p class="drawer-sub">Tự lọc bài đột biến (&gt;=3x view) đẩy về Trạm 1 cho Minh (VN) và Vân (US).</p>`;

    bodyEl.innerHTML = `
      <div class="drawer-section">
        <div id="radarStatusBox" class="note-box">Đang kiểm tra trạng thái Chrome Trạm Muse…</div>
        <div class="field-grid-2">
          <label class="field-label"><span>Thị trường &amp; Nhân sự</span>
            <select id="radarMarketSel">
              <option value="vn" ${defMkt === 'vn' ? 'selected' : ''}>Việt Nam — Minh VN</option>
              <option value="us" ${defMkt === 'us' ? 'selected' : ''}>Mỹ (US) — Vân US</option>
            </select>
          </label>
          <label class="field-label"><span>Nguồn quét</span>
            <select id="radarModeSel">
              <option value="both" ${defMode === 'both' ? 'selected' : ''}>Cả Page Đối Thủ + Hội Nhóm</option>
              <option value="pages" ${defMode === 'pages' ? 'selected' : ''}>Chỉ Page Reels Đối Thủ</option>
              <option value="groups" ${defMode === 'groups' ? 'selected' : ''}>Chỉ Hội Nhóm Facebook</option>
            </select>
          </label>
        </div>
        <div class="action-row">
          <button type="button" data-radar-setup="1" ${canRadar ? '' : 'disabled'}>1. Mở Chrome Trạm Muse</button>
          <button type="button" class="primary" data-radar-scan="1" ${canRadar ? '' : 'disabled'}>2. Chạy Quét Tự Động</button>
          <button type="button" data-radar-prompt="1" ${canRadar ? '' : 'disabled'}>Copy Lệnh Quét</button>
        </div>
        <div id="radarOutputBox"></div>
        <div id="radarLogBox" style="margin-top:10px"></div>
        <div id="radarWatchlistBox" style="margin-top:14px"></div>
      </div>
    `;
    loadRadarStatus();
    return;
  }

  // MODE 6: ROLE-FILTERED ACTOR SWITCHER
  if (drawerState.mode === 'actor') {
    const sessionHumanRole = window.halichiHumanRole || 'local_console';
    const allowedList = ROLE_ALLOWED_ACTORS[sessionHumanRole] || ROLE_ALLOWED_ACTORS.local_console;
    const visibleAccounts = accounts.filter((a) => allowedList.includes(a.username));

    headEl.innerHTML = `<div class="drawer-kicker">PHIÊN LÀM VIỆC HIỆN TẠI</div>
      <h2 class="drawer-title">${esc(currentProfile.name)}</h2>
      <p class="drawer-sub">Quyền máy: <strong>${esc(HUMAN_ROLE_LABELS[sessionHumanRole] || sessionHumanRole)}</strong></p>`;

    bodyEl.innerHTML = `
      <div class="drawer-section">
        <h3>Chuyển vai nhân sự trong phạm vi quyền (${visibleAccounts.length})</h3>
        <div class="actor-list">
          ${visibleAccounts
            .map(
              (acc) => `<button type="button" class="actor-card ${currentProfile.username === acc.username ? 'active' : ''}" data-switch-actor="${esc(acc.username)}">
                <strong>${esc(acc.name)}</strong>
                <small>${esc(acc.role)}</small>
              </button>`
            )
            .join('')}
        </div>
      </div>
    `;
    return;
  }

  // MODE 7: CTO & CHAIRMAN ROOT SYSTEM CONSOLE (STRICTLY LOCKED TO SEAT 1 & SEAT 3)
  if (drawerState.mode === 'cto_console') {
    if (!isRootArchitect) {
      closeDrawer();
      return;
    }
    const dg = ctoDiagnostics;
    const sa = dg?.serverAccess || {};
    const rq = dg?.renderQueue || {};
    const mem = dg?.memorySummary || {};
    const aiSt = dg?.aiEngine || {};
    const netUrls = [...(sa.tailscaleUrls || []), ...(sa.lanUrls || [])];

    headEl.innerHTML = `<div class="drawer-kicker">QUYỀN ROOT · CHỦ TỊCH &amp; GĐ CÔNG NGHỆ VŨ (CTO)</div>
      <h2 class="drawer-title">Quản Trị Hệ Thống &amp; Cập Nhật Từ Xa</h2>
      <p class="drawer-sub">Toàn quyền kéo code mới, đồng bộ giao diện, cấp Mã PIN 4 ghế và dạy Bộ nhớ gốc.</p>`;

    bodyEl.innerHTML = `
      <div class="drawer-section">
        <h3>1. Trạng thái Máy Chủ &amp; Đồng bộ Code (Git / Engine)</h3>
        <div id="ctoDiagBox" class="note-box">
          ${
            dg
              ? `<div>Nhánh Git: <strong>${esc(dg.gitBranch || 'main')} @ ${esc(dg.gitHead || 'local')}</strong></div>
                 <div>Động cơ AI: <strong>${esc(aiSt.activeModel || aiSt.mode || 'agy')}</strong> · Phiên online: <strong>${Number(dg.activeSessionsCount || 1)}</strong></div>
                 <div>Bộ nhớ 3 tầng: <strong>${Number(mem.totalDocs || 0)}</strong> tài liệu · <strong>${Number(mem.totalRules || 0)}</strong> quy tắc sống</div>
                 <div>Hàng đợi Render: Đang quay <strong>${rq.activeJob ? rq.activeJob.recordId : '0'}</strong> · Chờ <strong>${Number(rq.queuedCount || 0)}</strong></div>
                 ${netUrls.length ? `<div style="margin-top:4px;font-size:11.5px;color:var(--text-muted)">Mạng nội bộ / Tailscale: <code>${esc(netUrls.slice(0, 2).join(' · '))}</code></div>` : ''}`
              : 'Đang tải thông số kỹ thuật từ Máy Chủ…'
          }
        </div>
        <div class="action-row">
          <button type="button" class="primary" data-cto-act="git_pull">Kéo Code Mới (git pull)</button>
          <button type="button" data-cto-act="sync_docs">Đồng Bộ Giao Diện &amp; Nạp Bộ Nhớ</button>
          <button type="button" data-cto-act="status">Làm Mới</button>
        </div>
      </div>

      <form id="ctoPinsForm" class="drawer-section">
        <h3>2. Mã PIN Phân Quyền 4 Ghế Chỉ Huy Từ Xa</h3>
        <div class="field-grid-2">
          <label class="field-label"><span>Ghế 3 — GĐ Công nghệ Vũ (CTO · Full Root)</span>
            <input name="ctoPin" value="${esc(sa.ctoPin && sa.ctoPin !== '***' ? sa.ctoPin : '')}" placeholder="6 chữ số riêng" minlength="4" required>
          </label>
          <label class="field-label"><span>Ghế 2 — Linh CEO (Duyệt 3 Cổng)</span>
            <input name="ceoPin" value="${esc(sa.ceoPin && sa.ceoPin !== '***' ? sa.ceoPin : '')}" placeholder="6 chữ số riêng" minlength="4" required>
          </label>
          <label class="field-label"><span>Ghế 4 — GĐ Sản xuất Tuân (Xưởng &amp; Quay)</span>
            <input name="producerPin" value="${esc(sa.producerPin && sa.producerPin !== '***' ? sa.producerPin : '')}" placeholder="6 chữ số riêng" minlength="4" required>
          </label>
          <label class="field-label"><span>Kiểm duyệt &amp; Lịch đăng Page (QA)</span>
            <input name="qaPin" value="${esc(sa.qaPin && sa.qaPin !== '***' ? sa.qaPin : '')}" placeholder="6 chữ số riêng" minlength="4" required>
          </label>
        </div>
        <div class="action-row">
          <button type="submit" class="primary">Lưu Mã PIN 4 Ghế</button>
        </div>
      </form>

      <form id="ctoMemoryForm" class="drawer-section">
        <h3>3. Ghi Quy Tắc Gốc Vào Bộ Nhớ 3 Tầng Của AI</h3>
        <div class="field-grid-2">
          <label class="field-label"><span>Tầng Bộ nhớ</span>
            <select name="tier" id="ctoMemTier">
              <option value="chung">Tầng Chung (Toàn bộ 14 AI)</option>
              <option value="rieng">Tầng Riêng (1 Nhân sự AI)</option>
            </select>
          </label>
          <label class="field-label"><span>Đích áp dụng (Mã nhân sự / Sổ chung)</span>
            <select name="target" id="ctoMemTarget">
              <option value="chi-dao-chu-du-an">Chỉ đạo Chủ tịch &amp; CTO (Toàn xưởng)</option>
              ${Object.values(STAFF_DIRECTORY)
                .map((stf) => `<option value="${esc(stf.key)}">${esc(stf.name)} (${esc(stf.key)})</option>`)
                .join('')}
            </select>
          </label>
        </div>
        <label class="field-label"><span>Nội dung quy tắc bắt buộc AI tuân thủ</span>
          <textarea name="rule" rows="3" placeholder="VD: Mọi cảnh mở màn Hook 3s đầu bắt buộc vào thẳng va chạm đạo cụ, cấm mở bằng cảnh giới thiệu không gian." required></textarea>
        </label>
        <div class="action-row">
          <button type="submit" class="primary">Ghi Vĩnh Viễn Vào Não AI</button>
        </div>
      </form>
    `;

    if (!ctoDiagnostics) {
      loadCtoDiagnostics();
    }
  } else if (drawerState.mode === 'guide') {
    headEl.innerHTML = `<div class="d-sub">Cẩm nang vận hành · Kèm ảnh chụp màn hình thật</div><h2>Hướng Dẫn Sử Dụng Văn Phòng Ảo</h2><div class="d-sub">Bấm vào mục lục để nhảy nhanh · Bấm vào ảnh bất kỳ để phóng to</div>`;
    if (!guideManualCache) {
      bodyEl.innerHTML = `<div class="drawer-section"><div class="note-box">Đang tải Cẩm nang hướng dẫn sử dụng…</div></div>`;
      loadGuideManual(false);
    } else if (guideManualCache.error) {
      bodyEl.innerHTML = `<div class="drawer-section"><div class="note-box">${esc(guideManualCache.error)}</div><div class="action-row"><button type="button" class="primary" data-guide-refresh="1">Thử tải lại</button></div></div>`;
    } else {
      const rendered = renderGuideMarkdown(guideManualCache.markdown || '');
      const tocHtml = rendered.sections.length
        ? `<nav class="guide-toc" aria-label="Mục lục nhanh hướng dẫn">${rendered.sections
            .map((s) => `<button type="button" data-guide-jump="${esc(s.id)}">${esc(s.short)}</button>`)
            .join('')}<button type="button" data-guide-refresh="1" title="Tải bản hướng dẫn mới nhất">↻ Làm mới</button></nav>`
        : '';
      bodyEl.innerHTML = `${tocHtml}<article class="guide-article">${rendered.html}</article>`;
    }
  }
}

function formatGuideInline(raw) {
  let out = esc(raw);
  out = out.replace(/`([^`]+)`/g, '<code>$1</code>');
  out = out.replace(/\*\*([^*]+)\*\*/g, '<strong>$1</strong>');
  out = out.replace(/\*([^*]+)\*/g, '<em>$1</em>');
  out = out.replace(/\[([^\]]+)\]\(([^)]+)\)/g, (_m, label, href) => {
    if (String(href).startsWith('#')) {
      return `<strong>${label}</strong>`;
    }
    const clean = safeUrl(href);
    return clean && clean !== '#'
      ? `<a href="${esc(clean)}" target="_blank" rel="noopener">${label}</a>`
      : label;
  });
  return out;
}

function renderGuideMarkdown(mdText) {
  const lines = String(mdText || '').replace(/\r\n/g, '\n').split('\n');
  const sections = [];
  const chunks = [];
  let i = 0;
  let skipQuickToc = false;

  while (i < lines.length) {
    const line = lines[i];
    const trimmed = line.trim();

    if (!trimmed) {
      i += 1;
      continue;
    }

    if (/^##\s+/.test(trimmed)) {
      const heading = trimmed.replace(/^##\s+/, '').trim();
      if (/^mục lục nhanh/i.test(heading)) {
        skipQuickToc = true;
        i += 1;
        continue;
      }
      skipQuickToc = false;
      const secId = `guide-sec-${sections.length + 1}`;
      const shortLbl = heading
        .replace(/Màn Hình \d+:\s*/i, '')
        .replace(/\s*\([^)]*\)\s*/g, '')
        .replace(/\s*&\s*Ai Được Bấm Gì/i, '')
        .replace(/\s*Kiểu Zalo/i, ' Zalo')
        .replace(/\s*Cho Từng Nhân Sự AI/i, '')
        .trim();
      sections.push({ id: secId, title: heading, short: shortLbl });
      chunks.push(`<h2 id="${secId}">${formatGuideInline(heading)}</h2>`);
      i += 1;
      continue;
    }

    if (skipQuickToc) {
      if (/^---+$/.test(trimmed)) {
        skipQuickToc = false;
      }
      i += 1;
      continue;
    }

    if (/^#\s+/.test(trimmed)) {
      chunks.push(`<h1>${formatGuideInline(trimmed.replace(/^#\s+/, '').trim())}</h1>`);
      i += 1;
      continue;
    }

    if (/^###\s+/.test(trimmed)) {
      chunks.push(`<h3>${formatGuideInline(trimmed.replace(/^###\s+/, '').trim())}</h3>`);
      i += 1;
      continue;
    }

    if (/^---+$/.test(trimmed)) {
      chunks.push('<hr>');
      i += 1;
      continue;
    }

    const imgMatch = trimmed.match(/^!\[([^\]]*)\]\(([^)]+)\)$/);
    if (imgMatch) {
      const alt = imgMatch[1] || 'Ảnh minh họa màn hình';
      const src = safeUrl(imgMatch[2]);
      if (src && src !== '#') {
        chunks.push(
          `<figure class="guide-figure"><img src="${esc(src)}" alt="${esc(alt)}" loading="lazy" data-zoom-img="${esc(src)}" data-zoom-alt="${esc(alt)}"><figcaption><span>${esc(alt)}</span><span>Bấm vào ảnh để phóng to</span></figcaption></figure>`
        );
      }
      i += 1;
      continue;
    }

    if (trimmed.startsWith('>')) {
      const quoteLines = [];
      while (i < lines.length && lines[i].trim().startsWith('>')) {
        quoteLines.push(formatGuideInline(lines[i].trim().replace(/^>\s?/, '')));
        i += 1;
      }
      chunks.push(`<blockquote>${quoteLines.join('<br>')}</blockquote>`);
      continue;
    }

    if (trimmed.startsWith('|') && i + 1 < lines.length && /^\|[\s:-]+\|/.test(lines[i + 1].trim())) {
      const parseRow = (rowStr) =>
        rowStr
          .trim()
          .replace(/^\|/, '')
          .replace(/\|$/, '')
          .split('|')
          .map((cell) => formatGuideInline(cell.trim()));
      const headers = parseRow(trimmed);
      i += 2;
      const bodyRows = [];
      while (i < lines.length && lines[i].trim().startsWith('|')) {
        bodyRows.push(parseRow(lines[i]));
        i += 1;
      }
      chunks.push(
        `<div class="guide-table-wrap"><table class="guide-table"><thead><tr>${headers
          .map((h) => `<th>${h}</th>`)
          .join('')}</tr></thead><tbody>${bodyRows
          .map((r) => `<tr>${r.map((c) => `<td>${c}</td>`).join('')}</tr>`)
          .join('')}</tbody></table></div>`
      );
      continue;
    }

    if (/^\d+\.\s+/.test(trimmed) || /^-\s+/.test(trimmed)) {
      const isOrdered = /^\d+\.\s+/.test(trimmed);
      const tag = isOrdered ? 'ol' : 'ul';
      const items = [];
      while (i < lines.length) {
        const curRaw = lines[i];
        const curTrim = curRaw.trim();
        if (!curTrim) break;
        const isMain = isOrdered ? /^\d+\.\s+/.test(curTrim) : /^-\s+/.test(curTrim) && !/^\s{2,}-\s+/.test(curRaw);
        const isNested = /^\s{2,}-\s+/.test(curRaw);
        if (isMain) {
          const itemTxt = curTrim.replace(isOrdered ? /^\d+\.\s+/ : /^-\s+/, '');
          items.push({ text: formatGuideInline(itemTxt), sub: [] });
          i += 1;
        } else if (isNested && items.length) {
          items[items.length - 1].sub.push(formatGuideInline(curTrim.replace(/^-\s+/, '')));
          i += 1;
        } else if (/^\s{2,}/.test(curRaw) && items.length) {
          items[items.length - 1].text += '<br>' + formatGuideInline(curTrim);
          i += 1;
        } else {
          break;
        }
      }
      chunks.push(
        `<${tag}>${items
          .map(
            (it) =>
              `<li>${it.text}${it.sub.length ? `<ul>${it.sub.map((s) => `<li>${s}</li>`).join('')}</ul>` : ''}</li>`
          )
          .join('')}</${tag}>`
      );
      continue;
    }

    chunks.push(`<p>${formatGuideInline(trimmed)}</p>`);
    i += 1;
  }

  return { sections, html: chunks.join('\n') };
}

async function loadGuideManual(forceRefresh = false) {
  if (staticHostMode) {
    guideManualCache = { error: 'Bạn đang xem bản tĩnh — hãy mở trực tiếp Văn phòng ảo trên Máy Chủ để xem Cẩm nang đầy đủ kèm ảnh.' };
    if (drawerState.open && drawerState.mode === 'guide') renderDrawer();
    return;
  }
  if (!forceRefresh && guideManualCache && guideManualCache.markdown) return;
  try {
    const res = await api('guide');
    guideManualCache = res && res.ok ? res : { error: 'Chưa tải được nội dung Cẩm nang.' };
  } catch (err) {
    guideManualCache = { error: 'Không tải được Cẩm nang: ' + err.message };
  }
  if (drawerState.open && drawerState.mode === 'guide') {
    renderDrawer();
  }
}

async function loadCtoDiagnostics() {
  if (!isRootArchitect || staticHostMode) return;
  try {
    ctoDiagnostics = await api('cto-ops');
    if (drawerState.open && drawerState.mode === 'cto_console' && !drawerDirty) {
      renderDrawer();
    }
  } catch (err) {
    const box = $('#ctoDiagBox');
    if (box) box.textContent = err.message;
  }
}

async function loadRadarStatus() {
  try {
    const stR = await api('radar-status');
    const box = $('#radarStatusBox');
    if (box) {
      box.innerHTML = `Bộ máy Trạm Muse: <strong style="color:${stR.engine_found ? '#4ade80' : '#f87171'}">${stR.engine_found ? 'Sẵn sàng' : 'Chưa gắn trên Máy Chủ'}</strong> · Profile Chrome: <strong>${stR.profile_initialized ? 'Sẵn sàng' : 'Chưa đăng nhập'}</strong> · Tiện ích Muse: <strong style="color:${stR.extension_installed ? '#4ade80' : '#fbbf24'}">${stR.extension_installed ? 'Đã cài' : 'Chưa cài'}</strong><br>Nguồn đang bật — VN: <strong>${stR.vn_watchlist_pages || 0}</strong> Page, <strong>${stR.vn_watchlist_groups || 0}</strong> Nhóm · US: <strong>${stR.us_watchlist_pages || 0}</strong> Page, <strong>${stR.us_watchlist_groups || 0}</strong> Nhóm<br>Hàng đợi nháp: Minh (<strong>${stR.minh_queue_count || 0}</strong>) · Vân (<strong>${stR.van_queue_count || 0}</strong>)`;
    }
    if (stR.liveScan && stR.liveScan.running) {
      window.halichiOnRadarProgress(stR.liveScan);
    }
    loadRadarWatchlist();
    loadRadarLogs();
  } catch (err) {
    const box = $('#radarStatusBox');
    if (box) box.textContent = err.message;
  }
}

async function loadRadarLogs() {
  const box = $('#radarLogBox');
  if (!box) return;
  try {
    const res = await api('radar-logs');
    if (!res.latestFile) {
      box.innerHTML = '';
      return;
    }
    box.innerHTML = `
      <div style="border:1px solid rgba(148,163,184,0.2);border-radius:10px;padding:10px;background:rgba(15,23,42,0.55)">
        <div style="display:flex;justify-content:space-between;align-items:center;gap:8px;margin-bottom:6px">
          <div style="font-size:12px;color:#cbd5e1"><strong>Nhật ký lần quét gần nhất:</strong> ${esc(res.latestFile)} (${esc(res.latestMtime || '')})</div>
          <button type="button" data-radar-refresh-logs="1" style="padding:3px 8px;font-size:11px">Làm mới</button>
        </div>
        <pre style="margin:0;max-height:180px;overflow:auto;font-size:11px;line-height:1.45;white-space:pre-wrap;color:#94a3b8">${esc(res.latestText || '(Trống)')}</pre>
        ${res.latestReplyText ? `<div style="margin-top:8px;padding-top:8px;border-top:1px solid rgba(148,163,184,0.2)"><div style="font-size:12px;color:#cbd5e1;margin-bottom:4px"><strong>Phản hồi gốc của Muse (${esc(res.latestReplyFile || '')}):</strong></div><pre style="margin:0;max-height:160px;overflow:auto;font-size:11px;line-height:1.45;white-space:pre-wrap;color:#fde68a">${esc(res.latestReplyText)}</pre></div>` : ''}
      </div>
    `;
  } catch {}
}

let radarWatchlistCache = null;

async function loadRadarWatchlist() {
  const box = $('#radarWatchlistBox');
  if (!box) return;
  try {
    const res = await api('radar-watchlist');
    radarWatchlistCache = res.watchlist || null;
    renderRadarWatchlist();
  } catch (err) {
    box.innerHTML = `<div class="note-box">${esc(err.message)}</div>`;
  }
}

function renderRadarWatchlist() {
  const box = $('#radarWatchlistBox');
  if (!box) return;
  const mkt = ($('#radarMarketSel')?.value === 'us') ? 'us' : 'vn';
  const canRadar = canOperateRoom(1);
  const mktObj = radarWatchlistCache?.markets?.[mkt] || {};
  const pages = (mktObj.watchlist_pages || []).map((x, i) => ({ ...x, _idx: i })).filter((x) => (x.url || '').trim());
  const groups = (mktObj.watchlist_groups || []).map((x, i) => ({ ...x, _idx: i })).filter((x) => (x.url || '').trim());

  const renderGroupList = (arr, kindKey, title) => {
    const rows = arr.length
      ? arr.map((it, idx) => `
          <div style="display:flex;align-items:center;justify-content:space-between;gap:8px;padding:6px 8px;border:1px solid rgba(148,163,184,0.2);border-radius:8px;margin-top:6px;background:rgba(15,23,42,0.45)">
            <div style="min-width:0;flex:1">
              <div style="font-size:12.5px;font-weight:600;color:${it.enabled === false ? '#94a3b8' : '#e2e8f0'}">${esc(it.name || it.url)} ${it.enabled === false ? '<span style="color:#fbbf24">(Đang tắt)</span>' : ''}</div>
              <div style="font-size:11px;color:#94a3b8;overflow:hidden;text-overflow:ellipsis;white-space:nowrap">${esc(it.url)}</div>
            </div>
            <div style="display:flex;gap:4px;flex-shrink:0">
              <button type="button" style="padding:3px 7px;font-size:11px" data-radar-wl-toggle="1" data-wl-market="${mkt}" data-wl-kind="${kindKey}" data-wl-idx="${it._idx}" ${canRadar ? '' : 'disabled'}>${it.enabled === false ? 'Bật' : 'Tắt'}</button>
              <button type="button" class="danger" style="padding:3px 7px;font-size:11px" data-radar-wl-remove="1" data-wl-market="${mkt}" data-wl-kind="${kindKey}" data-wl-idx="${it._idx}" ${canRadar ? '' : 'disabled'}>Xóa</button>
            </div>
          </div>`).join('')
      : `<div style="font-size:12px;color:#94a3b8;margin-top:4px">Chưa có link nào.</div>`;
    return `<div style="margin-top:10px"><div style="font-size:12.5px;font-weight:700;color:#cbd5e1">${title} (${arr.length})</div>${rows}</div>`;
  };

  box.innerHTML = `
    <div style="border-top:1px solid rgba(148,163,184,0.2);padding-top:12px">
      <h3 style="margin:0 0 8px 0;font-size:14px">Danh sách Page Đối Thủ &amp; Hội Nhóm (${mkt === 'us' ? 'Mỹ — US' : 'Việt Nam — VN'})</h3>
      <form id="radarWatchlistForm" style="display:flex;flex-direction:column;gap:8px;background:rgba(15,23,42,0.5);padding:10px;border-radius:10px;border:1px solid rgba(148,163,184,0.2)">
        <div class="field-grid-2">
          <label class="field-label"><span>Loại nguồn</span>
            <select name="kind">
              <option value="pages">Page Reels đối thủ</option>
              <option value="groups">Hội Nhóm Facebook</option>
            </select>
          </label>
          <label class="field-label"><span>Tên gợi nhớ (tùy chọn)</span>
            <input name="name" type="text" placeholder="VD: Rạp Phim Gia Đình A" />
          </label>
        </div>
        <label class="field-label"><span>Link Page hoặc Hội nhóm Facebook</span>
          <input name="url" type="text" required placeholder="https://www.facebook.com/..." />
        </label>
        <div class="action-row" style="margin-top:2px">
          <button type="submit" class="primary" ${canRadar ? '' : 'disabled'}>+ Thêm vào danh sách quét</button>
        </div>
      </form>
      ${renderGroupList(pages, 'pages', 'Page Reels đối thủ')}
      ${renderGroupList(groups, 'groups', 'Hội Nhóm Facebook')}
    </div>
  `;
}

function openDrawer(nextState) {
  drawerDirty = false;
  drawerState = { ...drawerState, ...nextState, open: true };
  renderPipelineBoard();
  renderDrawer();
}

function closeDrawer() {
  if (liveLoginState.open && String(liveLoginState.incidentId || '').startsWith('muse_acc_')) {
    stopLiveLoginInChat(false);
  }
  drawerDirty = false;
  drawerState.open = false;
  renderPipelineBoard();
  renderDrawer();
}

function renderApp(opts = {}) {
  renderTopbar();
  renderZaloWorkspace({ preserveComposer: Boolean(opts.background) });
  renderPipelineBoard();
  if (!opts.background || !isDrawerBusyWithInputOrVideo()) {
    renderDrawer();
  } else {
    patchOpenRecordProgressInPlace();
  }
}

function toast(msg, opts = {}) {
  const el = $('#toast');
  if (!el) return;
  const txt = String(msg || '');
  const sticky = Boolean(opts.sticky) || /^(Lỗi|Mất kết nối|Từ chối|Chỉ )/i.test(txt);
  clearTimeout(toast._t);
  if (sticky) {
    el.innerHTML = `<span style="margin-right:12px">${esc(txt)}</span><button type="button" data-dismiss-toast="1" style="padding:3px 8px;font-size:12px">Đóng</button>`;
    el.style.display = 'flex';
    el.style.alignItems = 'center';
  } else {
    el.textContent = txt;
    el.style.display = 'block';
    toast._t = setTimeout(() => {
      el.style.display = 'none';
    }, 3600);
  }
}

// ============================================================================
// UNIFIED EVENT DELEGATION
// ============================================================================
if ($('#hardReloadAppBtn')) {
  $('#hardReloadAppBtn').onclick = async () => {
    const btn = $('#hardReloadAppBtn');
    btn.disabled = true;
    btn.textContent = '↻ Đang tải...';
    try {
      if ('caches' in window) {
        const keys = await caches.keys();
        await Promise.all(keys.map((k) => caches.delete(k)));
      }
    } catch {}
    try {
      const u = new URL(window.location.href);
      u.searchParams.set('_r', String(Date.now()));
      window.location.replace(u.toString());
    } catch {
      window.location.reload();
    }
  };
}
$('#newFilmBtn').onclick = () => openDrawer({ mode: 'new_film' });
$('#pagesDrawerBtn').onclick = () => openDrawer({ mode: 'pages' });
const guideDrawerBtnEl = $('#guideDrawerBtn');
if (guideDrawerBtnEl) {
  guideDrawerBtnEl.onclick = () => openDrawer({ mode: 'guide' });
}
const alertModeBtnEl = $('#alertModeBtn');
if (alertModeBtnEl) {
  alertModeBtnEl.onclick = () => {
    const order = ['awaiting_only', 'all', 'silent'];
    const nextIdx = (order.indexOf(alertMode) + 1) % order.length;
    alertMode = order[nextIdx];
    localStorage.setItem('halichi_alert_mode', alertMode);
    renderTopbar();
    const names = {
      awaiting_only: 'Chế độ thông báo: Chỉ báo chuông khi cần Sếp xác nhận',
      all: 'Chế độ thông báo: Báo chuông mọi sự cố (kể cả AI tự sơ cứu)',
      silent: 'Chế độ thông báo: Im lặng (chỉ hiện chấm đỏ)',
    };
    toast(names[alertMode]);
    if (alertMode !== 'silent') playZaloChime(alertMode === 'all' ? 'healing' : 'awaiting');
  };
}
const guideLightboxEl = $('#guideLightbox');
if (guideLightboxEl) {
  guideLightboxEl.onclick = () => {
    guideLightboxEl.hidden = true;
    guideLightboxEl.innerHTML = '';
  };
  document.addEventListener('keydown', (ev) => {
    if (ev.key === 'Escape' && !guideLightboxEl.hidden) {
      guideLightboxEl.hidden = true;
      guideLightboxEl.innerHTML = '';
    }
  });
}
$('#actorBtn').onclick = () => openDrawer({ mode: 'actor' });
$('#drawerCloseBtn').onclick = () => closeDrawer();
$('#drawerBackdrop').onclick = () => closeDrawer();
const ctoConsoleBtnEl = $('#ctoConsoleBtn');
if (ctoConsoleBtnEl) {
  ctoConsoleBtnEl.onclick = () => {
    if (!isRootArchitect) return;
    ctoDiagnostics = null;
    openDrawer({ mode: 'cto_console' });
  };
}

$('#runShiftBtn').onclick = async (e) => {
  const btn = e.currentTarget;
  const prev = btn.textContent;
  const sessionHumanRole = window.halichiHumanRole || 'local_console';
  if (sessionHumanRole === 'viewer') return;
  btn.disabled = true;
  btn.textContent = 'AI đang rà việc…';
  try {
    let doneCnt = 0;
    if (isCeoAdmin()) {
      const res = await api('ai-staff/run', { mode: 'all', noMuse: true });
      doneCnt = Number(res.executedCount || 0);
    } else if (sessionHumanRole === 'human_producer') {
      for (const rm of [1, 2]) {
        const res = await api('ai-staff/run', { mode: 'room', room: rm, noMuse: true });
        doneCnt += Number(res.executedCount || 0);
      }
    } else if (sessionHumanRole === 'human_qa') {
      for (const rm of [3, 4, 5]) {
        const res = await api('ai-staff/run', { mode: 'room', room: rm, noMuse: true });
        doneCnt += Number(res.executedCount || 0);
      }
    } else {
      const res = await api('ai-staff/run', { mode: 'person', person: currentProfile.username || 'hanh', noMuse: true });
      doneCnt = Number(res.executedCount || 0);
    }
    await sync();
    toast(doneCnt > 0 ? `Nhân sự AI vừa xử lý xong ${doneCnt} đầu việc.` : 'Các trạm trong quyền đã rà xong, không còn việc tồn tự động.');
  } catch (err) {
    toast('Lỗi chạy ca AI: ' + err.message, { sticky: true });
  } finally {
    btn.disabled = false;
    btn.textContent = prev;
  }
};

document.addEventListener('keydown', (e) => {
  if (e.key === 'Escape' && drawerState.open) {
    closeDrawer();
  }
});

document.addEventListener('input', (e) => {
  if (e.target.id === 'zaloChatInput') {
    zaloDraftText = e.target.value;
  }
  const drawerEl = $('#drawer');
  if (drawerEl && !drawerEl.hidden && drawerEl.contains(e.target)) {
    drawerDirty = true;
  }
});

$('#marketFilter').onchange = (e) => {
  marketFilter = e.target.value;
  renderPipelineBoard();
};

$('#pageFilter').onchange = (e) => {
  pageFilter = e.target.value;
  renderPipelineBoard();
};

$('#searchInput').oninput = (e) => {
  searchQuery = e.target.value;
  renderPipelineBoard();
};

document.addEventListener('change', (e) => {
  const drawerEl = $('#drawer');
  if (drawerEl && !drawerEl.hidden && drawerEl.contains(e.target)) {
    drawerDirty = true;
  }
  if (e.target.id === 'radarMarketSel') {
    drawerState.radarMarket = e.target.value;
  } else if (e.target.id === 'radarModeSel') {
    drawerState.radarMode = e.target.value;
  } else if (e.target.id === 'newFilmMarket') {
    const rInp = $('#newFilmResearcher');
    if (rInp) {
      rInp.value = e.target.value === 'Nước ngoài' ? 'Vân Xu hướng Ngoại' : 'Minh Xu hướng Việt';
    }
  } else if (e.target.id === 'decisionSelect') {
    const tInp = $('#nextEpisodeTitle');
    if (tInp) {
      tInp.disabled = e.target.value === 'Dừng';
      tInp.required = !tInp.disabled;
    }
  } else if (e.target.id === 'ctoMemTier') {
    const tgtSel = $('#ctoMemTarget');
    if (tgtSel) {
      if (e.target.value === 'chung') {
        tgtSel.value = 'chi-dao-chu-du-an';
      } else if (tgtSel.value === 'chi-dao-chu-du-an') {
        tgtSel.value = 'hanh';
      }
    }
  }
});

document.addEventListener('click', async (e) => {
  const zoomImg = e.target.closest('[data-zoom-img]');
  if (zoomImg) {
    const lb = $('#guideLightbox');
    const cleanSrc = safeUrl(zoomImg.dataset.zoomImg);
    if (lb && cleanSrc && cleanSrc !== '#') {
      lb.innerHTML = `<img src="${esc(cleanSrc)}" alt="${esc(zoomImg.dataset.zoomAlt || '')}"><span>${esc(zoomImg.dataset.zoomAlt || '')} · Bấm bất kỳ đâu hoặc nhấn Esc để đóng</span>`;
      lb.hidden = false;
    }
    return;
  }
  const liveImg = e.target.closest('#liveLoginImg');
  if (liveImg && liveLoginState.open) {
    const rect = liveImg.getBoundingClientRect();
    if (rect.width > 0 && rect.height > 0) {
      const rx = ((e.clientX - rect.left) / rect.width) * liveLoginState.width;
      const ry = ((e.clientY - rect.top) / rect.height) * liveLoginState.height;
      api('live-login/input', { action: 'click', x: Math.round(rx), y: Math.round(ry) })
        .then(() => setTimeout(pollLiveLoginFrame, 180))
        .catch(() => {});
    }
    return;
  }
  const b = e.target.closest('button, [data-jump-record-chat]');
  if (!b) return;
  const d = b.dataset;

  if (d.dismissToast) {
    $('#toast').style.display = 'none';
    return;
  }
  if (d.mainView) {
    activeMainView = d.mainView;
    renderApp();
    return;
  }
  if (d.s4Filter) {
    station4Filter = d.s4Filter;
    renderPipelineBoard();
    return;
  }
  if (d.s2ApproveChat || d.s2ApproveForm) {
    const recId = d.s2ApproveChat || d.s2ApproveForm;
    b.disabled = true;
    try {
      const payload = { id: recId, startProduction: true };
      if (d.s2ApproveForm) {
        const fEl = $('#recordEditForm');
        if (fEl) {
          const fd = new FormData(fEl);
          payload.page = String(fd.get('page') || '').trim();
          payload.script = String(fd.get('script') || '');
          payload.caption = String(fd.get('caption') || '');
        }
      }
      await api('script-approve', payload);
      drawerDirty = false;
      toast('Đã duyệt kịch bản và bắt đầu sản xuất video trên Máy Chủ!');
      await sync();
    } catch (err) {
      toast(err.message, { sticky: true });
    } finally {
      b.disabled = false;
    }
    return;
  }
  if (d.s2RewriteForm) {
    const recId = d.s2RewriteForm;
    const note = prompt('Sếp muốn biên kịch AI sửa lại điểm nào trong kịch bản? (Có thể để trống để AI viết mới hay hơn):', '');
    if (note === null) return;
    b.disabled = true;
    try {
      await api('script-rewrite', { id: recId, feedback: note });
      toast('Đã giao Biên kịch AI viết lại kịch bản — xong sẽ báo Sếp ngay!');
      await sync();
    } catch (err) {
      toast(err.message, { sticky: true });
    } finally {
      b.disabled = false;
    }
    return;
  }
  if (d.openMuseAccounts) {
    openDrawer({ mode: 'muse_accounts' });
    api('muse/accounts')
      .then((res) => {
        window._museAccountsCache = res;
        if (drawerState.open && drawerState.mode === 'muse_accounts') {
      renderDrawer();
      const db = $('#drawerBody');
      if (db) db.scrollTop = 0;
      $('#liveLoginPanel')?.scrollIntoView({ behavior: 'smooth', block: 'start' });
    }
      })
      .catch((err) => toast(err.message, { sticky: true }));
    return;
  }
  if (d.museAccLive) {
    startLiveMuseAccountRemote(Number(d.museAccLive), d.museAccName || '');
    return;
  }
  if (d.museAccOpen) {
    b.disabled = true;
    api('muse/accounts/open', { accountId: Number(d.museAccOpen) })
      .then((res) => toast(res.detail || `Đã gửi lệnh mở tài khoản Muse #${d.museAccOpen} trên Máy Chủ.`))
      .catch((err) => toast(err.message, { sticky: true }))
      .finally(() => {
        b.disabled = false;
      });
    return;
  }
  if (d.openS4Profiles !== undefined) {
    station4EditId = null;
    station4PrefillPage = d.openS4Profiles && d.openS4Profiles !== '1' ? d.openS4Profiles : '';
    openDrawer({ mode: 'station4_profiles' });
    loadStation4Profiles().then(() => {
      if (drawerState.open && drawerState.mode === 'station4_profiles') renderDrawer();
    });
    return;
  }
  if (d.s4Autoconnect) {
    b.disabled = true;
    try {
      const res = await api('station4/profiles/open-and-connect', { id: d.s4Autoconnect });
      if (Array.isArray(res.profiles)) station4Profiles = res.profiles;
      toast('Đã mở trình duyệt hồ sơ trên Máy Chủ — mời Sếp đăng nhập Via & Muse, AI đang canh để tự bấm Kết nối!');
      if (drawerState.open && (drawerState.mode === 'station4_profiles' || drawerState.mode === 'record')) {
        renderDrawer();
      }
      if (activeMainView === 'board') renderPipelineBoard();
    } catch (err) {
      toast(err.message, { sticky: true });
    } finally {
      b.disabled = false;
    }
    return;
  }
  if (d.s4Launch) {
    const [pid, mode] = String(d.s4Launch).split(':');
    b.disabled = true;
    try {
      const res = await api('station4/profiles/launch', { id: pid, mode: mode || 'both' });
      if (Array.isArray(res.profiles)) station4Profiles = res.profiles;
      toast(`Đã mở trình duyệt riêng cho hồ sơ trên Máy Chủ (đã bật đủ 2 lớp bảo vệ + Muse).`);
      if (drawerState.open && (drawerState.mode === 'station4_profiles' || drawerState.mode === 'record')) {
        renderDrawer();
      }
      if (activeMainView === 'board') renderPipelineBoard();
    } catch (err) {
      toast(err.message, { sticky: true });
    } finally {
      b.disabled = false;
    }
    return;
  }
  if (d.s4Close) {
    b.disabled = true;
    try {
      const res = await api('station4/profiles/close', { id: d.s4Close });
      if (Array.isArray(res.profiles)) station4Profiles = res.profiles;
      toast('Đã đóng cửa sổ trình duyệt của hồ sơ trên Máy Chủ.');
      if (drawerState.open && drawerState.mode === 'station4_profiles') renderDrawer();
    } catch (err) {
      toast(err.message, { sticky: true });
    } finally {
      b.disabled = false;
    }
    return;
  }
  if (d.s4ToggleVia) {
    const cur = station4Profiles.find((p) => p.id === d.s4ToggleVia);
    if (!cur) return;
    const order = ['not_logged_in', 'logged_in', 'checkpoint'];
    const next = order[(order.indexOf(cur.viaStatus || 'not_logged_in') + 1) % order.length];
    try {
      const res = await api('station4/profiles/status', { id: cur.id, viaStatus: next });
      if (Array.isArray(res.profiles)) station4Profiles = res.profiles;
      renderDrawer();
    } catch (err) {
      toast(err.message, { sticky: true });
    }
    return;
  }
  if (d.s4ToggleMuse) {
    const cur = station4Profiles.find((p) => p.id === d.s4ToggleMuse);
    if (!cur) return;
    const next = cur.museStatus === 'logged_in' ? 'not_logged_in' : 'logged_in';
    try {
      const res = await api('station4/profiles/status', { id: cur.id, museStatus: next });
      if (Array.isArray(res.profiles)) station4Profiles = res.profiles;
      renderDrawer();
    } catch (err) {
      toast(err.message, { sticky: true });
    }
    return;
  }
  if (d.s4Edit) {
    station4EditId = d.s4Edit;
    station4PrefillPage = '';
    renderDrawer();
    const formEl = $('#s4ProfileForm');
    if (formEl) formEl.scrollIntoView({ behavior: 'smooth', block: 'nearest' });
    return;
  }
  if (d.s4CancelEdit) {
    station4EditId = null;
    renderDrawer();
    return;
  }
  if (d.s4Del) {
    const cur = station4Profiles.find((p) => p.id === d.s4Del);
    if (!confirm(`Xóa hồ sơ Via & Muse của Page "${cur?.pageName || ''}" khỏi danh sách?`)) return;
    try {
      const res = await api('station4/profiles/delete', { id: d.s4Del });
      if (Array.isArray(res.profiles)) station4Profiles = res.profiles;
      if (station4EditId === d.s4Del) station4EditId = null;
      toast('Đã xóa hồ sơ khỏi Trạm 4.');
      renderDrawer();
      if (activeMainView === 'board') renderPipelineBoard();
    } catch (err) {
      toast(err.message, { sticky: true });
    }
    return;
  }
  if (d.zaloChan) {
    activeZaloChannel = d.zaloChan;
    _lastZaloStreamSig = '';
    renderZaloWorkspace();
    return;
  }
  if (d.zaloFill) {
    const inp = $('#zaloChatInput');
    if (inp && !inp.disabled) {
      inp.value = d.zaloFill;
      zaloDraftText = inp.value;
      inp.focus();
      const gapIdx = inp.value.indexOf('  ');
      const pos = gapIdx >= 0 ? gapIdx + 1 : inp.value.length;
      try {
        inp.setSelectionRange(pos, pos);
      } catch {}
    }
    return;
  }
  if (d.jumpRecordChat) {
    jumpToRecordChat(d.jumpRecordChat);
    return;
  }
  if (d.zaloQuickReject) {
    const recId = d.zaloQuickReject;
    const recObj = cleanFilmRecords().find((x) => x.id === recId);
    const ideaName = cleanIdeaTitle(recObj?.title || recId);
    if (!confirm(`Loại bỏ ý tưởng "${ideaName}" khỏi danh sách chờ duyệt?`)) return;
    b.disabled = true;
    try {
      await api('write', { id: recId, action: 'delete' });
      _lastZaloStreamSig = '';
      await sync();
      toast(`Đã loại bỏ ý tưởng "${ideaName}".`);
    } catch (err) {
      toast(err.message, { sticky: true });
    } finally {
      b.disabled = false;
    }
    return;
  }
  if (d.zaloQuickReturn) {
    const recId = d.zaloQuickReturn;
    const recObj = cleanFilmRecords().find((x) => x.id === recId);
    const ideaName = cleanIdeaTitle(recObj?.title || recId);
    const reason = prompt(`Nhập lý do trả sửa tập "${ideaName}" về Xưởng Sản Xuất:`);
    if (!reason || !reason.trim()) return;
    b.disabled = true;
    try {
      await api('chat/send', {
        channel: activeZaloChannel,
        text: `trả sửa ${recId}: ${reason.trim()}`,
        senderDisplay: currentProfile.name,
      });
      _lastZaloStreamSig = '';
      await sync();
      toast(`Đã trả sửa tập "${ideaName}" về Xưởng Sản Xuất.`);
    } catch (err) {
      toast(err.message, { sticky: true });
    } finally {
      b.disabled = false;
    }
    return;
  }
  if (d.zaloDec72h && d.decVal) {
    const recId = d.zaloDec72h;
    const recObj = cleanFilmRecords().find((x) => x.id === recId);
    const ideaName = cleanIdeaTitle(recObj?.title || recId);
    b.disabled = true;
    try {
      await api('decision', { id: recId, decision: d.decVal, conclusion: `Chốt trực tiếp trong nhóm chat: ${d.decVal}` });
      _lastZaloStreamSig = '';
      await sync();
      toast(`Đã chốt 72h cho "${ideaName}": ${d.decVal}.`);
    } catch (err) {
      toast(err.message, { sticky: true });
    } finally {
      b.disabled = false;
    }
    return;
  }
  if (d.zaloQuickApprove) {
    const recId = d.zaloQuickApprove;
    const prev = b.textContent;
    b.disabled = true;
    b.textContent = 'Đang duyệt…';
    try {
      const res = await api('chat/send', {
        channel: activeZaloChannel,
        text: 'duyệt ' + recId,
        senderDisplay: currentProfile.name,
      });
      _lastZaloStreamSig = '';
      await sync();
      const recObj = cleanFilmRecords().find((x) => x.id === recId);
      const ideaName = cleanIdeaTitle(recObj?.title || recId);
      if (res?.toolResult?.executed === false) {
        toast(res?.replies?.[0]?.text || 'Chưa đủ quyền duyệt cổng này.', { sticky: true });
      } else {
        toast(`Đã duyệt "${ideaName}" sang trạm kế tiếp.`);
      }
    } catch (err) {
      toast(err.message, { sticky: true });
    } finally {
      b.disabled = false;
      b.textContent = prev;
    }
    return;
  }
  if (d.ctoAct) {
    if (!isRootArchitect) return;
    const prev = b.textContent;
    b.disabled = true;
    b.textContent = 'Đang thực thi…';
    try {
      const res = await api('cto-ops', { action: d.ctoAct });
      ctoDiagnostics = res;
      drawerDirty = false;
      renderDrawer();
      toast(res.message || 'Đã cập nhật thông số Quản trị Hệ thống.');
    } catch (err) {
      toast('Lỗi Quản trị CTO: ' + err.message, { sticky: true });
    } finally {
      b.disabled = false;
      b.textContent = prev;
    }
    return;
  }
  if (d.pipeFilter) {
    pipeFilter = d.pipeFilter;
    renderTopbar();
    renderPipelineBoard();
    return;
  }
  if (d.openRecord) {
    openDrawer({ mode: 'record', recordId: d.openRecord });
    return;
  }
  if (d.openStaff) {
    const [sk, rm] = d.openStaff.split(':');
    openDrawer({ mode: 'staff', staffKey: sk, roomIdx: Number(rm || 0) });
    return;
  }
  if (d.openRadar) {
    openDrawer({ mode: 'radar', radarMarket: d.openRadar });
    return;
  }
  if (d.guideJump) {
    const bodyEl = $('#drawerBody');
    const secEl = document.getElementById(d.guideJump);
    if (bodyEl && secEl) {
      const tocEl = bodyEl.querySelector('.guide-toc');
      const tocBottom = tocEl ? tocEl.getBoundingClientRect().bottom + 10 : bodyEl.getBoundingClientRect().top + 12;
      const delta = secEl.getBoundingClientRect().top - tocBottom;
      bodyEl.scrollTo({ top: Math.max(0, bodyEl.scrollTop + delta), behavior: 'smooth' });
    }
    return;
  }
  if (d.guideRefresh) {
    guideManualCache = null;
    renderDrawer();
    loadGuideManual(true);
    return;
  }
    if (d.mentionTag) {
    const inp = $('#roomChatInput');
    if (inp) {
      inp.value = d.mentionTag + inp.value.replace(/^@[^ ]+\s*/, '');
      drawerDirty = true;
      inp.focus();
    }
    return;
  }
  if (d.reworkTag) {
    const ta = $('#recordEditForm textarea[name="feedback"]');
    if (ta) {
      const cur = ta.value.replace(/^\[Lỗi [^\]]+\]\s*/, '');
      ta.value = d.reworkTag + cur;
      drawerDirty = true;
      ta.focus();
    }
    return;
  }
  if (d.setSubstep) {
    const recId = d.setSubstep;
    const sval = Number(d.sval || 0);
    const sname = d.sname || '';
    const r = items.find((x) => x.id === recId);
    try {
      await api('write', { id: recId, revision: r?.rev, action: 'substep', data: { substep: sval, stepName: sname } });
      await sync();
      toast(`Đã chuyển sang ${sname}`);
    } catch (err) {
      toast(err.message, { sticky: true });
    }
    return;
  }
  if (d.rqEnqueue) {
    const recId = d.rqEnqueue;
    const allowFb = d.rqFallback === '1';
    b.disabled = true;
    try {
      if (window.HalichiBridge?.enqueueRender) {
        await window.HalichiBridge.enqueueRender(recId, allowFb);
      } else {
        await api('film-trigger', { id: recId, mode: allowFb ? 'fallback' : 'auto' });
      }
      await sync();
      toast('Đã đưa tập phim vào hàng đợi Sản xuất Video trên Máy Chủ.');
    } catch (err) {
      toast('Lỗi xếp hàng quay: ' + err.message, { sticky: true });
    } finally {
      b.disabled = false;
    }
    return;
  }
  if (d.rqCancel) {
    b.disabled = true;
    try {
      await window.HalichiBridge.cancelRender(d.rqCancel);
      await sync();
      toast('Đã hủy lượt chờ quay.');
    } catch (err) {
      toast(err.message, { sticky: true });
    } finally {
      b.disabled = false;
    }
    return;
  }
  if (d.aiRunRoom != null) {
    const rmIdx = Number(d.aiRunRoom);
    const prev = b.textContent;
    b.disabled = true;
    b.textContent = 'Đang chạy…';
    try {
      const res = await api('ai-staff/run', { mode: 'room', room: rmIdx });
      await sync();
      const cntDone = Number(res.executedCount || 0);
      toast(cntDone > 0 ? `Nhân sự AI vừa xử lý ${cntDone} tập phim.` : 'Trạm hiện chưa có tập phim mới cần xử lý tự động.');
    } catch (err) {
      toast('Lỗi gọi AI trạm: ' + err.message, { sticky: true });
    } finally {
      b.disabled = false;
      b.textContent = prev;
    }
    return;
  }
  if (d.aiRunPerson) {
    const sk = d.aiRunPerson;
    const prev = b.textContent;
    b.disabled = true;
    b.textContent = 'AI đang xử lý…';
    try {
      const res = await api('ai-staff/run', { mode: 'person', person: sk });
      await sync();
      const cntDone = Number(res.executedCount || 0);
      toast(cntDone > 0 ? `Đã xử lý xong ${cntDone} tác vụ.` : 'Nhân sự hiện không có thẻ việc tồn cần chạy thêm.');
    } catch (err) {
      toast('Lỗi chạy AI: ' + err.message, { sticky: true });
    } finally {
      b.disabled = false;
      b.textContent = prev;
    }
    return;
  }
  if (d.delPage) {
    try {
      await api('hub', { action: 'del_page', id: d.delPage });
      await sync();
      toast('Đã xóa Page khỏi danh sách.');
    } catch (err) {
      toast(err.message, { sticky: true });
    }
    return;
  }
  if (d.switchActor) {
    const targetKey = d.switchActor;
    const acc = accounts.find((a) => a.username === targetKey);
    if (!acc) return;
    if (!staticHostMode && window.halichiSessionToken) {
      const sRes = await api('session', { actor: acc.username }).catch((err) => ({ ok: false, error: err?.message }));
      if (!sRes || !sRes.ok) {
        toast(sRes?.error || 'Không thể chuyển sang vai này.', { sticky: true });
        return;
      }
      window.halichiSessionActor = sRes.actor;
    }
    if ((window.halichiHumanRole || 'local_console') === 'local_console') {
      isRootArchitect = ['owner', 'linh'].includes(acc.username);
      window.halichiIsRootArchitect = isRootArchitect;
    }
    currentProfile = {
      username: acc.username,
      name: acc.name,
      role: acc.role,
      initials: makeInitials(acc.name),
      roleType: acc.roleType || 'member',
    };
    renderApp();
    toast(`Đang thao tác dưới vai: ${acc.name}`);
    return;
  }
  if (d.radarSetup) {
    b.disabled = true;
    try {
      const res = await api('radar-scan', { action: 'setup' });
      const out = $('#radarOutputBox');
      if (out) out.innerHTML = `<div class="note-box">${esc(res.message || 'Đã mở Chrome Trạm Muse.')}</div>`;
    } catch (err) {
      const out = $('#radarOutputBox');
      if (out) out.innerHTML = `<div class="note-box" style="border-color:#ef4444;background:rgba(239,68,68,0.14);color:#fecaca"><strong>Không thể mở Chrome Trạm Muse:</strong> ${esc(err.message)}</div>`;
      toast(err.message, { sticky: true });
    } finally {
      b.disabled = false;
    }
    return;
  }
  if (d.radarScan) {
    const market = $('#radarMarketSel')?.value || 'vn';
    const mode = $('#radarModeSel')?.value || 'both';
    b.disabled = true;
    try {
      const res = await api('radar-scan', { action: 'scan', market, mode });
      const out = $('#radarOutputBox');
      if (out) out.innerHTML = `<div class="note-box">${esc(res.message || 'Đã kích hoạt quét Radar Kép.')}</div>`;
      toast(`Đã kích hoạt quét Radar (${market.toUpperCase()}).`);
    } catch (err) {
      const out = $('#radarOutputBox');
      if (out) out.innerHTML = `<div class="note-box" style="border-color:#ef4444;background:rgba(239,68,68,0.14);color:#fecaca"><strong>Chưa thể chạy Quét Tự Động:</strong> ${esc(err.message)}</div>`;
      toast(err.message, { sticky: true });
    } finally {
      b.disabled = false;
    }
    return;
  }
  if (d.dismissIncPopup) {
    const pop = $('#zaloIncidentPopup');
    if (pop) pop.hidden = true;
    return;
  }
  if (d.jumpIncChan) {
    const pop = $('#zaloIncidentPopup');
    if (pop) pop.hidden = true;
    if (drawerState.open) closeDrawer();
    activeMainView = 'zalo';
    activeZaloChannel = String(d.jumpIncChan);
    _lastZaloStreamSig = '';
    renderApp();
    return;
  }
  if (d.llTab) {
    api('live-login/input', { action: 'switch_tab', tab: d.llTab })
      .then(() => {
        liveLoginState.activeTab = d.llTab;
        _lastZaloStreamSig = '';
        renderZaloWorkspace({ preserveComposer: true });
        if (drawerState.open && drawerState.mode === 'muse_accounts') {
      renderDrawer();
      const db = $('#drawerBody');
      if (db) db.scrollTop = 0;
      $('#liveLoginPanel')?.scrollIntoView({ behavior: 'smooth', block: 'start' });
    }
        setTimeout(pollLiveLoginFrame, 200);
      })
      .catch((err) => toast(err.message, { sticky: true }));
    return;
  }
  if (d.llAutoconnect) {
    b.disabled = true;
    toast('AI đang tự gửi lệnh nối Facebook và bấm nút Kết nối trên Muse...');
    api('live-login/input', { action: 'auto_connect_muse' })
      .then(() => setTimeout(pollLiveLoginFrame, 300))
      .catch((err) => toast(err.message, { sticky: true }))
      .finally(() => {
        b.disabled = false;
      });
    return;
  }
  if (d.llFinish) {
    stopLiveLoginInChat(true);
    return;
  }
  if (d.llClose) {
    stopLiveLoginInChat(false);
    return;
  }
  if (d.llToggleMask) {
    liveLoginState.maskInput = !liveLoginState.maskInput;
    const inp = $('#liveLoginTypeInput');
    if (inp) inp.type = liveLoginState.maskInput ? 'password' : 'text';
    b.textContent = liveLoginState.maskInput ? '👁 Hiện' : '🙈 Ẩn';
    return;
  }
  if (d.llSendText || d.llSendEnter) {
    const inp = $('#liveLoginTypeInput');
    const txt = inp ? inp.value : '';
    api('live-login/input', { action: 'type', text: txt, pressEnter: Boolean(d.llSendEnter) })
      .then(() => {
        if (inp) inp.value = '';
        setTimeout(pollLiveLoginFrame, 220);
      })
      .catch((err) => toast(err.message, { sticky: true }));
    return;
  }
  if (d.llKey) {
    api('live-login/input', { action: 'key', key: d.llKey })
      .then(() => setTimeout(pollLiveLoginFrame, 180))
      .catch(() => {});
    return;
  }
  if (d.incAct && d.incId) {
    if (d.incAct === 'open_live_login' || d.incAct === 'open_muse_chrome') {
      startLiveLoginInChat(d.incId, 'room1', 'muse');
      return;
    }
    b.disabled = true;
    try {
      const res = await api('incidents/action', {
        incidentId: d.incId,
        actionId: d.incAct,
      });
      if (res.incident) {
        const idx = incidents.findIndex((x) => x.id === res.incident.id);
        if (idx >= 0) incidents[idx] = res.incident;
        else incidents.unshift(res.incident);
      }
      toast(res.message || 'Đã gửi xác nhận xử lý sự cố.');
      renderTopbar();
      renderZaloWorkspace({ preserveComposer: true });
    } catch (err) {
      toast(err.message, { sticky: true });
    } finally {
      b.disabled = false;
    }
    return;
  }
  if (d.radarRefreshLogs) {
    loadRadarLogs();
    loadRadarStatus();
    return;
  }
  if (d.radarWlToggle || d.radarWlRemove) {
    const action = d.radarWlRemove ? 'remove' : 'toggle';
    b.disabled = true;
    try {
      const res = await api('radar-watchlist', {
        market: d.wlMarket || 'vn',
        kind: d.wlKind || 'pages',
        action,
        index: Number(d.wlIdx ?? -1),
      });
      radarWatchlistCache = res.watchlist || radarWatchlistCache;
      renderRadarWatchlist();
      loadRadarStatus();
      toast(action === 'remove' ? 'Đã xóa nguồn khỏi danh sách quét.' : 'Đã cập nhật trạng thái nguồn quét.');
    } catch (err) {
      toast(err.message, { sticky: true });
    } finally {
      b.disabled = false;
    }
    return;
  }
  if (d.radarPrompt) {
    const market = $('#radarMarketSel')?.value || 'vn';
    const mode = $('#radarModeSel')?.value || 'both';
    try {
      const res = await api('radar-scan', { action: 'prompt', market, mode });
      const out = $('#radarOutputBox');
      if (out) {
        out.innerHTML = `<textarea readonly rows="6" style="font-family:monospace;font-size:11.5px">${esc(res.prompt || '')}</textarea>`;
      }
      if (navigator.clipboard && res.prompt) {
        navigator.clipboard.writeText(res.prompt).catch(() => {});
        toast('Đã sao chép lệnh Radar vào bộ nhớ tạm.');
      }
    } catch (err) {
      toast(err.message, { sticky: true });
    }
  }
});

document.addEventListener('change', (e) => {
  if (e.target && e.target.id === 'radarMarketSel') {
    drawerState.radarMarket = e.target.value;
    renderRadarWatchlist();
  }
});

document.addEventListener('keydown', (e) => {
  if (e.key === 'Enter' && e.target && e.target.id === 'liveLoginTypeInput' && liveLoginState.open) {
    e.preventDefault();
    const txt = e.target.value || '';
    api('live-login/input', { action: 'type', text: txt, pressEnter: true })
      .then(() => {
        e.target.value = '';
        setTimeout(pollLiveLoginFrame, 220);
      })
      .catch(() => {});
  }
});

document.addEventListener('wheel', (e) => {
  if (liveLoginState.open && e.target && e.target.id === 'liveLoginImg') {
    e.preventDefault();
    api('live-login/input', { action: 'scroll', deltaY: Math.round(e.deltaY || 240) })
      .then(() => setTimeout(pollLiveLoginFrame, 200))
      .catch(() => {});
  }
}, { passive: false });

document.addEventListener('submit', async (e) => {
  const f = e.target;

  if (f.id === 's4QuickOpenForm') {
    e.preventDefault();
    const fd = new FormData(f);
    const pageName = String(fd.get('pageName') || '').trim();
    const market = String(fd.get('market') || 'Việt Nam').trim();
    if (!pageName) {
      toast('Vui lòng chọn Page trước khi mở hồ sơ.', { sticky: true });
      return;
    }
    const submitBtn = f.querySelector('button[type="submit"]');
    if (submitBtn) submitBtn.disabled = true;
    try {
      const res = await api('station4/profiles/open-and-connect', { pageName, market });
      if (Array.isArray(res.profiles)) station4Profiles = res.profiles;
      station4PrefillPage = '';
      toast(`Đã mở trình duyệt riêng cho Page "${pageName}" trên Máy Chủ — mời Sếp đăng nhập Via & Muse, AI sẽ tự gửi lệnh và bấm Kết nối!`);
      renderDrawer();
      if (activeMainView === 'board') renderPipelineBoard();
    } catch (err) {
      toast(err.message, { sticky: true });
    } finally {
      if (submitBtn) submitBtn.disabled = false;
    }
    return;
  }

  if (f.id === 's4ProfileForm') {
    e.preventDefault();
    const fd = new FormData(f);
    const payload = {
      id: String(fd.get('id') || '').trim(),
      pageName: String(fd.get('pageName') || '').trim(),
      market: String(fd.get('market') || 'Việt Nam').trim(),
      viaName: String(fd.get('viaName') || '').trim(),
      viaUid: String(fd.get('viaUid') || '').trim(),
      museAccount: String(fd.get('museAccount') || '').trim(),
      devicePresetId: String(fd.get('devicePresetId') || '').trim(),
      shieldDevice: fd.get('shieldDevice') !== null,
      shieldWebrtc: fd.get('shieldWebrtc') !== null,
      notes: String(fd.get('notes') || '').trim(),
    };
    try {
      const res = await api('station4/profiles', payload);
      if (Array.isArray(res.profiles)) station4Profiles = res.profiles;
      station4EditId = null;
      station4PrefillPage = '';
      toast(payload.id ? 'Đã cập nhật hồ sơ Trạm 4!' : 'Đã thêm hồ sơ 1 Via – 1 Muse – 1 Page thành công!');
      renderDrawer();
      if (activeMainView === 'board') renderPipelineBoard();
    } catch (err) {
      toast(err.message, { sticky: true });
    }
    return;
  }

  if (f.id === 'radarWatchlistForm') {
    e.preventDefault();
    const market = $('#radarMarketSel')?.value || 'vn';
    const fd = new FormData(f);
    try {
      const res = await api('radar-watchlist', {
        market,
        kind: fd.get('kind') || 'pages',
        action: 'add',
        name: fd.get('name') || '',
        url: fd.get('url') || '',
      });
      radarWatchlistCache = res.watchlist || radarWatchlistCache;
      f.reset();
      renderRadarWatchlist();
      loadRadarStatus();
      toast('Đã thêm nguồn vào danh sách quét Radar!');
    } catch (err) {
      const out = $('#radarOutputBox');
      if (out) out.innerHTML = `<div class="note-box" style="border-color:#ef4444;background:rgba(239,68,68,0.14);color:#fecaca">${esc(err.message)}</div>`;
      toast(err.message, { sticky: true });
    }
    return;
  }

  if (f.id === 'newFilmForm') {
    e.preventDefault();
    if (busy) return;
    busy = true;
    try {
      const data = Object.fromEntries(new FormData(f));
      const res = await api('write', { kind: 'key', action: 'create', data });
      await sync();
      pipeFilter = 'active';
      openDrawer({ mode: 'record', recordId: res.id });
      toast('Đã tạo tập phim mới tại Trạm 1.');
    } catch (err) {
      toast(err.message, { sticky: true });
    } finally {
      busy = false;
    }
    return;
  }

  if (f.id === 'recordEditForm') {
    e.preventDefault();
    const act = e.submitter?.value || 'save';
    if (act === 'delete' && !confirm('Xóa tập phim này khỏi dây chuyền?')) return;
    const recId = f.dataset.id;
    const r = items.find((x) => x.id === recId);
    const data = Object.fromEntries(new FormData(f));

    const feedbackDetail = String(data.feedback || '').replace(/^\[Lỗi [^\]]+\]\s*/i, '').trim();
    if (r && Number(r.stage) === 3 && act === 'back' && !feedbackDetail) {
      const rwBox = $('#qaReworkBox');
      if (rwBox) rwBox.open = true;
      const errBox = $('#qaFeedbackError');
      if (errBox) {
        errBox.hidden = false;
        errBox.textContent = 'Cần ghi rõ chỗ cần sửa (VD: giây mấy, câu thoại nào) để xưởng sửa đúng chỗ.';
      }
      f.elements?.feedback?.focus();
      return;
    }

    if (busy) return;
    busy = true;
    try {
      await api('write', {
        id: recId,
        revision: r?.rev,
        kind: 'key',
        action: act,
        data,
      });
      await sync();
      if (act === 'delete') {
        closeDrawer();
        toast('Đã xóa tập phim.');
      } else {
        openDrawer({ mode: 'record', recordId: recId });
        toast(act === 'forward' ? 'Đã chuyển tập phim sang trạm kế tiếp.' : act === 'back' ? 'Đã trả tập phim về sửa đúng khâu.' : 'Đã lưu cập nhật.');
      }
    } catch (err) {
      toast(err.message, { sticky: true });
      await sync({ background: true }).catch(() => {});
    } finally {
      busy = false;
    }
    return;
  }

  if (f.id === 'decisionForm') {
    e.preventDefault();
    if (busy) return;
    busy = true;
    const recId = f.dataset.id;
    const r = items.find((x) => x.id === recId);
    try {
      const data = Object.fromEntries(new FormData(f));
      await api('decision', { id: recId, revision: r?.rev, data });
      await sync();
      const updated = items.find((x) => x.id === recId);
      if (updated?.childId) {
        pipeFilter = 'active';
        openDrawer({ mode: 'record', recordId: updated.childId });
        toast(`Đã chốt 72h và mở tập mới ${updated.childId} tại Trạm 1.`);
      } else {
        closeDrawer();
        toast('Đã chốt quyết định 72h.');
      }
    } catch (err) {
      toast(err.message, { sticky: true });
    } finally {
      busy = false;
    }
    return;
  }

  if (f.id === 'recCommentForm') {
    e.preventDefault();
    const recId = f.dataset.id;
    const inp = f.querySelector('input[name="text"]');
    const txt = String(inp?.value || '').trim();
    if (!txt) return;
    if (inp) inp.value = '';
    try {
      await api('hub', { action: 'add_comment', recordId: recId, by: currentProfile.name, text: txt });
      await sync();
      openDrawer({ mode: 'record', recordId: recId });
    } catch (err) {
      toast(err.message, { sticky: true });
    }
    return;
  }

  if (f.id === 'roomChatForm') {
    e.preventDefault();
    const rm = f.dataset.room;
    const inp = f.querySelector('input[name="text"]');
    const txt = String(inp?.value || '').trim();
    if (!txt) return;
    if (inp) inp.value = '';
    drawerDirty = false;
    try {
      const res = await api('hub', { action: 'add_chat', room: rm, by: currentProfile.name, text: txt });
      await sync();
      if (res?.aiParticipants?.length) {
        toast(`${res.aiParticipants.length} nhân sự AI đang phản hồi…`);
      }
    } catch (err) {
      toast(err.message, { sticky: true });
    }
    return;
  }

  if (f.id === 'addPageForm') {
    e.preventDefault();
    const data = Object.fromEntries(new FormData(f));
    if (isExcludedNewsText(data.name)) {
      toast('Kênh tin tức không thuộc luồng sản xuất Phim AI.', { sticky: true });
      return;
    }
    try {
      await api('hub', { action: 'add_page', ...data });
      await sync();
      openDrawer({ mode: 'pages' });
      toast('Đã thêm Fanpage mới.');
    } catch (err) {
      toast(err.message, { sticky: true });
    }
    return;
  }

  if (f.id === 'zaloSendForm') {
    e.preventDefault();
    const inp = $('#zaloChatInput');
    const txt = String(inp?.value || '').trim();
    if (!txt || busy) return;
    busy = true;
    const subBtn = f.querySelector('button[type="submit"]');
    if (subBtn) subBtn.disabled = true;
    if (inp) inp.value = '';
    zaloDraftText = '';

    // 1. Show Captain's message immediately + Zalo-style AI typing dots ("... đang suy nghĩ và gõ")
    const tempMsgId = 'tmp-' + Date.now();
    const curList = roomChats[activeZaloChannel] || [];
    roomChats[activeZaloChannel] = [
      ...curList,
      {
        id: tempMsgId,
        channel: activeZaloChannel,
        by: currentProfile.name || 'Sếp',
        text: txt,
        t: new Date().toISOString(),
        aiGenerated: false,
      },
    ].slice(-80);
    const repStaff = inferReplyingStaffForChannel(activeZaloChannel, txt);
    zaloTypingState = {
      active: true,
      channel: activeZaloChannel,
      staffKey: repStaff.key,
      staffName: repStaff.name,
    };
    _lastZaloStreamSig = '';
    renderZaloWorkspace({ preserveComposer: true });

    try {
      await api('chat/send', {
        channel: activeZaloChannel,
        text: txt,
        senderDisplay: currentProfile.name,
      });
      zaloTypingState = { active: false, channel: '', staffKey: '', staffName: '' };
      _lastZaloStreamSig = '';
      await sync();
    } catch (err) {
      zaloTypingState = { active: false, channel: '', staffKey: '', staffName: '' };
      roomChats[activeZaloChannel] = (roomChats[activeZaloChannel] || []).filter((m) => m.id !== tempMsgId);
      _lastZaloStreamSig = '';
      renderZaloWorkspace({ preserveComposer: true });
      if (inp && !inp.value) {
        inp.value = txt;
        zaloDraftText = txt;
      }
      toast(err.message, { sticky: true });
    } finally {
      busy = false;
      if (subBtn && (window.halichiHumanRole || 'local_console') !== 'viewer') subBtn.disabled = false;
      $('#zaloChatInput')?.focus();
    }
    return;
  }

  if (f.id === 'ctoPinsForm') {
    e.preventDefault();
    if (!isRootArchitect || busy) return;
    busy = true;
    try {
      const data = Object.fromEntries(new FormData(f));
      await api('server-access', data);
      ctoDiagnostics = await api('cto-ops');
      drawerDirty = false;
      renderDrawer();
      toast('Đã lưu Mã PIN phân quyền cho 4 Ghế Chỉ Huy.');
    } catch (err) {
      toast(err.message, { sticky: true });
    } finally {
      busy = false;
    }
    return;
  }

  if (f.id === 'ctoMemoryForm') {
    e.preventDefault();
    if (!isRootArchitect || busy) return;
    busy = true;
    try {
      const raw = Object.fromEntries(new FormData(f));
      const tier = raw.tier === 'rieng' && raw.target !== 'chi-dao-chu-du-an' ? 'rieng' : raw.target === 'chi-dao-chu-du-an' ? 'chung' : raw.tier;
      const target = tier === 'chung' ? 'chi-dao-chu-du-an' : raw.target === 'chi-dao-chu-du-an' ? 'hanh' : raw.target;
      const res = await api('cto-ops', {
        action: 'teach_memory',
        tier,
        target,
        rule: raw.rule,
      });
      ctoDiagnostics = res;
      f.reset();
      drawerDirty = false;
      renderDrawer();
      toast('Đã ghi quy tắc gốc vào Bộ nhớ 3 tầng của Nhân sự AI.');
    } catch (err) {
      toast(err.message, { sticky: true });
    } finally {
      busy = false;
    }
  }
});

// Initial boot + polite fallback polling when WebSocket is idle
renderApp();
sync().catch(() => {});

setInterval(() => {
  sync({ background: true }).catch(() => {});
}, 8000);
