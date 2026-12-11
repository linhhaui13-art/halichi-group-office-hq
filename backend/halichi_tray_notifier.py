# language: Python 3.11, file: backend/halichi_tray_notifier.py, target: Windows 11
"""
HALICHI STUDIO Native Windows System Tray & Taskbar Popup Notifier.
- Lives silently in the Windows System Tray (right next to the taskbar clock) with the custom HALICHI logo.
- Connects via WebSocket to the Master PC (or localhost) in real time, even when HALICHI STUDIO window is closed.
- Displays crisp Telegram/Zalo-style floating notifications right above the Windows taskbar clock with chime sound.
- Clicking a notification immediately opens HALICHI STUDIO straight to the exact Zalo chat room.
"""
from __future__ import annotations

import asyncio
import ctypes
from ctypes import wintypes
import io
import json
import math
import os
import queue
import struct
import subprocess
import sys
import threading
import time
import urllib.parse
import wave
from pathlib import Path

import tkinter as tk
from PIL import Image, ImageDraw, ImageTk

try:
    import winsound
except Exception:
    winsound = None

APP_MUTEX_NAME = "Global\\HalichiStudioTrayNotifierV1"
WM_USER = 0x0400
WM_TRAYICON = WM_USER + 20
WM_COMMAND = 0x0111
WM_DESTROY = 0x0002
WM_LBUTTONDBLCLK = 0x0203
WM_RBUTTONUP = 0x0205
NIM_ADD = 0x00000000
NIM_MODIFY = 0x00000001
NIM_DELETE = 0x00000002
NIF_MESSAGE = 0x00000001
NIF_ICON = 0x00000002
NIF_TIP = 0x00000004
IMAGE_ICON = 1
LR_LOADFROMFILE = 0x00000010
LR_DEFAULTSIZE = 0x00000040
TPM_LEFTALIGN = 0x0000
TPM_BOTTOMALIGN = 0x0020
TPM_RIGHTBUTTON = 0x0002
MF_STRING = 0x0000
MF_SEPARATOR = 0x0800
SPI_GETWORKAREA = 0x0030

CMD_OPEN = 1001
CMD_TEST = 1002
CMD_EXIT = 1003

WNDPROC = ctypes.WINFUNCTYPE(ctypes.c_ssize_t, wintypes.HWND, wintypes.UINT, wintypes.WPARAM, wintypes.LPARAM)


class WNDCLASSW(ctypes.Structure):
    _fields_ = [
        ("style", wintypes.UINT),
        ("lpfnWndProc", WNDPROC),
        ("cbClsExtra", ctypes.c_int),
        ("cbWndExtra", ctypes.c_int),
        ("hInstance", wintypes.HINSTANCE),
        ("hIcon", wintypes.HICON),
        ("hCursor", wintypes.HICON),
        ("hbrBackground", wintypes.HBRUSH),
        ("lpszMenuName", wintypes.LPCWSTR),
        ("lpszClassName", wintypes.LPCWSTR),
    ]


class NOTIFYICONDATAW(ctypes.Structure):
    _fields_ = [
        ("cbSize", wintypes.DWORD),
        ("hWnd", wintypes.HWND),
        ("uID", wintypes.UINT),
        ("uFlags", wintypes.UINT),
        ("uCallbackMessage", wintypes.UINT),
        ("hIcon", wintypes.HICON),
        ("szTip", wintypes.WCHAR * 128),
        ("dwState", wintypes.DWORD),
        ("dwStateMask", wintypes.DWORD),
        ("szInfo", wintypes.WCHAR * 256),
        ("uTimeoutOrVersion", wintypes.UINT),
        ("szInfoTitle", wintypes.WCHAR * 64),
        ("dwInfoFlags", wintypes.DWORD),
    ]


class RECT(ctypes.Structure):
    _fields_ = [
        ("left", wintypes.LONG),
        ("top", wintypes.LONG),
        ("right", wintypes.LONG),
        ("bottom", wintypes.LONG),
    ]


class POINT(ctypes.Structure):
    _fields_ = [("x", wintypes.LONG), ("y", wintypes.LONG)]


def _build_chime_wav() -> bytes:
    """Generates a gentle pleasant two-note Zalo/Telegram chime in memory (zero external files)."""
    sample_rate = 22050
    notes = [(880.0, 0.11), (1174.66, 0.18)]
    buf = io.BytesIO()
    with wave.open(buf, "wb") as wf:
        wf.setnchannels(1)
        wf.setsampwidth(2)
        wf.setframerate(sample_rate)
        frames = bytearray()
        for freq, dur in notes:
            n_samples = int(sample_rate * dur)
            for i in range(n_samples):
                t = i / sample_rate
                env = min(1.0, i / 250.0) * math.exp(-5.5 * t)
                val = int(11000 * env * math.sin(2 * math.pi * freq * t))
                frames.extend(struct.pack("<h", max(-32767, min(32767, val))))
        wf.writeframes(bytes(frames))
    return buf.getvalue()


CHIME_WAV_BYTES = _build_chime_wav()


def _play_chime() -> None:
    if not winsound:
        return
    try:
        winsound.PlaySound(CHIME_WAV_BYTES, winsound.SND_MEMORY | winsound.SND_ASYNC)
    except Exception:
        pass


def _resolve_paths() -> tuple[Path, Path]:
    here = Path(__file__).resolve().parent
    cfg_file = here / "launcher_config.json"
    hq_root = here.parent
    if cfg_file.is_file():
        try:
            d = json.loads(cfg_file.read_text(encoding="utf-8"))
            p = Path(str(d.get("hqRoot") or ""))
            if p.is_dir():
                hq_root = p
        except Exception:
            pass
    return here, hq_root


def _resolve_server_ws_target(hq_root: Path) -> tuple[str, str]:
    client_cfg = hq_root / "config.client.json"
    if client_cfg.is_file():
        try:
            cfg = json.loads(client_cfg.read_text(encoding="utf-8"))
            base = str(cfg.get("remoteServerUrl") or "").strip().rstrip("/")
            pin = str(cfg.get("rolePin") or "").strip()
            if base:
                return base, pin
        except Exception:
            pass
    return "http://localhost:8787", ""


def _clean_title(raw: str) -> str:
    s = str(raw or "").strip()
    if "|" in s:
        parts = [p.strip() for p in s.split("|") if p.strip()]
        if parts:
            s = parts[-1]
    return s or "Ý tưởng phim mới"


def _open_studio_app(bundle_dir: Path, channel: str = "") -> None:
    launcher = bundle_dir / "launch_halichi_app.py"
    if not launcher.is_file():
        launcher = Path(__file__).resolve().parent / "launch_halichi_app.py"
    exe = Path(sys.executable)
    pyw = exe.parent / "pythonw.exe"
    runner = str(pyw if pyw.is_file() else exe)
    cmd = [runner, str(launcher)]
    if channel:
        cmd.extend(["--channel", str(channel)])
    try:
        subprocess.Popen(cmd, creationflags=0x00000008 | 0x00000200, close_fds=True)
    except Exception:
        pass


def _get_work_area() -> tuple[int, int, int, int]:
    rect = RECT()
    ok = ctypes.windll.user32.SystemParametersInfoW(SPI_GETWORKAREA, 0, ctypes.byref(rect), 0)
    if ok:
        return rect.left, rect.top, rect.right, rect.bottom
    return 0, 0, 1920, 1040


def _make_round_logo(icon_path: Path, size: int = 46) -> Image.Image:
    if icon_path.is_file():
        img = Image.open(icon_path).convert("RGBA").resize((size, size), Image.LANCZOS)
    else:
        img = Image.new("RGBA", (size, size), (14, 165, 233, 255))
    mask = Image.new("L", (size, size), 0)
    draw = ImageDraw.Draw(mask)
    draw.ellipse((0, 0, size - 1, size - 1), fill=255)
    out = Image.new("RGBA", (size, size), (255, 255, 255, 0))
    out.paste(img, (0, 0), mask)
    return out


class TaskbarToastManager:
    """Renders sleek Telegram/Zalo-style floating notifications right above the Windows taskbar clock."""

    def __init__(self, bundle_dir: Path, hq_root: Path):
        self.bundle_dir = bundle_dir
        self.hq_root = hq_root
        self.queue: queue.Queue[dict] = queue.Queue()
        self.root = tk.Tk()
        self.root.withdraw()
        self.active_popups: list[tk.Toplevel] = []
        self._stop = False

        png_cand = bundle_dir / "halichi-icon.png"
        if not png_cand.is_file():
            png_cand = hq_root / "public" / "halichi-icon.png"
        if not png_cand.is_file():
            png_cand = bundle_dir / "halichi-icon.ico"
        self._logo_img = ImageTk.PhotoImage(_make_round_logo(png_cand, 48))

    def enqueue(self, title: str, body: str, channel: str = "hq", duration_ms: int = 12000) -> None:
        self.queue.put({"title": title, "body": body, "channel": channel, "duration_ms": duration_ms})

    def request_quit(self) -> None:
        self._stop = True
        try:
            self.root.after(0, self.root.quit)
        except Exception:
            pass

    def _reposition_popups(self) -> None:
        _, _, right, bottom = _get_work_area()
        gap = 10
        cur_bottom = bottom - 10
        for win in list(self.active_popups):
            if not win.winfo_exists():
                self.active_popups.remove(win)
                continue
            w = 356
            h = 92
            x = max(12, right - w - 12)
            y = max(12, cur_bottom - h)
            win.geometry(f"{w}x{h}+{x}+{y}")
            cur_bottom = y - gap

    def _dismiss(self, win: tk.Toplevel) -> None:
        if win in self.active_popups:
            self.active_popups.remove(win)
        try:
            if win.winfo_exists():
                win.destroy()
        except Exception:
            pass
        self._reposition_popups()

    def _show_popup(self, item: dict) -> None:
        # Cap at 3 stacked notifications above the taskbar
        while len(self.active_popups) >= 3:
            self._dismiss(self.active_popups[0])

        win = tk.Toplevel(self.root)
        win.overrideredirect(True)
        win.attributes("-topmost", True)
        try:
            win.attributes("-alpha", 0.98)
        except Exception:
            pass

        bg = "#FFFFFF"
        border = "#CBD5E1"
        win.configure(bg=border)

        card = tk.Frame(win, bg=bg, padx=12, pady=10, cursor="hand2")
        card.pack(fill="both", expand=True, padx=1, pady=1)

        logo_lbl = tk.Label(card, image=self._logo_img, bg=bg, cursor="hand2")
        logo_lbl.pack(side="left", padx=(0, 11), anchor="center")

        text_col = tk.Frame(card, bg=bg, cursor="hand2")
        text_col.pack(side="left", fill="both", expand=True)

        top_row = tk.Frame(text_col, bg=bg, cursor="hand2")
        top_row.pack(fill="x")

        title_lbl = tk.Label(
            top_row,
            text=str(item.get("title") or "HALICHI STUDIO")[:44],
            bg=bg,
            fg="#0F172A",
            font=("Segoe UI", 10, "bold"),
            anchor="w",
            cursor="hand2",
        )
        title_lbl.pack(side="left", fill="x", expand=True)

        close_lbl = tk.Label(
            top_row,
            text="✕",
            bg=bg,
            fg="#94A3B8",
            font=("Segoe UI", 9, "bold"),
            padx=4,
            cursor="hand2",
        )
        close_lbl.pack(side="right")

        body_lbl = tk.Label(
            text_col,
            text=str(item.get("body") or "")[:125],
            bg=bg,
            fg="#475569",
            font=("Segoe UI", 9),
            justify="left",
            anchor="nw",
            wraplength=256,
            cursor="hand2",
        )
        body_lbl.pack(fill="both", expand=True, pady=(3, 0))

        chan = str(item.get("channel") or "hq")

        def _on_click(_e=None):
            self._dismiss(win)
            _open_studio_app(self.bundle_dir, chan)

        def _on_close(_e=None):
            self._dismiss(win)
            return "break"

        for w in (card, logo_lbl, text_col, top_row, title_lbl, body_lbl):
            w.bind("<Button-1>", _on_click)
        close_lbl.bind("<Button-1>", _on_close)

        self.active_popups.append(win)
        self._reposition_popups()
        _play_chime()
        win.after(int(item.get("duration_ms") or 12000), lambda: self._dismiss(win))

    def _poll_queue(self) -> None:
        if self._stop:
            return
        try:
            while True:
                item = self.queue.get_nowait()
                self._show_popup(item)
        except queue.Empty:
            pass
        self.root.after(180, self._poll_queue)

    def run_mainloop(self) -> None:
        self.root.after(150, self._poll_queue)
        self.root.mainloop()


class Win32TrayThread(threading.Thread):
    """Creates a genuine Windows System Tray icon (next to the clock) using pure Win32 ctypes."""

    def __init__(self, bundle_dir: Path, ico_path: Path, toast_mgr: TaskbarToastManager):
        super().__init__(daemon=True)
        self.bundle_dir = bundle_dir
        self.ico_path = ico_path
        self.toast_mgr = toast_mgr
        self.hwnd = None
        self._wndproc_ref = None

    def _show_menu(self, hwnd: int) -> None:
        user32 = ctypes.windll.user32
        hmenu = user32.CreatePopupMenu()
        user32.AppendMenuW(hmenu, MF_STRING, CMD_OPEN, "Mở HALICHI STUDIO")
        user32.AppendMenuW(hmenu, MF_STRING, CMD_TEST, "Gửi thử thông báo")
        user32.AppendMenuW(hmenu, MF_SEPARATOR, 0, None)
        user32.AppendMenuW(hmenu, MF_STRING, CMD_EXIT, "Tắt thông báo ngầm")
        pt = POINT()
        user32.GetCursorPos(ctypes.byref(pt))
        user32.SetForegroundWindow(hwnd)
        user32.TrackPopupMenu(hmenu, TPM_LEFTALIGN | TPM_BOTTOMALIGN | TPM_RIGHTBUTTON, pt.x, pt.y, 0, hwnd, None)
        user32.DestroyMenu(hmenu)

    def run(self) -> None:
        user32 = ctypes.windll.user32
        kernel32 = ctypes.windll.kernel32
        shell32 = ctypes.windll.shell32

        user32.DefWindowProcW.argtypes = [wintypes.HWND, wintypes.UINT, wintypes.WPARAM, wintypes.LPARAM]
        user32.DefWindowProcW.restype = ctypes.c_ssize_t

        def wnd_proc(hwnd, msg, wparam, lparam):
            if msg == WM_TRAYICON:
                if lparam == WM_LBUTTONDBLCLK:
                    _open_studio_app(self.bundle_dir, "")
                elif lparam == WM_RBUTTONUP:
                    self._show_menu(hwnd)
                return 0
            if msg == WM_COMMAND:
                cmd = wparam & 0xFFFF
                if cmd == CMD_OPEN:
                    _open_studio_app(self.bundle_dir, "")
                elif cmd == CMD_TEST:
                    self.toast_mgr.enqueue(
                        "HALICHI STUDIO · Đang kết nối",
                        "Thông báo trên thanh công cụ đang hoạt động ổn định. Bấm vào đây để mở nhanh Văn phòng!",
                        channel="hq",
                    )
                elif cmd == CMD_EXIT:
                    nid = NOTIFYICONDATAW()
                    nid.cbSize = ctypes.sizeof(NOTIFYICONDATAW)
                    nid.hWnd = hwnd
                    nid.uID = 1
                    shell32.Shell_NotifyIconW(NIM_DELETE, ctypes.byref(nid))
                    user32.PostQuitMessage(0)
                    self.toast_mgr.request_quit()
                return 0
            if msg == WM_DESTROY:
                user32.PostQuitMessage(0)
                return 0
            return user32.DefWindowProcW(hwnd, msg, wparam, lparam)

        self._wndproc_ref = WNDPROC(wnd_proc)
        hinst = kernel32.GetModuleHandleW(None)
        cls_name = f"HalichiStudioTrayWnd_{os.getpid()}"

        wc = WNDCLASSW()
        wc.lpfnWndProc = self._wndproc_ref
        wc.hInstance = hinst
        wc.lpszClassName = cls_name
        user32.RegisterClassW(ctypes.byref(wc))

        hwnd = user32.CreateWindowExW(0, cls_name, "HALICHI STUDIO", 0, 0, 0, 0, 0, 0, 0, hinst, None)
        self.hwnd = hwnd

        hicon = 0
        if self.ico_path.is_file():
            hicon = user32.LoadImageW(0, str(self.ico_path), IMAGE_ICON, 0, 0, LR_LOADFROMFILE | LR_DEFAULTSIZE)
        if not hicon:
            hicon = user32.LoadIconW(0, 32512)

        nid = NOTIFYICONDATAW()
        nid.cbSize = ctypes.sizeof(NOTIFYICONDATAW)
        nid.hWnd = hwnd
        nid.uID = 1
        nid.uFlags = NIF_MESSAGE | NIF_ICON | NIF_TIP
        nid.uCallbackMessage = WM_TRAYICON
        nid.hIcon = hicon
        nid.szTip = "HALICHI STUDIO · Nhận thông báo trực tuyến"
        shell32.Shell_NotifyIconW(NIM_ADD, ctypes.byref(nid))

        msg = wintypes.MSG()
        while user32.GetMessageW(ctypes.byref(msg), 0, 0, 0) > 0:
            user32.TranslateMessage(ctypes.byref(msg))
            user32.DispatchMessageW(ctypes.byref(msg))

        shell32.Shell_NotifyIconW(NIM_DELETE, ctypes.byref(nid))


async def _ws_listener_loop(hq_root: Path, toast_mgr: TaskbarToastManager) -> None:
    import aiohttp

    seen_keys: dict[str, float] = {}
    connected_profiles: set[str] = set()
    first_profiles_seen = False

    def _is_dup(key: str, window_sec: float = 15.0) -> bool:
        now = time.monotonic()
        for k in [x for x, ts in seen_keys.items() if now - ts > 120.0]:
            seen_keys.pop(k, None)
        if key in seen_keys and now - seen_keys[key] < window_sec:
            return True
        seen_keys[key] = now
        return False

    while True:
        base_url, pin = _resolve_server_ws_target(hq_root)
        ws_base = base_url.replace("https://", "wss://").replace("http://", "ws://")
        ws_url = f"{ws_base}/ws" + (f"?pin={urllib.parse.quote(pin)}" if pin else "")
        headers = {"Origin": base_url}
        if pin:
            headers["X-Halichi-Pin"] = pin
            headers["X-Halichi-Role-Pin"] = pin

        try:
            async with aiohttp.ClientSession(timeout=aiohttp.ClientTimeout(total=None, sock_connect=8)) as sess:
                async with sess.ws_connect(ws_url, headers=headers, heartbeat=25.0) as ws:
                    async for msg in ws:
                        if msg.type != aiohttp.WSMsgType.TEXT:
                            continue
                        try:
                            ev = json.loads(msg.data)
                        except Exception:
                            continue
                        etype = str(ev.get("type") or "")
                        data = ev.get("data") or {}

                        # 1. Script drafted and waiting for approval (Station 2)
                        if etype == "script_review_ready":
                            rid = str(data.get("recordId") or "")
                            if not _is_dup(f"script:{rid}"):
                                staff = str(data.get("staffName") or "Biên kịch AI")
                                title = _clean_title(str(data.get("title") or "Tập phim mới"))
                                toast_mgr.enqueue(
                                    f"{staff} → Duyệt kịch bản",
                                    f"Đã viết xong kịch bản «{title}». Bấm để mở nhóm chat duyệt ngay!",
                                    channel="2",
                                )

                        # 2. Incident awaiting human confirmation (Room 6 - Khang KT)
                        elif etype == "incident_updated":
                            inc = data.get("incident") or {}
                            if inc.get("status") == "awaiting_human":
                                iid = str(inc.get("id") or "")
                                if not _is_dup(f"inc:{iid}", 45.0):
                                    prob = str(inc.get("problem") or "Có sự cố cần Sếp xác nhận hướng xử lý.")
                                    toast_mgr.enqueue(
                                        "Khang Kỹ Thuật → Cần Sếp xác nhận",
                                        prob,
                                        channel="6",
                                    )

                        # 3. AI staff posted a review card awaiting approval in Room 1, 3, or 5
                        elif etype == "room_chat":
                            card = data.get("actionCard") or {}
                            ckind = str(card.get("kind") or "")
                            if data.get("aiGenerated") and ckind == "record_card" and card.get("needsApproval"):
                                rid = str(card.get("recordId") or "")
                                rm = str(data.get("room") or data.get("channel") or "1")
                                if not _is_dup(f"rev:{rid}:{rm}", 30.0):
                                    who = str(data.get("by") or "Nhân sự AI")
                                    title = _clean_title(str(card.get("title") or "Ý tưởng mới"))
                                    toast_mgr.enqueue(
                                        f"{who} → Cần Sếp duyệt",
                                        f"Mời Sếp xem nhận xét và duyệt tập «{title}».",
                                        channel=rm,
                                    )

                        # 4. Station 4 AI Auto-Connect succeeded
                        elif etype == "station4_profiles_updated":
                            profs = data.get("profiles") or []
                            if not first_profiles_seen:
                                for p in profs:
                                    if p.get("museConnected"):
                                        connected_profiles.add(str(p.get("id") or ""))
                                first_profiles_seen = True
                            else:
                                for p in profs:
                                    pid = str(p.get("id") or "")
                                    if p.get("museConnected") and pid and pid not in connected_profiles:
                                        connected_profiles.add(pid)
                                        pg_name = str(p.get("pageName") or "Page")
                                        toast_mgr.enqueue(
                                            "Trạm 4 · Kết nối Muse thành công",
                                            f"AI đã tự kết nối xong Facebook Via & Muse cho «{pg_name}»!",
                                            channel="4",
                                        )
        except Exception:
            pass
        await asyncio.sleep(4.0)


def _acquire_single_instance_mutex() -> int | None:
    kernel32 = ctypes.windll.kernel32
    handle = kernel32.CreateMutexW(None, False, APP_MUTEX_NAME)
    if not handle:
        return None
    # ERROR_ALREADY_EXISTS = 183
    if kernel32.GetLastError() == 183:
        kernel32.CloseHandle(handle)
        return None
    return handle


def main() -> None:
    demo_mode = "--demo" in sys.argv
    mutex_handle = _acquire_single_instance_mutex()
    if mutex_handle is None and not demo_mode:
        # Already running silently in tray
        return

    bundle_dir, hq_root = _resolve_paths()
    ico_path = bundle_dir / "halichi-icon.ico"
    if not ico_path.is_file():
        ico_path = hq_root / "public" / "halichi-icon.ico"

    toast_mgr = TaskbarToastManager(bundle_dir, hq_root)

    if demo_mode and mutex_handle is None:
        # Show one standalone preview toast if main tray is already running
        toast_mgr.enqueue(
            "HALICHI STUDIO · Thông báo đã bật",
            "Từ giờ mọi tin duyệt ý tưởng, duyệt kịch bản và báo lỗi sẽ hiện ngay tại góc này (kể cả khi tắt app)!",
            channel="hq",
            duration_ms=9000,
        )
        toast_mgr.root.after(9500, toast_mgr.request_quit)
        toast_mgr.run_mainloop()
        return

    tray = Win32TrayThread(bundle_dir, ico_path, toast_mgr)
    tray.start()

    ws_thread = threading.Thread(
        target=lambda: asyncio.run(_ws_listener_loop(hq_root, toast_mgr)),
        daemon=True,
    )
    ws_thread.start()

    if demo_mode:
        toast_mgr.enqueue(
            "HALICHI STUDIO · Đã chạy trên thanh công cụ",
            "Thông báo đã bật giống Telegram/Zalo! Bấm vào thông báo bất cứ lúc nào để mở thẳng phòng chat xử lý.",
            channel="hq",
            duration_ms=10000,
        )

    toast_mgr.run_mainloop()


if __name__ == "__main__":
    main()
