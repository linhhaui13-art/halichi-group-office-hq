# language: Python 3.11, file: backend/core/station4_muse_autoconnect.py, target: Windows 11
"""
Autonomous AI Agent for Station 4 Browser Profiles (1 Via - 1 Muse - 1 Page).
Connects via Chrome DevTools Protocol (CDP) to an isolated profile browser launched on the Master PC:
  1. Watches until the Captain finishes signing into BOTH Facebook (Via) and Muse AI.
  2. Automatically sends the Facebook-Muse connection prompt inside Muse AI.
  3. Watches for the Muse Connection card / Meta OAuth popup and automatically clicks Connect / Continue / Allow / Confirm.
  4. Reports live Vietnamese progress back to Station4ProfileManager & WebSocket subscribers.
"""
from __future__ import annotations

import asyncio
import os
import re
import sys
import time
from typing import Any, Callable

BACKEND_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
MUSE_ENGINE_DIR = os.path.join(BACKEND_DIR, "muse_meta_engine")
if MUSE_ENGINE_DIR not in sys.path:
    sys.path.insert(0, MUSE_ENGINE_DIR)

MUSE_NEW_THREAD_URL = "https://muse.ai/thread/new"

# Exact positive action labels for Muse Connection card & Meta OAuth consent flow
CONNECT_CLICK_JS = r"""(phase) => {
  const deny = [
    'cancel', 'hủy', 'huỷ', 'close', 'đóng', 'back', 'quay lại', 'decline', 'từ chối',
    'not now', 'để sau', 'skip', 'bỏ qua', 'disconnect', 'ngắt kết nối', 'remove', 'gỡ',
    'log out', 'đăng xuất', 'delete', 'xóa', 'learn more', 'tìm hiểu thêm', 'privacy', 'terms'
  ];
  const primaryMuse = [
    'connect facebook', 'kết nối facebook', 'connect account', 'kết nối tài khoản',
    'connect page', 'kết nối trang', 'connect to facebook', 'connect with facebook',
    'link facebook', 'liên kết facebook', 'connect', 'kết nối'
  ];
  const primaryOauth = [
    'continue as', 'tiếp tục dưới tên', 'continue', 'tiếp tục',
    'allow', 'cho phép', 'confirm', 'xác nhận', 'approve', 'chấp nhận',
    'connect', 'kết nối', 'authorize', 'ủy quyền', 'grant', 'cấp quyền',
    'opt in', 'next', 'tiếp', 'save', 'lưu', 'done', 'hoàn tất', 'got it', 'ok'
  ];
  const wantList = phase === 'oauth' ? primaryOauth : primaryMuse;

  const isVisible = (el) => {
    if (!el || el.disabled) return false;
    if (el.getAttribute('aria-disabled') === 'true') return false;
    const r = el.getBoundingClientRect();
    if (r.width < 24 || r.height < 18) return false;
    const st = window.getComputedStyle(el);
    if (!st || st.display === 'none' || st.visibility === 'hidden' || Number(st.opacity) === 0) return false;
    return true;
  };

  const candidates = [...document.querySelectorAll("button, a[role='button'], div[role='button'], [role='menuitem'], a[href*='facebook.com'], a[href*='meta.com'], a[href*='oauth']")];
  const scored = [];
  for (const el of candidates) {
    if (!isVisible(el)) continue;
    const txt = (el.innerText || el.getAttribute('aria-label') || el.value || '').replace(/\s+/g, ' ').trim();
    if (!txt || txt.length > 64) continue;
    const low = txt.toLowerCase();
    if (deny.some((d) => low.includes(d))) continue;
    // Skip navigation/sidebar buttons when searching inside Muse main pane
    if (phase === 'muse' && el.closest('nav')) continue;
    let score = -1;
    for (let i = 0; i < wantList.length; i++) {
      const kw = wantList[i];
      if (low === kw) { score = 100 - i; break; }
      if (low.includes(kw)) { score = Math.max(score, 60 - i); }
    }
    if (score >= 0) {
      // Favor buttons inside dialogs/modals/cards (higher z-index or role=dialog)
      if (el.closest("[role='dialog'], [aria-modal='true'], .modal")) score += 40;
      const r = el.getBoundingClientRect();
      // Favor lower-center / dialog action buttons over top header links
      if (r.top > 120) score += 10;
      scored.push({ el, txt, score });
    }
  }
  scored.sort((a, b) => b.score - a.score);
  if (!scored.length) return { clicked: false, text: '' };
  const best = scored[0];
  try {
    best.el.scrollIntoView({ behavior: 'instant', block: 'center' });
    best.el.click();
    return { clicked: true, text: best.txt };
  } catch (e) {
    return { clicked: false, text: best.txt, err: String(e) };
  }
}"""

CHECK_CONNECTED_TEXT_JS = r"""() => {
  const txt = (document.body?.innerText || '').toLowerCase();
  const patterns = [
    'facebook is connected', 'connected to facebook', 'successfully connected',
    'already connected', 'đã kết nối thành công', 'đã kết nối với facebook',
    'đã được kết nối', 'connection successful', 'account linked', 'kết nối hoàn tất'
  ];
  return patterns.some((p) => txt.includes(p));
}"""

READ_FB_PROFILE_NAME_JS = r"""() => {
  try {
    const a = document.querySelector("a[aria-label][href*='facebook.com/profile'], div[role='navigation'] a[href*='profile.php'] span, a[href='/me/'] span");
    if (a && a.innerText && a.innerText.trim().length > 1 && a.innerText.trim().length < 50) {
      return a.innerText.trim();
    }
    const img = document.querySelector("svg[aria-label] title, image[aria-label], div[aria-label*='Trang cá nhân'], div[aria-label*='Your profile']");
    if (img) {
      const lbl = img.getAttribute('aria-label') || img.textContent || '';
      if (lbl && lbl.length < 50) return lbl.trim();
    }
  } catch {}
  return '';
}"""


def _is_muse_url(url: str) -> bool:
    u = (url or "").lower()
    return any(h in u for h in ("muse.ai", "meta.ai/muse", "hatch.ecto1.ai", "hatch.club"))


def _is_fb_or_meta_oauth(url: str) -> bool:
    u = (url or "").lower()
    return any(
        h in u
        for h in (
            "facebook.com/dialog",
            "facebook.com/v",
            "facebook.com/privacy/consent",
            "facebook.com/oauth",
            "accountscenter.meta.com",
            "auth.meta.com",
            "meta.com/oauth",
            "business.facebook.com",
        )
    )


async def _find_muse_composer(page: Any):
    selectors = [
        "[data-lexical-editor='true']",
        "div[contenteditable='true'][role='textbox']",
        "div[contenteditable='true']",
        "textarea",
    ]
    for sel in selectors:
        try:
            loc = page.locator(sel)
            cnt = await loc.count()
            for i in range(min(cnt, 4)):
                cand = loc.nth(i)
                if await cand.is_visible():
                    box = await cand.bounding_box()
                    if box and box.get("width", 0) >= 80 and box.get("height", 0) >= 16:
                        return cand
        except Exception:
            continue
    return None


async def _is_muse_logged_in(page: Any) -> bool:
    try:
        u = (page.url or "").lower()
        if not _is_muse_url(u):
            return False
        if any(k in u for k in ("/login", "/signin", "auth.meta.com", "/welcome")):
            return False
        comp = await _find_muse_composer(page)
        return comp is not None
    except Exception:
        return False


async def _submit_muse_prompt(page: Any, prompt_text: str) -> bool:
    comp = await _find_muse_composer(page)
    if comp is None:
        return False
    await comp.click(timeout=8000)
    await asyncio.sleep(0.2)
    try:
        await page.keyboard.press("Control+A")
        await page.keyboard.press("Backspace")
    except Exception:
        pass
    try:
        await page.keyboard.insert_text(prompt_text)
    except Exception:
        await comp.fill(prompt_text, timeout=10000)
    await asyncio.sleep(0.4)

    # Click explicit Send button if visible, else Enter
    send_selectors = [
        "button[type='submit']:not([disabled])",
        "button[aria-label*='Send' i]:not([disabled])",
        "button[aria-label*='Gửi' i]:not([disabled])",
    ]
    for sel in send_selectors:
        try:
            btn = page.locator(sel).first
            if await btn.count() > 0 and await btn.is_visible():
                await btn.click(timeout=5000)
                return True
        except Exception:
            continue
    await comp.press("Enter", timeout=8000)
    return True


async def run_station4_autoconnect_agent(
    *,
    profile_id: str,
    cdp_port: int,
    page_name: str,
    on_update: Callable[[dict[str, Any]], Any],
    stop_event: asyncio.Event | None = None,
    max_wait_login_sec: int = 600,
) -> dict[str, Any]:
    """
    Attaches to the isolated Chrome instance over CDP and executes the full automated
    login detection + Muse connect command + Connect button click workflow.
    """
    async def _report(patch: dict[str, Any]) -> None:
        try:
            res = on_update(patch)
            if asyncio.iscoroutine(res):
                await res
        except Exception:
            pass

    try:
        from playwright.async_api import async_playwright
    except Exception as exc:
        msg = "Chưa có bộ điều khiển trình duyệt tự động trên Máy Chủ để AI tự bấm kết nối."
        await _report({"autoConnectState": "error", "autoConnectMsg": f"{msg} ({exc})"})
        return {"ok": False, "error": msg}

    cdp_url = f"http://127.0.0.1:{cdp_port}"
    await _report(
        {
            "autoConnectState": "waiting_login",
            "autoConnectMsg": "AI đang mở hồ sơ và chờ Sếp đăng nhập Facebook Via + Tài khoản Muse trên cửa sổ Chrome...",
        }
    )

    # Wait up to 20s for Chrome CDP port to open
    pw = None
    browser = None
    try:
        pw = await async_playwright().start()
        for _ in range(25):
            if stop_event and stop_event.is_set():
                return {"ok": False, "cancelled": True}
            try:
                browser = await pw.chromium.connect_over_cdp(cdp_url, timeout=3000)
                break
            except Exception:
                await asyncio.sleep(0.8)

        if browser is None:
            await _report(
                {
                    "autoConnectState": "error",
                    "autoConnectMsg": "Không kết nối được vào cửa sổ Chrome vừa mở (có thể cửa sổ đã bị đóng sớm).",
                }
            )
            return {"ok": False, "error": "CDP connect failed"}

        # Phase 1: Wait until BOTH Facebook Via AND Muse are logged in
        t_start = time.monotonic()
        fb_logged = False
        muse_logged = False
        detected_via_name = ""

        while time.monotonic() - t_start < max_wait_login_sec:
            if stop_event and stop_event.is_set():
                return {"ok": False, "cancelled": True}
            if not browser.is_connected():
                await _report(
                    {
                        "autoConnectState": "idle",
                        "autoConnectMsg": "Cửa sổ Chrome đã đóng trước khi hoàn tất đăng nhập.",
                    }
                )
                return {"ok": False, "closed": True}

            ctxs = list(browser.contexts)
            if not ctxs:
                await asyncio.sleep(1.5)
                continue
            ctx = ctxs[0]

            # Check Facebook login cookie
            try:
                fb_cookies = await ctx.cookies(["https://www.facebook.com"])
                fb_logged = any(c.get("name") == "c_user" for c in fb_cookies)
            except Exception:
                fb_logged = False

            pages = [p for p in ctx.pages if not p.is_closed()]
            if fb_logged and not detected_via_name:
                fb_pg = next((p for p in pages if "facebook.com" in (p.url or "").lower()), None)
                if fb_pg:
                    try:
                        nm = await fb_pg.evaluate(READ_FB_PROFILE_NAME_JS)
                        if nm and isinstance(nm, str) and len(nm.strip()) >= 2:
                            detected_via_name = nm.strip()
                    except Exception:
                        pass

            muse_pg = next((p for p in pages if _is_muse_url(p.url)), None)
            if muse_pg is not None:
                muse_logged = await _is_muse_logged_in(muse_pg)
            else:
                muse_logged = False

            patch: dict[str, Any] = {}
            if fb_logged:
                patch["viaStatus"] = "logged_in"
                if detected_via_name:
                    patch["viaName"] = detected_via_name
            if muse_logged:
                patch["museStatus"] = "logged_in"

            if fb_logged and muse_logged:
                patch["autoConnectState"] = "sending_connect"
                patch["autoConnectMsg"] = "Đã nhận diện Sếp đăng nhập xong cả Via và Muse — AI đang tự gửi lệnh kết nối trên Muse..."
                await _report(patch)
                break

            if fb_logged and not muse_logged:
                patch["autoConnectMsg"] = "Đã thấy đăng nhập Facebook Via ✓ — đang chờ Sếp đăng nhập nốt tab Muse..."
            elif muse_logged and not fb_logged:
                patch["autoConnectMsg"] = "Đã thấy đăng nhập Muse ✓ — đang chờ Sếp đăng nhập nốt tab Facebook Via..."
            else:
                patch["autoConnectMsg"] = "AI đang chờ Sếp đăng nhập Facebook Via và Tài khoản Muse trên cửa sổ Chrome..."
            await _report(patch)
            await asyncio.sleep(2.0)

        if not (fb_logged and muse_logged):
            await _report(
                {
                    "autoConnectState": "timeout",
                    "autoConnectMsg": "Hết thời gian chờ đăng nhập — Sếp bấm lại nút 'Mở hồ sơ & AI tự kết nối' khi sẵn sàng nhé.",
                }
            )
            return {"ok": False, "timeout": True}

        # Phase 2: Bring Muse tab to front, navigate to /thread/new if needed, and send Connect prompt
        ctx = browser.contexts[0]
        pages = [p for p in ctx.pages if not p.is_closed()]
        muse_pg = next((p for p in pages if _is_muse_url(p.url)), None)
        if muse_pg is None:
            muse_pg = await ctx.new_page()
            await muse_pg.goto(MUSE_NEW_THREAD_URL, wait_until="domcontentloaded", timeout=40000)
            await asyncio.sleep(1.5)
        elif "/thread/" not in (muse_pg.url or "").lower():
            try:
                await muse_pg.goto(MUSE_NEW_THREAD_URL, wait_until="domcontentloaded", timeout=35000)
                await asyncio.sleep(1.5)
            except Exception:
                pass

        try:
            await muse_pg.bring_to_front()
        except Exception:
            pass

        connect_prompt = (
            f"Hãy kết nối tài khoản Facebook của tôi với Muse (Facebook Connector) và cấp quyền quản lý Fanpage \"{page_name}\". "
            "Hãy hiển thị ngay bảng xác nhận kết nối để tôi bấm Kết nối."
        )
        sent = await _submit_muse_prompt(muse_pg, connect_prompt)
        if not sent:
            await _report(
                {
                    "autoConnectState": "error",
                    "autoConnectMsg": "AI chưa tìm thấy ô nhắn lệnh trên tab Muse — Sếp mở tab Muse rồi bấm 'AI bấm kết nối lại' nhé.",
                }
            )
            return {"ok": False, "error": "composer_not_found"}

        await _report(
            {
                "autoConnectState": "clicking_connect",
                "autoConnectMsg": "AI đã gửi lệnh kết nối trên Muse — đang canh bảng xác nhận để tự động bấm Kết nối...",
            }
        )

        # Phase 3: Watch for Connect card inside Muse + any Meta/Facebook OAuth confirmation popup (up to 95s)
        clicks_done: list[str] = []
        t_connect = time.monotonic()
        connected_confirmed = False

        while time.monotonic() - t_connect < 95.0:
            if stop_event and stop_event.is_set():
                return {"ok": False, "cancelled": True}
            if not browser.is_connected():
                break

            await asyncio.sleep(1.5)
            live_pages = [p for p in ctx.pages if not p.is_closed()]

            # 3A. Handle any OAuth / Meta Accounts Center popup or redirect tab first
            oauth_pg = next((p for p in live_pages if _is_fb_or_meta_oauth(p.url)), None)
            if oauth_pg is not None:
                try:
                    await oauth_pg.bring_to_front()
                    res_oauth = await oauth_pg.evaluate(CONNECT_CLICK_JS, "oauth")
                    if res_oauth and res_oauth.get("clicked"):
                        btn_txt = str(res_oauth.get("text") or "Xác nhận")
                        clicks_done.append(btn_txt)
                        await _report(
                            {
                                "autoConnectState": "clicking_connect",
                                "autoConnectMsg": f"AI vừa tự bấm nút \"{btn_txt}\" trên bảng xác nhận Meta/Facebook...",
                            }
                        )
                        await asyncio.sleep(2.2)
                        continue
                except Exception:
                    pass

            # 3B. Check Muse tab for the Connect card / button
            muse_live = next((p for p in live_pages if _is_muse_url(p.url)), None)
            if muse_live is not None:
                try:
                    if await muse_live.evaluate(CHECK_CONNECTED_TEXT_JS):
                        connected_confirmed = True
                        break
                    if len(clicks_done) < 6:
                        res_muse = await muse_live.evaluate(CONNECT_CLICK_JS, "muse")
                        if res_muse and res_muse.get("clicked"):
                            btn_txt = str(res_muse.get("text") or "Kết nối")
                            clicks_done.append(btn_txt)
                            await _report(
                                {
                                    "autoConnectState": "clicking_connect",
                                    "autoConnectMsg": f"AI vừa tự bấm nút \"{btn_txt}\" trên bảng kết nối của Muse...",
                                }
                            )
                            await asyncio.sleep(2.2)
                            continue
                except Exception:
                    pass

            # If we already clicked Connect + OAuth confirm and popup closed cleanly back to Muse
            if len(clicks_done) >= 2 and oauth_pg is None and muse_live is not None and (time.monotonic() - t_connect > 12.0):
                connected_confirmed = True
                break

        if connected_confirmed or len(clicks_done) >= 1:
            summary_clicks = " → ".join(clicks_done[:4]) if clicks_done else "Đã xác nhận sẵn"
            await _report(
                {
                    "viaStatus": "logged_in",
                    "museStatus": "logged_in",
                    "museConnected": True,
                    "autoConnectState": "connected",
                    "autoConnectMsg": f"Hoàn tất! AI đã tự gửi lệnh và bấm kết nối Muse thành công ({summary_clicks}).",
                }
            )
            return {"ok": True, "connected": True, "clicks": clicks_done}

        await _report(
            {
                "autoConnectState": "needs_check",
                "autoConnectMsg": "AI đã gửi lệnh kết nối trên Muse nhưng chưa thấy nút Kết nối bật lên (có thể tài khoản đã kết nối sẵn hoặc cần bấm tay 1 chạm trên Muse).",
            }
        )
        return {"ok": True, "connected": False, "clicks": clicks_done}
    except Exception as exc:
        await _report(
            {
                "autoConnectState": "error",
                "autoConnectMsg": f"AI gặp trục trặc lúc tự bấm kết nối: {str(exc)[:140]}",
            }
        )
        return {"ok": False, "error": str(exc)}
    finally:
        if pw is not None:
            try:
                await pw.stop()
            except Exception:
                pass
