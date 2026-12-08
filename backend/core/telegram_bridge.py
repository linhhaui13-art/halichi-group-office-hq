# language: Python 3.11, file: backend/core/telegram_bridge.py, target: Windows 11
"""Zero-dependency Telegram Bot bridge for mobile alerts and 1-tap Kanban stage approvals."""
from __future__ import annotations

import asyncio
import html
import json
import os
import urllib.error
import urllib.request
from typing import Callable, Awaitable


def mask_bot_token(token: str) -> str:
    t = (token or "").strip()
    if not t:
        return ""
    if len(t) <= 10:
        return "***"
    return f"{t[:6]}...{t[-4:]}"


class TelegramOfficeBridge:
    """Polls Telegram updates in background and dispatches stage-1 / stage-3 / stage-6 1-tap inline buttons."""

    def __init__(
        self,
        hq_root: str,
        on_callback_action: Callable[[str, str, str], Awaitable[tuple[bool, str]]] | None = None,
        on_status_query: Callable[[], str] | None = None,
    ):
        self.hq_root = os.path.abspath(hq_root)
        self.config_path = os.path.join(self.hq_root, "config.local.json")
        self.on_callback_action = on_callback_action
        self.on_status_query = on_status_query

        self._poll_task: asyncio.Task | None = None
        self._offset: int = 0
        self.last_error: str = ""
        self.last_sent_at: str = ""
        self._cfg = self._load_config()

    def _load_full_local(self) -> dict:
        try:
            if os.path.isfile(self.config_path):
                with open(self.config_path, "r", encoding="utf-8") as f:
                    d = json.load(f)
                    if isinstance(d, dict):
                        return d
        except Exception:
            pass
        return {}

    def _load_config(self) -> dict:
        full = self._load_full_local()
        tg = full.get("telegram") if isinstance(full.get("telegram"), dict) else {}
        return {
            "enabled": bool(tg.get("enabled", False)),
            "botToken": str(tg.get("botToken") or os.environ.get("HALICHI_TG_BOT_TOKEN") or "").strip(),
            "chatId": str(tg.get("chatId") or os.environ.get("HALICHI_TG_CHAT_ID") or "").strip(),
            "notifyStage1": bool(tg.get("notifyStage1", True)),
            "notifyStage3": bool(tg.get("notifyStage3", True)),
            "notifyStage6": bool(tg.get("notifyStage6", True)),
        }

    def save_config(
        self,
        *,
        enabled: bool | None = None,
        bot_token: str | None = None,
        chat_id: str | None = None,
        notify_stage1: bool | None = None,
        notify_stage3: bool | None = None,
        notify_stage6: bool | None = None,
    ) -> dict:
        if enabled is not None:
            self._cfg["enabled"] = bool(enabled)
        if bot_token is not None:
            cleaned_tok = bot_token.strip()
            # Ignore masked placeholder if UI submits unchanged form
            if cleaned_tok and "..." not in cleaned_tok and cleaned_tok != "***":
                self._cfg["botToken"] = cleaned_tok
            elif cleaned_tok == "":
                self._cfg["botToken"] = ""
        if chat_id is not None:
            self._cfg["chatId"] = chat_id.strip()
        if notify_stage1 is not None:
            self._cfg["notifyStage1"] = bool(notify_stage1)
        if notify_stage3 is not None:
            self._cfg["notifyStage3"] = bool(notify_stage3)
        if notify_stage6 is not None:
            self._cfg["notifyStage6"] = bool(notify_stage6)

        full = self._load_full_local()
        full["telegram"] = dict(self._cfg)
        with open(self.config_path, "w", encoding="utf-8") as f:
            json.dump(full, f, ensure_ascii=False, indent=2)
        self.last_error = ""
        return self.get_status()

    def is_configured(self) -> bool:
        return bool(self._cfg.get("botToken") and self._cfg.get("chatId"))

    def is_active(self) -> bool:
        return bool(self._cfg.get("enabled")) and self.is_configured()

    def get_status(self) -> dict:
        return {
            "ok": True,
            "enabled": bool(self._cfg.get("enabled")),
            "configured": self.is_configured(),
            "maskedToken": mask_bot_token(self._cfg.get("botToken", "")),
            "chatId": self._cfg.get("chatId", ""),
            "notifyStage1": bool(self._cfg.get("notifyStage1", True)),
            "notifyStage3": bool(self._cfg.get("notifyStage3", True)),
            "notifyStage6": bool(self._cfg.get("notifyStage6", True)),
            "polling": self._poll_task is not None and not self._poll_task.done(),
            "lastSentAt": self.last_sent_at,
            "lastError": self.last_error,
        }

    def _tg_api_sync(self, method: str, payload: dict, timeout_sec: int = 25) -> dict:
        tok = self._cfg.get("botToken", "").strip()
        if not tok:
            raise RuntimeError("Chưa cấu hình Telegram Bot Token.")
        url = f"https://api.telegram.org/bot{tok}/{method}"
        body = json.dumps(payload, ensure_ascii=False).encode("utf-8")
        req = urllib.request.Request(
            url,
            data=body,
            headers={"Content-Type": "application/json; charset=utf-8"},
            method="POST",
        )
        with urllib.request.urlopen(req, timeout=timeout_sec) as resp:
            return json.loads(resp.read().decode("utf-8"))

    async def tg_call(self, method: str, payload: dict, timeout_sec: int = 25) -> dict:
        loop = asyncio.get_running_loop()
        return await loop.run_in_executor(None, self._tg_api_sync, method, payload, timeout_sec)

    async def send_test_message(self) -> dict:
        if not self.is_configured():
            raise ValueError("Vui lòng điền đủ Bot Token và Chat ID trước khi gửi thử.")
        summary = html.escape(self.on_status_query() if self.on_status_query else "Văn phòng ảo 14 Nhân sự AI đang trực tuyến.")
        res = await self.tg_call(
            "sendMessage",
            {
                "chat_id": self._cfg["chatId"],
                "text": (
                    "🏢 <b>HALICHI GROUP · Văn phòng ảo v2.2</b>\n"
                    "✅ Đã kết nối Bot duyệt bài 1 chạm thành công!\n\n"
                    f"{summary}"
                ),
                "parse_mode": "HTML",
            },
            timeout_sec=12,
        )
        from datetime import datetime, timezone

        self.last_sent_at = datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
        self.last_error = ""
        return res

    async def notify_record_gate(self, record: dict, event_kind: str) -> None:
        """Fires non-blocking mobile alert with 1-tap inline buttons when record enters Stage 1, 3, or 6."""
        if not self.is_active():
            return
        rid = str(record.get("id") or "")
        e_rid = html.escape(rid)
        e_title = html.escape(str(record.get("title") or "Hồ sơ Phim AI"))
        e_page = html.escape(str(record.get("page") or "Chưa gán Page"))
        e_mkt = html.escape(str(record.get("market") or "Việt Nam"))

        text = ""
        buttons: list[list[dict]] = []

        if event_kind == "stage_1" and self._cfg.get("notifyStage1", True):
            notes_preview = html.escape(" ".join(str(record.get("notes") or "").split())[:220])
            text = (
                f"🎬 <b>[CỔNG CEO · STAGE 1]</b> <code>{e_rid}</code>\n"
                f"• <b>Đề tài:</b> {e_title}\n"
                f"• <b>Thị trường:</b> {e_mkt} · <b>Page:</b> {e_page}\n"
                f"• <b>Đề xuất:</b> {notes_preview or 'Sẵn sàng vào sản xuất 5 trạm'}"
            )
            buttons = [
                [
                    {"text": "✅ Duyệt Sản xuất ngay", "callback_data": f"approve1:{rid}"},
                    {"text": "↩ Trả Nghiên cứu", "callback_data": f"back1:{rid}"},
                ]
            ]
        elif event_kind == "stage_3" and self._cfg.get("notifyStage3", True):
            prod = html.escape(str(record.get("producer") or "Phòng 2"))
            text = (
                f"🛡 <b>[CỔNG KIỂM DUYỆT · STAGE 3]</b> <code>{e_rid}</code>\n"
                f"• <b>Tập phim:</b> {e_title}\n"
                f"• <b>Đầu mối bàn giao:</b> {prod} · <b>Page:</b> {e_page}\n"
                f"• <b>Trạng thái:</b> Chờ An (Kỹ thuật) &amp; Linh Cute (BKT) / Chủ dự án chốt lên lịch."
            )
            buttons = [
                [
                    {"text": "✅ Duyệt Lên lịch Giờ vàng", "callback_data": f"approve3:{rid}"},
                    {"text": "↩ Trả sửa Hậu kỳ", "callback_data": f"back3:{rid}"},
                ]
            ]
        elif event_kind == "stage_6" and self._cfg.get("notifyStage6", True):
            v24 = html.escape(str(record.get("v24") or 0))
            v72 = html.escape(str(record.get("v72") or 0))
            concl = html.escape(" ".join(str(record.get("conclusion") or "").split())[:180])
            text = (
                f"📊 <b>[CHỐT VÒNG 72H · STAGE 6]</b> <code>{e_rid}</code>\n"
                f"• <b>Tập phim:</b> {e_title} ({e_page})\n"
                f"• <b>Số liệu:</b> 24h <code>{v24}</code> views · 72h <code>{v72}</code> views\n"
                f"• <b>Tham mưu Thảo Số liệu:</b> {concl or 'Chờ quyết định mở Series'}"
            )
            buttons = [
                [
                    {"text": "🔥 Làm tiếp Tập sau", "callback_data": f"dec_cont:{rid}"},
                    {"text": "🔄 Đổi góc", "callback_data": f"dec_pivot:{rid}"},
                    {"text": "⏹ Dừng", "callback_data": f"dec_stop:{rid}"},
                ]
            ]
        elif event_kind == "qa_returned" and self._cfg.get("notifyStage3", True):
            fb = html.escape(" ".join(str(record.get("feedback") or "").split())[:220])
            e_prod = html.escape(str(record.get("producer") or "Phòng 2"))
            text = (
                f"⚠️ <b>[QA TRẢ SỬA TỰ ĐỘNG]</b> <code>{e_rid}</code>\n"
                f"• <b>Tập phim:</b> {e_title}\n"
                f"• <b>Người nhận sửa:</b> {e_prod} (<code>substep {record.get('substep', 0)}</code>)\n"
                f"• <b>Lỗi ghi sổ tay:</b> {fb}"
            )

        if not text:
            return

        payload: dict = {"chat_id": self._cfg["chatId"], "text": text, "parse_mode": "HTML"}
        if buttons:
            payload["reply_markup"] = {"inline_keyboard": buttons}
        try:
            await self.tg_call("sendMessage", payload, timeout_sec=12)
            from datetime import datetime, timezone

            self.last_sent_at = datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
            self.last_error = ""
        except Exception as exc:
            self.last_error = f"Lỗi gửi Telegram: {str(exc)[:140]}"

    async def notify_incident_alert(self, incident: dict) -> bool:
        """Escalates an unconfirmed awaiting_human incident to Telegram with 1-tap action buttons."""
        if not self.is_active():
            return False
        inc_id = str(incident.get("id") or "")
        e_id = html.escape(inc_id)
        e_src = html.escape(str(incident.get("sourceName") or incident.get("sourceStaff") or "Nhân sự AI"))
        e_asg = html.escape(str(incident.get("assignedName") or "Khang Kỹ Thuật"))
        e_prob = html.escape(str(incident.get("problem") or "")[:200])
        e_cause = html.escape(str(incident.get("rootCause") or "")[:240])
        e_sol = html.escape(str(incident.get("proposedSolution") or "")[:240])
        text = (
            f"🚨 <b>[SỰ CỐ CHỜ SẾP XÁC NHẬN]</b> <code>{e_id}</code>\n"
            f"• <b>Nhân sự báo / Khám:</b> {e_src} → {e_asg}\n"
            f"• <b>Vấn đề:</b> {e_prob}\n"
            f"• <b>Nguyên nhân:</b> {e_cause}\n"
            f"• <b>Giải pháp:</b> {e_sol}"
        )
        buttons: list[list[dict]] = []
        row: list[dict] = []
        for act in (incident.get("actions") or [])[:3]:
            aid = str(act.get("id") or "")
            lbl = str(act.get("label") or aid)[:28]
            if aid in ("open_muse_chrome", "retry_radar", "retry_render", "run_peer_staff", "approve_tech_fix", "dismiss"):
                row.append({"text": lbl, "callback_data": f"inc_{aid}:{inc_id}"})
        if row:
            buttons.append(row[:2])
            if len(row) > 2:
                buttons.append(row[2:])
        payload: dict = {"chat_id": self._cfg["chatId"], "text": text, "parse_mode": "HTML"}
        if buttons:
            payload["reply_markup"] = {"inline_keyboard": buttons}
        try:
            await self.tg_call("sendMessage", payload, timeout_sec=12)
            from datetime import datetime, timezone

            self.last_sent_at = datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
            self.last_error = ""
            return True
        except Exception as exc:
            self.last_error = f"Lỗi gửi Telegram sự cố: {str(exc)[:140]}"
            return False

    def start_background(self) -> None:
        if self._poll_task is None or self._poll_task.done():
            self._poll_task = asyncio.create_task(self._poll_loop())

    async def stop_background(self) -> None:
        if self._poll_task and not self._poll_task.done():
            self._poll_task.cancel()
            try:
                await self._poll_task
            except asyncio.CancelledError:
                pass

    async def _poll_loop(self) -> None:
        while True:
            try:
                if not self.is_active():
                    await asyncio.sleep(4.0)
                    continue
                res = await self.tg_call(
                    "getUpdates",
                    {"offset": self._offset, "timeout": 15, "allowed_updates": ["message", "callback_query"]},
                    timeout_sec=22,
                )
                for upd in res.get("result") or []:
                    upd_id = int(upd.get("update_id", 0))
                    if upd_id >= self._offset:
                        self._offset = upd_id + 1
                    await self._handle_single_update(upd)
                self.last_error = ""
            except asyncio.CancelledError:
                break
            except Exception as exc:
                self.last_error = str(exc)[:160]
                await asyncio.sleep(8.0)

    async def _handle_single_update(self, upd: dict) -> None:
        allowed_chat = str(self._cfg.get("chatId") or "").strip()
        if "callback_query" in upd and self.on_callback_action:
            cq = upd["callback_query"]
            cq_id = str(cq.get("id") or "")
            msg = cq.get("message") or {}
            chat_id = str((msg.get("chat") or {}).get("id") or "")
            if allowed_chat and chat_id != allowed_chat:
                await self.tg_call(
                    "answerCallbackQuery",
                    {"callback_query_id": cq_id, "text": "Từ chối: Chat ID không nằm trong danh sách Chủ dự án.", "show_alert": True},
                    timeout_sec=8,
                )
                return
            data_raw = str(cq.get("data") or "")
            if ":" in data_raw:
                act_code, rec_id = data_raw.split(":", 1)
                ok, summary_txt = await self.on_callback_action(act_code, rec_id.strip(), "owner")
                await self.tg_call(
                    "answerCallbackQuery",
                    {"callback_query_id": cq_id, "text": summary_txt[:190], "show_alert": not ok},
                    timeout_sec=8,
                )
                if ok and msg.get("message_id"):
                    orig_txt = str(msg.get("text") or "")
                    await self.tg_call(
                        "editMessageText",
                        {
                            "chat_id": chat_id,
                            "message_id": msg["message_id"],
                            "text": f"{orig_txt}\n\n✅ {summary_txt}",
                        },
                        timeout_sec=8,
                    )
            return

        if "message" in upd:
            msg = upd["message"]
            chat_id = str((msg.get("chat") or {}).get("id") or "")
            if allowed_chat and chat_id != allowed_chat:
                return
            txt = str(msg.get("text") or "").strip().lower()
            if txt in ("/start", "/status", "/trangthai", "status"):
                report = self.on_status_query() if self.on_status_query else "Văn phòng ảo đang hoạt động."
                await self.tg_call("sendMessage", {"chat_id": chat_id, "text": report}, timeout_sec=10)
