# language: Python 3.11, file: backend/core/javis_chat_hub.py, target: Windows 11
"""Javis-OS Inspired Unified Chat Command Router, Tool Hub & Inline Approval Card Engine for Zalo Workspace."""
from __future__ import annotations

import asyncio
import os
import re
import subprocess
import uuid
from datetime import datetime, timedelta, timezone

from .database import utc_now_iso
from .gate_prereview import build_gate1_ai_review
from .room_bus import ROOM_STAFF_MAP, STAFF_PROFILE_FILES, STAFF_ROLE_HINTS
from .rules import (
    AI_PERSONA_LABELS,
    STAFF_KEYS,
    compute_stage_transition,
    is_excluded_news_page,
    normalize_actor_key,
    normalize_vi_slug,
)

VN_TZ = timezone(timedelta(hours=7))

HUMAN_SEAT_DISPLAY: dict[str, str] = {
    "local_console": "Chủ tịch (Máy Chủ)",
    "human_ceo": "Linh CEO",
    "human_cto": "GĐ Công nghệ Vũ (CTO)",
    "human_producer": "GĐ Sản xuất Tuân",
    "human_qa": "Kiểm duyệt QA",
    "viewer": "Khách xem",
}

STAGE_SHORT_LABELS: dict[int, str] = {
    0: "Trạm 1 · Săn Xu Hướng",
    1: "Cổng 1 · Chờ Duyệt Concept",
    2: "Trạm 3 · Sản Xuất 5 Khâu",
    3: "Cổng 2 · Kiểm Duyệt QA & MP4",
    4: "Trạm 5 · Đăng Page Giờ Vàng",
    5: "Trạm 6 · Theo Dõi 24h / 72h",
    6: "Cổng 3 · Chốt Chiến Lược Series 72h",
}

ALL_BROADCAST_TOKENS = frozenset({"all", "caphong", "ca-phong", "caxuong", "hop", "team", "moinguoi"})


def build_record_action_card(rec: dict) -> dict:
    """Builds a compact interactive card embedded directly inside a Zalo chat message bubble."""
    stg = int(rec.get("stage") or 0)
    sub = int(rec.get("substep") or 0)
    needs_approve = (
        stg == 1
        or (stg == 3 and sub >= 3)
        or (stg == 6 and not rec.get("decision"))
    )
    return {
        "kind": "record_card",
        "recordId": str(rec.get("id") or ""),
        "title": str(rec.get("title") or ""),
        "page": str(rec.get("page") or ""),
        "market": str(rec.get("market") or "Việt Nam"),
        "stage": stg,
        "substep": sub,
        "stageLabel": (
            f"Đã chốt: {rec.get('decision')}"
            if (stg == 6 and rec.get("decision"))
            else STAGE_SHORT_LABELS.get(stg, f"Trạm {stg + 1}")
        ),
        "summary": str(rec.get("notes") or rec.get("feedback") or rec.get("caption") or "")[:240],
        "draft": str(rec.get("draft") or ""),
        "subs": str(rec.get("subs") or ""),
        "needsApproval": needs_approve,
        "canEnqueueRender": stg == 2,
    }


def extract_all_mentioned_ai(text: str, channel: str) -> list[str]:
    """Extracts mentioned AI staff keys across all 14 AI personas (supporting @Kiên, @Đức, @Trợ lý, @Minh, etc.)."""
    found: list[str] = []
    if channel.startswith("dm:"):
        dm_sk = normalize_actor_key(channel.split(":", 1)[1])
        if dm_sk in STAFF_KEYS:
            found.append(dm_sk)

    if text and "@" in text:
        for match in re.finditer(r"@([A-Za-zÀ-ỹ0-9_-]{2,32})(?:\s+([A-Za-zÀ-ỹ0-9]{2,16}))?", text):
            first = match.group(1) or ""
            second = match.group(2) or ""
            slug1 = normalize_vi_slug(first).replace("-", "")
            if slug1 in ALL_BROADCAST_TOKENS:
                if channel in ("1", "2", "3", "4", "5", "6"):
                    for rk in ROOM_STAFF_MAP.get(int(channel), ()):
                        if rk not in found:
                            found.append(rk)
                else:
                    for rk in ("minh", "hanh"):
                        if rk not in found:
                            found.append(rk)
                continue

            combined = f"{first} {second}".strip()
            if normalize_vi_slug(combined).startswith("linh-cute"):
                if "linhcute" not in found:
                    found.append("linhcute")
                continue

            for cand_raw in (combined, first):
                ck = normalize_actor_key(cand_raw)
                if ck in STAFF_KEYS and ck not in found:
                    found.append(ck)
                    break

    if not found:
        if channel in ("0", "1", "2", "3", "4", "5", "6"):
            rm_list = ROOM_STAFF_MAP.get(int(channel), ("linh",))
            found.append(rm_list[0])
        else:
            found.append("linh")

    return found[:2]


def _extract_record_id(text: str, records: list[dict]) -> dict | None:
    m = re.search(r"\b(HL-[A-Za-z0-9_-]{3,20}|THU-[A-Za-z0-9_-]{2,20}|M-[0-9]{2,6})\b", text or "", flags=re.I)
    if not m:
        return None
    target_lower = m.group(1).lower()
    return next((r for r in records if str(r.get("id") or "").lower() == target_lower), None)


def read_git_head_summary(hq_root: str) -> tuple[str, str]:
    try:
        head = subprocess.run(
            ["git", "rev-parse", "--short", "HEAD"],
            cwd=hq_root,
            capture_output=True,
            text=True,
            timeout=5,
        ).stdout.strip()
        branch = subprocess.run(
            ["git", "branch", "--show-current"],
            cwd=hq_root,
            capture_output=True,
            text=True,
            timeout=5,
        ).stdout.strip()
        return head or "local", branch or "main"
    except Exception:
        return "local", "main"


class JavisChatHub:
    """Routes Zalo-style chat messages to real guarded tools (create, approve/rework, render, teach memory, CTO ops) or AI dialogue."""

    def __init__(self, office_app):
        self.office = office_app

    def _append_channel_msg(self, state: dict, channel: str, msg_obj: dict) -> None:
        chats = state.setdefault("roomChats", {})
        bucket = list(chats.get(channel) or [])
        bucket.append(msg_obj)
        chats[channel] = bucket[-80:]

    async def _emit_reply(
        self,
        state: dict,
        channel: str,
        staff_key: str,
        text: str,
        action_card: dict | None = None,
    ) -> dict:
        persona_name = AI_PERSONA_LABELS.get(staff_key, "Trợ lý Điều phối AI")
        msg_obj = {
            "id": "m-" + uuid.uuid4().hex[:8],
            "channel": channel,
            "by": persona_name,
            "staffKey": staff_key,
            "text": text,
            "t": utc_now_iso(),
            "aiGenerated": True,
        }
        if action_card:
            msg_obj["actionCard"] = action_card
        self._append_channel_msg(state, channel, msg_obj)
        self.office.db.save_state_dict(state)
        await self.office.broadcast("room_chat", {"room": channel, **msg_obj})
        return msg_obj

    async def process_chat_message(
        self,
        *,
        channel: str,
        text: str,
        human_role: str,
        actor_key: str,
        is_root_architect: bool,
        sender_display: str | None = None,
    ) -> dict:
        clean_channel = (channel or "hq").strip() or "hq"
        clean_text = (text or "").strip()
        if not clean_text:
            return {"ok": False, "error": "Tin nhắn không được để trống."}
        if human_role == "viewer":
            return {"ok": False, "error": "Tài khoản Khách xem chỉ được đọc hội thoại."}

        by_name = (sender_display or "").strip() or HUMAN_SEAT_DISPLAY.get(human_role, "Điều hành viên")
        state = self.office.db.load_state_dict()
        human_msg = {
            "id": "m-" + uuid.uuid4().hex[:8],
            "channel": clean_channel,
            "by": by_name,
            "humanRole": human_role,
            "text": clean_text,
            "t": utc_now_iso(),
            "aiGenerated": False,
        }
        self._append_channel_msg(state, clean_channel, human_msg)
        self.office.db.save_state_dict(state)
        await self.office.broadcast("room_chat", {"room": clean_channel, **human_msg})

        lower_txt = clean_text.lower()
        mentioned_ai = extract_all_mentioned_ai(clean_text, clean_channel)
        records = [r for r in (state.get("records") or []) if r.get("kind") == "key"]
        matched_rec = _extract_record_id(clean_text, records)

        # ------------------------------------------------------------------
        # TOOL 0: Active Incident Dialogue & Natural Human Confirmation (Khang Kỹ Thuật + Peer)
        # ------------------------------------------------------------------
        incidents_list = [x for x in (state.get("incidents") or []) if isinstance(x, dict)]
        inc_id_match = re.search(r"\b(INC-[A-Za-z0-9]{4,12})\b", clean_text, flags=re.I)
        active_inc = None
        if inc_id_match:
            tid = inc_id_match.group(1).upper()
            active_inc = next((x for x in incidents_list if str(x.get("id") or "").upper() == tid), None)
        if not active_inc:
            active_inc = next(
                (
                    x
                    for x in incidents_list
                    if x.get("status") == "awaiting_human"
                    and (
                        clean_channel == "6"
                        or str(x.get("sourceRoom") or "") == clean_channel
                        or (clean_channel in ("hq", "dm:khang") and x.get("assignedStaff") == "khang")
                        or (clean_channel == f"dm:{x.get('sourceStaff')}")
                    )
                ),
                None,
            )

        if active_inc and active_inc.get("status") == "awaiting_human" and hasattr(self.office, "healer"):
            chosen_act = ""
            if re.search(r"(mở\s*chrome|bật\s*chrome|open\s*chrome)", lower_txt):
                chosen_act = "open_muse_chrome"
            elif re.search(r"(đã\s*(nối|xử\s*lý|xong|cài|đăng\s*nhập)|chạy\s*lại|quét\s*lại|thử\s*lại|làm\s*tiếp)", lower_txt):
                acts_avail = [str(a.get("id") or "") for a in (active_inc.get("actions") or [])]
                for pref in ("retry_radar", "retry_render", "run_peer_staff", "approve_tech_fix", "mark_resolved"):
                    if pref in acts_avail:
                        chosen_act = pref
                        break
            elif re.search(r"(duyệt\s*(sửa|kỹ\s*thuật|xử\s*lý|cho\s*khang))", lower_txt):
                chosen_act = "approve_tech_fix"
            elif re.search(r"(tạm\s*dừng|bỏ\s*qua|hủy\s*sự\s*cố|thôi\s*bỏ)", lower_txt):
                chosen_act = "dismiss"

            if chosen_act:
                ok_act, msg_act, upd_inc = await self.office.healer.handle_human_action(
                    incident_id=str(active_inc["id"]),
                    action_id=chosen_act,
                    human_role=human_role,
                    human_label=by_name,
                    note=clean_text,
                )
                rep = await self._emit_reply(
                    self.office.db.load_state_dict(),
                    clean_channel,
                    str((upd_inc or active_inc).get("assignedStaff") or "khang"),
                    msg_act,
                    action_card=None,
                )
                return {
                    "ok": True,
                    "humanMessage": human_msg,
                    "replies": [rep],
                    "toolResult": {"tool": "incident_action", "executed": ok_act, "incidentId": active_inc["id"], "action": chosen_act},
                }

        # ------------------------------------------------------------------
        # TOOL 1: CTO / Chairman Root Slash Commands (/status, /pull, /sync-brain)
        # ------------------------------------------------------------------
        if lower_txt.startswith(("/status", "/pull", "/sync-brain")):
            if not is_root_architect:
                rep = await self._emit_reply(
                    state,
                    clean_channel,
                    "linh",
                    "Lệnh can thiệp hệ thống chỉ mở cho Ghế Chủ tịch (Máy Chủ) và Ghế Giám đốc Công nghệ Vũ (CTO).",
                )
                return {"ok": True, "humanMessage": human_msg, "replies": [rep], "toolResult": {"tool": "cto_denied", "executed": False}}

            if lower_txt.startswith("/status"):
                head, branch = read_git_head_summary(self.office.hq_root)
                rq = self.office.render_queue.get_summary()
                mem_ov = self.office.memory.get_overview()
                active_cnt = sum(1 for r in records if not (int(r.get("stage") or 0) == 6 and r.get("decision")))
                summary = (
                    f"[CTO System Status] Nhánh {branch}@{head} · Đang chạy {active_cnt} tập phim · "
                    f"Hàng đợi Render: {rq['runningCount']} quay / {rq['queuedCount']} chờ · "
                    f"Bộ nhớ sống: {mem_ov['totalDocs']} sổ tay ({mem_ov['totalRules']} quy tắc)."
                )
                rep = await self._emit_reply(state, clean_channel, "linh", summary)
                return {"ok": True, "humanMessage": human_msg, "replies": [rep], "toolResult": {"tool": "cto_status", "executed": True}}

            if lower_txt.startswith("/sync-brain"):
                synced_mem = self.office.memory.sync_all_from_disk()
                self.office.wiki.sync_from_disk()
                rep = await self._emit_reply(
                    state,
                    clean_channel,
                    "linh",
                    f"[CTO Sync] Đã nạp lại trực tiếp Bộ nhớ 3 Tầng ({synced_mem} tệp đổi mới) & Kho Tri thức Wiki từ ổ cứng.",
                )
                return {"ok": True, "humanMessage": human_msg, "replies": [rep], "toolResult": {"tool": "cto_sync_brain", "executed": True}}

            if lower_txt.startswith("/pull"):
                out_msg = await self.office.execute_cto_git_pull()
                rep = await self._emit_reply(state, clean_channel, "linh", f"[CTO Live Update] {out_msg}")
                return {"ok": True, "humanMessage": human_msg, "replies": [rep], "toolResult": {"tool": "cto_git_pull", "executed": True}}

        # ------------------------------------------------------------------
        # TOOL 2: Teach Permanent Memory Rule via Chat ("ghi nhớ", "lưu ý từ nay", "/teach")
        # ------------------------------------------------------------------
        teach_match = re.search(r"(?:ghi nhớ|lưu ý từ nay|nhớ kỹ|^/teach)\s*:?\s*(.+)$", clean_text, flags=re.I)
        if teach_match:
            rule_body = teach_match.group(1).strip()
            target_sk = mentioned_ai[0] if mentioned_ai else "hanh"
            if human_role == "human_producer" and target_sk not in ("minh", "van", "hanh", "khoi", "vu", "nhi", "tuan", "chi"):
                rep = await self._emit_reply(
                    state,
                    clean_channel,
                    "linh",
                    f"GĐ Sản xuất chỉ ghi sổ tay cho đội Săn Trend & Xưởng Sản Xuất; sổ tay của {AI_PERSONA_LABELS.get(target_sk, target_sk)} cần CEO hoặc CTO.",
                )
                return {"ok": True, "humanMessage": human_msg, "replies": [rep], "toolResult": {"tool": "teach_memory", "executed": False}}

            if len(rule_body) >= 6:
                self.office.memory.append_rule("owner", "rieng", target_sk, rule_body, event_kind="append_rule")
                self.office.brain_sync.mark_dirty()
                rep = await self._emit_reply(
                    state,
                    clean_channel,
                    target_sk,
                    f"Đã ghi nhớ vĩnh viễn vào Sổ tay cá nhân: \"{rule_body}\" — em sẽ áp dụng ngay từ tập phim kế tiếp.",
                )
                return {
                    "ok": True,
                    "humanMessage": human_msg,
                    "replies": [rep],
                    "toolResult": {"tool": "teach_memory", "executed": True, "staffKey": target_sk},
                }

        # ------------------------------------------------------------------
        # TOOL 3: Approve or Return Episode Directly via Chat ("duyệt HL-...", "trả sửa HL-...")
        # ------------------------------------------------------------------
        if matched_rec and re.search(r"\b(duyệt|chốt duyệt|approve)\b", lower_txt) and not re.search(r"trả sửa|từ chối|không duyệt", lower_txt):
            cur_stg = int(matched_rec.get("stage") or 0)
            rec_id = str(matched_rec["id"])
            if human_role != "local_console":
                ok_perm, reason = self.office.role_auth.check_gate_permission(human_role, cur_stg, "forward", "key")
            else:
                ok_perm, reason = True, ""
            if not ok_perm:
                rep = await self._emit_reply(
                    state,
                    clean_channel,
                    "linh",
                    f"Chưa chuyển cổng được cho [{rec_id}]: {reason} — mời @Linh CEO hoặc @GĐ Công nghệ Vũ bấm duyệt.",
                    action_card=build_record_action_card(matched_rec),
                )
                return {"ok": True, "humanMessage": human_msg, "replies": [rep], "toolResult": {"tool": "gate_approve", "executed": False, "recordId": rec_id}}

            vn_date = datetime.now(VN_TZ).strftime("%Y-%m-%d")
            updated, _ = compute_stage_transition(matched_rec, "forward", feedback=f"[Duyệt qua Zalo Chat bởi {by_name}]", date_tag=vn_date)
            if cur_stg == 3:
                try:
                    await asyncio.to_thread(self.office._stage_record_at_gate2, updated, state["records"], by_name)
                except Exception:
                    pass
                if self.office.role_auth._state.get("autoAdvanceStage4To5"):
                    updated, _ = compute_stage_transition(updated, "forward", feedback="[Tự động] Xuất san-sang-dang/", date_tag=vn_date)

            updated.setdefault("history", []).append({"t": utc_now_iso(), "msg": f"{by_name} duyệt qua Chat Zalo → {STAGE_SHORT_LABELS.get(int(updated.get('stage', 0)), '')}"})
            for idx, item in enumerate(state["records"]):
                if item.get("id") == rec_id:
                    state["records"][idx] = updated
                    break
            self.office.db.save_state_dict(state)
            await self.office.broadcast("state_updated", {"id": rec_id, "stage": updated.get("stage"), "event": "chat_approve"})
            next_ai = "hanh" if updated.get("stage") == 2 else "thuy" if updated.get("stage") == 4 else "thao"
            rep = await self._emit_reply(
                state,
                clean_channel,
                next_ai,
                f"Đã nhận lệnh duyệt [{rec_id}] từ {by_name}! Hồ sơ đã chuyển sang {STAGE_SHORT_LABELS.get(int(updated.get('stage', 0)), '')}.",
                action_card=build_record_action_card(updated),
            )
            return {"ok": True, "humanMessage": human_msg, "replies": [rep], "toolResult": {"tool": "gate_approve", "executed": True, "recordId": rec_id}}

        if matched_rec and re.search(r"\b(trả sửa|làm lại|sửa lại)\b", lower_txt):
            cur_stg = int(matched_rec.get("stage") or 0)
            rec_id = str(matched_rec["id"])
            if cur_stg in (1, 3):
                if human_role != "local_console":
                    ok_perm, reason = self.office.role_auth.check_gate_permission(human_role, cur_stg, "back", "key")
                else:
                    ok_perm, reason = True, ""
                if not ok_perm:
                    rep = await self._emit_reply(state, clean_channel, "linh", reason)
                    return {"ok": True, "humanMessage": human_msg, "replies": [rep], "toolResult": {"tool": "gate_rework", "executed": False}}

                fb_note = clean_text
                vn_date = datetime.now(VN_TZ).strftime("%Y-%m-%d")
                updated, lesson_ev = compute_stage_transition(matched_rec, "back", feedback=fb_note, date_tag=vn_date)
                updated.setdefault("history", []).append({"t": utc_now_iso(), "msg": f"{by_name} trả sửa qua Chat Zalo: {fb_note[:120]}"})
                for idx, item in enumerate(state["records"]):
                    if item.get("id") == rec_id:
                        state["records"][idx] = updated
                        break
                if lesson_ev:
                    try:
                        self.office.memory.append_rule("owner", "rieng", lesson_ev["target"], lesson_ev["rule"], event_kind="qa_return_learned")
                    except Exception:
                        pass
                self.office.db.save_state_dict(state)
                await self.office.broadcast("state_updated", {"id": rec_id, "stage": updated.get("stage"), "event": "chat_rework"})
                target_ai = "minh" if updated.get("stage") == 0 else "hanh"
                rep = await self._emit_reply(
                    state,
                    clean_channel,
                    target_ai,
                    f"Đã nhận phiếu trả sửa [{rec_id}] từ {by_name}. Đội bắt tay chỉnh lại ngay theo yêu cầu.",
                    action_card=build_record_action_card(updated),
                )
                return {"ok": True, "humanMessage": human_msg, "replies": [rep], "toolResult": {"tool": "gate_rework", "executed": True, "recordId": rec_id}}

        # ------------------------------------------------------------------
        # TOOL 4: Enqueue Video Render on Master Server ("quay video HL-...", "render HL-...")
        # ------------------------------------------------------------------
        if matched_rec and re.search(r"\b(sản xuất video|sản xuất phim|quay video|quay bài|quay ngay|dựng video|render)\b", lower_txt):
            rec_id = str(matched_rec["id"])
            if human_role == "human_qa":
                rep = await self._emit_reply(state, clean_channel, "tuan", "Hàng đợi Sản xuất Video do GĐ Sản xuất Tuân, CEO hoặc CTO điều phối.")
                return {"ok": True, "humanMessage": human_msg, "replies": [rep], "toolResult": {"tool": "enqueue_render", "executed": False}}
            if int(matched_rec.get("stage") or 0) < 2 and not (is_root_architect or human_role == "human_ceo"):
                rep = await self._emit_reply(
                    state,
                    clean_channel,
                    "tuan",
                    f"Tập phim \"{str(matched_rec.get('title') or 'mới').strip()}\" đang chờ Sếp duyệt ý tưởng — duyệt xong em sẽ đưa vào sản xuất ngay nhé!",
                    action_card=build_record_action_card(matched_rec),
                )
                return {"ok": True, "humanMessage": human_msg, "replies": [rep], "toolResult": {"tool": "enqueue_render", "executed": False}}

            job = self.office._spawn_muse_worker(rec_id, allow_fallback=True, requested_by=actor_key or "producer")
            await self.office.broadcast("render_queue_updated", self.office.render_queue.get_summary())
            state = self.office.db.load_state_dict()
            refreshed = next((r for r in state["records"] if r.get("id") == rec_id), matched_rec)
            pos_txt = "đang khởi chạy ngay" if job.get("status") == "running" else f"xếp vị trí #{job.get('position', 1)}"
            rep = await self._emit_reply(
                state,
                clean_channel,
                "tuan",
                f"Đã đưa tập phim \"{str(refreshed.get('title') or matched_rec.get('title') or 'mới').strip()}\" vào hàng đợi Sản xuất Video trên Máy Chủ ({pos_txt}). Khi làm xong em sẽ gửi thẳng sang tổ kiểm duyệt nhé!",
                action_card=build_record_action_card(refreshed),
            )
            return {"ok": True, "humanMessage": human_msg, "replies": [rep], "toolResult": {"tool": "enqueue_render", "executed": True, "recordId": rec_id, "job": job}}

        # ------------------------------------------------------------------
        # TOOL 5: Create New Film Idea & 3 Hooks Directly From Chat ("lên ý tưởng ...", "tạo phim ...")
        # ------------------------------------------------------------------
        create_match = re.search(
            r"(?:lên ý tưởng|tạo ý tưởng|tạo key|tạo phim|làm phim mới|lên kịch bản mới)\s+(.+)$",
            clean_text,
            flags=re.I,
        )
        if create_match and not matched_rec:
            if human_role != "local_console":
                ok_perm, reason = self.office.role_auth.check_gate_permission(human_role, 0, "create", "key")
            else:
                ok_perm, reason = True, ""
            if not ok_perm:
                rep = await self._emit_reply(state, clean_channel, "linh", reason)
                return {"ok": True, "humanMessage": human_msg, "replies": [rep], "toolResult": {"tool": "create_film_brief", "executed": False}}

            raw_tail = create_match.group(1).strip()
            page_name = ""
            topic_text = raw_tail
            pg_split = re.split(r"\s+(?:cho\s+page|trên\s+page|kênh|page)\s+", raw_tail, maxsplit=1, flags=re.I)
            if len(pg_split) == 2:
                topic_text = pg_split[0].strip(" ,.-")
                page_name = pg_split[1].strip(" ,.-")

            if is_excluded_news_page(page_name) or is_excluded_news_page(topic_text):
                rep = await self._emit_reply(
                    state,
                    clean_channel,
                    "minh",
                    "Kênh tin tức nằm ngoài phạm vi Xưởng Phim AI 9:16 — vui lòng chọn Fanpage phim khác.",
                )
                return {"ok": True, "humanMessage": human_msg, "replies": [rep], "toolResult": {"tool": "create_film_brief", "executed": False}}

            is_us = ("van" in mentioned_ai or "khoi" in mentioned_ai) or bool(re.search(r"\b(us|mỹ|ngoại)\b", clean_text, flags=re.I))
            market = "Nước ngoài" if is_us else "Việt Nam"
            scout_sk = "van" if is_us else "minh"
            if not page_name:
                clean_pgs = [p for p in (state.get("pages") or []) if not is_excluded_news_page(p.get("name", ""))]
                matched_pg = next((p["name"] for p in clean_pgs if p.get("market") == market), None)
                page_name = matched_pg or ("US Family Drama Shorts" if is_us else "VN Phim Gia Đình")

            page_slug = self.office._ensure_film_page_structure(page_name, market)
            if not page_slug:
                rep = await self._emit_reply(state, clean_channel, scout_sk, "Tên Page không hợp lệ cho luồng Phim AI.")
                return {"ok": True, "humanMessage": human_msg, "replies": [rep], "toolResult": {"tool": "create_film_brief", "executed": False}}

            new_id = "HL-" + uuid.uuid4().hex[:6].upper()
            prefix = "Mỹ" if is_us else "Việt"
            full_title = f"{prefix} | Phim ngắn | {topic_text[:72]} | Tập 01"
            hooks_note = (
                f"Đề bài từ {by_name}: {topic_text}\n"
                f"• Hook 1 (0–3s Vật lý): Đạo cụ mấu chốt rơi/đặt mạnh ngay 0.1s mở cảnh, khóa câu hỏi lớn.\n"
                f"• Hook 2 (0–3s Lật mặt): Nhân vật chính tung bằng chứng trực diện ngay câu thoại đầu (<=14 từ).\n"
                f"• Hook 3 (0–3s Nghịch lý): Tương phản địa vị tại bối cảnh chính, giữ chân tới giây 15."
            )
            now_iso = utc_now_iso()
            new_rec = {
                "id": new_id,
                "kind": "key",
                "rev": 1,
                "stage": 1,
                "substep": 0,
                "title": full_title,
                "market": market,
                "page": page_name,
                "pageSlug": page_slug,
                "filmDuration": "full_20",
                "scriptMode": "antigravity_ai",
                "researcher": AI_PERSONA_LABELS[scout_sk],
                "producer": AI_PERSONA_LABELS["khoi" if is_us else "hanh"],
                "observed": datetime.now(VN_TZ).strftime("%Y-%m-%d"),
                "notes": hooks_note,
                "versions": [],
                "history": [
                    {"t": now_iso, "msg": f"{by_name} giao đề bài qua Chat Zalo cho {AI_PERSONA_LABELS[scout_sk]}"},
                    {"t": now_iso, "msg": f"{AI_PERSONA_LABELS[scout_sk]} hoàn tất 3 phương án Hook → trình Cổng 1 chờ duyệt"},
                ],
            }
            new_rec["aiGateReview"] = build_gate1_ai_review(new_rec, self.office.memory)
            state["records"].insert(0, new_rec)
            self.office.db.save_state_dict(state)
            await self.office.broadcast("state_updated", {"id": new_id, "stage": 1, "event": "chat_create"})

            g1_note = str((new_rec.get("aiGateReview") or {}).get("recommendation") or "")
            rep = await self._emit_reply(
                state,
                clean_channel,
                scout_sk,
                f"Em đã lập hồ sơ [{new_id}] cho kênh {page_name} kèm 3 phương án Hook mở màn và đẩy lên Cổng 1. Trợ lý AI vòng 1 nhận xét: {g1_note}",
                action_card=build_record_action_card(new_rec),
            )
            return {
                "ok": True,
                "humanMessage": human_msg,
                "replies": [rep],
                "toolResult": {"tool": "create_film_brief", "executed": True, "recordId": new_id},
            }

        # ------------------------------------------------------------------
        # TOOL 1C: Kiên Quay AI — Live Muse Accounts Check On Demand
        # ------------------------------------------------------------------
        if re.search(r"(tài khoản muse|tai khoan muse|acc muse|5 tài khoản|6 tài khoản|tình trạng muse|tinh trang muse|check muse|kiểm tra muse|kiem tra muse)", lower_txt):
            m_data = await asyncio.to_thread(self.office._read_muse_accounts_sync)
            m_msg, _ = self.office.format_kien_muse_report(m_data, trigger="manual")
            rep = await self._emit_reply(state, clean_channel, "tuan", m_msg)
            return {"ok": True, "humanMessage": human_msg, "replies": [rep], "toolResult": {"tool": "kien_muse_accounts_check", "executed": True}}

        # ------------------------------------------------------------------
        # TOOL 1B: Natural-Language Live Server & Muse Profile Check
        # ------------------------------------------------------------------
        if re.search(r"(máy chủ|may chu|hồ sơ muse|ho so muse|trình duyệt muse|đang chạy gì|tình hình xưởng|tình hình hệ thống)", lower_txt) and re.search(r"(kiểm tra|kiem tra|có đang|co dang|hoạt động|hoat dong|chạy ko|chay ko|chạy không|tình hình|xem giúp|báo cáo)", lower_txt):
            rq_sum = self.office.render_queue.get_summary()
            rec_map = {str(r.get("id") or ""): r for r in records}

            def _clean_t(rid: str) -> str:
                rr = rec_map.get(rid) or {}
                t = str(rr.get("title") or "tập phim").strip()
                return t.split("|")[-1].strip() or t

            active_jobs = [j for j in (rq_sum.get("jobs") or []) if j.get("status") in ("running", "queued")]
            running_j = next((j for j in active_jobs if j.get("status") == "running"), None)
            queued_cnt = sum(1 for j in active_jobs if j.get("status") == "queued")

            if running_j:
                r_obj = rec_map.get(str(running_j.get("recordId") or "")) or {}
                pct = int(r_obj.get("autoJobPct") or 0)
                prod_line = f"• Xưởng sản xuất: Đang chạy tập «{_clean_t(str(running_j.get('recordId') or ''))}» ({pct}%)" + (f" và có {queued_cnt} tập đang xếp hàng chờ." if queued_cnt else ".")
            elif queued_cnt:
                prod_line = f"• Xưởng sản xuất: Có {queued_cnt} tập đang xếp hàng chờ tới lượt."
            else:
                prod_line = "• Xưởng sản xuất: Hiện đang rảnh, chưa có tập nào đang chạy."

            s4_profs = []
            if hasattr(self.office, "station4_profiles"):
                try:
                    s4_profs = self.office.station4_profiles.list_payload().get("profiles") or []
                except Exception:
                    s4_profs = []
            s4_open = [p for p in s4_profs if p.get("isRunning")]
            s4_conn = [p for p in s4_profs if p.get("museConnected")]
            if s4_profs:
                open_names = ", ".join(str(p.get("pageName") or "") for p in s4_open[:3])
                muse_line = (
                    f"• Hồ sơ Muse (Trạm 4): Đã tạo {len(s4_profs)} hồ sơ ({len(s4_conn)} hồ sơ đã kết nối Muse)"
                    + (f", hiện đang mở {len(s4_open)} trình duyệt ({open_names})." if s4_open else ", hiện chưa mở cửa sổ trình duyệt nào.")
                )
            else:
                muse_line = "• Hồ sơ Muse (Trạm 4): Hiện chưa có hồ sơ nào được mở chạy."

            wait_incs = [x for x in incidents_list if x.get("status") == "awaiting_human"]
            inc_line = (
                f"\n• Lưu ý cần Sếp xem: Đang có {len(wait_incs)} việc chờ Sếp xác nhận trong Phòng Kỹ Thuật."
                if wait_incs
                else "\n• Hệ thống ổn định, không có sự cố nào bị kẹt."
            )
            status_reply = f"Dạ Sếp, em vừa kiểm tra nhanh Máy Chủ Trung Tâm — hiện máy đang hoạt động bình thường ạ:\n{prod_line}\n{muse_line}{inc_line}"
            rep = await self._emit_reply(state, clean_channel, "khang", status_reply)
            return {"ok": True, "humanMessage": human_msg, "replies": [rep], "toolResult": {"tool": "live_server_check", "executed": True}}

        # ------------------------------------------------------------------
        # DEFAULT: Conversational Exchange With 1-2 AI Personas (agy_engine + fallback)
        # ------------------------------------------------------------------
        # If an active incident exists in this channel and human asks/discusses it, bring assignedStaff (Khang/Peer) in!
        if active_inc and active_inc.get("assignedStaff") and active_inc["assignedStaff"] not in mentioned_ai:
            mentioned_ai = [active_inc["assignedStaff"], *mentioned_ai][:2]

        from core.incident_healer import _extract_clean_error_summary

        replies_out: list[dict] = []
        for sk in mentioned_ai[:2]:
            persona = AI_PERSONA_LABELS.get(sk, "Trợ lý Điều phối AI")
            role_hint = STAFF_ROLE_HINTS.get(sk, "phối hợp sản xuất phim ngắn")
            prof_fp = os.path.join(self.office.nhan_su_dir, STAFF_PROFILE_FILES.get(sk, ""))
            prof_md = open(prof_fp, "r", encoding="utf-8").read() if os.path.isfile(prof_fp) else ""
            mem_bundle = self.office.memory.build_agent_memory_prompt(
                staff_key=sk,
                page_slug_or_name=str(matched_rec.get("page") or "") if matched_rec else "",
                market=str(matched_rec.get("market") or "Việt Nam") if matched_rec else "Việt Nam",
                topic_query=clean_text,
                top_private=3,
            )
            clean_inc_cause = _extract_clean_error_summary(str(active_inc.get("rootCause") or "")) if active_inc else ""
            inc_ctx = (
                f"\nSự cố đang theo dõi: Vấn đề='{active_inc.get('problem')}'; "
                f"Nguyên nhân='{clean_inc_cause}'; Giải pháp='{active_inc.get('proposedSolution')}'."
                if active_inc
                else ""
            )
            rec_title = str((matched_rec or {}).get("title") or "").split("|")[-1].strip() if matched_rec else ""
            rec_ctx = (
                f"Đang trao đổi về tập phim «{rec_title}» ({STAGE_SHORT_LABELS.get(int(matched_rec.get('stage', 0)), '')})."
                if matched_rec
                else f"Hiện trên dây chuyền có {len(records)} tập phim."
            )
            prompt = (
                f"Sếp vừa nhắn trên nhóm chat: \"{clean_text}\"\n"
                f"{rec_ctx}{inc_ctx}\n"
                f"Quy tắc bắt buộc khi trả lời với tư cách {persona}:\n"
                f"- Gọi người nhắn là 'Sếp' (tuyệt đối không gọi bằng chức danh dài kiểu 'GĐ Công nghệ Vũ (CTO)').\n"
                f"- Nói bằng tiếng Việt đời thường, ngắn gọn 2–3 câu dễ hiểu, đi thẳng vào câu trả lời.\n"
                f"- TUYỆT ĐỐI KHÔNG viết mã nội bộ ([INC-...], [HL-...], [M-...]) hay dòng lỗi/thuật ngữ kỹ thuật ([pid=...], <gracefully close>, closed pipe, LUFS, RMS, Hard Hook, Superpowers)."
            )
            ai_ans = await self.office.agy.ask_staff(
                staff_key=sk,
                staff_profile_md=prof_md,
                memory_bundle=mem_bundle,
                task_prompt=prompt,
                ai_config=state.get("aiConfig"),
                timeout_sec=24,
            )
            if ai_ans.get("ok") and ai_ans.get("text") and ai_ans.get("engine") == "agy_cli":
                reply_txt = " ".join(str(ai_ans["text"]).strip().split())[:360]
            elif sk == "khang" and hasattr(self.office, "healer"):
                if active_inc:
                    reply_txt = (
                        f"Dạ Sếp, em đang xử lý vướng mắc này: {clean_inc_cause} "
                        f"Hướng xử lý: {active_inc.get('proposedSolution')}"
                    )
                else:
                    wait_cnt = sum(1 for x in incidents_list if x.get("status") == "awaiting_human")
                    reply_txt = (
                        f"Dạ Sếp, em đã nắm yêu cầu và đang kiểm tra trực tiếp trên Máy Chủ ạ. "
                        + (f"Hiện có {wait_cnt} mục đang chờ Sếp xác nhận trong Phòng Kỹ Thuật." if wait_cnt else "Hiện hệ thống đang chạy ổn định, không có lỗi nào bị kẹt.")
                    )
            else:
                title_prefix = f"Về tập «{rec_title}», " if rec_title else ""
                reply_txt = (
                    f"Dạ Sếp, {title_prefix}em đã tiếp nhận yêu cầu và đang phối hợp cùng tổ xử lý ngay ạ."
                )

            card_payload = build_record_action_card(matched_rec) if matched_rec else None
            rep = await self._emit_reply(state, clean_channel, sk, reply_txt, action_card=card_payload)
            replies_out.append(rep)

        return {
            "ok": True,
            "humanMessage": human_msg,
            "replies": replies_out,
            "toolResult": {"tool": "dialogue", "executed": True},
        }
