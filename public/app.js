const $ = (s) => document.querySelector(s);
const esc = (s) =>
  String(s ?? '').replace(/[&<>"']/g, (c) =>
    ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;' }[c])
  );

const instant = (t) => (typeof t === 'string' && t.length === 16 ? t + ':00+07:00' : t);
const fmt = (t) =>
  t
    ? new Date(instant(t)).toLocaleString('vi-VN', {
        timeZone: 'Asia/Ho_Chi_Minh',
        dateStyle: 'short',
        timeStyle: 'short',
      })
    : 'Chưa có';
const money = (n) => Number(n || 0).toLocaleString('vi-VN') + ' đ';

const paths = [
  'M3 3h7v7H3z M14 3h7v7h-7z M3 14h7v7H3z M14 14h7v7h-7z',
  'M5 4h14v17H5z M8 8h8 M8 12h8 M8 16h5',
  'M3 20h18 M5 17V9l4 3 3-8 3 8 4-3v8z',
  'M10 3a7 7 0 1 0 .1 0 M15 15l6 6',
  'M3 7h18v13H3z M3 7l3-4h15l-3 4 M9 3l-3 4 M15 3l-3 4',
  'M12 2l8 4v6c0 5-4 8-8 10-4-2-8-5-8-10V6z M8 12l3 3 5-6',
  'M3 5h18v15H3z M3 10h18 M8 3v5 M16 3v5',
  'M3 3v18h18 M7 16v-4 M12 16V7 M17 16v-6',
  'M12 3a9 9 0 1 0 .1 0 M12 7v5l4 2',
  'M12 2l2 7 7 3-7 2-2 8-2-8-7-2 7-3z',
  'M6 3v12 M18 9a3 3 0 1 0 0-6 3 3 0 0 0 0 6z M6 21a3 3 0 1 0 0-6 3 3 0 0 0 0 6z M18 9a9 9 0 0 1-9 9',
  'M15 10l4.55-2.27A1 1 0 0 1 21 8.62v6.76a1 1 0 0 1-1.45.89L15 14M3 6h12v12H3z',
  'M17 21v-2a4 4 0 0 0-4-4H5a4 4 0 0 0-4 4v2 M9 11a4 4 0 1 0 0-8 4 4 0 0 0 0 8z M23 21v-2a4 4 0 0 0-3-3.87 M16 3.13a4 4 0 0 1 0 7.75',
];
const icon = (i) => `<svg class="ico" viewBox="0 0 24 24" aria-hidden="true"><path d="${paths[i]}"/></svg>`;
const roomIcon = (rmIdx) => icon(rmIdx === 4 ? 12 : rmIdx + 2);

const rooms = [
  'CEO và Điều phối',
  'Nghiên cứu nội dung',
  'Sản xuất nội dung',
  'Kiểm duyệt',
  'Vận hành Page và Hội nhóm',
  'Dữ liệu và Báo cáo',
];
const short = [
  'CEO & Điều phối',
  'Nghiên cứu',
  'Sản xuất',
  'Kiểm duyệt',
  'Page & Hội nhóm',
  'Dữ liệu & Báo cáo',
];
const stages = [
  'Nghiên cứu',
  'Chờ Linh chốt key',
  'Sản xuất',
  'Chờ kiểm duyệt',
  'Lên lịch đăng',
  'Theo dõi 24h / 72h',
  'Hoàn tất',
];
const roomOf = [1, 0, 2, 3, 4, 5, 5];

// Exact 2x3 glass room interior coordinates matching office.jpg (1376x768)
// Index 0: CEO (Top-Center), 1: Nghiên cứu (Top-Left), 2: Sản xuất (Top-Right)
// Index 3: Kiểm duyệt (Bottom-Left), 4: Page & Hội nhóm (Bottom-Right), 5: Dữ liệu & Báo cáo (Bottom-Center)
const roomBoxes = [
  { left: 34.5, top: 19.2, width: 31.0, height: 33.3 },
  { left: 4.1,  top: 19.2, width: 28.6, height: 33.3 },
  { left: 67.3, top: 19.2, width: 28.6, height: 33.3 },
  { left: 4.1,  top: 55.0, width: 28.6, height: 32.8 },
  { left: 67.3, top: 55.0, width: 28.6, height: 32.8 },
  { left: 34.5, top: 55.0, width: 31.0, height: 32.8 },
];

const duties = [
  'Giám sát việc quá hạn, quyết định chờ duyệt, can thiệp học viên, sự cố và tài chính.',
  'Tổng hợp nguồn, ngày ghi nhận và tín hiệu theo thị trường. Linh chốt key cuối cùng.',
  'Chuẩn bị kịch bản, danh sách cảnh, prompt và hồ sơ bàn giao theo phiên bản.',
  'Rà ảnh, video, phụ đề, caption và quyền sử dụng tư liệu.',
  'Lập lịch theo thị trường, theo dõi Page, hội nhóm và thời gian đăng thực tế.',
  'Đọc số liệu 24h và 72h, so sánh bài cùng định dạng trên cùng Page.',
];

const defaultStaff = [
  [{ id: 's-ceo-linh', name: 'Linh CEO', role: 'Tổng đạo diễn · Showrunner', gender: 'f', color: '#e5c58e', mode: 'auto' }],
  [
    { id: 's-nc-minh', name: 'Minh Xu hướng Việt', role: 'Săn Trend & Hook Việt', gender: 'm', color: '#c084fc', mode: 'auto' },
    { id: 's-nc-van', name: 'Vân Xu hướng Ngoại', role: 'Săn Trend & Hook Mỹ', gender: 'f', color: '#83cabc', mode: 'auto' },
  ],
  [
    { id: 's-sx-hanh', name: 'Hạnh Biên kịch Việt', role: 'Kịch bản 5 nhịp VN', gender: 'f', color: '#f9a8d4', mode: 'auto' },
    { id: 's-sx-khoi', name: 'Khôi Biên kịch Mỹ', role: 'Kịch bản 5 nhịp US', gender: 'm', color: '#7dd3fc', mode: 'auto' },
    { id: 's-sx-vu', name: 'Vũ Đạo diễn', role: 'Shotlist 20 cảnh 180°', gender: 'm', color: '#c4b5fd', mode: 'auto' },
    { id: 's-sx-nhi', name: 'Nhi Mỹ thuật', role: 'Khóa DNA & Keyframe', gender: 'f', color: '#fda4af', mode: 'auto' },
    { id: 's-sx-tuan', name: 'Tuân Quay AI', role: 'Muse I2V & Giọng Hz', gender: 'm', color: '#8dcbd0', mode: 'auto' },
    { id: 's-sx-chi', name: 'Chi Hậu kỳ', role: '15-30CPM & -14 LUFS', gender: 'f', color: '#fde047', mode: 'auto' },
  ],
  [
    { id: 's-kd-an', name: 'An Kiểm duyệt Kỹ thuật', role: 'QA SafeZone & LipSync', gender: 'm', color: '#67e8f9', mode: 'auto' },
    { id: 's-kd-linhcute', name: 'Linh Cute Kiểm duyệt BKT', role: 'QA Luật xanh BKT & 3s', gender: 'f', color: '#f5a9cb', mode: 'auto' },
  ],
  [
    { id: 's-vh-thuy', name: 'Thủy Page Việt', role: 'Phát hành Giờ vàng VN', gender: 'f', color: '#86efac', mode: 'auto' },
    { id: 's-vh-lan', name: 'Lan Page Ngoại', role: 'Phát hành Giờ vàng US', gender: 'f', color: '#93c5fd', mode: 'auto' },
  ],
  [{ id: 's-dl-thao', name: 'Thảo Số liệu', role: 'Retention 24h / 72h', gender: 'f', color: '#fcd34d', mode: 'auto' }],
];

const defaultRecords = [
  {
    id: 'HL-eb9464e2',
    kind: 'key',
    rev: 1,
    stage: 0,
    title: 'LINH XINH ĐẸP',
    market: 'Việt Nam',
    researcher: 'Linh',
    producer: 'Hành',
    observed: '2026-11-30',
    notes: '',
    source: '',
    deadline: '',
    versions: [],
    history: [{ t: '2026-11-29T19:22:55.123Z', msg: 'Tạo hồ sơ' }],
  },
  {
    id: 'THU-NGOAI-01',
    sample: true,
    kind: 'key',
    rev: 1,
    stage: 0,
    title: 'Ngoại | Video | Nhật ký chăm sóc thú cưng | Bài 01',
    market: 'Nước ngoài',
    researcher: 'Vân',
    producer: 'Hành',
    notes: 'Bài chạy thử. Vân bổ sung nguồn, thị trường mục tiêu và góc kể nguyên gốc.',
    observed: '2026-11-29',
    versions: [],
    history: [{ t: '2026-11-29T19:19:27.668Z', msg: 'Mở luồng chạy thử tại phòng Nghiên cứu' }],
  },
  {
    id: 'THU-VIET-01',
    sample: true,
    kind: 'key',
    rev: 1,
    stage: 0,
    title: 'Việt | Video | Một ngày ở làng nghề | Bài 01',
    market: 'Việt Nam',
    researcher: 'Linh',
    producer: 'Hành',
    notes: 'Bài chạy thử. Linh bổ sung liên kết nguồn, tín hiệu quan tâm và góc kể bằng tư liệu tự quay.',
    observed: '2026-11-29',
    versions: [],
    history: [{ t: '2026-11-29T19:19:27.668Z', msg: 'Mở luồng chạy thử tại phòng Nghiên cứu' }],
  },
  {
    id: 'M-103',
    sample: true,
    kind: 'key',
    rev: 1,
    stage: 0,
    title: 'Nhật ký chăm sóc thú cưng',
    market: 'Nước ngoài',
    researcher: 'Vân',
    producer: 'Hành',
    notes: 'Hồ sơ mẫu để trải nghiệm quy trình bàn giao.',
    observed: '2026-11-29',
    versions: [],
    history: [{ t: '2026-11-29T19:07:30.603Z', msg: 'Khởi tạo hồ sơ mẫu' }],
  },
  {
    id: 'M-102',
    sample: true,
    kind: 'key',
    rev: 1,
    stage: 2,
    title: 'Một ngày làm việc tại xưởng',
    market: 'Việt Nam',
    researcher: 'Linh',
    producer: 'Hành',
    notes: 'Hồ sơ mẫu để trải nghiệm quy trình bàn giao.',
    observed: '2026-11-29',
    versions: [],
    history: [{ t: '2026-11-29T19:07:30.603Z', msg: 'Khởi tạo hồ sơ mẫu' }],
  },
  {
    id: 'M-101',
    sample: true,
    kind: 'key',
    rev: 1,
    stage: 1,
    title: 'Chuyện nghề qua một bức ảnh',
    market: 'Việt Nam',
    researcher: 'Linh',
    producer: 'Hành',
    notes: 'Hồ sơ mẫu để trải nghiệm quy trình bàn giao.',
    observed: '2026-11-29',
    versions: [],
    history: [{ t: '2026-11-29T19:07:30.603Z', msg: 'Khởi tạo hồ sơ mẫu' }],
  },
];

let items = [];
let staff = structuredClone(defaultStaff);
let roles = { reviewer: 'linhcute@halichi.vn' };
let strictAuth = false;
window.halichiSessionToken = '';
window.halichiSessionActor = 'viewer';
const OWNER_ACCOUNT_ENTRY = {
  username: 'owner',
  name: 'Chủ dự án',
  role: 'Toàn quyền hệ thống & Bộ nhớ',
  roleType: 'ceo',
  homeRoom: 0,
};
let accounts = [
  OWNER_ACCOUNT_ENTRY,
  { username: 'linh', name: 'Linh CEO', role: 'Tổng đạo diễn · Showrunner', roleType: 'ceo', homeRoom: 0 },
  { username: 'minh', name: 'Minh Xu hướng Việt', role: 'Săn Trend & Hook Việt', roleType: 'member', homeRoom: 1 },
  { username: 'van', name: 'Vân Xu hướng Ngoại', role: 'Săn Trend & Hook Mỹ', roleType: 'member', homeRoom: 1 },
  { username: 'hanh', name: 'Hạnh Biên kịch Việt', role: 'Kịch bản 5 nhịp VN', roleType: 'member', homeRoom: 2 },
  { username: 'khoi', name: 'Khôi Biên kịch Mỹ', role: 'Kịch bản 5 nhịp US', roleType: 'member', homeRoom: 2 },
  { username: 'vu', name: 'Vũ Đạo diễn', role: 'Shotlist 20 cảnh 180°', roleType: 'member', homeRoom: 2 },
  { username: 'nhi', name: 'Nhi Mỹ thuật', role: 'Khóa DNA & Keyframe', roleType: 'member', homeRoom: 2 },
  { username: 'tuan', name: 'Tuân Quay AI', role: 'Muse I2V & Giọng Hz', roleType: 'member', homeRoom: 2 },
  { username: 'chi', name: 'Chi Hậu kỳ', role: 'Dựng 15-30CPM & -14 LUFS', roleType: 'member', homeRoom: 2 },
  { username: 'an', name: 'An Kiểm duyệt Kỹ thuật', role: 'QA SafeZone & LipSync', roleType: 'reviewer', homeRoom: 3 },
  { username: 'linhcute', name: 'Linh Cute Kiểm duyệt BKT', role: 'QA Luật xanh BKT & 3s', roleType: 'reviewer', homeRoom: 3 },
  { username: 'thuy', name: 'Thủy Page Việt', role: 'Phát hành Giờ vàng VN', roleType: 'member', homeRoom: 4 },
  { username: 'lan', name: 'Lan Page Ngoại', role: 'Phát hành Giờ vàng US', roleType: 'member', homeRoom: 4 },
  { username: 'thao', name: 'Thảo Số liệu', role: 'Retention 24h / 72h', roleType: 'member', homeRoom: 5 },
];
let pages = [];
let meetings = [0, 1, 2, 3, 4, 5].map((i) => ({
  room: i,
  active: false,
  link: 'https://meet.jit.si/Halichi-Phong-' + i,
  topic: 'Phòng họp trực tuyến riêng',
}));
let eodReports = [];
let docs = [];
let roomChats = {};
let notifications = [];
let view = location.hash === '#video' ? 'flow' : 'map';
let room = -1;
let mapMode = true;
let roomViewMode = 'kanban'; // 'kanban' | 'list'
let sopFilter = 'all'; // 'all' | '0'..'5'
let roomStateFilter = 'all'; // 'all' | 'work' | 'chill'
let filter = '';
let query = '';
let busy = false;
let currentProfile = { name: 'Linh', role: 'CEO · Điều phối', initials: 'LL', roleType: 'ceo', homeRoom: 0 };

const DEFAULT_AI_PROFILES = {
  linh: { username: 'linh', name: 'Linh CEO', summary: 'Tổng đạo diễn Showrunner: phản biện Hook 3s đầu vào & chốt vòng Series 72h', skills: ['dieu-hanh-nhan-su-van-phong-ao', 'phan-tich-retention-72h-nhan-ban-series'], profileRelPath: 'nhan-su/linh-ceo-showrunner.md', markdown: '' },
  minh: { username: 'minh', name: 'Minh Xu hướng Việt', summary: 'Săn xu hướng Douyin/Reels Việt & lập Brief 3 phương án Hard Hook 0–3s', skills: ['phan-tich-kenh-xu-huong-tai-tao-kich-ban'], profileRelPath: 'nhan-su/minh-xu-huong-viet.md', markdown: '' },
  van: { username: 'van', name: 'Vân Xu hướng Ngoại', summary: 'Săn xu hướng ReelShort/DramaBox Mỹ & tái tạo Concept cho chuỗi us-*', skills: ['phan-tich-kenh-xu-huong-tai-tao-kich-ban', 'bien-kich-ban-dia-hoa-phim-my-us'], profileRelPath: 'nhan-su/van-xu-huong-ngoai.md', markdown: '' },
  hanh: { username: 'hanh', name: 'Hạnh Biên kịch Việt', summary: 'Kịch bản Văn học 5 nhịp (60–90s) kênh Việt, thoại 10–18 từ/cảnh', skills: ['bien-kich-cau-chuyen-va-hoi-thoai-phim'], profileRelPath: 'nhan-su/hanh-bien-kich-viet.md', markdown: '' },
  khoi: { username: 'khoi', name: 'Khôi Biên kịch Mỹ', summary: 'Kịch bản Văn học 5 nhịp & Bản địa hoá văn hoá Mỹ, thoại 10–16 words', skills: ['bien-kich-ban-dia-hoa-phim-my-us'], profileRelPath: 'nhan-su/khoi-bien-kich-my.md', markdown: '' },
  vu: { username: 'vu', name: 'Vũ Đạo diễn', summary: 'Tổng Đạo diễn Phân cảnh 9:16: Shotlist 20 cảnh, khóa trục 180° & Z-Axis', skills: ['xay-dung-kich-ban-phim-ngan-trieu-view'], profileRelPath: 'nhan-su/vu-dao-dien-phan-canh.md', markdown: '' },
  nhi: { username: 'nhi', name: 'Nhi Mỹ thuật', summary: 'Character/Location Bible data/refs/, 20 Keyframe 9:16 Safe Zone & Thumbnail', skills: ['kiem-duyet-keyframe-va-bo-cuc-dao-dien'], profileRelPath: 'nhan-su/nhi-my-thuat-dna.md', markdown: '' },
  tuan: { username: 'tuan', name: 'Tuân Quay AI', summary: 'Vận hành 5 tài khoản Muse I2V (account_id, thread_url=NULL Trio, giọng Hz)', skills: ['kiem-duyet-keyframe-va-bo-cuc-dao-dien', 'kiem-duyet-video-am-thanh-va-hau-ky-phim'], profileRelPath: 'nhan-su/tuan-quay-ai-muse.md', markdown: '' },
  chi: { username: 'chi', name: 'Chi Hậu kỳ', summary: 'Dựng nhịp 15–30 CPM Zero Dead Frames, mix loa điện thoại -14 LUFS & SRT', skills: ['kiem-duyet-video-am-thanh-va-hau-ky-phim'], profileRelPath: 'nhan-su/chi-hau-ky-am-thanh.md', markdown: '' },
  an: { username: 'an', name: 'An Kiểm duyệt Kỹ thuật', summary: 'Thanh tra QA Gates 2, 3, 4 (FFprobe, Safe Zone, faster-whisper & -14 LUFS)', skills: ['kiem-duyet-keyframe-va-bo-cuc-dao-dien', 'kiem-duyet-video-am-thanh-va-hau-ky-phim'], profileRelPath: 'nhan-su/an-kiem-duyet-ky-thuat.md', markdown: '' },
  linhcute: { username: 'linhcute', name: 'Linh Cute Kiểm duyệt BKT', summary: 'Thanh tra tắt tiếng 5s đầu, quyền nguyên gốc 100% & Luật xanh BKT Reels', skills: ['kiem-duyet-video-am-thanh-va-hau-ky-phim', 'van-hanh-phat-hanh-page-gio-vang'], profileRelPath: 'nhan-su/linh-cute-kiem-duyet-bkt.md', markdown: '' },
  thuy: { username: 'thuy', name: 'Thủy Page Việt', summary: 'Quản trị chuỗi Page Việt (vn-*), tối ưu Caption & lên lịch Giờ vàng VN', skills: ['van-hanh-phat-hanh-page-gio-vang'], profileRelPath: 'nhan-su/thuy-page-viet.md', markdown: '' },
  lan: { username: 'lan', name: 'Lan Page Ngoại', summary: 'Quản trị chuỗi Page Ngoại (us-*), tối ưu Caption Anh Mỹ & Giờ vàng EST', skills: ['van-hanh-phat-hanh-page-gio-vang', 'bien-kich-ban-dia-hoa-phim-my-us'], profileRelPath: 'nhan-su/lan-page-ngoai.md', markdown: '' },
  thao: { username: 'thao', name: 'Thảo Số liệu', summary: 'Phân tích Retention 24h/72h (3s Hook Rate, 15s Drop-off) & tham mưu Series', skills: ['phan-tich-retention-72h-nhan-ban-series'], profileRelPath: 'nhan-su/thao-so-lieu.md', markdown: '' },
};

let aiProfiles = structuredClone(DEFAULT_AI_PROFILES);
let aiProfilesLoaded = false;

function staffKeyFromName(nm) {
  const raw = String(nm || '').trim().toLowerCase();
  if (raw.startsWith('khôi') || raw === 'khoi') return 'khoi';
  if (raw.startsWith('hạnh') || raw.startsWith('hành') || raw === 'hanh') return 'hanh';
  if (raw.includes('linh cute')) return 'linhcute';
  const clean = raw
    .normalize('NFD')
    .replace(/[\u0300-\u036f]/g, '')
    .replace(/[đĐ]/g, 'd')
    .replace(/[^a-z0-9]/g, '');
  if (DEFAULT_AI_PROFILES[clean]) return clean;
  for (const k of Object.keys(DEFAULT_AI_PROFILES)) {
    if (clean.startsWith(k.replace('_', ''))) return k;
  }
  return null;
}

// Pleasant Web Audio two-tone office knock / chime
function playKnockSound() {
  try {
    const Ctx = window.AudioContext || window.webkitAudioContext;
    if (!Ctx) return;
    const ctx = new Ctx();
    [587.33, 880].forEach((freq, idx) => {
      const osc = ctx.createOscillator();
      const gain = ctx.createGain();
      osc.type = 'sine';
      osc.frequency.value = freq;
      gain.gain.setValueAtTime(0.09, ctx.currentTime + idx * 0.14);
      gain.gain.exponentialRampToValueAtTime(0.001, ctx.currentTime + idx * 0.14 + 0.28);
      osc.connect(gain);
      gain.connect(ctx.destination);
      osc.start(ctx.currentTime + idx * 0.14);
      osc.stop(ctx.currentTime + idx * 0.14 + 0.3);
    });
  } catch {}
}

function checkPermission(actionNeed) {
  const hRole = window.halichiHumanRole || 'local_console';
  if (hRole === 'human_ceo') return true;
  if (hRole === 'viewer') return false;
  if (hRole === 'human_producer') {
    if (actionNeed === 'ceo' || actionNeed === 'reviewer') return false;
    return true;
  }
  if (hRole === 'human_qa') {
    if (actionNeed === 'ceo') return false;
    if (actionNeed === 'reviewer') return true;
    return true;
  }
  if (!strictAuth) return true;
  if (actionNeed === 'ceo') return currentProfile.roleType === 'ceo' || sameName(currentProfile.name, 'Linh');
  if (actionNeed === 'reviewer')
    return (
      currentProfile.roleType === 'ceo' ||
      currentProfile.roleType === 'reviewer' ||
      sameName(currentProfile.name, 'Linh Cute') ||
      sameName(currentProfile.name, 'Linh')
    );
  return true;
}

// Sequential pipeline order of the 6 rooms from idea to 72h analytics loop
const PIPELINE_ORDER = [1, 0, 2, 3, 4, 5];

// Detailed internal 4-step workflow specification for EACH individual room (0..5)
const ROOM_FLOWS = {
  1: {
    orderNum: 1,
    inTitle: 'Xu hướng thị trường / Báo cáo 72h của Linh',
    inDesc: 'Nhận yêu cầu tìm key mới (Việt / Ngoại) hoặc bài kế tiếp tự động sinh ra từ quyết định 72h của CEO.',
    outTitle: 'Chuyển sang Phòng CEO & Điều phối',
    outDesc: 'Hồ sơ đủ nguồn + tín hiệu + góc triển khai nguyên gốc sẽ đẩy lên bàn Chị Linh chờ chốt key.',
    nextRoom: 0,
    forwardLabel: 'Gửi Linh chốt key →',
    steps: [
      { title: 'Săn nguồn & Ghi nhận', desc: 'Tìm bài mẫu đúng thị trường Việt/Ngoại, dán link tham chiếu & ngày quan sát.' },
      { title: 'Bóc tách tín hiệu', desc: 'Ghi rõ lý do bài gốc thắng: câu mở đầu 3s, cảm xúc hoặc chủ đề hút bình luận.' },
      { title: 'Chốt góc nguyên gốc', desc: 'Đề xuất cách làm mới bằng tư liệu tự quay / AI Muse, tránh sao chép nguyên bản.' },
      { title: 'Kiểm chuẩn & Trình CEO', desc: 'Rà đủ 3 mục (Nguồn, Tín hiệu, Góc mới) và bấm Gửi Linh chốt key.' },
    ],
  },
  0: {
    orderNum: 2,
    inTitle: 'Key từ Nghiên cứu / Báo cáo 72h từ Thảo / Sự cố nội bộ',
    inDesc: 'Trung tâm điều hành nhận key chờ duyệt, báo cáo 72h chờ quyết định vòng mới và các vấn đề học viên, kỹ thuật, tài chính.',
    outTitle: 'Giao Sản xuất hoặc Mở vòng Nghiên cứu mới',
    outDesc: 'Key duyệt xong chuyển thẳng cho Hành/Tuân/Vũ; báo cáo 72h chọn Làm tiếp/Đổi góc tự tạo Bài 02 về Nghiên cứu.',
    nextRoom: 2,
    forwardLabel: 'Duyệt & Giao Sản xuất →',
    steps: [
      { title: 'Duyệt Key & Giao người làm', desc: 'Linh xem nguồn + góc đề xuất, chọn Hành/Tuân/Vũ (ưu tiên người đang rảnh ghế) hoặc trả bổ sung.' },
      { title: 'Chốt hướng sau Báo cáo 72h', desc: 'Đọc số liệu Thảo gửi để quyết định Làm tiếp, Đổi góc (tự tạo bài mới) hoặc Dừng.' },
      { title: 'Can thiệp Học viên & Kỹ thuật', desc: 'Xử lý điểm nghẽn nóng về học viên, lỗi công cụ và các quyết định điều phối chờ CEO.' },
      { title: 'Đối soát Thu - Chi & Đã đóng', desc: 'Theo dõi các khoản doanh thu, chi phí vận hành và lưu trữ hồ sơ điều phối đã xử lý.' },
    ],
  },
  2: {
    orderNum: 3,
    inTitle: 'Key đã chốt từ Linh CEO (hoặc Phiếu Trả sửa Đúng Khâu từ An & Linh Cute)',
    inDesc: 'Dây chuyền 6 chuyên gia nối tiếp nhau qua 5 công đoạn; nếu bị trả sửa sẽ nhảy thẳng về đúng khâu gây lỗi.',
    outTitle: 'Chuyển sang Phòng Kiểm duyệt (An Kỹ thuật & Linh Cute BKT)',
    outDesc: 'Đóng gói đúng 4 tệp sạch (video-chinh.mp4, anh-bia.png, phu-de.srt, caption.txt) bàn giao sang Phòng 3.',
    nextRoom: 3,
    forwardLabel: 'Gửi Kiểm duyệt 4 Cổng →',
    steps: [
      { title: 'Kịch bản 5 Nhịp (Hạnh VN / Khôi US)', desc: 'Viết kịch bản văn học 60–90s, thoại Móc Đuôi — Đốp Đầu nén gọn 10–18 từ/cảnh.' },
      { title: 'Shotlist 20 Cảnh 180° (Vũ Đạo diễn)', desc: 'Chia 20 cảnh 9:16, khóa trục 180°, Z-Axis 3 lớp, 1 miệng nói & tách Prompt T2I/I2V.' },
      { title: 'DNA & Keyframe SafeZone (Nhi Mỹ thuật)', desc: 'Khóa Character/Location Bible data/refs/, sinh 20 Keyframe 9:16, ốp lưới Safe Zone & Ảnh bìa.' },
      { title: 'Quay Muse I2V & Giọng Hz (Tuân Quay AI)', desc: 'Chạy 5 nick Muse (account_id khóa vai, thread_url=NULL cho Trio, giọng Hz & khởi thoại 0.08s).' },
      { title: 'Dựng 15–30CPM & -14LUFS (Chi Hậu kỳ)', desc: 'Cắt Zero Dead Frames (-0.10s/+0.14s), mix loa điện thoại -14 LUFS, phụ đề Y<=1200px & đóng gói.' },
    ],
  },
  3: {
    orderNum: 4,
    inTitle: 'Gói bản dựng + Phụ đề + Caption từ Phòng Sản xuất',
    inDesc: 'Linh Cute (hoặc người được ủy quyền) tiếp nhận phiên bản mới nhất từ Hành, Tuân hoặc Vũ để kiểm định chất lượng.',
    outTitle: 'Sang Page & Hội nhóm (hoặc Trả Sản xuất sửa)',
    outDesc: 'Đạt chuẩn chuyển sang Thủy (Việt) / Lan (Ngoại) lên lịch đăng; chưa đạt trả về đúng người dựng kèm vị trí lỗi.',
    nextRoom: 4,
    forwardLabel: 'Duyệt lên lịch →',
    steps: [
      { title: 'Soát Hình ảnh & Nhịp dựng', desc: 'Xem 3 giây mở đầu, chất lượng khung hình, âm thanh và kiểm tra không dính watermark lạ.' },
      { title: 'Soát Phụ đề & Caption', desc: 'Rà chính tả từng câu phụ đề, độ khớp âm thanh và câu dẫn caption theo thị trường.' },
      { title: 'Xác minh Nguyên gốc & Quyền', desc: 'Đối chiếu với nguồn tham chiếu ban đầu, đảm bảo nội dung nguyên gốc an toàn cho Page.' },
      { title: 'Ra quyết định Duyệt / Trả sửa', desc: 'Bấm Duyệt để lên lịch đăng hoặc ghi rõ mốc giây cần chỉnh để trả về người sản xuất.' },
    ],
  },
  4: {
    orderNum: 5,
    inTitle: 'Bài đã được Phòng Kiểm duyệt đóng dấu đạt chuẩn',
    inDesc: 'Tự động phân nhánh theo thị trường: Thủy nhận bài Việt Nam, Lan nhận bài Nước ngoài để đưa lên hệ thống Page & Nhóm.',
    outTitle: 'Chuyển sang Phòng Dữ liệu & Báo cáo (Thảo)',
    outDesc: 'Sau khi điền Link bài đã đăng + Giờ đăng thực tế, hệ thống kích hoạt mốc đếm 24h/72h và bàn giao cho Thảo.',
    nextRoom: 5,
    forwardLabel: 'Xác nhận đã đăng →',
    steps: [
      { title: 'Phân kênh Page & Định dạng', desc: 'Chọn đúng Page mục tiêu hoặc hội nhóm phân phối và định dạng đăng (Video / Reel / Ảnh).' },
      { title: 'Tối ưu Caption & Hẹn giờ vàng', desc: 'Tinh chỉnh caption hợp tệp độc giả Page, đặt lịch đăng dự kiến vào khung giờ cao điểm.' },
      { title: 'Xuất bản & Phân phối nhóm', desc: 'Đăng bài lên Facebook Page và triển khai chia sẻ vào các hội nhóm vệ tinh liên quan.' },
      { title: 'Gắn Link & Chốt giờ thực tế', desc: 'Dán link bài viết công khai + giờ đăng thực tế rồi bấm Xác nhận đã đăng cho Thảo đo.' },
    ],
  },
  5: {
    orderNum: 6,
    inTitle: 'Link bài đăng & Giờ xuất bản thực tế từ Thủy / Lan',
    inDesc: 'Thảo tiếp nhận bài vừa lên sóng, theo dõi sát 2 mốc 24 giờ và 72 giờ (phân biệt rõ 0 lượt xem với chưa tới giờ đo).',
    outTitle: 'Trình Báo cáo 72h về Phòng CEO (Khép kín vòng lặp)',
    outDesc: 'Thảo gửi kết luận 72h cho Chị Linh quyết định Làm tiếp / Đổi góc / Dừng để mở chu kỳ nội dung tiếp theo.',
    nextRoom: 0,
    forwardLabel: 'Gửi báo cáo 72h cho Linh →',
    steps: [
      { title: 'Theo dõi chạm mốc 24 giờ', desc: 'Đợi đủ 24h từ giờ đăng thực tế (chưa đủ giờ để trống, tuyệt đối không điền 0 sớm).' },
      { title: 'Cập nhật 24h & Chờ 72h', desc: 'Ghi nhận chính xác Lượt xem + Tương tác 24h, tiếp tục theo dõi đà phân phối tới 72h.' },
      { title: 'Đo 72h & Đối chiếu chuẩn Page', desc: 'Nhập số liệu 72h, so sánh tự động với mức trung bình các bài cùng định dạng trên cùng Page.' },
      { title: 'Đề xuất & Gửi CEO chốt vòng', desc: 'Ghi nhận định (Làm tiếp / Đổi góc / Dừng) và gửi báo cáo 72h về bàn Chị Linh.' },
    ],
  },
};

// Determine which of the 4 internal columns (0..3) a record belongs to inside roomIdx
function recordSubstep(roomIdx, r) {
  if (roomIdx === 0) {
    if (r.kind !== 'issue' && r.stage === 1) return 0;
    if (r.kind !== 'issue' && r.stage === 6 && !r.decision) return 1;
    if (r.kind === 'issue' && !r.closed && !['Doanh thu', 'Chi phí'].includes(r.category)) return 2;
    return 3;
  }
  if (roomIdx === 5) {
    if (r.stage === 6 && r.decision) return 3;
    if (r.substep != null && r.substep >= 0 && r.substep <= 3) {
      const auto5 = r.v72 != null ? 2 : r.v24 != null ? 1 : 0;
      return Math.max(Number(r.substep), auto5);
    }
    if (r.v72 != null) return 2;
    if (r.v24 != null) return 1;
    return 0;
  }
  const manual = Number(r.substep ?? -1);
  let auto = 0;
  if (roomIdx === 1) {
    if (r.source && r.notes) auto = 2;
    else if (r.source) auto = 1;
  } else if (roomIdx === 2) {
    if (r.draft && r.caption && r.rights) auto = 4;
    else if (r.draft) auto = 3;
    else if (r.thumb) auto = 2;
    else if (r.filmPlan) auto = 1;
  } else if (roomIdx === 4) {
    if (r.link) auto = 3;
    else if (r.scheduled) auto = 2;
    else if (r.page) auto = 1;
  }
  const maxStep = (ROOM_FLOWS[roomIdx]?.steps?.length || 4) - 1;
  return Math.min(maxStep, Math.max(manual >= 0 ? manual : 0, auto));
}

function recordChecks(roomIdx, r) {
  if (roomIdx === 1) {
    return [
      [Boolean(r.source), 'Nguồn'],
      [Boolean(r.observed), 'Ngày ghi'],
      [Boolean(r.notes), 'Tín hiệu & Góc'],
    ];
  }
  if (roomIdx === 0) {
    if (r.kind === 'issue') return [[Boolean(r.notes), r.category], [!r.closed, r.closed ? 'Đã đóng' : 'Chờ xử lý']];
    if (r.stage === 6) return [[r.v24 != null, 'Số 24h'], [r.v72 != null, 'Số 72h'], [Boolean(r.conclusion), 'Đề xuất Thảo']];
    return [[Boolean(r.source), 'Nguồn gốc'], [Boolean(r.notes), 'Góc đề xuất'], [Boolean(r.producer), 'Giao: ' + (r.producer || 'Hành')]];
  }
  if (roomIdx === 2) {
    return [
      [Boolean(r.script), 'Kịch bản'],
      [Boolean(r.draft), 'Bản dựng'],
      [Boolean(r.subs), 'Phụ đề'],
      [Boolean(r.caption && r.rights), 'Caption & Quyền'],
    ];
  }
  if (roomIdx === 3) {
    return [
      [Boolean(r.draft), 'Video/Ảnh'],
      [Boolean(r.subs), 'Phụ đề'],
      [Boolean(r.caption), 'Caption'],
      [Boolean(r.rights), 'Bản quyền'],
    ];
  }
  if (roomIdx === 4) {
    return [
      [Boolean(r.page), r.page || 'Chưa chọn Page'],
      [Boolean(r.scheduled), 'Lịch dự kiến'],
      [Boolean(r.link), 'Link bài'],
      [Boolean(r.actual), 'Giờ thực tế'],
    ];
  }
  return [
    [r.v24 != null, r.v24 != null ? `24h: ${r.v24} xem` : '24h: trống'],
    [r.v72 != null, r.v72 != null ? `72h: ${r.v72} xem` : '72h: trống'],
    [Boolean(r.conclusion || r.decision), r.decision || 'Kết luận'],
  ];
}

const sameName = (a, b) => String(a || '').trim().toLocaleLowerCase('vi') === String(b || '').trim().toLocaleLowerCase('vi');

const belongs = (r, n) =>
  r.kind === 'issue' ? n === 0 : (r.stage === 6 && !r.decision && n === 0) || roomOf[r.stage] === n;

const active = (r) => (r.kind === 'issue' ? !r.closed : r.stage < 6 || !r.decision);

const late = (r) =>
  active(r) &&
  ((r.deadline && Date.parse(instant(r.deadline)) < Date.now()) ||
    (r.stage === 5 &&
      [24, 72].some((h) => r['v' + h] == null && r.actual && Date.parse(instant(r.actual)) + h * 36e5 < Date.now())));

function normStaffKeyUi(raw) {
  const s = String(raw || '').trim().toLocaleLowerCase('vi');
  if (!s) return '';
  if (s.includes('linh cute') || s === 'linhcute' || s.includes('s-kd-linhcute')) return 'linhcute';
  if (s.startsWith('khôi') || s.startsWith('khoi') || s.includes('s-sx-khoi')) return 'khoi';
  if (s.startsWith('hạnh') || s.startsWith('hành') || s === 'hanh' || s.includes('s-sx-hanh')) return 'hanh';
  if (s.startsWith('minh') || s.includes('s-nc-minh')) return 'minh';
  if (s.startsWith('vân') || s.startsWith('van') || s.includes('s-nc-van')) return 'van';
  if (s.startsWith('vũ') || s.startsWith('vu') || s.includes('s-sx-vu')) return 'vu';
  if (s.startsWith('nhi') || s.includes('s-sx-nhi')) return 'nhi';
  if (s.startsWith('tuân') || s.startsWith('tuan') || s.includes('s-sx-tuan')) return 'tuan';
  if (s.startsWith('chi') || s.includes('s-sx-chi')) return 'chi';
  if (s === 'an' || s.startsWith('an ') || s.includes('s-kd-an')) return 'an';
  if (s.startsWith('thủy') || s.startsWith('thuy') || s.includes('s-vh-thuy')) return 'thuy';
  if (s.startsWith('lan') || s.includes('s-vh-lan')) return 'lan';
  if (s.startsWith('thảo') || s.startsWith('thao') || s.includes('s-dl-thao')) return 'thao';
  if (s.startsWith('linh') || s.includes('s-ceo-linh')) return 'linh';
  return s;
}

function crossRoomHint(roomIdx) {
  const hints = [
    'Phản biện Concept & Chốt 72h',
    'Minh (VN) · Vân (US)',
    '5 trạm: Hạnh/Khôi → Vũ → Nhi → Tuân → Chi',
    '2 cổng: An (Kỹ thuật) ⇄ Linh Cute (BKT)',
    'Thủy (VN) · Lan (US EST/PST)',
    'Retention 24h / 72h',
  ];
  return `<span class="v2-mention-hint">⚡ ${esc(hints[roomIdx] || '')}</span>`;
}

const owner = (r) => {
  if (r.kind === 'issue') return 'Linh CEO';
  const r0 = staff[0]?.[0]?.name || 'Linh CEO';
  const r3 = Number(r.substep || 0) >= 1 ? (staff[3]?.[1]?.name || 'Linh Cute Kiểm duyệt BKT') : (staff[3]?.[0]?.name || 'An Kiểm duyệt Kỹ thuật');
  const r5 = staff[5]?.[0]?.name || 'Thảo Số liệu';
  const pubVN = staff[4]?.[0]?.name || 'Thủy Page Việt';
  const pubInt = staff[4]?.[1]?.name || staff[4]?.[0]?.name || 'Lan Page Ngoại';
  const resDef = r.market === 'Nước ngoài' ? 'Vân Xu hướng Ngoại' : 'Minh Xu hướng Việt';
  return [
    r.researcher || resDef,
    r0,
    r.producer || 'Hạnh Biên kịch Việt',
    r3,
    r.market === 'Việt Nam' ? pubVN : pubInt,
    r5,
    r.decision ? r5 : r0,
  ][r.stage];
};

const status = (r) =>
  r.kind === 'issue'
    ? r.closed
      ? 'Đã xử lý'
      : r.category
    : r.stage === 6
      ? r.decision || 'Chờ Linh chốt báo cáo'
      : stages[r.stage];

const peopleLabel = (n) => (staff[n] || []).map((p) => p.name).join(' · ') || 'Chưa phân công';

const cnt = (n) => items.filter((r) => belongs(r, n) && active(r)).length;

// Exact tasks currently handled by a specific person inside a specific room (14-staff substep-aware)
function personTasks(roomIdx, personName) {
  const pk = normStaffKeyUi(personName);
  return items.filter((r) => {
    if (!active(r) || !belongs(r, roomIdx)) return false;
    if (roomIdx === 0) {
      return pk === 'linh' || sameName(owner(r), personName);
    }
    if (roomIdx === 1) {
      if (r.kind === 'issue' || r.stage !== 0) return false;
      const rk = normStaffKeyUi(r.researcher);
      if (rk === pk) return true;
      return (!rk || rk === 'linh') && (r.market === 'Nước ngoài' ? pk === 'van' : pk === 'minh');
    }
    if (roomIdx === 2) {
      if (r.kind === 'issue' || r.stage !== 2) return false;
      const sub = Number(r.substep || 0);
      const prodK = normStaffKeyUi(r.producer);
      if (prodK === pk) return true;
      if (sub === 0) return r.market === 'Nước ngoài' ? pk === 'khoi' : pk === 'hanh';
      if (sub === 1) return pk === 'vu';
      if (sub === 2) return pk === 'nhi';
      if (sub === 3) return pk === 'tuan';
      if (sub >= 4) return pk === 'chi';
      return false;
    }
    if (roomIdx === 3) {
      if (r.kind === 'issue' || r.stage !== 3) return false;
      return Number(r.substep || 0) === 0 ? pk === 'an' : pk === 'linhcute';
    }
    if (roomIdx === 4) {
      if (r.kind === 'issue' || r.stage !== 4) return false;
      return r.market === 'Nước ngoài' ? pk === 'lan' : pk === 'thuy';
    }
    if (roomIdx === 5) {
      return r.kind !== 'issue' && r.stage === 5 && (pk === 'thao' || sameName(owner(r), personName));
    }
    return false;
  });
}

function personStatus(roomIdx, p) {
  const tasks = personTasks(roomIdx, p.name);
  const isWorking = p.mode === 'working' ? true : p.mode === 'chill' ? false : tasks.length > 0;
  return { isWorking, tasks };
}

function roomIsWorking(roomIdx) {
  const rmStaff = staff[roomIdx] || [];
  return rmStaff.some((p) => personStatus(roomIdx, p).isWorking) || cnt(roomIdx) > 0;
}

// 3/4 Side-Profile Workstation SVG:
// - isWorking = true  -> Upright chair, leaning forward, BOTH HANDS ON LAPTOP KEYBOARD, glowing screen
// - isWorking = false -> Chair reclined ~34 deg back, LEANING BACK IN CHAIR (ngã lưng ra ghế), hands off computer
function renderWorkstationSvg(person, isWorking) {
  const blazer = person.color || '#83cabc';
  const isFemale = person.gender !== 'm';
  const hairColor = '#271e30';
  const skin = '#f7cfb6';

  if (isWorking) {
    const hairBack = isFemale
      ? `<path d="M51 24 C45 30, 44 45, 49 52 L58 48 Z" fill="${hairColor}"/>`
      : '';
    const hairTop = isFemale
      ? `<path d="M51 31 C50 20, 68 18, 71 29 C67 25, 58 25, 53 32 Z" fill="${hairColor}"/>`
      : `<path d="M52 30 C52 20, 69 19, 71 28 C67 25, 57 25, 52 30 Z" fill="${hairColor}"/>`;

    return `<svg class="person-svg" viewBox="0 0 152 114" aria-hidden="true">
      <!-- Soft Floor Shadow -->
      <ellipse cx="78" cy="107" rx="58" ry="5" fill="rgba(4,16,13,0.42)"/>

      <!-- Ergonomic Chair (Upright) -->
      <path d="M52 84 L52 103 M39 105 L65 105" stroke="#9aa8a4" stroke-width="3" stroke-linecap="round"/>
      <circle cx="40" cy="106.5" r="2.2" fill="#465250"/>
      <circle cx="64" cy="106.5" r="2.2" fill="#465250"/>
      <rect x="34" y="45" width="8" height="35" rx="4" fill="#d9ece5" stroke="#6aa594" stroke-width="1.4"/>
      <rect x="36" y="77" width="31" height="7" rx="3.5" fill="#d9ece5" stroke="#6aa594" stroke-width="1.4"/>

      <!-- Seated Legs -->
      <path d="M54 76 L73 79 L76 101" fill="none" stroke="#2c3144" stroke-width="7.5" stroke-linecap="round" stroke-linejoin="round"/>
      <ellipse cx="78" cy="103" rx="6" ry="2.8" fill="#1e202c"/>

      <!-- Upright Torso Leaning Slightly Toward Laptop -->
      ${hairBack}
      <path d="M49 76 L54 47 C58 45, 65 46, 67 51 L64 77 Z" fill="${blazer}" stroke="#1c242b" stroke-width="1.1"/>

      <!-- Head Focused on Screen -->
      <circle cx="62" cy="33" r="10.2" fill="${skin}"/>
      ${hairTop}
      <circle cx="66.5" cy="33.5" r="1.25" fill="#1e1926"/>
      <path d="M64.5 37.5 Q67 38.8 68.8 37.6" fill="none" stroke="#a66a5e" stroke-width="1.1" stroke-linecap="round"/>

      <!-- Luxury Marble & Champagne Gold Desk -->
      <rect x="78" y="72" width="62" height="5" rx="2" fill="#f3f7f5" stroke="#c8ab76" stroke-width="1.3"/>
      <rect x="83" y="77" width="52" height="26" rx="2" fill="rgba(232,245,240,0.86)" stroke="#b59b6d" stroke-width="1.1"/>
      <line x1="81" y1="77" x2="81" y2="105" stroke="#c8ab76" stroke-width="2.4"/>
      <line x1="137" y1="77" x2="137" y2="105" stroke="#c8ab76" stroke-width="2.4"/>

      <!-- Glowing Laptop Screen Cone -->
      <polygon class="laptop-glow" points="116,44 74,30 74,69 112,69" fill="rgba(110,231,183,0.19)"/>

      <!-- BOTH ARMS & HANDS ON KEYBOARD -->
      <g class="typing-hands">
        <path d="M58 51 L73 63 L90 67.5" fill="none" stroke="${blazer}" stroke-width="6.2" stroke-linecap="round" stroke-linejoin="round"/>
        <circle cx="92" cy="67.8" r="3.1" fill="${skin}"/>
        <circle cx="97" cy="68.2" r="2.8" fill="${skin}"/>
      </g>

      <!-- Open Laptop (Keyboard + Glowing Tilted Display) -->
      <rect x="83" y="68.5" width="31" height="3.5" rx="1.5" fill="#cbd5e1" stroke="#475569" stroke-width="1"/>
      <path d="M113 70 L123 43 L127 44.2 L117 71 Z" fill="#38bdf8" stroke="#0f172a" stroke-width="1.1"/>
      <line x1="116" y1="63" x2="122" y2="48" stroke="#ecfeff" stroke-width="1.6" stroke-linecap="round"/>
    </svg>`;
  }

  // CHILLING / PLAYING POSE: Chair Reclined ~34 deg Back, Person Leaning Back in Chair, Hands Off Laptop
  const chillHair = isFemale
    ? `<path d="M16 36 C12 43, 12 55, 20 60 L27 49 Z" fill="${hairColor}"/>
       <path d="M19 37 C20 26, 36 27, 36 37 C32 33, 24 33, 19 37 Z" fill="${hairColor}"/>`
    : `<path d="M19 37 C20 27, 35 27, 36 36 C31 33, 24 33, 19 37 Z" fill="${hairColor}"/>`;

  return `<svg class="person-svg" viewBox="0 0 152 114" aria-hidden="true">
    <!-- Soft Floor Shadow -->
    <ellipse cx="78" cy="107" rx="58" ry="5" fill="rgba(4,16,13,0.38)"/>

    <!-- Chair Base -->
    <path d="M54 83 L54 103 M40 105 L68 105" stroke="#9aa8a4" stroke-width="3" stroke-linecap="round"/>
    <circle cx="41" cy="106.5" r="2.2" fill="#465250"/>
    <circle cx="67" cy="106.5" r="2.2" fill="#465250"/>
    <rect x="41" y="77" width="30" height="6.8" rx="3.4" fill="#e5deeb" stroke="#8b7d9b" stroke-width="1.3"/>

    <!-- Stretched Relaxed Legs Under Desk -->
    <path d="M56 77 L79 84 L96 101" fill="none" stroke="#2c3144" stroke-width="7.2" stroke-linecap="round" stroke-linejoin="round"/>
    <ellipse cx="98" cy="102.5" rx="6" ry="2.8" fill="#1e202c"/>

    <!-- RECLINED CHAIR BACKREST + PERSON LEANING ALL THE WAY BACK -->
    <g class="recline-group">
      <!-- Reclined Backrest (~34 deg tilt) -->
      <path d="M44 79 L18 50" stroke="#dfd6e8" stroke-width="8.5" stroke-linecap="round"/>
      <path d="M44 79 L18 50" stroke="#8b7d9b" stroke-width="1.3" stroke-linecap="round"/>

      <!-- Reclined Torso -->
      <path d="M53 77 L30 52 C34 48, 41 49, 44 54 L62 76 Z" fill="${blazer}" stroke="#1c242b" stroke-width="1.1"/>

      <!-- Arm Tucked Relaxed Behind Head + Other Arm on Lap (Hands Completely Off PC) -->
      <path d="M34 53 L14 42 L24 36" fill="none" stroke="${blazer}" stroke-width="5.6" stroke-linecap="round" stroke-linejoin="round"/>
      <path d="M39 58 L54 73" fill="none" stroke="${blazer}" stroke-width="5.2" stroke-linecap="round"/>
      <circle cx="56" cy="74" r="2.8" fill="${skin}"/>

      <!-- Relaxed Head Leaning Back -->
      <circle cx="28" cy="39" r="10" fill="${skin}"/>
      ${chillHair}
      <!-- Happy Closed / Relaxed Eye -->
      <path d="M31 38.5 Q33.2 40.5 35.2 38.5" fill="none" stroke="#231c2e" stroke-width="1.4" stroke-linecap="round"/>
      <path d="M31.5 43 Q34 44.4 35.8 42.8" fill="none" stroke="#a66a5e" stroke-width="1.1" stroke-linecap="round"/>
    </g>

    <!-- Desk with Standby/Closed Laptop & Coffee Cup -->
    <rect x="84" y="72" width="58" height="5" rx="2" fill="#f3f7f5" stroke="#c8ab76" stroke-width="1.3"/>
    <rect x="89" y="77" width="48" height="26" rx="2" fill="rgba(232,245,240,0.8)" stroke="#b59b6d" stroke-width="1.1"/>
    <line x1="87" y1="77" x2="87" y2="105" stroke="#c8ab76" stroke-width="2.4"/>
    <line x1="139" y1="77" x2="139" y2="105" stroke="#c8ab76" stroke-width="2.4"/>

    <!-- Closed / Sleeping Laptop -->
    <rect x="94" y="68.5" width="28" height="3.5" rx="1.6" fill="#64748b" stroke="#334155" stroke-width="1"/>
    <!-- Coffee Mug -->
    <rect x="127" y="63.5" width="8" height="8.5" rx="1.8" fill="#fef3c7" stroke="#d97706" stroke-width="1"/>
    <path d="M135 65.5 C138 65.5, 138 70, 135 70" fill="none" stroke="#d97706" stroke-width="1.1"/>

    <!-- Floating Chill Music / Relax Symbol -->
    <text class="chill-float" x="45" y="25" font-size="12" fill="#fcd34d" font-weight="bold"></text>
  </svg>`;
}

const list = (rs) =>
  rs.length
    ? rs
        .map(
          (r) => `<div class="row">
            <div>
              <button class="link" data-record="${esc(r.id)}">${esc(r.title)}</button>
              <p class="muted">${esc(owner(r))} · ${esc(r.market || r.category)}${r.sample ? ' · Mẫu' : ''}</p>
            </div>
            <span class="chip">${esc(status(r))}</span>
          </div>`
        )
        .join('')
    : '<p class="empty">Chưa có hồ sơ trong mục này.</p>';

function renderMapScene() {
  const workingRooms = [0, 1, 2, 3, 4, 5].filter(roomIsWorking).length;
  const chillRooms = 6 - workingRooms;

  let workingSeats = 0;
  let chillSeats = 0;
  for (let i = 0; i < 6; i++) {
    for (const p of staff[i] || []) {
      if (personStatus(i, p).isWorking) workingSeats++;
      else chillSeats++;
    }
  }

  const zonesHtml = [0, 1, 2, 3, 4, 5]
    .map((i) => {
      const box = roomBoxes[i];
      const rmWorking = roomIsWorking(i);
      const rmCount = cnt(i);
      const rmStaff = staff[i] || [];
      const dimmed =
        (roomStateFilter === 'work' && !rmWorking) || (roomStateFilter === 'chill' && rmWorking) ? 'dimmed' : '';

      const peopleHtml = rmStaff
        .map((p) => {
          const st = personStatus(i, p);
          const firstTask = st.tasks && st.tasks[0];
          const cleanTitle = firstTask
            ? String(firstTask.title || 'Đang xử lý')
                .replace(/^(Việt|Mỹ|Ngoại|US|VN)\s*\|\s*[^|]+\|\s*/i, '').replace(/\s*\|\s*Tập\s*\d+.*$/i, '').replace(/\s*\|.*$/, '')
                .trim()
            : 'Đang xử lý';
          const shortTitle = cleanTitle.length > 18 ? cleanTitle.slice(0, 17).trim() + '…' : cleanTitle;
          const bubbleHtml = st.isWorking
            ? `<span class="p-bubble">${esc(shortTitle)}</span>`
            : `<span class="p-bubble">Rảnh</span>`;
          const tipDetail = firstTask ? ` · Hồ sơ ${firstTask.id}: ${firstTask.title}` : '';
          return `<button type="button" class="person-unit ${st.isWorking ? 'working' : 'chill'}" data-person="${i}:${esc(p.id)}" title="${esc(p.name)} (${esc(p.role)}) — ${st.isWorking ? 'Đang làm việc' + tipDetail : 'Đang rảnh'}">
            ${bubbleHtml}
            ${renderWorkstationSvg(p, st.isWorking)}
            <span class="p-tag">
              <span class="p-name">${esc(p.name)}</span>
              <span class="p-pose">${st.isWorking ? 'Đang làm' : 'Rảnh'}</span>
            </span>
          </button>`;
        })
        .join('');

      const mtg = meetings.find((m) => Number(m.room) === i) || { active: false };
      const qaDemoBtn =
        i === 3 && rmCount === 0
          ? `<button type="button" class="rm-act-btn v2-mobile-tile-only" data-v2-demo-moment="1" title="Chạy thử hộp cát trả sửa QA để xem Hành tự ghi bài học">Thử học bài QA</button>`
          : '';
      return `<div class="room-zone ${rmWorking ? 'is-working' : 'is-chill'} ${dimmed}" style="left:${box.left}%;top:${box.top}%;width:${box.width}%;height:${box.height}%">
        <div>
          <button type="button" class="room-head" data-room="${i}">
            <span class="rh-left">
              <i class="rh-dot"></i>
              <span>${esc(short[i])}</span>
              <span class="rh-count-people">${rmStaff.length} người</span>
            </span>
            <span class="rh-state ${rmWorking ? 'work' : 'chill'}">
              ${rmWorking ? `Đang làm · ${rmCount} hồ sơ` : 'Rảnh · 0 hồ sơ'}
            </span>
          </button>
          <div class="room-mini-actions">
            <button type="button" class="rm-act-btn" data-knock="${i}" title="Gõ cửa báo chuông riêng cho phòng này">Gõ cửa</button>
            ${qaDemoBtn}
            <button type="button" class="rm-act-btn ${mtg.active ? 'meeting-on' : ''}" data-meet-toggle="${i}" title="Bật/tắt họp phòng hoặc vào phòng gọi riêng">
              ${mtg.active ? 'Đang họp' : 'Phòng họp'}
            </button>
          </div>
        </div>
        <div class="room-stage" data-count="${Math.min(Math.max(rmStaff.length, 1), 5)}">
          ${peopleHtml}
        </div>
      </div>`;
    })
    .join('');

  return `<div class="overview-bar">
      <div class="overview-pills">
        <span class="ov-pill work"><i class="legend-dot" style="background:var(--v2-accent, #34d399)"></i>${workingRooms} phòng đang làm</span>
        <span class="ov-pill chill"><i class="legend-dot" style="background:#fbbf24"></i>${chillRooms} phòng rảnh</span>
        <span class="ov-pill pose">${workingSeats} trực máy · ${chillSeats} ghế rảnh</span>
      </div>
      <div style="display:flex;align-items:center;flex-wrap:wrap;gap:8px">
        <div class="tabs" role="group" aria-label="Lọc trạng thái phòng">
          <button type="button" data-rfilter="all" class="${roomStateFilter === 'all' ? 'sel' : ''}">Tất cả (6)</button>
          <button type="button" data-rfilter="work" class="${roomStateFilter === 'work' ? 'sel' : ''}">Đang làm (${workingRooms})</button>
          <button type="button" data-rfilter="chill" class="${roomStateFilter === 'chill' ? 'sel' : ''}">Rảnh (${chillRooms})</button>
        </div>
        <button type="button" data-v2-demo-moment="1" title="Chạy thử khoảnh khắc Linh Cute trả sửa QA và Hành tự ghi nhớ bài học (Hộp cát)">Thử khoảnh khắc học bài (Hộp cát)</button>
        <button type="button" class="primary" data-ai-run-all="1" title="Xem kế hoạch và xác nhận chạy ca trực 14 Nhân sự AI">Chạy Ca Trực 14 Nhân Sự AI…</button>
      </div>
    </div>
    ${window.lastShiftSummaryHtml || ''}
    <div class="sceneWrap">
      <div class="scene">
        ${zonesHtml}
      </div>
    </div>`;
}

function renderListGrid() {
  return `<div class="grid">
    ${rooms
      .map((n, i) => {
        const rmWorking = roomIsWorking(i);
        const rmStaff = staff[i] || [];
        return `<button type="button" class="card" data-room="${i}">
          <div class="card-top">
            ${roomIcon(i)}
            <span class="chip ${rmWorking ? 'work' : 'chill'}">${rmWorking ? `Đang làm · ${cnt(i)} hồ sơ` : 'Rảnh · 0 hồ sơ'}</span>
          </div>
          <strong>${esc(n)}</strong>
          <small>${rmStaff.length} nhân sự: ${esc(peopleLabel(i))}</small>
        </button>`;
      })
      .join('')}
  </div>`;
}

function renderPagesView() {
  const scheduledItems = items.filter((r) => r.kind === 'key' && r.stage >= 4);
  return `<div class="panel" style="margin-bottom:16px">
      <div class="head">
        <div>
          <h2>${icon(6)} Hệ thống Page BKT & Hội nhóm (${pages.length} kênh)</h2>
          <p class="muted">Thủy phụ trách kênh Việt Nam · Lan phụ trách kênh Nước ngoài.</p>
        </div>
        <button type="button" class="primary" data-open-addpage="1">＋ Thêm Page / Nhóm</button>
      </div>
      <div class="kpi-table-wrap">
        <table class="kpi-table">
          <thead>
            <tr>
              <th>Tên Page Phim</th>
              <th>Thư mục chuẩn trên ổ cứng</th>
              <th>Thị trường</th>
              <th>Phụ trách</th>
              <th>Kho phim sạch</th>
              <th>Số hồ sơ</th>
              <th>Thao tác</th>
            </tr>
          </thead>
          <tbody>
            ${
              pages
                .filter((pg) => !/tin-nay-nghia-la-gi/i.test((pg.slug || '') + ' ' + (pg.name || '')))
                .map((pg) => {
                  const postCnt = items.filter((x) => sameName(x.page, pg.name)).length;
                  const folderRel = pg.folderRel || (pg.slug ? '01-pages/' + pg.slug : 'Tự tạo khi giao bài');
                  const cWait = pg.choDuyetCount ?? 0;
                  const cDone = pg.daDangCount ?? 0;
                  return `<tr>
                    <td><strong>${esc(pg.name)}</strong><br><small class="muted">${esc(pg.kind)} · ${esc(pg.status)}</small></td>
                    <td><code>${esc(folderRel)}/</code></td>
                    <td><span class="chip">${esc(pg.market)}</span></td>
                    <td>${esc(pg.owner)}</td>
                    <td>
                      <span class="chip work">${cWait} chờ duyệt</span>
                      <span class="chip" style="margin-left:4px">${cDone} đã đăng</span>
                    </td>
                    <td><b>${postCnt}</b> bài</td>
                    <td>
                      ${hyperlink(pg.url, 'Mở kênh ↗')}
                      <button type="button" class="danger k-btn-mini" style="margin-left:6px" data-delpage="${esc(pg.id)}">Xóa</button>
                    </td>
                  </tr>`;
                })
                .join('') || '<tr><td colspan="7" class="empty">Chưa có Page phim nào. Bấm "+ Thêm Page / Nhóm" để tạo tự động!</td></tr>'
            }
          </tbody>
        </table>
      </div>
    </div>
    <div class="panel">
      <div class="head">
        <h2>${icon(8)} Lịch đăng & Bài đã xuất bản (${scheduledItems.length})</h2>
        <button type="button" data-room="4">Vào Phòng Page & Hội nhóm →</button>
      </div>
      ${list(scheduledItems)}
    </div>`;
}

function renderKpiView() {
  const uniquePeople = ['Linh', 'Vân', 'Hành', 'Tuân', 'Vũ', 'Linh Cute', 'Thủy', 'Lan', 'Thảo'];
  const revTotal = items
    .filter((x) => x.kind === 'issue' && x.category === 'Doanh thu')
    .reduce((a, b) => a + Number(b.amount || 0), 0);
  const costTotal = items
    .filter((x) => x.kind === 'issue' && x.category === 'Chi phí')
    .reduce((a, b) => a + Number(b.amount || 0), 0);

  return `<div class="panel" style="margin-bottom:16px">
      <div class="head">
        <div>
          <h2>${icon(7)} Bảng KPI Nhân sự & Hiệu suất Hệ thống</h2>
          <p class="muted">Thống kê trực tiếp từ hồ sơ công việc, lịch sử phiên bản và trạng thái bàn làm việc.</p>
        </div>
        <div class="actions" style="margin-top:0">
          <span class="chip work">Thu: ${money(revTotal)}</span>
          <span class="chip chill">Chi: ${money(costTotal)}</span>
          <span class="chip">Ròng: ${money(revTotal - costTotal)}</span>
          <button type="button" class="primary" data-open-eod="1">Nộp Báo cáo cuối ngày</button>
        </div>
      </div>
      <div class="kpi-table-wrap">
        <table class="kpi-table">
          <thead>
            <tr>
              <th>Nhân sự</th>
              <th>Chức trách chính</th>
              <th>Việc đang giữ</th>
              <th>Key nghiên cứu</th>
              <th>Bản dựng đã nộp</th>
              <th>Báo cáo cuối ngày</th>
            </tr>
          </thead>
          <tbody>
            ${uniquePeople
              .map((nm) => {
                const holding = items.filter((r) => active(r) && sameName(owner(r), nm)).length;
                const keysCreated = items.filter((r) => r.kind === 'key' && sameName(r.researcher, nm)).length;
                const builds = items.reduce(
                  (acc, r) => acc + (r.versions || []).filter((v) => sameName(v.producer || r.producer, nm)).length,
                  0
                );
                const eods = eodReports.filter((er) => sameName(er.author, nm)).length;
                const accObj = accounts.find((a) => sameName(a.name, nm));
                return `<tr>
                  <td><strong>${esc(nm)}</strong></td>
                  <td class="muted">${esc(accObj?.role || 'Thành viên')}</td>
                  <td><span class="chip ${holding > 0 ? 'work' : 'chill'}">${
                    holding > 0 ? `${holding} việc đang làm` : '0 việc (Đang rảnh)'
                  }</span></td>
                  <td>${keysCreated} key</td>
                  <td>${builds} phiên bản</td>
                  <td>${eods} báo cáo</td>
                </tr>`;
              })
              .join('')}
          </tbody>
        </table>
      </div>
    </div>
    <div class="panel">
      <div class="head">
        <h2>${icon(1)} Báo cáo cuối ngày của Đội ngũ (${eodReports.length})</h2>
        <div class="actions" style="margin-top:0">
          <button type="button" data-ai-eod-person="all" title="Yêu cầu cả 14 nhân sự AI tự tổng hợp tiến độ thực tế và nộp báo cáo cuối ngày">14 Nhân sự AI tự nộp EOD</button>
          <button type="button" class="primary" data-open-eod="1">＋ Viết báo cáo hôm nay</button>
        </div>
      </div>
      ${
        eodReports
          .map(
            (er) => `<div class="row" style="align-items:flex-start">
              <div>
                <strong>${esc(er.author)} <span class="muted">· ${esc(short[er.room] || '')} · ${esc(er.date)}</span></strong>
                <p style="margin-top:5px">✓ <b>Đã hoàn thành:</b> ${esc(er.done)}</p>
                ${er.blockers ? `<p class="muted"><b>Vướng mắc:</b> ${esc(er.blockers)}</p>` : ''}
                ${er.plan ? `<p class="muted">→ <b>Kế hoạch tiếp:</b> ${esc(er.plan)}</p>` : ''}
              </div>
              <div>
                ${
                  er.ack
                    ? '<span class="chip work">✓ CEO đã xem</span>'
                    : `<button type="button" class="k-btn-mini primary" data-ackeod="${esc(er.id)}">Xác nhận đã xem</button>`
                }
              </div>
            </div>`
          )
          .join('') || '<p class="empty">Chưa có báo cáo cuối ngày nào.</p>'
      }
    </div>`;
}

function renderHubView() {
  return `<div class="panel" style="margin-bottom:16px">
      <div class="head">
        <div>
          <h2>Trung tâm Họp riêng 6 Phòng & Gõ cửa</h2>
          <p class="muted">Mỗi phòng có link gọi video tách biệt. Bấm Gõ cửa để báo chuông riêng cho người trong phòng đó.</p>
        </div>
      </div>
      <div class="sop-grid">
        ${[0, 1, 2, 3, 4, 5]
          .map((i) => {
            const mtg = meetings.find((m) => Number(m.room) === i) || {
              room: i,
              active: false,
              link: 'https://meet.jit.si/Halichi-Phong-' + i,
              topic: 'Họp nội bộ phòng',
            };
            return `<div class="sop-card">
              <div class="sop-head">
                <div>
                  <span class="sop-num">${esc(rooms[i].toUpperCase())}</span>
                  <h3>${icon(i + 2)} ${esc(short[i])} (${(staff[i] || []).length} người)</h3>
                  <small class="muted">${esc(mtg.topic || 'Trao đổi nhanh công việc trong phòng')}</small>
                </div>
                <span class="chip ${mtg.active ? 'work' : ''}">${mtg.active ? 'Đang họp' : 'Phòng họp trống'}</span>
              </div>
              <div class="actions" style="margin-top:4px">
                <button type="button" data-knock="${i}">Gõ cửa gọi phòng</button>
                <button type="button" class="${mtg.active ? 'danger' : 'primary'}" data-meet-toggle="${i}">
                  ${mtg.active ? 'Kết thúc họp' : 'Bật trạng thái Đang họp'}
                </button>
                <a href="${esc(mtg.link)}" target="_blank" rel="noopener" style="padding:8px 12px;background:#26212f;border:1px solid #4d4360;border-radius:8px;text-decoration:none">↗ Mở phòng gọi Video</a>
                <button type="button" data-editmeet="${i}">Đổi link Zoom/Meet</button>
              </div>
            </div>`;
          })
          .join('')}
      </div>
    </div>
    <div class="panel">
      <div class="head">
        <div>
          <h2>Kho Tài liệu SOP & Quy chuẩn Nội bộ (${docs.length})</h2>
          <p class="muted">Lưu trữ quy tắc đặt tên, checklist Muse, tiêu chuẩn duyệt Page BKT và quy định đo 24h/72h.</p>
        </div>
        <button type="button" class="primary" data-open-adddoc="1">＋ Thêm tài liệu SOP</button>
      </div>
      <div class="sop-grid">
        ${
          docs
            .map(
              (dc) => `<div class="sop-card">
                <div class="sop-head">
                  <div>
                    <span class="sop-num">${esc(dc.category)}</span>
                    <h3>${esc(dc.title)}</h3>
                  </div>
                  <button type="button" class="danger k-btn-mini" data-deldoc="${esc(dc.id)}">Xóa</button>
                </div>
                <p class="note" style="margin:0">${esc(dc.content)}</p>
              </div>`
            )
            .join('') || '<p class="empty">Chưa có tài liệu nội bộ.</p>'
        }
      </div>
    </div>`;
}

function draw() {
  $('#profileName').textContent = currentProfile.name;
  $('#profileRole').textContent = currentProfile.role;
  $('#profileInitials').textContent = currentProfile.initials;
  if ($('#hdrUser')) {
    $('#hdrUser').textContent = `${currentProfile.name}${strictAuth ? ' · Khóa quyền' : ''}`;
  }
  const unreadCnt = notifications.filter((n) => !n.read).length;
  const nb = $('#notifBadge');
  if (nb) {
    nb.hidden = unreadCnt === 0;
    nb.textContent = String(unreadCnt);
  }

  const navItems = [
    ['map', 'Văn phòng ảo', 0],
    ['files', 'Hồ sơ công việc', 1],
    ['flow', 'Luồng bàn giao', 10],
    ['pages', 'Lịch đăng & Page', 6],
    ['kpi', 'KPI & Báo cáo ngày', 7],
    ['hub', 'Họp phòng & SOP', 11],
    ['log', 'Nhật ký hoạt động', 8],
  ];

  $('#nav').innerHTML = navItems
    .map(
      ([vKey, label, icoIdx]) =>
        `<button type="button" data-view="${vKey}" class="${view === vKey ? 'active' : ''}">${icon(icoIdx)}${label}</button>`
    )
    .join('');

  $('#rooms').innerHTML = short
    .map((x, i) => {
      const w = roomIsWorking(i);
      const c = cnt(i);
      const mtg = meetings.find((m) => Number(m.room) === i);
      return `<button type="button" data-room="${i}" class="${view === 'room' && i === room ? 'active' : ''}">
        ${roomIcon(i)}
        <span>${esc(x)}${mtg?.active ? ' (Họp)' : ''}</span>
        <span class="nav-badge ${w ? 'live' : ''}">${w ? c : 'Rảnh'}</span>
      </button>`;
    })
    .join('');

  const t = {
    map: 'Văn phòng ảo',
    flow: 'Luồng bàn giao',
    files: 'Hồ sơ công việc',
    pages: 'Lịch đăng & Hệ thống Page',
    kpi: 'KPI Nhân sự & Báo cáo cuối ngày',
    hub: 'Trung tâm Họp phòng & Kho SOP',
    log: 'Nhật ký hoạt động',
    room: rooms[room],
  }[view];
  $('#title').textContent = $('#crumb').textContent = t;

  const workingRoomCount = [0, 1, 2, 3, 4, 5].filter(roomIsWorking).length;
  $('#stats').innerHTML = [
    ['Phòng ban hoạt động', `${workingRoomCount}/6`, `${6 - workingRoomCount} phòng rảnh`, 0, '#c5a1e5', 'map'],
    ['Hồ sơ đang xử lý', String(items.filter(active).length).padStart(2, '0'), 'Toàn bộ luồng 6 phòng', 1, '#83cabc', 'active'],
    [
      'Chờ phê duyệt',
      String(items.filter((r) => r.kind !== 'issue' && ([1, 3].includes(r.stage) || (r.stage === 6 && !r.decision))).length).padStart(2, '0'),
      'CEO & Kiểm duyệt',
      5,
      '#efc58b',
      'approval',
    ],
    ['Việc quá hạn', String(items.filter(late).length).padStart(2, '0'), 'Cần ưu tiên gỡ nghẽn', 8, '#e4a4ba', 'late'],
  ]
    .map(
      ([n, v, sub, i, c, f]) =>
        `<button type="button" class="metric" style="--accent:${c}" data-metric="${f}">
          <div>${icon(i)}${n}</div>
          <b>${v}</b>
          <small>${sub}</small>
        </button>`
    )
    .join('');

  const logs = items
    .flatMap((r) => (r.history || []).map((l) => ({ ...l, r })))
    .sort((a, b) => String(b.t).localeCompare(String(a.t)));

  function feed(max) {
    return `<div class="panel">
      <div class="head">
        <h2>${icon(8)} Nhật ký hoạt động</h2>
        ${max === 4 ? '<button type="button" class="link" data-view="log">Xem tất cả</button>' : ''}
      </div>
      ${
        logs
          .slice(0, max)
          .map(
            (l) => `<div class="row">
              <p><span class="feedicon">◇</span>${esc(l.msg)} · <button type="button" class="link" data-record="${esc(l.r.id)}">${esc(l.r.title)}</button></p>
              <small>${fmt(l.t)}</small>
            </div>`
          )
          .join('') || '<p class="empty">Các lần bàn giao sẽ xuất hiện tại đây.</p>'
      }
    </div>`;
  }

  $('#recent').innerHTML = view === 'map' ? feed(4) : '';
  const w = $('#workspace');

  if (view === 'log') {
    w.innerHTML = feed(logs.length);
    return;
  }
  if (view === 'flow') {
    w.innerHTML = workflow();
    return;
  }
  if (view === 'pages') {
    w.innerHTML = renderPagesView();
    return;
  }
  if (view === 'kpi') {
    w.innerHTML = renderKpiView();
    return;
  }
  if (view === 'hub') {
    w.innerHTML = renderHubView();
    return;
  }
  if (view === 'memory') {
    return;
  }
  if (view === 'map') {
    w.innerHTML = `<div class="panel">
      <div class="head">
        <h2>${icon(0)} Sơ đồ tổng quan văn phòng</h2>
        <div class="tabs">
          <button type="button" data-mode="map" class="${mapMode ? 'sel' : ''}">Sơ đồ 3D</button>
          <button type="button" data-mode="list" class="${!mapMode ? 'sel' : ''}">Danh sách</button>
        </div>
      </div>
      ${mapMode ? renderMapScene() : renderListGrid()}
      <div class="legend">
        <div class="legend-items">
          <span><i class="legend-dot" style="background:var(--v2-accent, #34d399)"></i><b>Đang làm:</b> Nhân sự đang trực máy xử lý hồ sơ</span>
          <span><i class="legend-dot" style="background:#fbbf24"></i><b>Rảnh:</b> Ngả lưng ra ghế chờ việc mới</span>
        </div>
        <span>Bấm vào <b>tên phòng</b> hoặc <b>từng nhân sự</b> để xem việc & điều phối</span>
      </div>
    </div>`;
    return;
  }
  if (view === 'room') {
    const rmStaff = staff[room] || [];
    const rmWork = roomIsWorking(room);
    const rf = ROOM_FLOWS[room];
    const roomRecs = items.filter((r) => belongs(r, room));

    const stepperHtml = `<div class="room-stepper-nav">
      ${PIPELINE_ORDER.map((rId, idx) => {
        const c = cnt(rId);
        return `${idx > 0 ? '<span class="room-step-arrow">→</span>' : ''}
          <button type="button" class="room-step-pill ${rId === room ? 'active' : ''}" data-room="${rId}">
            <span>${idx + 1}. ${esc(short[rId])}</span>
            <span class="nav-badge ${c > 0 ? 'live' : ''}">${c}</span>
          </button>`;
      }).join('')}
    </div>`;

    const totalSteps = rf.steps.length;
    const stepCounts = rf.steps.map((_, sIdx) => roomRecs.filter((r) => recordSubstep(room, r) === sIdx).length);

    const flowBannerHtml = `<div class="room-flow-banner">
      <div class="io-box in">
        <span class="io-label">ĐẦU VÀO CỦA PHÒNG</span>
        <strong>${esc(rf.inTitle)}</strong>
        <small>${esc(rf.inDesc)}</small>
      </div>
      <div class="mini-pipeline ${totalSteps === 5 ? 'cols-5' : ''}">
        ${rf.steps
          .map(
            (st, sIdx) => `<div class="mp-step ${stepCounts[sIdx] > 0 ? 'has-items' : ''}">
              <div class="mp-num"><span>BƯỚC ${sIdx + 1}/${totalSteps}</span><b>${stepCounts[sIdx]}</b></div>
              <strong>${esc(st.title)}</strong>
            </div>`
          )
          .join('')}
      </div>
      <div class="io-box out">
        <span class="io-label">ĐẦU RA & BÀN GIAO</span>
        <strong>${esc(rf.outTitle)}</strong>
        <small>${esc(rf.outDesc)}</small>
      </div>
    </div>`;

    const kanbanHtml = `<div class="kanban-board ${totalSteps === 5 ? 'cols-5' : ''}">
      ${rf.steps
        .map((st, sIdx) => {
          const colRecs = roomRecs.filter((r) => recordSubstep(room, r) === sIdx);
          const cardsHtml = colRecs.length
            ? colRecs
                .map((r) => {
                  const checks = recordChecks(room, r);
                  const canStepNext = room !== 0 && !(room === 5 && sIdx >= 2) && sIdx < totalSteps - 1;
                  const isFinalStep = (room === 0 && (r.stage === 1 || (r.stage === 6 && !r.decision))) || (room !== 0 && sIdx === totalSteps - 1) || (room === 5 && sIdx === 2);

                  return `<div class="k-card ${r.returned ? 'returned' : ''}">
                    <div class="k-card-meta">
                      <span>${esc(r.id)}</span>
                      <div style="display:flex;gap:4px;align-items:center">
                        ${r.returned ? '<span class="k-badge-ret">Trả sửa</span>' : ''}
                        <span class="k-badge-mkt">${esc(r.market || r.category)}</span>
                      </div>
                    </div>
                    <button type="button" class="link k-card-title" data-record="${esc(r.id)}">${esc(r.title)}</button>
                    <div class="k-checks">
                      ${checks
                        .map(([ok, lbl]) => `<span class="k-chk ${ok ? 'ok' : ''}">${ok ? '✓ ' : '□ '}${esc(lbl)}</span>`)
                        .join('')}
                    </div>
                    <div class="k-card-foot">
                      <span class="k-owner">${esc(owner(r))}</span>
                      <div style="display:flex;gap:5px">
                        <button type="button" class="k-btn-mini" data-record="${esc(r.id)}">${
                          isFinalStep ? 'Bàn giao ↗' : 'Xử lý'
                        }</button>
                        ${
                          canStepNext
                            ? `<button type="button" class="k-btn-mini primary" data-substep-next="${esc(
                                r.id
                              )}" data-next-val="${sIdx + 1}" data-next-name="${esc(rf.steps[sIdx + 1].title)}">Bước ${
                                sIdx + 2
                              } →</button>`
                            : ''
                        }
                      </div>
                    </div>
                  </div>`;
                })
                .join('')
            : `<p class="k-empty">Trống ở bước ${sIdx + 1}</p>`;

          return `<div class="kanban-col">
            <div class="kanban-col-head">
              <div class="k-col-top">
                <span class="k-step-tag">Bước ${sIdx + 1} / ${totalSteps}</span>
                <span class="chip">${colRecs.length} hồ sơ</span>
              </div>
              <span class="k-col-head-title">${esc(st.title)}</span>
              <small>${esc(st.desc)}</small>
            </div>
            <div class="kanban-cards">${cardsHtml}</div>
          </div>`;
        })
        .join('')}
    </div>`;

    const rmMtg = meetings.find((m) => Number(m.room) === room) || { active: false, link: 'https://meet.jit.si/Halichi-Phong-' + room };
    const chatMsgs = (roomChats && roomChats[String(room)]) || [];
    const mentionChipsHtml = [
      ...(rmStaff.length > 1 ? [`<button type="button" class="v2-mention-chip all" data-mention-tag="@Cả phòng ">🗣 @Họp cả phòng (tối đa 2 lượt)</button>`] : []),
      ...rmStaff.map((p) => `<button type="button" class="v2-mention-chip" data-mention-tag="@${esc(p.name)} ">@${esc(p.name)}</button>`), crossRoomHint(room),
    ].join('');
    const roomChatHtml = `<div class="chat-box" data-room-chat-box="${room}">
      <div class="head" style="padding:0 0 6px">
        <h3 style="margin:0">Bộ đàm Nội phòng & Hội ý AI · ${esc(short[room])}</h3>
        <a href="${esc(rmMtg.link)}" target="_blank" rel="noopener" style="font-size:12.5px">↗ Mở phòng gọi Video riêng (${esc(short[room])})</a>
      </div>
      <div class="v2-mention-bar">${mentionChipsHtml}</div>
      <div class="chat-messages" id="roomChatFeed">
        ${
          chatMsgs.length
            ? chatMsgs
                .map((m) => `<div class="chat-msg ${m.aiGenerated ? 'is-ai-msg' : ''}"><b>${esc(m.by)}${m.aiGenerated ? ' <span class="v2-ai-tag">AI</span>' : ''}:</b> ${esc(m.text)}<small>${fmt(m.t)}</small></div>`)
                .join('')
            : '<p class="muted" style="padding:6px 0">Chưa có tin nhắn. Bấm @Tên nhân sự ở trên để gọi AI trao đổi trực tiếp.</p>'
        }
      </div>
      <form id="roomChatForm" data-room="${room}" class="chat-form">
        <input name="text" placeholder="Gõ @Tên nhân sự để giao việc / hội ý trực tiếp dưới tên ${esc(currentProfile.name)}…" required>
        <button type="submit" class="primary">Gửi</button>
      </form>
    </div>`;

    w.innerHTML = `<div class="panel">
      ${stepperHtml}
      <div class="head">
        <div>
          <h2>${roomIcon(room)} Luồng ${esc(rooms[room])} <span class="chip ${rmWork ? 'work' : 'chill'}">${
            rmWork ? 'Phòng đang làm' : 'Phòng đang rảnh'
          }</span> ${rmMtg.active ? '<span class="chip" style="background:#581c87;color:#f5d0fe;border-color:#c084fc">Đang họp</span>' : ''}</h2>
          <p class="muted">${esc(duties[room])}</p>
        </div>
        <div class="actions" style="margin-top:0">
          <div class="tabs">
            <button type="button" data-rmode="kanban" class="${roomViewMode === 'kanban' ? 'sel' : ''}">Bảng luồng 4 bước</button>
            <button type="button" data-rmode="list" class="${roomViewMode === 'list' ? 'sel' : ''}">Danh sách</button>
          </div>
          ${room === 1 ? `<button type="button" class="primary" data-radar-modal="vn" title="Mở Trạm Muse Meta quét tự động Page Reels đối thủ & Hội Nhóm Facebook cho Minh (VN) và Vân (US)">📡 Radar Kép Muse (Page + Nhóm)</button>` : ''}
          ${room === 3 ? `<button type="button" class="primary" data-v2-demo-moment="1">Thử khoảnh khắc học bài (Hộp cát)</button>` : ''}
          <button type="button" data-knock="${room}">Gõ cửa</button>
          <button type="button" data-meet-toggle="${room}">${rmMtg.active ? 'Tắt họp' : 'Bật họp'}</button>
          <button type="button" data-seedroom="${room}" title="Tạo nhanh 1 hồ sơ mẫu đúng chuẩn đầu vào của phòng này để trải nghiệm luồng">Thử luồng phòng này</button>
          <button type="button" data-staffroom="${room}">Nhân sự (${rmStaff.length})</button>
          <button type="button" class="primary" data-ai-run-room="${room}" title="Kích hoạt đội Nhân sự AI của phòng này xử lý toàn bộ thẻ Kanban">Chạy AI Phòng này</button>
          <button type="button" data-assist="${room}">${icon(9)} Trợ lý phòng</button>
        </div>
      </div>
      <div class="staff-strip">
        ${rmStaff
          .map((p) => {
            const st = personStatus(room, p);
            return `<button type="button" class="staff-card ${st.isWorking ? 'working' : 'chill'}" data-person="${room}:${esc(p.id)}">
              <div class="mini-svg">${renderWorkstationSvg(p, st.isWorking)}</div>
              <div>
                <strong>${esc(p.name)}</strong>
                <small>${esc(p.role)}</small>
                <small style="color:${st.isWorking ? '#6ee7b7' : '#fcd34d'};margin-top:4px;font-weight:600">
                  ${st.isWorking ? `Tay trên máy (${st.tasks.length} việc)` : 'Ngả lưng ra ghế (0 việc)'}
                </small>
              </div>
            </button>`;
          })
          .join('')}
      </div>
      ${flowBannerHtml}
      ${roomViewMode === 'kanban' ? kanbanHtml : list(roomRecs)}
      ${roomChatHtml}
    </div>`;
    return;
  }

  w.innerHTML = `<div class="panel">
    <div class="head"><h2>${icon(1)} Danh sách hồ sơ</h2></div>
    <div class="filters">
      <input class="search" placeholder="Tìm theo tên, mã, người phụ trách" aria-label="Tìm hồ sơ" value="${esc(query)}">
      <select id="filter">
        ${[
          ['', 'Tất cả'],
          ['active', 'Đang xử lý'],
          ['approval', 'Chờ phê duyệt'],
          ['late', 'Quá hạn'],
          ['done', 'Hoàn tất'],
        ]
          .map(([v, n]) => `<option value="${v}" ${v === filter ? 'selected' : ''}>${n}</option>`)
          .join('')}
      </select>
    </div>
    <div id="rows"></div>
  </div>`;
  rows();
}

function rows() {
  const q = query.toLocaleLowerCase('vi');
  $('#rows').innerHTML = list(
    items.filter(
      (r) =>
        (r.title + ' ' + r.id + ' ' + owner(r)).toLocaleLowerCase('vi').includes(q) &&
        (!filter ||
          {
            active: active(r),
            approval: r.kind !== 'issue' && ([1, 3].includes(r.stage) || (r.stage === 6 && !r.decision)),
            late: late(r),
            done: !active(r),
          }[filter])
    )
  );
}

function openModal(html) {
  $('article').innerHTML = html;
  if (!$('#modal').open) $('#modal').showModal();
  $('#modal').scrollTop = 0;
}

function toast(s, opts = {}) {
  const t = $('#toast');
  const txt = String(s || '');
  const isErr = opts.sticky || /^(Lỗi|Mất kết nối|Từ chối|Xung đột|Chỉ |Không )/i.test(txt);
  clearTimeout(toast._timer);
  if (isErr) {
    t.innerHTML = `<div style="display:flex;align-items:center;gap:12px;justify-content:space-between"><span>${esc(txt)}</span><button type="button" data-dismiss-toast="1" style="min-height:36px;padding:4px 10px">Đóng</button></div>`;
    t.style.display = 'block';
  } else {
    t.textContent = txt;
    t.style.display = 'block';
    toast._timer = setTimeout(() => (t.style.display = 'none'), 4000);
  }
}

const field = (n, l, v = '', type = 'text', required = false) =>
  `<label>${l}<input name="${n}" type="${type}" value="${esc(v)}" ${
    type === 'number' ? 'min="0" step="any"' : ''
  } ${required ? 'required' : ''}></label>`;

const ta = (n, l, v = '') => `<label>${l}<textarea name="${n}">${esc(v)}</textarea></label>`;

const sel = (n, l, arr, v) =>
  `<label>${l}<select name="${n}">${arr
    .map((x) => `<option ${x === v ? 'selected' : ''}>${esc(x)}</option>`)
    .join('')}</select></label>`;

const btn = (s, l, cls = '') => `<button name="action" value="${s}" class="${cls}">${l}</button>`;

const selKv = (n, l, pairs, v) =>
  `<label>${l}<select name="${n}">${pairs
    .map(([val, label]) => `<option value="${esc(val)}" ${val === v ? 'selected' : ''}>${esc(label)}</option>`)
    .join('')}</select></label>`;

const FILM_DURATION_OPTS = [
  ['short_6', 'Ngắn (~30 giây · 6 cảnh · quay ~5 phút)'],
  ['medium_10', 'Vừa (~1 phút · 10 cảnh · quay ~12 phút)'],
  ['full_20', 'Tập chuẩn (~2 phút · 20 cảnh · quay ~30 phút)'],
];

const SCRIPT_MODE_OPTS = [
  ['antigravity_ai', 'Antigravity AI đạo diễn chuẩn 4 Skill (Khuyên dùng)'],
  ['instant_auto', 'Tự sinh kịch bản nhanh & chạy thẳng Xưởng Phim ngay'],
];

function pagePickerField(val = '') {
  const cleanPages = pages.filter((pg) => !/tin-nay-nghia-la-gi/i.test((pg.slug || '') + ' ' + (pg.name || '')));
  const opts = cleanPages
    .map((pg) => `<option value="${esc(pg.name)}">${esc(pg.folderRel || '')} · ${esc(pg.market)}</option>`)
    .join('');
  return (
    `<label>Page nhận phim (chọn hoặc gõ tên Page mới — tự tạo thư mục chuẩn)` +
    `<input name="page" list="filmPagesDatalist" value="${esc(val || cleanPages[0]?.name || 'VN Phim Gia Đình')}" placeholder="VD: VN Phim Gia Đình">` +
    `</label><datalist id="filmPagesDatalist">${opts}</datalist>`
  );
}

function renderFilmAutoBox(r) {
  if (r.kind !== 'key' || r.stage !== 2) return '';
  const pct = Number(r.autoJobPct || 0);
  const st = r.autoJobStatus || 'idle';
  const msg = r.autoJobMsg || 'Sẵn sàng kết nối Xưởng Sản Xuất Phim Việt (5 tài khoản Muse).';
  const barColor = st === 'error' ? '#f87171' : st === 'done' ? 'var(--v2-accent, #34d399)' : '#38bdf8';
  return `<div class="note" style="border:1px solid #355070;background:#131f30;margin-bottom:12px">
    <div style="display:flex;justify-content:space-between;align-items:center;gap:8px;margin-bottom:6px">
      <strong>Xưởng Sản Xuất Phim Việt · Tự động khép kín</strong>
      <span class="chip ${st === 'running' || st === 'waiting_ai_script' ? 'work' : ''}">${pct}%</span>
    </div>
    <div style="height:8px;background:#1e293b;border-radius:99px;overflow:hidden;margin-bottom:8px">
      <div style="height:100%;width:${Math.max(4, Math.min(100, pct))}%;background:${barColor};transition:width .4s"></div>
    </div>
    <div style="font-size:13px;color:#cbd5e1;margin-bottom:8px">${esc(msg)}</div>
    <div class="actions">
      <button type="button" class="primary" data-film-trigger="fallback" data-id="${esc(r.id)}">Quay tự động ngay (Tự sinh kịch bản)</button>
      <button type="button" data-film-trigger="auto" data-id="${esc(r.id)}">Chạy từ Kịch bản đã nhập</button>
    </div>
  </div>`;
}

function renderFilmMediaPreview(r) {
  if (!r || !r.draft) return '';
  const isMp4 = /\.mp4(\?|$)/i.test(r.draft) || r.draft.includes('/video-chinh.mp4');
  if (!isMp4) return '';
  const diskFolder = r.pageSlug && r.itemFolder
    ? `01-pages/${r.pageSlug}/03-noi-dung/${r.folderState || 'cho-duyet'}/${r.itemFolder}/`
    : '';
  return `<div class="panel" style="margin:10px 0 14px;padding:12px;background:#121826;border:1px solid #2dd4bf55">
    <div style="display:flex;justify-content:space-between;align-items:center;flex-wrap:wrap;gap:8px;margin-bottom:8px">
      <strong>Xem trực tiếp thành phẩm từ Xưởng Phim</strong>
      <div>
        <a href="${esc(r.draft)}" download style="margin-right:10px">⬇ Tải MP4</a>
        ${r.subs ? `<a href="${esc(r.subs)}" target="_blank" rel="noopener">Mở Phụ đề .SRT</a>` : ''}
      </div>
    </div>
    ${diskFolder ? `<p class="muted" style="margin:0 0 8px;font-size:12px">Lưu tại: <code>${esc(diskFolder)}</code></p>` : ''}
    <video controls playsinline preload="metadata" ${r.thumb ? `poster="${esc(r.thumb)}"` : ''} src="${esc(r.draft)}" style="width:100%;max-height:480px;border-radius:10px;background:#000"></video>
  </div>`;
}

function create(kind = 'key', preset = {}) {
  const researchers = (staff[1] || []).map((p) => p.name);
  const defaultResearcher = preset.researcher || researchers[0] || 'Linh';
  const defaultMarket = preset.market || (sameName(defaultResearcher, 'Vân') ? 'Nước ngoài' : 'Việt Nam');

  openModal(
    `<div class="kicker">HỒ SƠ MỚI</div>
    <h2>Tạo hồ sơ</h2>
    <div class="tabs">
      <button type="button" data-new="key" class="${kind === 'key' ? 'sel' : ''}">Key phim mới</button>
      <button type="button" data-new="issue" class="${kind === 'issue' ? 'sel' : ''}">Điều phối CEO</button>
    </div>
    <form id="entry" data-kind="${kind}">
      ${field('title', kind === 'key' ? 'Tên key / Ý tưởng tập phim' : 'Tên hồ sơ', preset.title || '', 'text', true)}
      ${
        kind === 'key'
          ? `<div class="pair">
              ${sel('market', 'Thị trường', ['Việt Nam', 'Nước ngoài'], defaultMarket)}
              ${field('researcher', 'Người nghiên cứu', defaultResearcher, 'text', true)}
            </div>
            <div class="pair">
              ${pagePickerField(preset.page || '')}
              ${selKv('filmDuration', 'Thời lượng phim tự động', FILM_DURATION_OPTS, 'short_6')}
            </div>
            ${field('source', 'Liên kết tham chiếu', '', 'url')}
            ${field('observed', 'Ngày ghi nhận', new Date().toLocaleDateString('en-CA', { timeZone: 'Asia/Ho_Chi_Minh' }), 'date')}
            ${ta('notes', 'Tóm tắt cốt truyện / xung đột mở màn 3s đầu')}`
          : `${sel(
              'category',
              'Loại hồ sơ',
              ['Học viên cần can thiệp', 'Lỗi kỹ thuật', 'Doanh thu', 'Chi phí', 'Quyết định chờ Linh'],
              preset.category
            )}
            ${field('amount', 'Số tiền (đồng)', '', 'number')}
            ${field('source', 'Liên kết hồ sơ gốc', '', 'url')}
            ${ta('notes', 'Chi tiết')}`
      }
      ${field('deadline', 'Hạn xử lý', '', 'datetime-local')}
      ${btn('create', 'Tạo hồ sơ', 'primary')}
    </form>`
  );
}

const hyperlink = (s, l) =>
  /^(https?:\/\/|\/media\/)/i.test(s || '') ? `<a href="${esc(s)}" target="_blank" rel="noopener">${l}</a>` : '';

const steps = [
  ['Nghiên cứu', 'Linh / Vân', 'Ghi nguồn, ngày quan sát, tín hiệu và góc nội dung đề xuất.'],
  ['Chốt key', 'Linh', 'Chọn người sản xuất và ghi rõ sản phẩm cần bàn giao.'],
  ['Sản xuất', 'Hành / Tuân / Vũ', 'Gắn bản dựng, caption, tư liệu và các link Muse, phụ đề nếu có.'],
  ['Kiểm duyệt', 'Linh Cute', 'Duyệt bản mới nhất hoặc trả sửa kèm vị trí và yêu cầu cụ thể.'],
  ['Đăng bài', 'Thủy / Lan', 'Lưu lịch, đăng trên Page hoặc nhóm rồi điền link và giờ đăng thực tế.'],
  ['Đo 24h và 72h', 'Thảo', 'Lưu từng mốc. Ghi đề xuất làm tiếp, đổi góc hoặc dừng.'],
  ['Chốt hướng tiếp theo', 'Linh', 'Xem báo cáo và quyết định. Bài mới sẽ được chuyển về Nghiên cứu.'],
];

function flowVideo() {
  return `<section class="panel film">
    <div class="head">
      <h2>Sơ đồ hoạt động bằng video</h2>
      <a href="./luong-ban-giao.mp4" download="HALICHI-Luong-ban-giao.mp4">Tải MP4</a>
    </div>
    <video controls playsinline preload="metadata" poster="./luong-ban-giao.png" aria-label="Sơ đồ hoạt động của sáu phòng HALICHI GROUP" src="./luong-ban-giao.mp4"></video>
  </section>`;
}

function workflow() {
  const orderedRooms = sopFilter === 'all' ? PIPELINE_ORDER : [Number(sopFilter)];

  const sopCardsHtml = orderedRooms
    .map((rId) => {
      const rf = ROOM_FLOWS[rId];
      const rmWork = roomIsWorking(rId);
      const rmStaff = staff[rId] || [];
      return `<div class="sop-card">
        <div class="sop-head">
          <div>
            <span class="sop-num">LUỒNG PHÒNG ${rf.orderNum} / 6</span>
            <h3>${icon(rId + 2)} ${esc(rooms[rId])}</h3>
            <small class="muted">Nhân sự (${rmStaff.length} người): <b>${esc(peopleLabel(rId))}</b></small>
          </div>
          <span class="chip ${rmWork ? 'work' : 'chill'}">${
            rmWork ? `Đang làm · ${cnt(rId)}` : 'Rảnh · 0'
          }</span>
        </div>

        <div class="sop-io">
          <span><b>Đầu vào:</b> ${esc(rf.inTitle)}</span>
        </div>

        <div class="sop-steps">
          ${rf.steps
            .map(
              (st, idx) => `<div class="sop-step-item">
                <b>Bước ${idx + 1}. ${esc(st.title)}</b>
                <span>${esc(st.desc)}</span>
              </div>`
            )
            .join('')}
        </div>

        <div class="sop-io" style="background:#172133;border-color:#354c70;color:#c7dcff">
          <span><b>Đầu ra:</b> ${esc(rf.outTitle)}</span>
        </div>

        <div class="actions" style="margin-top:auto">
          <button type="button" class="primary" data-room="${rId}">Mở Bảng luồng 4 bước phòng này →</button>
          <button type="button" data-seedroom="${rId}">Chạy thử 1 bài tại phòng</button>
        </div>
      </div>`;
    })
    .join('');

  return (
    flowVideo() +
    `<div class="panel" style="margin-bottom:18px">
      <div class="head">
        <div>
          <h2>${icon(6)} Thiết kế Luồng Từng Phòng 1 (6 Phòng khép kín)</h2>
          <p class="muted">Mỗi phòng vận hành qua 4 bước chuẩn nội bộ trước khi bàn giao sang phòng kế tiếp.</p>
        </div>
        <div class="tabs" style="flex-wrap:wrap">
          <button type="button" data-sopfilter="all" class="${sopFilter === 'all' ? 'sel' : ''}">Tất cả 6 phòng</button>
          ${PIPELINE_ORDER.map(
            (rId, idx) =>
              `<button type="button" data-sopfilter="${rId}" class="${
                String(sopFilter) === String(rId) ? 'sel' : ''
              }">${idx + 1}. ${esc(short[rId])}</button>`
          ).join('')}
        </div>
      </div>
      <div class="sop-grid">${sopCardsHtml}</div>
    </div>
    <div class="panel">
      <div class="head"><h2>Hai nhánh chạy thử mẫu</h2></div>
      ${list(items.filter((x) => ['THU-VIET-01', 'THU-NGOAI-01'].includes(x.id)))}
    </div>`
  );
}

function handoff(r) {
  if (r.kind !== 'key') return '';
  const curRoom = r.stage === 6 && !r.decision ? 0 : roomOf[r.stage];
  const rf = ROOM_FLOWS[curRoom];
  const curSub = recordSubstep(curRoom, r);
  const parent = r.parentId
    ? `<button type="button" class="link" data-record="${esc(r.parentId)}">← Mở báo cáo gốc (${esc(r.parentId)})</button>`
    : '';
  const child = r.childId
    ? `<button type="button" class="link" data-record="${esc(r.childId)}">→ Mở bài đã giao tiếp (${esc(r.childId)})</button>`
    : '';

  const subBar =
    !r.decision && curRoom !== 0
      ? `<div class="substep-bar">
          ${rf.steps
            .map(
              (st, idx) =>
                `<button type="button" class="substep-btn ${idx === curSub ? 'active' : idx < curSub ? 'done' : ''}" data-set-substep="${esc(
                  r.id
                )}" data-sval="${idx}" data-sname="${esc(st.title)}">
                  ${idx < curSub ? '✓ ' : ''}B${idx + 1}. ${esc(st.title)}
                </button>`
            )
            .join('')}
        </div>`
      : '';

  return `<div class="handoff">
    ${parent}${child}
    ${
      r.decision
        ? ''
        : `<strong>Phòng hiện tại: ${esc(rooms[curRoom])} · Người giữ việc: ${esc(owner(r))}</strong>
           <p>${steps[r.stage][2]}</p>
           ${subBar}`
    }
  </div>`;
}

function decisionForm(r) {
  if (r.kind !== 'key' || r.stage !== 6 || r.decision) return '';
  const nextTitle =
    r.title.replace(/ *[|] Bài [0-9]+$/, '') +
    ' | Bài ' +
    String(Number(r.title.match(/[|] Bài ([0-9]+)$/)?.[1] || 1) + 1).padStart(2, '0');
  return `<form id="nextStep" data-id="${esc(r.id)}">
    <h3>Quyết định sau 72 giờ · Linh</h3>
    ${sel('decision', 'Hướng tiếp theo', ['Làm tiếp', 'Đổi góc', 'Dừng'])}
    ${field('title', 'Tên bài mới', nextTitle, 'text', true)}
    ${ta('direction', 'Lý do hoặc yêu cầu cho người nghiên cứu')}
    ${btn('decision', 'Chốt quyết định', 'primary')}
  </form>`;
}

function detail(id) {
  const r = items.find((x) => x.id === id);
  if (!r) return;
  const s = r.stage;
  const producers = (staff[2] || []).map((p) => p.name);
  if (!producers.length) producers.push('Hành', 'Tuân', 'Vũ');
  if (r.producer && !producers.includes(r.producer)) producers.push(r.producer);

  let body = '';
  if (r.kind === 'issue') {
    body =
      `<p>${esc(r.category)} · ${money(r.amount)}</p>` +
      ta('notes', 'Ghi chú', r.notes) +
      `<div class="actions">` +
      (!r.closed ? btn('close', 'Đánh dấu đã xử lý', 'primary') : btn('save', 'Lưu ghi chú')) +
      btn('delete', 'Xóa hồ sơ', 'danger') +
      `</div>`;
  } else if (s === 0) {
    body =
      `<div class="pair">` +
      field('researcher', 'Người nghiên cứu', r.researcher, 'text', true) +
      field('observed', 'Ngày ghi nhận', r.observed, 'date', true) +
      `</div><div class="pair">` +
      pagePickerField(r.page || '') +
      selKv('filmDuration', 'Thời lượng phim tự động', FILM_DURATION_OPTS, r.filmDuration || 'short_6') +
      `</div>` +
      field('source', 'Nguồn tham chiếu', r.source, 'url') +
      ta('notes', 'Tóm tắt cốt truyện và tín hiệu', r.notes) +
      `<div class="actions">` +
      btn('save', 'Lưu nháp') +
      btn('forward', 'Gửi CEO chốt key', 'primary') +
      btn('delete', 'Xóa', 'danger') +
      `</div>`;
  } else if (s === 1) {
    body =
      `<div class="pair">` +
      pagePickerField(r.page || '') +
      sel('producer', 'Giao sản xuất cho', producers, r.producer) +
      `</div><div class="pair">` +
      selKv('filmDuration', 'Thời lượng phim tự động', FILM_DURATION_OPTS, r.filmDuration || 'short_6') +
      selKv('scriptMode', 'Chế độ Đạo diễn Kịch bản', SCRIPT_MODE_OPTS, r.scriptMode || 'antigravity_ai') +
      `</div>` +
      ta('feedback', 'Định hướng của CEO cho tập phim', r.feedback) +
      `<div class="actions">` +
      btn('forward', 'Duyệt Key & Tự động sản xuất 100%', 'primary') +
      btn('back', 'Yêu cầu bổ sung') +
      `</div>`;
  } else if (s === 2) {
    body =
      renderFilmAutoBox(r) +
      `<div class="pair">` +
      pagePickerField(r.page || '') +
      sel('producer', 'Người sản xuất', producers, r.producer) +
      `</div>` +
      field('muse', 'Link cổng Muse', r.muse, 'url') +
      field('draft', 'Link bản dựng (.mp4)', r.draft, 'url') +
      field('subs', 'Link phụ đề (.srt)', r.subs, 'url') +
      ta('script', 'Kịch bản phân cảnh (Cảnh 01 (Tên): Lời thoại...)', r.script) +
      ta('caption', 'Caption bàn giao', r.caption) +
      ta('rights', 'Nguồn tư liệu và quyền sử dụng', r.rights) +
      `<div class="actions">` +
      btn('save', 'Lưu tiến độ') +
      btn('forward', 'Lưu phiên bản và gửi kiểm duyệt', 'primary') +
      `</div>`;
  } else if (s === 3) {
    const reworkChips = `<div style="margin:8px 0 6px;display:flex;flex-wrap:wrap;gap:6px;align-items:center">
      <small class="muted" style="width:100%">Định tuyến Trả sửa Đúng Khâu (An Kỹ thuật & Linh Cute BKT):</small>
      <button type="button" class="k-btn-mini" data-qa-rework-tag="[Lỗi Biên kịch] ">1. Biên kịch (Hạnh/Khôi)</button>
      <button type="button" class="k-btn-mini" data-qa-rework-tag="[Lỗi Phân cảnh] ">2. Phân cảnh 180° (Vũ)</button>
      <button type="button" class="k-btn-mini" data-qa-rework-tag="[Lỗi Mỹ thuật] ">3. Keyframe/SafeZone (Nhi)</button>
      <button type="button" class="k-btn-mini" data-qa-rework-tag="[Lỗi Quay AI] ">4. Muse/Giọng Hz (Tuân)</button>
      <button type="button" class="k-btn-mini" data-qa-rework-tag="[Lỗi Hậu kỳ] ">5. Âm thanh -14LUFS/SRT (Chi)</button>
    </div>`;
    body =
      `<div class="note">${esc(r.caption || 'Chưa có caption')}\nTư liệu: ${esc(r.rights || 'Chưa ghi nhận')}</div>` +
      reworkChips +
      ta('feedback', 'Ghi chú lỗi của Phòng Kiểm duyệt (bắt buộc khi trả sửa)', r.returned ? r.feedback : '') +
      `<div id="qaFeedbackError" class="mem-perm-banner locked" style="display:none;margin:8px 0"></div>` +
      `<div class="actions">` +
      btn('forward', 'Duyệt để lên lịch', 'primary') +
      btn('back', 'Trả người sản xuất sửa') +
      `</div>`;
  } else if (s === 4) {
    const pageOpts = pages.map((pg) => `<option value="${esc(pg.name)}">${esc(pg.market)} · ${esc(pg.owner)}</option>`).join('');
    body =
      `<label>Tên Page hoặc hội nhóm<input name="page" list="pagesDatalist" value="${esc(r.page || '')}" required></label>` +
      `<datalist id="pagesDatalist">${pageOpts}</datalist>` +
      sel('format', 'Định dạng', ['Video', 'Ảnh', 'Reel'], r.format) +
      field('scheduled', 'Lịch đăng dự kiến', r.scheduled, 'datetime-local') +
      ta('caption', 'Caption đăng bài', r.caption) +
      field('link', 'Link bài đã đăng', r.link, 'url') +
      field('actual', 'Giờ đăng thực tế', r.actual, 'datetime-local') +
      `<div class="actions">` +
      btn('save', 'Lưu lịch đăng') +
      btn('forward', 'Xác nhận đã đăng', 'primary') +
      `</div>`;
  } else {
    body =
      [24, 72]
        .map(
          (h) =>
            `<h3>Mốc ${h} giờ · ${r.actual ? fmt(Date.parse(instant(r.actual)) + h * 36e5) : 'Tính từ giờ đăng thực tế'}</h3>
            <div class="pair">
              ${field('v' + h, 'Lượt xem (để trống nếu chưa đo)', r['v' + h] ?? '', 'number')}
              ${field('e' + h, 'Tương tác', r['e' + h] ?? '', 'number')}
            </div>`
        )
        .join('') +
      ta('conclusion', 'Nhận định và đề xuất', r.conclusion) +
      `<div class="actions">` +
      btn('save', 'Lưu số liệu') +
      (s === 5 ? btn('forward', 'Gửi báo cáo 72h cho Linh', 'primary') : '') +
      `</div>`;
  }

  openModal(
    `<div class="kicker">${esc(r.id)}${r.sample ? ' · HỒ SƠ MẪU' : ''}</div>
    <h2>${esc(r.title)}</h2>
    <p class="muted">${esc(status(r))} · ${esc(owner(r))} · ${esc(r.market || 'Điều phối')}</p>
    <div class="line">${[
      hyperlink(r.source, 'Nguồn tham chiếu'),
      hyperlink(r.muse, 'Muse'),
      hyperlink(r.draft, 'Bản dựng'),
      hyperlink(r.subs, 'Phụ đề'),
      hyperlink(r.link, 'Bài đã đăng'),
    ]
      .filter(Boolean)
      .join(' · ')}</div>
    ${r.notes ? `<p class="note">${esc(r.notes)}</p>` : ''}
    ${r.feedback ? `<p>Nhận xét gần nhất · ${esc(r.feedback)}</p>` : ''}
    ${handoff(r)}
    ${renderFilmMediaPreview(r)}
    <form id="edit" data-id="${esc(id)}">
      <h3>${esc(status(r))}</h3>
      ${r.decision ? `<p class="note">Quyết định của Linh: ${esc(r.decision)}\n${esc(r.direction || '')}</p>` : body}
    </form>
    ${decisionForm(r)}
    <div class="actions">
      <button type="button" data-assist="${r.kind === 'issue' ? 0 : roomOf[s]}" data-for="${esc(id)}">Trợ lý hồ sơ</button>
    </div>
    <div style="margin-top:14px;border-top:1px solid #383047;padding-top:12px">
      <h3 style="margin:0 0 8px">Trao đổi trên hồ sơ (${(r.comments || []).length})</h3>
      ${(r.comments || [])
        .map((c) => `<div class="chat-msg" style="margin-bottom:6px"><b>${esc(c.by)}:</b>${esc(c.text)}<small>${fmt(c.t)}</small></div>`)
        .join('')}
      <form id="recCommentForm" data-id="${esc(id)}" class="chat-form" style="margin-top:8px">
        <input name="text" placeholder="Ghi chú nhanh trên hồ sơ này dưới tên ${esc(currentProfile.name)}…" required>
        <button type="submit">Gửi</button>
      </form>
    </div>
    <details>
      <summary>Lịch sử bàn giao và phiên bản (${(r.history || []).length})</summary>
      ${(r.history || [])
        .slice()
        .reverse()
        .map((h) => `<p class="line">◇ ${esc(h.msg)} · ${fmt(h.t)}</p>`)
        .join('')}
      ${(r.versions || [])
        .map(
          (v, i) =>
            `<p class="note">Phiên bản ${i + 1} (${esc(v.producer || '')}) · ${hyperlink(v.draft, 'Bản dựng')} ${hyperlink(
              v.subs,
              'Phụ đề'
            )} ${hyperlink(v.muse, 'Muse')}<br>${esc(v.caption || '')}</p>`
        )
        .join('')}
    </details>`
  );
}

// Person Detail Modal (click on any person in the 3D Virtual Office!)
function openPersonModal(roomIdx, personId) {
  const p = (staff[roomIdx] || []).find((x) => x.id === personId);
  if (!p) return;
  const st = personStatus(roomIdx, p);
  const sKey = staffKeyFromName(p.name);
  const aiMeta = (sKey && aiProfiles[sKey]) || null;

  const aiBrainBox = aiMeta
    ? `<div class="note" style="margin:12px 0;border:1px solid #2dd4bf66;background:#112228">
        <div style="display:flex;justify-content:space-between;align-items:center;flex-wrap:wrap;gap:6px;margin-bottom:6px">
          <strong>Bộ não Nhân sự AI · Chuỗi Page Phim AI</strong>
          <span class="chip work">✓ Đã đấu nối API & Hồ sơ</span>
        </div>
        <p style="margin:0 0 6px;font-size:13px;color:#e2e8f0">${esc(aiMeta.summary)}</p>
        <div style="display:flex;flex-wrap:wrap;gap:5px;margin-bottom:8px">
          ${(aiMeta.skills || []).map((sk) => `<span class="chip" style="font-size:11.5px">${esc(sk)}</span>`).join('')}
        </div>
        <small class="muted" style="display:block;margin-bottom:8px">Hồ sơ chuẩn: <code>${esc(aiMeta.profileRelPath)}</code></small>
        <div class="actions" style="margin-top:4px">
          <button type="button" class="primary" data-ai-run-person="${esc(sKey)}" data-proom="${roomIdx}" data-pid="${esc(p.id)}">
            Giao AI ${esc(p.name)} xử lý việc ngay
          </button>
          ${
            (sKey === 'minh' || sKey === 'van') && roomIdx === 1
              ? `<button type="button" data-radar-modal="${sKey === 'van' ? 'us' : 'vn'}" title="Mở Trạm Muse Meta quét Page Reels đối thủ + Hội Nhóm Facebook">
                  📡 Quét Radar Kép Muse
                </button>`
              : ''
          }
          ${
            sKey === 'linh' && roomIdx === 0
              ? `<button type="button" data-ai-run-person="linh" data-auto-ceo="1" data-proom="0" data-pid="${esc(p.id)}" title="Tự động duyệt các Key đạt chuẩn ở Phòng CEO & giao cho Đạo diễn rảnh ghế">
                  Duyệt & Giao Sản xuất tự động
                </button>`
              : ''
          }
          <button type="button" data-ai-eod-person="${esc(sKey)}">${esc(p.name)} tự nộp EOD</button>
        </div>
        ${
          aiMeta.markdown
            ? `<details style="margin-top:10px;border-top:1px solid #23424a;padding-top:8px">
                <summary style="cursor:pointer;font-weight:600;color:#6ee7b7">Đọc toàn văn Hồ sơ & Quyền hạn của ${esc(p.name)} (.md)</summary>
                <pre style="white-space:pre-wrap;font-size:12.2px;line-height:1.55;color:#cbd5e1;margin:8px 0 0;max-height:280px;overflow:auto">${esc(
                  aiMeta.markdown
                )}</pre>
              </details>`
            : ''
        }
      </div>`
    : '';

  openModal(
    `<div class="kicker">${esc(rooms[roomIdx].toUpperCase())}</div>
    <h2>${esc(p.name)} <span class="chip ${st.isWorking ? 'work' : 'chill'}">${
      st.isWorking ? 'Tay trên máy tính · Đang làm việc' : 'Ngả lưng ra ghế · Rảnh'
    }</span></h2>
    <p class="muted">Vai trò: ${esc(p.role)}</p>

    <div class="staff-preview-box">
      ${renderWorkstationSvg(p, st.isWorking)}
      <div>
        <strong style="font-size:15px;display:block;margin-bottom:6px">
          ${st.isWorking ? 'Đang tập trung xử lý công việc trên máy tính' : 'Hiện đang rảnh tay, ngả lưng nghỉ tại ghế'}
        </strong>
        <p class="muted">
          Số hồ sơ đang phụ trách tại phòng này: <b>${st.tasks.length}</b> hồ sơ.
          ${
            p.mode === 'auto'
              ? 'Trạng thái tự động đổi theo số lượng công việc thực tế.'
              : `Đang bật chế độ thủ công: ${p.mode === 'working' ? 'Đang làm việc' : 'Đang giải lao'}.`
          }
        </p>
      </div>
    </div>

    ${aiBrainBox}

    <h3>Chế độ hiển thị tư thế trên văn phòng ảo</h3>
    <div class="actions" style="margin-top:6px">
      <button type="button" data-pmode="auto" data-proom="${roomIdx}" data-pid="${esc(p.id)}" class="${
        p.mode === 'auto' ? 'primary' : ''
      }">Tự động theo hồ sơ</button>
      <button type="button" data-pmode="working" data-proom="${roomIdx}" data-pid="${esc(p.id)}" class="${
        p.mode === 'working' ? 'primary' : ''
      }">Tay để lên máy tính</button>
      <button type="button" data-pmode="chill" data-proom="${roomIdx}" data-pid="${esc(p.id)}" class="${
        p.mode === 'chill' ? 'primary' : ''
      }">Ngả lưng ra ghế</button>
    </div>

    <h3>Hồ sơ đang trong tay ${esc(p.name)} (${st.tasks.length})</h3>
    <div class="panel" style="margin-top:8px">
      ${list(st.tasks)}
    </div>

    <div class="actions">
      ${
        roomIdx === 1
          ? `<button type="button" class="primary" data-assign-research="${esc(p.name)}">＋ Giao key nghiên cứu cho ${esc(p.name)}</button>`
          : ''
      }
      <button type="button" data-switch-profile="${esc(p.name)}" data-switch-role="${esc(p.role)}">Đặt làm góc nhìn của tôi</button>
      <button type="button" data-staffroom="${roomIdx}">Chỉnh nhân sự phòng này</button>
    </div>`
  );
}

// Room Staff Management Modal (exact headcount & names per room)
function openStaffManager(defaultRoom = 0) {
  const rm = defaultRoom >= 0 ? defaultRoom : 0;
  const rmStaff = staff[rm] || [];

  openModal(
    `<div class="kicker">QUẢN LÝ ĐỘI NGŨ</div>
    <h2>Nhân sự từng phòng ban</h2>
    <p class="muted">Mỗi phòng trên sơ đồ 3D chỉ hiển thị đúng số lượng bàn ghế và tên của danh sách nhân sự dưới đây.</p>

    <div class="tabs" style="margin:14px 0;flex-wrap:wrap">
      ${short
        .map(
          (nm, idx) =>
            `<button type="button" data-staffroom="${idx}" class="${idx === rm ? 'sel' : ''}">${esc(nm)} (${
              (staff[idx] || []).length
            })</button>`
        )
        .join('')}
    </div>

    <h3>${esc(rooms[rm])} · ${rmStaff.length} người</h3>
    <div>
      ${
        rmStaff
          .map((p) => {
            const st = personStatus(rm, p);
            return `<div class="staff-mgr-row">
              <div>
                <strong>${esc(p.name)}</strong> <span class="muted">· ${esc(p.role)}</span>
                <span class="chip ${st.isWorking ? 'work' : 'chill'}" style="margin-left:6px">${
                  st.isWorking ? 'Đang làm' : 'Rảnh'
                }</span>
              </div>
              <button type="button" class="danger" style="padding:5px 10px;font-size:12.5px" data-delstaff="${esc(
                p.id
              )}" data-sroom="${rm}">Xóa</button>
            </div>`;
          })
          .join('') || '<p class="empty">Chưa có nhân sự trong phòng này.</p>'
      }
    </div>

    <form id="addStaffForm" data-room="${rm}" style="margin-top:16px;border-top:1px solid #393146;padding-top:12px">
      <h3>＋ Thêm nhân sự vào ${esc(short[rm])}</h3>
      <div class="pair">
        ${field('name', 'Tên hiển thị trên sơ đồ', '', 'text', true)}
        ${field('role', 'Chức trách', 'Chuyên viên', 'text')}
      </div>
      ${sel('gender', 'Hình đại diện', ['Nữ', 'Nam'], 'Nữ')}
      <div class="actions">
        <button type="submit" class="primary">Thêm vào phòng</button>
      </div>
    </form>`
  );
}

function assist(n, id) {
  const r = items.find((x) => x.id === id);
  const rs = r ? [r] : items.filter((x) => belongs(x, n));
  const links = (a) =>
    a.map((x) => `<button type="button" class="link" data-record="${esc(x.id)}">${esc(x.title)}</button>`).join(' · ') ||
    'Chưa có';

  let out = '';
  if (n === 0 && !r) {
    out =
      `<p>Quá hạn · ${links(items.filter(late))}</p>` +
      `<p>Chờ Linh quyết định · ${links(
        items.filter(
          (x) => x.stage === 1 || (x.stage === 6 && !x.decision) || (x.category === 'Quyết định chờ Linh' && !x.closed)
        )
      )}</p>` +
      ['Học viên cần can thiệp', 'Lỗi kỹ thuật', 'Doanh thu', 'Chi phí']
        .map((c) => {
          const a = items.filter((x) => x.category === c && (['Chi phí', 'Doanh thu'].includes(c) || !x.closed));
          return `<p>${c} · ${
            ['Chi phí', 'Doanh thu'].includes(c) ? money(a.reduce((v, x) => v + Number(x.amount || 0), 0)) + ' · ' : ''
          }${links(a)}</p>`;
        })
        .join('');
  } else {
    out =
      rs
        .map((x) => {
          let t = '';
          if (n === 0) {
            t = `Trạng thái: ${status(x)} · Người gửi: ${x.researcher || 'Linh'}\nThị trường: ${
              x.market || 'Điều phối'
            }\nGhi chú: ${x.notes || 'Chưa có'}`;
          }
          if (n === 1) {
            t = `${x.market} · Ghi nhận ${x.observed || 'chưa có ngày'}\nTín hiệu đã nhập: ${
              x.notes || 'Chưa ghi nhận'
            }\nCùng thị trường: ${
              items.filter((y) => y.kind === 'key' && y.market === x.market && y.id !== x.id).length
            } key khác.\nGóc đề xuất: thử kể “${x.title}” qua trải nghiệm thực tế của người xem, dùng tư liệu tự sản xuất.`;
          }
          if (n === 2) {
            t = `Kịch bản nháp cho “${x.title}”\n1. Mở bằng một câu hỏi cụ thể về chủ đề.\n2. Minh họa bằng cảnh tự quay hoặc hình ảnh tự tạo.\n3. Kết bằng một phát hiện từ trải nghiệm.\nPrompt nháp: Minh họa ${
              x.title
            }, bối cảnh phù hợp thị trường ${x.market}, ánh sáng tự nhiên, không chữ.\nBàn giao: ${[
              x.draft ? '✓ Bản dựng' : '□ Bản dựng',
              x.subs ? '✓ Phụ đề' : '□ Phụ đề',
              x.rights ? '✓ Tư liệu' : '□ Nguồn tư liệu',
            ].join(' · ')}`;
          }
          if (n === 3) {
            t = [
              x.draft ? '✓ Có bản dựng' : '□ Thiếu bản dựng',
              x.caption ? '✓ Có caption' : '□ Thiếu caption',
              x.subs ? '✓ Có link phụ đề' : '□ Kiểm tra phụ đề',
              x.rights ? 'Rà quyền sử dụng: ' + x.rights : '□ Thiếu ghi nhận quyền tư liệu',
              'Người duyệt cần đối chiếu bản dựng với nguồn và xác nhận tính nguyên gốc.',
            ].join('\n');
          }
          if (n === 4) {
            t =
              `Phụ trách: ${owner(x)}\nCaption gợi ý: ${
                x.caption || 'Bạn từng gặp tình huống này chưa? Cùng khám phá ' + x.title + '.'
              }\n` +
              (x.scheduled
                ? (Date.parse(instant(x.scheduled)) <= Date.now() ? 'Đã đến giờ đăng: ' : 'Lịch đăng: ') + fmt(x.scheduled)
                : 'Đề xuất: chọn khung giờ người theo dõi hoạt động mạnh trên Page tại thị trường ' + x.market) +
              '. ' +
              (!x.link ? 'Cần bổ sung link bài. ' : '') +
              (!x.actual ? 'Cần ghi giờ đăng thực tế.' : '');
          }
          if (n === 5) {
            t = [24, 72]
              .map((h) => {
                const v = x['v' + h];
                const peers = items.filter(
                  (y) => y.id !== x.id && x.page && y.page === x.page && y.format === x.format && y['v' + h] != null
                );
                if (v == null) return h + 'h: chưa có số liệu.';
                if (!peers.length) return h + 'h: ' + v + ' lượt xem. Chưa có bài cùng Page và định dạng để so sánh.';
                const avg = peers.reduce((a, y) => a + Number(y['v' + h]), 0) / peers.length;
                return (
                  h +
                  'h: ' +
                  v +
                  ' lượt xem, trung bình ' +
                  peers.length +
                  ' bài đối chiếu là ' +
                  Math.round(avg) +
                  '. ' +
                  (v > avg
                    ? 'Có tín hiệu tốt, đề xuất làm tiếp.'
                    : v === 0 && avg > 0
                      ? 'Đề xuất tạm dừng để rà lại phân phối.'
                      : 'Đề xuất thử góc tiếp cận khác.')
                );
              })
              .join('\n');
          }
          return `<h3>${links([x])}</h3><p class="note">${esc(t)}</p>${hyperlink(x.source, 'Mở nguồn gốc')}`;
        })
        .join('') || '<p class="empty">Phòng chưa có hồ sơ cần phân tích.</p>';
  }

  openModal(
    `<div class="kicker">TRỢ LÝ PHÒNG BAN</div>
    <h2>${esc(rooms[n])}</h2>
    <p class="muted">Tổng hợp theo dữ liệu và quy tắc nghiệp vụ</p>
    ${out}
    ${
      n === 0
        ? `<details>
            <summary>Phân quyền kiểm duyệt</summary>
            <form id="roles">
              ${field('reviewer', 'Email Linh Cute hoặc người được Linh ủy quyền', roles.reviewer || '', 'email', true)}
              ${btn('roles', 'Lưu người kiểm duyệt')}
            </form>
          </details>`
        : ''
    }
    <div class="actions">
      <button type="button" class="primary" data-ai="${n}" data-for="${esc(id || '')}">Phân tích bằng mô hình AI</button>
    </div>
    <p id="aiout" class="muted"></p>`
  );
}

// Dual-Mode API: Live HTTP Server (/api/*) with seamless LocalStorage fallback for standalone file:// mode
const LS_KEY = 'halichi_virtual_office_v3';

function loadLocalFallback() {
  try {
    const raw = localStorage.getItem(LS_KEY);
    if (raw) return JSON.parse(raw);
  } catch {}
  return {
    records: structuredClone(defaultRecords),
    staff: structuredClone(defaultStaff),
    roles: { reviewer: 'linhcute@halichi.vn' },
    strictAuth: false,
    accounts: structuredClone(accounts),
    pages: [
      { id: 'pg-1', name: 'Halichi Stories VN', kind: 'Page BKT', market: 'Việt Nam', owner: 'Thủy', status: 'Đang bật kiếm tiền', url: 'https://facebook.com' },
      { id: 'pg-2', name: 'Chuyện Nghề Truyền Thống', kind: 'Page BKT', market: 'Việt Nam', owner: 'Thủy', status: 'Đang tăng trưởng', url: 'https://facebook.com' },
      { id: 'pg-3', name: 'Cozy Paws & Pet Diary', kind: 'Page BKT', market: 'Nước ngoài', owner: 'Lan', status: 'Đang bật kiếm tiền', url: 'https://facebook.com' },
      { id: 'pg-4', name: 'Smart Home Life Global', kind: 'Page BKT', market: 'Nước ngoài', owner: 'Lan', status: 'Đang nuôi tương tác', url: 'https://facebook.com' },
      { id: 'pg-5', name: 'Cộng đồng Làng Nghề Việt', kind: 'Hội nhóm vệ tinh', market: 'Việt Nam', owner: 'Thủy', status: 'Hoạt động tốt', url: 'https://facebook.com' },
    ],
    meetings: structuredClone(meetings),
    eodReports: [
      { id: 'eod-1', author: 'Vân', room: 1, date: '2026-11-30', done: 'Quét 5 nguồn xu hướng thú cưng thị trường Mỹ, bóc tách tín hiệu cho bài THU-NGOAI-01 và M-103.', blockers: 'Cần chốt thêm 1 góc quay thực tế.', plan: 'Gửi 2 key ngoại lên bàn Chị Linh.', ack: true, t: '2026-11-30T11:30:00.000Z' },
      { id: 'eod-2', author: 'Hành', room: 2, date: '2026-11-30', done: 'Đang dựng bản nháp v1 cho hồ sơ M-102 (Một ngày làm việc tại xưởng).', blockers: 'Không có vướng mắc.', plan: 'Xuất phụ đề và gửi sang Linh Cute kiểm duyệt.', ack: false, t: '2026-11-30T12:15:00.000Z' },
    ],
    docs: [
      { id: 'doc-1', category: 'Quy chuẩn đặt tên', title: 'Quy tắc đặt tên Hồ sơ & Chuỗi bài theo Thị trường', content: 'Định dạng chuẩn: [Việt / Ngoại] | [Video / Reel / Ảnh] | [Tên Key] | [Bài 01..03].' },
      { id: 'doc-2', category: 'Sản xuất & Muse', title: 'Checklist bàn giao Sản xuất sang Kiểm duyệt', content: 'Hook 3s đầu trực diện, đính kèm đủ Link dự án Muse, Link bản dựng và Link phụ đề nguyên gốc.' },
      { id: 'doc-3', category: 'Kiểm duyệt Page BKT', title: 'Tiêu chí duyệt nội dung an toàn cho Page bật kiếm tiền', content: 'Phụ đề khớp lời đọc, hình ảnh/âm thanh nguyên gốc; trả sửa ghi rõ mốc giây cụ thể.' },
      { id: 'doc-4', category: 'Đo lường 24h / 72h', title: 'Quy tắc phân biệt 0 lượt xem và Chưa có số liệu', content: 'Chưa đủ 24h/72h từ giờ đăng thực tế thì để trống (null), chỉ điền 0 khi kiểm tra thực tế bằng 0.' },
    ],
    roomChats: { '0': [{ by: 'Linh', text: 'Mọi người cập nhật tiến độ trực tiếp trên thẻ Kanban từng phòng nhé!', t: '2026-11-30T02:30:00.000Z' }] },
    notifications: [
      { id: 'nt-1', text: 'Hành đã nộp Báo cáo cuối ngày chờ Linh xem.', room: 0, read: false, t: '2026-11-30T12:15:00.000Z' },
    ],
  };
}

function saveLocalFallback(state) {
  try {
    localStorage.setItem(LS_KEY, JSON.stringify(state));
  } catch {}
}

let staticHostMode = location.protocol === 'file:' || location.hostname.endsWith('.github.io');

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
    throw Error('Mất kết nối máy chủ cục bộ — thao tác chưa được lưu. Hãy kiểm tra cửa sổ máy chủ Python.');
  }
  if ((res.status === 404 || res.status === 405) && (path === 'state' || path === 'records')) {
    staticHostMode = true;
    return localApiFallback(path, body);
  }
  if (!res.ok) {
    const rawErr = await res.text();
    let msg = rawErr;
    try {
      const parsed = JSON.parse(rawErr);
      if (parsed && parsed.error) msg = parsed.error;
    } catch {}
    throw Error(String(msg || `HTTP ${res.status}`).slice(0, 240));
  }
  return await res.json();
}

function localApiFallback(path, body) {
  const st = loadLocalFallback();
  const now = new Date().toISOString();
  if (path === 'state') return st;
  if (path === 'records') return st.records;
  if (path === 'ai-staff/profiles') return { ok: true, profiles: DEFAULT_AI_PROFILES };
  if (path === 'ai-staff/run' || path === 'radar-scan' || path === 'radar-status') {
    throw Error('Cần chạy server.ps1 trên máy (http://localhost:8787) để kích hoạt Worker Nhân sự AI & Trạm Muse Meta thực thi thật!');
  }
  if (path === 'roles') {
    st.roles.reviewer = body.reviewer;
    saveLocalFallback(st);
    return { ok: true, roles: st.roles };
  }
  if (path === 'staff') {
    const rm = Number(body.room || 0);
    if (body.action === 'mode') {
      for (const rList of st.staff) {
        for (const p of rList) if (p.id === body.personId) p.mode = body.mode;
      }
    } else if (body.action === 'add') {
      st.staff[rm].push({
        id: 's-' + Math.random().toString(36).slice(2, 9),
        name: body.name,
        role: body.role || 'Thành viên',
        gender: body.gender || 'f',
        color: '#83cabc',
        mode: 'auto',
      });
    } else if (body.action === 'remove') {
      st.staff[rm] = st.staff[rm].filter((p) => p.id !== body.personId);
    }
    saveLocalFallback(st);
    return { ok: true, staff: st.staff };
  }
  if (path === 'assistant') {
    return {
      answer: `BÁO CÁO ĐIỀU HÀNH AI — ${rooms[body.room || 0]}\n• Đang có ${cnt(body.room || 0)} hồ sơ hoạt động tại phòng.\n• Gợi ý: Ưu tiên phân bổ hồ sơ mới cho các nhân sự đang ở trạng thái 'Ngả lưng ra ghế' để cân bằng tải và đẩy nhanh luồng duyệt → đăng Page.`,
    };
  }
  if (path === 'hub') {
    const act = body.action;
    if (act === 'toggle_strict_auth') st.strictAuth = Boolean(body.strictAuth);
    if (act === 'knock_room') {
      st.notifications = [{ id: 'nt-' + Date.now(), text: `${body.caller || 'Linh'} vừa gõ cửa gọi ${rooms[body.room]}!`, room: body.room, read: false, t: now }, ...(st.notifications || [])];
    }
    if (act === 'toggle_meeting') {
      const m = (st.meetings || []).find((x) => Number(x.room) === Number(body.room));
      if (m) m.active = !m.active;
      saveLocalFallback(st);
      return { ok: true, active: m?.active };
    }
    if (act === 'save_meeting_link') {
      const m = (st.meetings || []).find((x) => Number(x.room) === Number(body.room));
      if (m) { m.link = body.link; m.topic = body.topic; }
    }
    if (act === 'add_chat') {
      st.roomChats = st.roomChats || {};
      st.roomChats[body.room] = [...(st.roomChats[body.room] || []), { by: body.by, text: body.text, t: now }];
    }
    if (act === 'add_comment') {
      const rec = st.records.find((x) => x.id === body.recordId);
      if (rec) rec.comments = [...(rec.comments || []), { by: body.by, text: body.text, t: now }];
    }
    if (act === 'add_page') {
      st.pages = [{ id: 'pg-' + Date.now(), name: body.name, kind: body.kind, market: body.market, owner: body.owner, status: body.status, url: body.url }, ...(st.pages || [])];
    }
    if (act === 'del_page') st.pages = (st.pages || []).filter((x) => x.id !== body.id);
    if (act === 'add_eod') {
      st.eodReports = [{ id: 'eod-' + Date.now(), author: body.author, room: body.room, date: now.slice(0, 10), done: body.done, blockers: body.blockers, plan: body.plan, ack: false, t: now }, ...(st.eodReports || [])];
    }
    if (act === 'ack_eod') {
      const er = (st.eodReports || []).find((x) => x.id === body.id);
      if (er) er.ack = true;
    }
    if (act === 'add_doc') {
      st.docs = [{ id: 'doc-' + Date.now(), category: body.category, title: body.title, content: body.content }, ...(st.docs || [])];
    }
    if (act === 'del_doc') st.docs = (st.docs || []).filter((x) => x.id !== body.id);
    if (act === 'mark_notifs_read') (st.notifications || []).forEach((n) => (n.read = true));
    saveLocalFallback(st);
    return { ok: true, strictAuth: st.strictAuth };
  }
  if (path === 'write') {
    if (body.action === 'delete') {
      st.records = st.records.filter((x) => x.id !== body.id);
      saveLocalFallback(st);
      return { ok: true, deleted: body.id };
    }
    if (body.action === 'seed_room') {
      const tr = Number(body.data?.room || 0);
      const stg = [1, 0, 2, 3, 4, 5][tr];
      const sid = 'THU-P' + tr + '-' + Math.random().toString(36).slice(2, 6).toUpperCase();
      st.records.unshift({
        id: sid,
        sample: true,
        kind: 'key',
        rev: 1,
        stage: stg,
        substep: 0,
        title: `Hồ sơ chạy thử luồng ${short[tr]}`,
        market: tr === 1 || tr === 4 ? 'Nước ngoài' : 'Việt Nam',
        researcher: tr === 1 || tr === 4 ? 'Vân' : 'Linh',
        producer: tr === 2 ? 'Tuân' : 'Hành',
        source: 'https://example.com/nguon',
        observed: now.slice(0, 10),
        notes: 'Hồ sơ mẫu tạo nhanh để chạy thử luồng 4 bước của phòng.',
        draft: stg >= 3 ? 'https://example.com/ban-dung.mp4' : '',
        subs: stg >= 3 ? 'https://example.com/phu-de.srt' : '',
        caption: stg >= 3 ? 'Caption bàn giao mẫu' : '',
        rights: stg >= 3 ? 'Tư liệu tự sản xuất nguyên gốc' : '',
        page: stg >= 5 ? 'Halichi Stories VN' : '',
        link: stg >= 5 ? 'https://example.com/post' : '',
        actual: stg >= 5 ? now.slice(0, 16) : '',
        versions: [],
        history: [{ t: now, msg: `Khởi tạo hồ sơ thử tại ${rooms[tr]}` }],
      });
      saveLocalFallback(st);
      return { id: sid, ok: true };
    }
    if (!body.id) {
      const id = 'HL-' + Math.random().toString(36).slice(2, 10);
      const nr =
        body.kind === 'issue'
          ? { id, kind: 'issue', rev: 1, ...body.data, amount: body.data.amount === '' ? null : Number(body.data.amount), closed: false, history: [{ t: now, msg: 'Tạo hồ sơ' }] }
          : { id, kind: 'key', rev: 1, stage: 0, producer: 'Hành', ...body.data, versions: [], history: [{ t: now, msg: 'Tạo hồ sơ' }] };
      st.records.unshift(nr);
      saveLocalFallback(st);
      return { id, ok: true };
    }
    const r = st.records.find((x) => x.id === body.id);
    if (r && body.data) {
      for (const [k, v] of Object.entries(body.data)) {
        r[k] = ['v24', 'e24', 'v72', 'e72', 'amount', 'substep'].includes(k) ? (v === '' ? null : Number(v)) : v;
      }
    }
    if (r) {
      if (body.action === 'close') r.closed = true;
      if (body.action === 'forward') {
        r.substep = 0;
        r.returned = false;
        if (r.stage === 2) r.versions = [...(r.versions || []), { t: now, producer: r.producer, draft: r.draft, subs: r.subs, muse: r.muse, caption: r.caption }];
        r.stage = Math.min(6, (r.stage || 0) + 1);
      }
      if (body.action === 'back') {
        r.substep = 0;
        r.returned = true;
        r.stage = r.stage === 3 ? 2 : 0;
      }
      r.rev = (r.rev || 1) + 1;
      r.history = [...(r.history || []), { t: now, msg: body.action === 'substep' ? `Chuyển sang ${body.data?.stepName || 'bước tiếp'}` : 'Cập nhật trạng thái: ' + status(r) }];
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
        const cid = 'HL-' + Math.random().toString(36).slice(2, 10);
        r.childId = cid;
        st.records.unshift({
          id: cid,
          parentId: r.id,
          kind: 'key',
          rev: 1,
          stage: 0,
          title: body.data.title,
          market: r.market,
          researcher: r.market === 'Việt Nam' ? 'Linh' : 'Vân',
          producer: r.producer || 'Hành',
          notes: body.data.direction,
          observed: now.slice(0, 10),
          versions: [],
          history: [{ t: now, msg: `Tạo từ quyết định 72h (${r.decision})` }],
        });
      }
      saveLocalFallback(st);
    }
    return { id: body.id, ok: true };
  }
  return {};
}

async function sync() {
  try {
    const st = await api('state');
    window.lastStatePayload = st;
    if (st && st.sessionToken) {
      window.halichiSessionToken = st.sessionToken;
      window.halichiSessionActor = st.sessionActor || window.halichiSessionActor;
      if (st.sessionHumanRole) window.halichiHumanRole = st.sessionHumanRole;
    }
    if (st && Array.isArray(st.records)) {
      items = st.records;
      if (Array.isArray(st.staff) && st.staff.length === 6) staff = st.staff;
      if (st.roles) roles = st.roles;
      if (typeof st.strictAuth === 'boolean') strictAuth = st.strictAuth;
      if (Array.isArray(st.accounts) && st.accounts.length) {
        accounts = st.accounts.some((a) => a.username === 'owner')
          ? st.accounts
          : [OWNER_ACCOUNT_ENTRY, ...st.accounts];
      }
      if (Array.isArray(st.pages)) pages = st.pages;
      if (Array.isArray(st.meetings) && st.meetings.length === 6) meetings = st.meetings;
      if (Array.isArray(st.eodReports)) eodReports = st.eodReports;
      if (Array.isArray(st.docs)) docs = st.docs;
      if (st.roomChats) roomChats = st.roomChats;
      if (Array.isArray(st.notifications)) notifications = st.notifications;
      const hRole = st.sessionHumanRole || 'local_console';
      if (['human_ceo', 'human_producer', 'human_qa'].includes(hRole) && st.sessionActor) {
        const matchedAcc = accounts.find((a) => a.username === st.sessionActor);
        if (matchedAcc && currentProfile.username !== matchedAcc.username) {
          const parts = matchedAcc.name.trim().split(/\s+/);
          const ini = parts.length > 1 ? (parts[0][0] + parts[parts.length - 1][0]).toUpperCase() : matchedAcc.name.slice(0, 2).toUpperCase();
          currentProfile = {
            username: matchedAcc.username,
            name: matchedAcc.name,
            role: matchedAcc.role,
            initials: ini,
            roleType: matchedAcc.roleType || 'member',
            homeRoom: matchedAcc.homeRoom || 0,
          };
        }
      } else if (!staticHostMode && window.halichiSessionToken && st.sessionActor === 'viewer' && hRole === 'local_console') {
        const curAcc = accounts.find((a) => sameName(a.name, currentProfile.name));
        const initActor = curAcc ? curAcc.username : 'linh';
        const sRes = await api('session', { actor: initActor }).catch(() => null);
        if (sRes && sRes.actor) window.halichiSessionActor = sRes.actor;
      }
    } else {
      items = await api('records');
    }
    if (!aiProfilesLoaded && !staticHostMode) {
      const profRes = await api('ai-staff/profiles').catch(() => null);
      if (profRes && profRes.profiles) {
        aiProfiles = { ...DEFAULT_AI_PROFILES, ...profRes.profiles };
        aiProfilesLoaded = true;
      }
    }
  } catch {
    items = await api('records');
  }
  draw();
}

function openNotifModal() {
  openModal(
    `<div class="kicker">TRUNG TÂM THÔNG BÁO</div>
    <h2>Chuông gõ cửa & Thông báo hệ thống</h2>
    <div class="actions" style="margin:8px 0 14px">
      <button type="button" class="primary" data-markread="1">✓ Đánh dấu tất cả đã đọc</button>
    </div>
    <div class="panel">
      ${
        notifications
          .map(
            (nt) => `<div class="row">
              <p>${nt.read ? '' : ''}<b>${esc(nt.text)}</b></p>
              <div style="display:flex;gap:8px;align-items:center">
                <small>${fmt(nt.t)}</small>
                ${nt.room != null ? `<button type="button" class="k-btn-mini" data-room="${nt.room}" onclick="$('#modal').close()">Mở phòng</button>` : ''}
              </div>
            </div>`
          )
          .join('') || '<p class="empty">Chưa có thông báo nào.</p>'
      }
    </div>`
  );
}

function openAccountModal() {
  openModal(
    `<div class="kicker">TÀI KHOẢN NỘI BỘ & PHÂN QUYỀN</div>
    <h2>Chọn nhân sự thao tác</h2>
    <p class="muted">Đang đăng nhập: <b>${esc(currentProfile.name)}</b> (${esc(currentProfile.role)}).</p>
    <div class="acc-grid">
      ${accounts
        .map(
          (acc) => `<button type="button" class="acc-card ${sameName(currentProfile.name, acc.name) ? 'sel' : ''}" data-login-acc="${esc(
            acc.username
          )}">
            <strong>${esc(acc.name)}</strong>
            <small class="muted" style="display:block;margin-top:3px">${esc(acc.role)}</small>
          </button>`
        )
        .join('')}
    </div>
    <div class="note" style="margin-top:12px">
      <b>Chế độ phân vai nội bộ (Giai đoạn 1 · Máy cá nhân):</b> Chọn vai nhân sự để thử nghiệm hoặc khóa đúng phạm vi Bộ nhớ 3 Tầng (xác thực mật khẩu đa người dùng thuộc Giai đoạn 2).<br>
      <b>Khóa cổng phê duyệt Kanban:</b> ${strictAuth ? 'ĐANG BẬT' : 'ĐANG TẮT (Mở nút duyệt nhanh khi chạy thử)'}<br>
      Khi bật khóa quyền: Chỉ <b>Chủ dự án / Linh (CEO)</b> mới bấm chốt Key & Báo cáo 72h; chỉ <b>Linh Cute</b> (hoặc CEO) mới bấm Duyệt ở Phòng Kiểm duyệt.
      <div class="actions">
        <button type="button" class="primary" data-toggle-strict="1">
          ${strictAuth ? 'Mở khóa để dễ chạy thử' : 'Bật khóa phân quyền thực tế'}
        </button>
        <button type="button" data-v2-sched="1">Lịch trực nền tự động</button>
      </div>
    </div>`
  );
}

function openEodModal() {
  openModal(
    `<div class="kicker">BÁO CÁO CUỐI NGÀY (EOD)</div>
    <h2>Nộp báo cáo công việc hôm nay</h2>
    <form id="eodForm">
      <div class="pair">
        ${sel('author', 'Nhân sự báo cáo', accounts.map((a) => a.name), currentProfile.name)}
        ${sel('room', 'Thuộc phòng ban', rooms, rooms[currentProfile.homeRoom || 0])}
      </div>
      ${ta('done', '1. Hôm nay đã hoàn thành những việc gì?', '')}
      ${ta('blockers', '2. Khó khăn / điểm nghẽn cần Chị Linh hỗ trợ', '')}
      ${ta('plan', '3. Kế hoạch ưu tiên ngày mai', '')}
      <div class="actions">
        <button type="submit" class="primary">Gửi báo cáo lên CEO</button>
      </div>
    </form>`
  );
}

function openAddPageModal() {
  openModal(
    `<div class="kicker">HỆ THỐNG KÊNH PHÂN PHỐI</div>
    <h2>＋ Thêm Page BKT hoặc Hội nhóm</h2>
    <form id="addPageForm">
      ${field('name', 'Tên Page / Hội nhóm', '', 'text', true)}
      <div class="pair">
        ${sel('kind', 'Loại kênh', ['Page BKT', 'Page vệ tinh', 'Hội nhóm vệ tinh'], 'Page BKT')}
        ${sel('market', 'Thị trường', ['Việt Nam', 'Nước ngoài'], 'Việt Nam')}
      </div>
      <div class="pair">
        ${sel('owner', 'Nhân sự phụ trách', ['Thủy', 'Lan', 'Linh'], 'Thủy')}
        ${sel('status', 'Trạng thái kênh', ['Đang bật kiếm tiền', 'Đang tăng trưởng', 'Đang nuôi tương tác', 'Cần kiểm tra'], 'Đang bật kiếm tiền')}
      </div>
      ${field('url', 'Link Facebook Page / Nhóm', 'https://facebook.com', 'url')}
      <div class="actions"><button type="submit" class="primary">Lưu kênh mới</button></div>
    </form>`
  );
}

function openAddDocModal() {
  openModal(
    `<div class="kicker">KHO TRI THỨC NỘI BỘ</div>
    <h2>＋ Thêm Tài liệu SOP / Prompt chuẩn</h2>
    <form id="addDocForm">
      <div class="pair">
        ${field('category', 'Nhóm tài liệu', 'Quy chuẩn nội dung', 'text', true)}
        ${field('title', 'Tiêu đề tài liệu', '', 'text', true)}
      </div>
      ${ta('content', 'Nội dung hướng dẫn / Prompt chi tiết', '')}
      <div class="actions"><button type="submit" class="primary">Lưu vào kho SOP</button></div>
    </form>`
  );
}

function openEditMeetingModal(rmIdx) {
  const mtg = meetings.find((m) => Number(m.room) === rmIdx) || { room: rmIdx, link: '', topic: '' };
  openModal(
    `<div class="kicker">CẤU HÌNH PHÒNG HỌP RIÊNG</div>
    <h2>${esc(rooms[rmIdx])}</h2>
    <form id="editMeetForm" data-room="${rmIdx}">
      ${field('link', 'Link Google Meet / Zoom / Jitsi riêng của phòng', mtg.link, 'url', true)}
      ${field('topic', 'Chủ đề / Lịch giao ban cố định', mtg.topic || '', 'text')}
      <div class="actions"><button type="submit" class="primary">Lưu cấu hình họp</button></div>
    </form>`
  );
}

document.addEventListener('click', async (e) => {
  const b = e.target.closest('button');
  if (!b) return;
  const d = b.dataset;

  if (d.view) {
    view = d.view;
    history.replaceState(null, '', location.pathname + (view === 'flow' ? '#video' : ''));
    query = filter = '';
    draw();
  } else if (d.room != null) {
    room = +d.room;
    view = 'room';
    draw();
  } else if (d.person) {
    const [rIdx, pId] = d.person.split(':');
    openPersonModal(+rIdx, pId);
  } else if (d.pmode) {
    const rIdx = +d.proom;
    const pId = d.pid;
    const res = await api('staff', { action: 'mode', room: rIdx, personId: pId, mode: d.pmode });
    if (res.staff) staff = res.staff;
    draw();
    openPersonModal(rIdx, pId);
    toast('Đã cập nhật tư thế hiển thị của nhân sự');
  } else if (d.staffroom != null) {
    openStaffManager(+d.staffroom);
  } else if (d.delstaff) {
    const rIdx = +d.sroom;
    if ((staff[rIdx] || []).length <= 1) {
      toast('Mỗi phòng cần giữ tối thiểu 1 nhân sự phụ trách');
      return;
    }
    const res = await api('staff', { action: 'remove', room: rIdx, personId: d.delstaff });
    if (res.staff) staff = res.staff;
    draw();
    openStaffManager(rIdx);
    toast('Đã cập nhật danh sách nhân sự phòng');
  } else if (d.assignResearch) {
    const nm = d.assignResearch;
    create('key', { researcher: nm, market: sameName(nm, 'Vân') ? 'Nước ngoài' : 'Việt Nam' });
  } else if (d.switchProfile) {
    const nm = d.switchProfile;
    const rl = d.switchRole || 'Thành viên';
    const parts = nm.trim().split(/\s+/);
    const ini = parts.length > 1 ? (parts[0][0] + parts[parts.length - 1][0]).toUpperCase() : (nm.slice(0, 2)).toUpperCase();
    currentProfile = { name: nm, role: rl, initials: ini };
    draw();
    $('#modal').close();
    toast(`Đang xem dưới góc nhìn của ${nm}`);
  } else if (d.rfilter) {
    roomStateFilter = d.rfilter;
    draw();
  } else if (d.rmode) {
    roomViewMode = d.rmode;
    draw();
  } else if (d.sopfilter) {
    sopFilter = d.sopfilter;
    draw();
  } else if (d.substepNext) {
    const recId = d.substepNext;
    const nextVal = Number(d.nextVal || 1);
    const nextName = d.nextName || '';
    const r = items.find((x) => x.id === recId);
    await api('write', { id: recId, revision: r?.rev, action: 'substep', data: { substep: nextVal, stepName: nextName } });
    await sync();
    toast(`Đã chuyển sang Bước ${nextVal + 1}: ${nextName}`);
  } else if (d.setSubstep) {
    const recId = d.setSubstep;
    const sval = Number(d.sval || 0);
    const sname = d.sname || '';
    const r = items.find((x) => x.id === recId);
    await api('write', { id: recId, revision: r?.rev, action: 'substep', data: { substep: sval, stepName: sname } });
    await sync();
    detail(recId);
    toast(`Đang ở Bước ${sval + 1}: ${sname}`);
  } else if (d.seedroom != null) {
    const tr = +d.seedroom;
    const res = await api('write', { action: 'seed_room', data: { room: tr } });
    await sync();
    room = tr;
    view = 'room';
    roomViewMode = 'kanban';
    draw();
    toast(`Đã nạp 1 hồ sơ mẫu vào ${rooms[tr]} (${res.id})`);
  } else if (d.knock != null) {
    const rm = +d.knock;
    playKnockSound();
    await api('hub', { action: 'knock_room', room: rm, caller: currentProfile.name }).catch(() => {});
    await sync();
    toast(`Đã gõ cửa báo chuông tới ${rooms[rm]}`);
  } else if (d.meetToggle != null) {
    const rm = +d.meetToggle;
    const res = await api('hub', { action: 'toggle_meeting', room: rm, caller: currentProfile.name }).catch(() => ({}));
    await sync();
    toast(res.active ? `Đã bật trạng thái Đang họp cho ${rooms[rm]}` : `Đã kết thúc cuộc họp tại ${rooms[rm]}`);
  } else if (d.editmeet != null) {
    openEditMeetingModal(+d.editmeet);
  } else if (d.openEod) {
    openEodModal();
  } else if (d.ackeod) {
    if (!checkPermission('ceo')) {
      toast('Chỉ CEO Linh mới có quyền xác nhận báo cáo cuối ngày');
      return;
    }
    await api('hub', { action: 'ack_eod', id: d.ackeod });
    await sync();
    toast('✓ Đã xác nhận xem báo cáo cuối ngày');
  } else if (d.openAddpage) {
    openAddPageModal();
  } else if (d.delpage) {
    await api('hub', { action: 'del_page', id: d.delpage });
    await sync();
    toast('Đã xóa kênh khỏi danh sách');
  } else if (d.openAdddoc) {
    openAddDocModal();
  } else if (d.deldoc) {
    await api('hub', { action: 'del_doc', id: d.deldoc });
    await sync();
    toast('Đã xóa tài liệu khỏi kho SOP');
  } else if (d.loginAcc) {
    const acc = accounts.find((a) => a.username === d.loginAcc);
    if (acc) {
      if (!staticHostMode && window.halichiSessionToken) {
        const sRes = await api('session', { actor: acc.username }).catch((err) => ({ ok: false, error: err?.message }));
        if (!sRes || !sRes.ok) {
          toast(sRes?.error || 'Vai trò Máy Con hiện tại không được chuyển sang tài khoản này.', { sticky: true });
          return;
        }
        window.halichiSessionActor = sRes.actor;
      }
      const parts = acc.name.trim().split(/\s+/);
      const ini =
        parts.length > 1 ? (parts[0][0] + parts[parts.length - 1][0]).toUpperCase() : acc.name.slice(0, 2).toUpperCase();
      currentProfile = {
        username: acc.username,
        name: acc.name,
        role: acc.role,
        initials: ini,
        roleType: acc.roleType || 'member',
        homeRoom: acc.homeRoom || 0,
      };
      draw();
      openAccountModal();
      toast(`Đã chuyển sang tài khoản: ${acc.name} (${acc.role})`);
    }
  } else if (d.toggleStrict) {
    const res = await api('hub', { action: 'toggle_strict_auth', strictAuth: !strictAuth });
    strictAuth = Boolean(res.strictAuth);
    draw();
    openAccountModal();
    toast(strictAuth ? 'Đã bật khóa phân quyền thực tế' : 'Đã tắt khóa phân quyền để dễ chạy thử');
  } else if (d.markread) {
    await api('hub', { action: 'mark_notifs_read' });
    await sync();
    openNotifModal();
    toast('Đã đánh dấu đọc toàn bộ thông báo');
  } else if (d.aiRunPerson) {
    const sk = d.aiRunPerson;
    const autoCeo = Boolean(d.autoCeo);
    const rIdx = d.proom != null ? +d.proom : -1;
    const pId = d.pid || '';
    const prevTxt = b.textContent;
    b.disabled = true;
    b.textContent = 'AI đang xử lý công việc…';
    try {
      const res = await api('ai-staff/run', { mode: 'person', person: sk, autoCeo });
      await sync();
      if (rIdx >= 0 && pId && $('#modal').open) openPersonModal(rIdx, pId);
      const cntDone = Number(res.executedCount || 0);
      toast(
        cntDone > 0
          ? `Đã xử lý xong ${cntDone} tác vụ: ${res.actions?.[0]?.detail || ''}`
          : '✓ Nhân sự hiện không có thẻ Kanban mới cần xử lý thêm'
      );
    } catch (err) {
      toast('Lỗi chạy AI: ' + err.message);
    } finally {
      b.disabled = false;
      b.textContent = prevTxt;
    }
  } else if (d.aiRunRoom != null) {
    const rmIdx = +d.aiRunRoom;
    const prevTxt = b.textContent;
    b.disabled = true;
    b.textContent = 'Đang chạy AI…';
    try {
      const res = await api('ai-staff/run', { mode: 'room', room: rmIdx });
      await sync();
      const cntDone = Number(res.executedCount || 0);
      toast(
        cntDone > 0
          ? `Đội AI ${short[rmIdx]} đã xử lý ${cntDone} hồ sơ!`
          : `✓ Phòng ${short[rmIdx]} hiện không còn hồ sơ chờ xử lý tự động`
      );
    } catch (err) {
      toast('Lỗi chạy AI phòng: ' + err.message);
    } finally {
      b.disabled = false;
      b.textContent = prevTxt;
    }
  } else if (d.radarModal) {
    const defMkt = d.radarModal === 'us' ? 'us' : 'vn';
    openModal(`
      <div class="kicker">PHÒNG 1 · RADAR KÉP MUSE AI (META)</div>
      <h2>📡 Quét Tự Động Page Đối Thủ &amp; Hội Nhóm Facebook</h2>
      <p class="muted" style="margin-bottom:10px">
        Dùng cửa sổ Chrome riêng của <b>Trạm Muse Meta</b> (tách khỏi Chrome cá nhân) để quét cả <b>Page Reels đối thủ (&gt;=3x view)</b> lẫn <b>Hội Nhóm tranh luận 2 chiều</b>, tự chấm điểm 0–100 và đẩy thẳng hồ sơ Hạng S/A lên Phòng 1 trình Linh CEO.
      </p>
      <div id="radarStatusBox" style="padding:10px 12px;border-radius:10px;background:#0f172a;border:1px solid #334155;font-size:12.5px;margin-bottom:12px">
        Đang kiểm tra trạng thái Chrome Trạm Muse &amp; Tiện ích...
      </div>
      <div style="display:grid;grid-template-columns:1fr 1fr;gap:10px;margin-bottom:12px">
        <label style="display:block;font-size:12.5px">
          <b>Thị trường &amp; Nhân sự:</b>
          <select id="radarMarketSel" style="width:100%;margin-top:4px;padding:7px;border-radius:8px">
            <option value="vn" ${defMkt === 'vn' ? 'selected' : ''}>🇻🇳 Việt Nam — Minh Xu hướng Việt</option>
            <option value="us" ${defMkt === 'us' ? 'selected' : ''}>🇺🇸 Mỹ (US) — Vân Xu hướng Ngoại</option>
          </select>
        </label>
        <label style="display:block;font-size:12.5px">
          <b>Nguồn quét Facebook:</b>
          <select id="radarModeSel" style="width:100%;margin-top:4px;padding:7px;border-radius:8px">
            <option value="both" selected>🔥 Cả Page Reels Đối Thủ + Hội Nhóm</option>
            <option value="pages">🎬 Chỉ Page Reels Đối Thủ</option>
            <option value="groups">💬 Chỉ Hội Nhóm Facebook</option>
          </select>
        </label>
      </div>
      <div class="actions" style="flex-wrap:wrap;gap:8px">
        <button type="button" data-radar-setup="1">🔑 Bước 1: Mở Chrome Trạm Muse (Đăng nhập Muse + FB + Tiện ích)</button>
        <button type="button" class="primary" data-radar-scan="1">🚀 Bước 2: Chạy Quét Radar Kép Tự Động</button>
        <button type="button" data-radar-prompt="1">📋 Xem / Copy Lệnh Quét Tay</button>
      </div>
      <div id="radarOutputBox" style="margin-top:10px"></div>
    `);
    try {
      const stR = await api('radar-status');
      const box = $('#radarStatusBox');
      if (box) {
        const extBadge = stR.extension_installed
          ? '<span class="chip work">✓ Đã cài Tiện ích Muse from Meta</span>'
          : '<span class="chip chill">⚠ Chưa cài Tiện ích Muse from Meta (bấm Bước 1)</span>';
        const profBadge = stR.profile_initialized
          ? '<span class="chip work">✓ Đã tạo Profile Chrome riêng</span>'
          : '<span class="chip chill">⚠ Chưa đăng nhập lần đầu (bấm Bước 1)</span>';
        const zipBadge = stR.skill_zip_ready
          ? '<span class="chip work">✓ Gói Skill Radar Kép sẵn sàng</span>'
          : '<span class="chip chill">Chưa đóng gói Skill</span>';
        box.innerHTML = `<div style="display:flex;flex-wrap:wrap;gap:6px;margin-bottom:6px">${profBadge} ${extBadge} ${zipBadge}</div>
          <div class="muted" style="font-size:12px">Hàng đợi bàn nháp: Minh (<b>${stR.minh_queue_count || 0}</b>) · Vân (<b>${stR.van_queue_count || 0}</b>) · Cấu hình nguồn: <code>data/watchlist_radar.json</code></div>`;
      }
    } catch (err) {
      const box = $('#radarStatusBox');
      if (box) box.innerHTML = `<span style="color:#fca5a5">${esc(err.message)}</span>`;
    }
  } else if (d.radarSetup) {
    const prevTxt = b.textContent;
    b.disabled = true;
    b.textContent = 'Đang mở Chrome Trạm Muse…';
    try {
      const res = await api('radar-scan', { action: 'setup' });
      const out = $('#radarOutputBox');
      if (out) {
        out.innerHTML = `<div style="padding:10px 12px;border-radius:10px;background:#064e3b;color:#ecfdf5;font-size:12.5px;line-height:1.5">
          <b>✓ ${esc(res.message || 'Đã mở cửa sổ Chrome riêng Trạm Muse!')}</b>
        </div>`;
      }
      toast('Đã mở cửa sổ Chrome Trạm Muse (3 tab: muse.ai, Tiện ích, Facebook)');
    } catch (err) {
      toast('Lỗi mở Chrome Trạm Muse: ' + err.message);
    } finally {
      b.disabled = false;
      b.textContent = prevTxt;
    }
  } else if (d.radarScan) {
    const market = $('#radarMarketSel')?.value || 'vn';
    const mode = $('#radarModeSel')?.value || 'both';
    const prevTxt = b.textContent;
    b.disabled = true;
    b.textContent = 'Đang kích hoạt quét…';
    try {
      const res = await api('radar-scan', { action: 'scan', market, mode });
      const out = $('#radarOutputBox');
      if (out) {
        out.innerHTML = `<div style="padding:10px 12px;border-radius:10px;background:#1e3a8a;color:#eff6ff;font-size:12.5px;line-height:1.5">
          <b>🚀 ${esc(res.message || 'Đã kích hoạt quét Radar Kép tự động!')}</b><br/>
          <small>Nhật ký chạy ngầm: <code>${esc(res.logFile || '')}</code></small>
        </div>`;
      }
      toast(`Đã kích hoạt Radar Kép (${market.toUpperCase()} · ${mode})!`);
    } catch (err) {
      toast('Lỗi chạy Radar Kép: ' + err.message);
    } finally {
      b.disabled = false;
      b.textContent = prevTxt;
    }
  } else if (d.radarPrompt) {
    const market = $('#radarMarketSel')?.value || 'vn';
    const mode = $('#radarModeSel')?.value || 'both';
    try {
      const res = await api('radar-scan', { action: 'prompt', market, mode });
      const out = $('#radarOutputBox');
      if (out) {
        out.innerHTML = `<div style="font-size:12px;margin-bottom:4px;color:#93c5fd"><b>Lệnh Radar Kép chuẩn (${esc(market.toUpperCase())} · ${esc(mode)}):</b></div>
          <textarea readonly style="width:100%;height:190px;font-family:monospace;font-size:11.5px;padding:8px;border-radius:8px;background:#020617;color:#e2e8f0;border:1px solid #334155">${esc(res.prompt || '')}</textarea>`;
      }
      if (navigator.clipboard && res.prompt) {
        navigator.clipboard.writeText(res.prompt).catch(() => {});
        toast('Đã copy lệnh Radar Kép vào Clipboard!');
      }
    } catch (err) {
      toast('Lỗi sinh lệnh Radar: ' + err.message);
    }
  } else if (d.dismissToast) {
    $('#toast').style.display = 'none';
  } else if (d.closeModal) {
    $('#modal')?.close();
  } else if (d.aiRunAll) {
    const stageCounts = [0, 1, 2, 3, 4, 5].map((rmIdx) => `${short[rmIdx]}: ${cnt(rmIdx)} hồ sơ`).join(' · ');
    openModal(`
      <div class="kicker">XÁC NHẬN CHẠY CA TRỰC TỰ ĐỘNG</div>
      <h2>Chạy Ca Trực 14 Nhân Sự AI</h2>
      <p class="muted">Ca trực sẽ quét qua 6 phòng ban theo chế độ Trợ lý an toàn (chuẩn bị tờ trình cho CEO, chưa tự bật quay video nặng).</p>
      <div class="note" style="margin:12px 0"><strong>Tình trạng hàng đợi hiện tại:</strong><br>${esc(stageCounts)}</div>
      <div class="actions">
        <button type="button" data-close-modal="1">Huỷ</button>
        <button type="button" class="primary" data-ai-run-all-confirm="1">Xác nhận chạy ca trực ngay</button>
      </div>
    `);
  } else if (d.aiRunAllConfirm) {
    b.disabled = true;
    b.textContent = 'Đang chạy ca trực 14 nhân sự…';
    try {
      const res = await api('ai-staff/run', { mode: 'all', noMuse: true });
      await sync();
      $('#modal')?.close();
      const cntDone = Number(res.executedCount || 0);
      const nowTime = new Date().toLocaleTimeString('vi-VN', { hour: '2-digit', minute: '2-digit' });
      window.lastShiftSummaryHtml = `<div class="mem-perm-banner" style="margin-bottom:10px;display:flex;justify-content:space-between;align-items:center;flex-wrap:wrap;gap:8px"><span>Ca trực lúc ${esc(nowTime)}: Đã rà soát 6 phòng và xử lý ${cntDone} đầu việc.</span><button type="button" class="link" data-view="log">Xem nhật ký →</button></div>`;
      draw();
      toast(
        cntDone > 0
          ? `Ca trực hoàn tất: đã xử lý ${cntDone} đầu việc qua các phòng`
          : 'Toàn bộ 6 phòng ban đã được rà soát, chưa phát sinh đầu việc mới'
      );
    } catch (err) {
      toast('Lỗi chạy ca trực AI: ' + err.message, { sticky: true });
    } finally {
      b.disabled = false;
      b.textContent = 'Xác nhận chạy ca trực ngay';
    }
  } else if (d.aiEodPerson) {
    const who = d.aiEodPerson;
    const prevTxt = b.textContent;
    b.disabled = true;
    b.textContent = 'Đang tổng hợp EOD…';
    try {
      const res = await api('ai-staff/run', { mode: 'eod', person: who });
      await sync();
      $('#modal').close();
      view = 'kpi';
      draw();
      toast(`Đã tự động nộp ${res.count || 1} Báo cáo cuối ngày (EOD) lên CEO!`);
    } catch (err) {
      toast('Lỗi tạo EOD: ' + err.message);
    } finally {
      b.disabled = false;
      b.textContent = prevTxt;
    }
  } else if (d.filmTrigger) {
    const rid = d.id;
    const mode = d.filmTrigger;
    b.disabled = true;
    try {
      await api('film-trigger', { id: rid, mode });
      await sync();
      detail(rid);
      toast('Đã kích hoạt Xưởng Sản Xuất Phim Việt chạy ngầm!');
    } catch (err) {
      toast(err.message);
    } finally {
      b.disabled = false;
    }
  } else if (d.record) {
    detail(d.record);
  } else if (d.mode) {
    mapMode = d.mode === 'map';
    draw();
  } else if (d.metric) {
    view = d.metric === 'map' ? 'map' : 'files';
    filter = d.metric === 'map' ? '' : d.metric;
    draw();
  } else if (d.new) {
    create(d.new);
  } else if (d.assist != null) {
    assist(+d.assist, d.for);
  } else if (d.ai != null) {
    b.disabled = true;
    $('#aiout').textContent = 'Đang phân tích dữ liệu phòng ban…';
    try {
      const a = await api('assistant', { room: +d.ai, id: d.for });
      $('#aiout').className = 'note';
      $('#aiout').textContent = a.answer;
    } catch (err) {
      $('#aiout').textContent = err.message;
    } finally {
      b.disabled = false;
    }
  }
});

$('#create').onclick = () => create();
$('#staffMgrBtn').onclick = () => openStaffManager(view === 'room' && room >= 0 ? room : 0);
$('#profileBtn').onclick = () => openAccountModal();
if ($('#accountBtn')) $('#accountBtn').onclick = () => openAccountModal();
if ($('#notifBtn')) $('#notifBtn').onclick = () => openNotifModal();
if ($('#eodQuickBtn')) $('#eodQuickBtn').onclick = () => openEodModal();

document.addEventListener('input', (e) => {
  if (e.target.matches('.search')) {
    query = e.target.value;
    rows();
  }
});

document.addEventListener('change', (e) => {
  if (e.target.name === 'decision') {
    const title = e.target.form.elements.title;
    title.disabled = e.target.value === 'Dừng';
    title.required = !title.disabled;
  }
  if (e.target.id === 'filter') {
    filter = e.target.value;
    rows();
  }
  if (e.target.name === 'market' && $('#entry')) {
    const rField = $('#entry [name=researcher]');
    if (rField) rField.value = e.target.value === 'Việt Nam' ? 'Linh' : 'Vân';
  }
});

document.addEventListener('submit', async (e) => {
  const f = e.target;

  if (f.id === 'addStaffForm') {
    e.preventDefault();
    const rIdx = +f.dataset.room;
    const fd = new FormData(f);
    const res = await api('staff', {
      action: 'add',
      room: rIdx,
      name: fd.get('name'),
      role: fd.get('role'),
      gender: fd.get('gender') === 'Nam' ? 'm' : 'f',
    });
    if (res.staff) staff = res.staff;
    draw();
    openStaffManager(rIdx);
    toast('Đã thêm nhân sự mới vào sơ đồ phòng');
    return;
  }

  if (f.id === 'roomChatForm') {
    e.preventDefault();
    const rm = f.dataset.room;
    const inp = f.querySelector('input[name="text"]');
    const txt = new FormData(f).get('text');
    if (inp) inp.value = '';
    const res = await api('hub', { action: 'add_chat', room: rm, by: currentProfile.name, text: txt });
    await sync();
    if (res && Array.isArray(res.aiParticipants) && res.aiParticipants.length) {
      toast(`🎙 Đã gửi — ${res.aiParticipants.length} nhân sự AI trong phòng đang phản hồi…`);
    } else {
      toast('Đã gửi tin nhắn vào phòng');
    }
    return;
  }

  if (f.id === 'recCommentForm') {
    e.preventDefault();
    const rid = f.dataset.id;
    const txt = new FormData(f).get('text');
    await api('hub', { action: 'add_comment', recordId: rid, by: currentProfile.name, text: txt });
    await sync();
    detail(rid);
    toast('Đã lưu ghi chú trao đổi trên hồ sơ');
    return;
  }

  if (f.id === 'eodForm') {
    e.preventDefault();
    const fd = new FormData(f);
    const rmIdx = Math.max(0, rooms.indexOf(fd.get('room')));
    await api('hub', {
      action: 'add_eod',
      author: fd.get('author'),
      room: rmIdx,
      done: fd.get('done'),
      blockers: fd.get('blockers'),
      plan: fd.get('plan'),
    });
    await sync();
    $('#modal').close();
    view = 'kpi';
    draw();
    toast('Đã gửi Báo cáo cuối ngày lên CEO Linh');
    return;
  }

  if (f.id === 'addPageForm') {
    e.preventDefault();
    const fd = new FormData(f);
    await api('hub', {
      action: 'add_page',
      name: fd.get('name'),
      kind: fd.get('kind'),
      market: fd.get('market'),
      owner: fd.get('owner'),
      status: fd.get('status'),
      url: fd.get('url'),
    });
    await sync();
    $('#modal').close();
    toast('Đã thêm kênh mới vào hệ thống Page');
    return;
  }

  if (f.id === 'addDocForm') {
    e.preventDefault();
    const fd = new FormData(f);
    await api('hub', {
      action: 'add_doc',
      category: fd.get('category'),
      title: fd.get('title'),
      content: fd.get('content'),
    });
    await sync();
    $('#modal').close();
    toast('Đã lưu tài liệu mới vào kho SOP');
    return;
  }

  if (f.id === 'editMeetForm') {
    e.preventDefault();
    const fd = new FormData(f);
    await api('hub', {
      action: 'save_meeting_link',
      room: +f.dataset.room,
      link: fd.get('link'),
      topic: fd.get('topic'),
    });
    await sync();
    $('#modal').close();
    toast('Đã cập nhật phòng họp trực tuyến');
    return;
  }

  if (f.id === 'nextStep') {
    e.preventDefault();
    if (!checkPermission('ceo')) {
      toast('Chỉ tài khoản CEO Linh mới có quyền chốt hướng sau 72h');
      return;
    }
    if (busy) return;
    busy = true;
    try {
      const r = items.find((x) => x.id === f.dataset.id);
      const result = await api('decision', {
        id: r.id,
        revision: r.rev,
        data: Object.fromEntries(new FormData(f)),
      });
      await sync();
      detail(result.id);
      toast('Đã lưu quyết định của Linh');
    } catch (err) {
      toast(err.message);
    } finally {
      busy = false;
    }
    return;
  }

  if (f.id === 'roles') {
    e.preventDefault();
    try {
      await api('roles', { reviewer: new FormData(f).get('reviewer') });
      roles.reviewer = new FormData(f).get('reviewer');
      toast('Đã lưu người kiểm duyệt');
    } catch (err) {
      toast(err.message);
    }
    return;
  }

  if (!['entry', 'edit'].includes(f.id)) return;
  e.preventDefault();
  const act = e.submitter?.value || 'save';
  if (act === 'delete' && !confirm('Xóa hồ sơ này khỏi văn phòng ảo?')) return;

  if (busy) return;
  busy = true;
  const data = Object.fromEntries(new FormData(f));
  const id = f.dataset.id;
  const r = items.find((x) => x.id === id);
  if (r && ['forward', 'back', 'close'].includes(act)) {
    if ((r.kind === 'issue' || r.stage === 1) && !checkPermission('ceo')) {
      busy = false;
      toast('Chỉ tài khoản CEO Linh mới có quyền phê duyệt mục này');
      return;
    }
    if (r.kind === 'key' && r.stage === 3 && !checkPermission('reviewer')) {
      busy = false;
      toast('Chỉ Linh Cute (hoặc CEO Linh) mới có quyền duyệt Kiểm duyệt');
      return;
    }
    if (r.kind === 'key' && r.stage === 3 && act === 'back' && !String(data.feedback || '').trim()) {
      busy = false;
      const errBox = document.getElementById('qaFeedbackError');
      if (errBox) {
        errBox.style.display = 'block';
        errBox.textContent = 'Cần ghi rõ lỗi cần sửa để hệ thống lưu thành bài học riêng cho Đạo diễn.';
      }
      f.elements?.feedback?.focus();
      return;
    }
  }

  try {
    const result = await api('write', {
      id,
      revision: r?.rev,
      kind: f.dataset.kind,
      action: act,
      data,
    });
    await sync();
    if (act === 'delete') {
      $('#modal').close();
      toast('Đã xóa hồ sơ');
    } else if (result && result.memoryLearned && result.learnedLesson) {
      detail(result.id);
      window.dispatchEvent(new CustomEvent('halichi:lesson-learned', { detail: result.learnedLesson }));
      toast(`${result.learnedLesson.producerName} đã tự ghi bài học mới vào Sổ tay riêng`);
    } else {
      detail(result.id);
      toast('Đã lưu & cập nhật trạng thái văn phòng');
    }
  } catch (err) {
    toast(err.message);
    await sync().catch(() => {});
  } finally {
    busy = false;
  }
});

$('#date').textContent = new Date().toLocaleDateString('vi-VN', {
  weekday: 'long',
  day: '2-digit',
  month: '2-digit',
  year: 'numeric',
  timeZone: 'Asia/Ho_Chi_Minh',
});

draw();
sync().catch((e) => toast(e.message));

setInterval(() => {
  const hasRunningJob = items.some((x) => x.stage === 2 && ['running', 'waiting_ai_script'].includes(x.autoJobStatus));
  if (view !== 'flow' && !document.activeElement?.matches('input,select,textarea')) {
    if (!$('#modal').open) {
      sync().catch(() => {});
    } else if (hasRunningJob) {
      const openEdit = $('#edit');
      const openId = openEdit?.dataset?.id;
      sync()
        .then(() => {
          if (openId && $('#modal').open) {
            const cur = items.find((x) => x.id === openId);
            if (cur && (cur.stage === 3 || cur.stage === 2)) detail(openId);
          }
        })
        .catch(() => {});
    }
  }
}, 6000);
