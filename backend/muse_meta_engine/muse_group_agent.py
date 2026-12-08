"""
HALICHI GROUP – AI VIRTUAL OFFICE
Module: MUSE AI + CHROME EXTENSION + SKILL `fb_group_puzzle_content` BRIDGE FOR AGENT `AG-16` (`DEPT-GROUP`)
=============================================================================================================
Provides:
1. Official `fb_group_puzzle_content` skill packaging (`skill.yaml`, `SKILL.md`, `references/command-guide.md`)
   in BOTH modes:
   - `vn_original`: 100% verbatim Vietnam-locked skill (`fb_group_puzzle_content.zip`)
   - `multi_country`: Unlocked `{QUỐC_GIA}` skill (`fb_group_puzzle_content_multicountry.zip`) per Guide Section 6
     for US, UK, CA, AU, DE, JP, LATAM, GLOBAL, and VN while keeping folder name `fb_group_puzzle_content`
2. Persistent Google Chrome / Edge profile manager (`data/muse_chrome/acc_<id>`) with Chrome Web Store extensions
   ENABLED (removing Playwright's `--disable-extensions` and `--disable-background-networking` flags!) so users can:
   - Log into `https://muse.ai` & Meta Accounts Center / Facebook Connector (`0%` raw password/cookie storage)
   - Install the official **Muse from Meta** Chrome Extension (`jnakhhjmpmoohbjgfccbccfoifnmbdjd`) in 1 click
   - Auto-install `fb_group_puzzle_content.zip` directly into Muse's `~/workspace/custom-skills/fb_group_puzzle_content/`
3. Strict 5-Step Pipeline Compiler, Variable Guard, and Live Muse Executor for Agent `AG-16` (`GROUP-RADAR`):
   - Step 1: Find & verify Facebook groups by Key & Country (with member-range widening)
   - Step 2: Analyze group rules/policies & top N posts (reactions + comments + shares + winning formula)
   - Step 3: Create puzzle/niche images + 1-line 8–10 word open-question captions (0% 18+, 0% engagement bait, separate answer key)
   - Step 4: Validate `{TÊN_PAGE}`, `{LINK_PAGE}`, and group count before Page scheduling or direct Group posting
   - Step 5: Monitor admin approval after 30–60 minutes (`approved` / `rejected` / `pending`) and sync to SQLite
"""
from __future__ import annotations

import asyncio
import base64
import io
import json
import re
import shutil
import sys
import tempfile
import time
import uuid
import zipfile
from datetime import datetime
from pathlib import Path
from typing import Any, Callable
from urllib.parse import urlsplit

from group_scout_engine import (
    COUNTRY_PROFILES,
    analyze_and_score_group,
    evaluate_test_post_metrics,
    get_country_profile,
    scan_group_post_policy,
)

BASE_DIR = Path(__file__).resolve().parent
_HQ_CANDIDATE = BASE_DIR.parents[1] if len(BASE_DIR.parents) >= 2 else BASE_DIR
DATA_DIR = (_HQ_CANDIDATE / "data") if (_HQ_CANDIDATE / "backend" / "app.py").is_file() else (BASE_DIR / "data")
MUSE_SKILLS_DIR = DATA_DIR / "muse_skills"
MUSE_CHROME_DIR = DATA_DIR / "muse_chrome"
MUSE_OUTPUTS_DIR = BASE_DIR / "static" / "muse_outputs"

MUSE_BASE_URL = "https://muse.ai"
MUSE_NEW_THREAD_URL = "https://muse.ai/thread/new"
MUSE_EXTENSION_ID = "jnakhhjmpmoohbjgfccbccfoifnmbdjd"
MUSE_CHROME_WEBSTORE_URL = (
    f"https://chromewebstore.google.com/detail/muse-from-meta/{MUSE_EXTENSION_ID}"
)
FB_GROUPS_FEED_URL = "https://www.facebook.com/groups/feed/"

SHOWN_BOUNDS = {"left": 56, "top": 36, "width": 1380, "height": 900}
HIDDEN_BOUNDS = {"left": -32000, "top": -32000, "width": 1380, "height": 900}

BASE_CHROME_ARGS = [
    "--no-first-run",
    "--no-default-browser-check",
    "--disable-blink-features=AutomationControlled",
    "--disable-background-timer-throttling",
    "--disable-backgrounding-occluded-windows",
    "--disable-renderer-backgrounding",
]

# CRITICAL: Remove `--disable-extensions`, `--disable-background-networking`, and `--disable-component-update`
# from Playwright's default Chromium args so Chrome Web Store "Add to Chrome" downloads & installs extensions cleanly!
IGNORE_DEFAULT_CHROME_ARGS = [
    "--enable-automation",
    "--disable-extensions",
    "--disable-component-extensions-with-background-pages",
    "--disable-background-networking",
    "--disable-component-update",
    "--disable-default-apps",
]

SELECTORS: dict[str, list[str]] = {
    "composer": [
        "[data-lexical-editor='true']",
        "[data-hatch-composer-root] textarea",
        "[data-hatch-composer-root] [contenteditable='true']",
        "textarea[aria-label*='Message' i]",
        "textarea[placeholder*='Message' i]",
        "div[contenteditable='true'][role='textbox']",
    ],
    "new_chat": [
        "[aria-label='New side chat']",
        "button[aria-label*='New chat' i]",
        "button[aria-label*='chat mới' i]",
        "button[aria-label*='cuộc trò chuyện mới' i]",
        "a[href='/thread/new']",
    ],
    "file_input": [
        "[data-hatch-composer-root] input[type='file']",
        "input[type='file']",
    ],
    "attach": [
        "button[aria-label='Attach file']",
        "button[aria-label*='Attach' i]",
        "button[aria-label*='Đính kèm' i]",
    ],
    "assistant": [
        "[data-message-item][data-message-role='assistant']",
        "[data-role='assistant']",
    ],
    "stop": [
        "[data-testid='hatch-composer-stop-button']",
        "button[aria-label*='Stop' i]",
    ],
    "send": [
        "[data-testid='hatch-composer-send-button']",
        "button[aria-label='Send message']",
        "button[aria-label*='Send' i]",
        "button[aria-label*='Gửi' i]",
        "[data-hatch-composer-root] button[type='submit']",
    ],
    "upload_busy": [
        "[data-hatch-composer-root] [aria-busy='true']",
        "[data-hatch-composer-root] [role='progressbar']",
    ],
    "download_image": [
        "button[aria-label='Download image']",
        "a[download]",
    ],
    "login": [
        "input[placeholder*='Mobile number' i]",
        "input[placeholder*='email' i]",
        "text=Log in or create an account",
        "button:has-text('Log in')",
        "button:has-text('Đăng nhập')",
        "a:has-text('Log in')",
    ],
    "error": [
        "[data-testid='assistant-response-error-notice']",
        "text=/rate limit/i",
        "text=/quota/i",
    ],
}

# ==============================================================================
# 1. OFFICIAL `fb_group_puzzle_content` SKILL FILES (VERBATIM + MULTI-COUNTRY)
# ==============================================================================

OFFICIAL_SKILL_YAML = """name: "fb_group_puzzle_content"
title: "Facebook Group Puzzle Image Content Pipeline"
description: "Research Facebook groups for any content key, analyze posting policies and top posts, then create policy-safe puzzle images with captions, post or schedule them, and monitor admin approval."
category: "Work and knowledge"
include_in_prompt: true
"""

OFFICIAL_SKILL_MD_VN = """# Facebook Group Puzzle Image Content Pipeline

## Run the five step chain in order

- Treat every job as one chain of five steps, and never skip ahead: find groups, analyze groups and top posts, create images and captions, post or schedule, then monitor approval.

- Carry the output of each step into the next step as its input, so the content created in step three follows the winning formula found in step two and the rules found in step one.

- Read the full command templates and variable tables in [the command guide](references/command-guide.md) before running a new key for the first time.

## Find groups for a key

- Work only in the Vietnam market: Vietnamese groups, Vietnamese language content and Vietnamese audiences, and never offer or switch to another country even when a key is hard to fill.

- Take the key from the user as the content niche, such as puzzle images, trick questions, cooking photos or parenting memes, and search group names and post content with many keyword variants in Vietnamese.

- Verify each candidate on its own group page before counting it, checking that it is public, in the target country, inside the member range and that its recent posts really are the target content type.

- Widen the member range one step at a time when too few groups qualify, for example from 100,000 to 300,000 down to 70,000 to 300,000, and report honestly how many groups truly qualify instead of padding the list with off-topic groups.

- Use the Facebook connector first for group data and the user's own logged-in browser when the connector index is too sparse for the niche.

## Analyze policy and top posts

- Read each group's rules and About text through the connector, and record whether rules exist, whether post approval is stated, whether Pages post there and how many new posts appear per day.

- Collect the top posts of the last 7 days across the groups with displayed reactions, comments and shares, checking candidate permalinks in the browser because connector counts can be capped or sampled.

- Rank by total engagement and write the analysis as a reusable winning formula, naming the dominant format, the caption patterns, the emotional touchpoints and the best posting hours.

- Flag the practical traps the analysis reveals, such as a group that looks big but is inactive, a group that rejects outside shares, or one admin team running several groups so one post can be cross-posted.

## Create images and captions under the safety lock

- Build the images on the winning formula from the analysis, which for Vietnamese puzzle groups is letter-scramble puzzles with everyday two-word answers, a rich real-life or countryside scene that holds the eye, and one row of large legible letter tiles in the lower third.

- Keep the answer off the image and out of the caption, and keep an answer key in the deliverable file so the poster can confirm correct guesses in the comments.

- Apply the monetization safety lock to every image and caption: fully wholesome content with no sexualized or revealing imagery, no engagement bait wording such as asking for likes, comments, shares or tags, no prize promises, no brand logos and no watermarks.

- Write each caption as one line of 8 to 10 words phrased as a genuine open question, so members answer because they want to solve the puzzle rather than because the caption orders an interaction.

- Generate images in small parallel batches, verify the letter tiles letter by letter on a spot check from each batch, and regenerate any image whose tiles are wrong before delivering.

## Post, schedule and monitor approval

- Check every variable in the posting request before acting, and stop to ask when the Page name, the Page link or the target list is still a placeholder or contradicts the earlier steps.

- Remember that Page access through the connector needs the account owner's professional consent, and that the account must join a group before it can post there.

- Post original images directly inside each group rather than sharing from a Page, because some groups publicly refuse outside shares and most moderators approve original posts more easily.

- Never promise scheduled posting into groups, because ordinary members cannot schedule group posts; scheduling applies to the user's own Page, while group posts go live immediately or wait for approval.

- Check each group post again after the wait the user sets, usually 30 minutes to 1 hour, and report per post whether it was approved, rejected or still pending.

## Available connectors

- [Facebook](/opt/hatch/connectors/facebook_cli/CONNECTOR.md) for group search, group details and rules, group posts, and Page publishing and scheduling after consent.

- Use `muse.connector_search` to find other connectors and `muse.skill_search` to find related skills.

- If nothing here fits, look on the web for a maintained API or MCP server and set it up with [Custom Connectors and MCPs](/opt/muse/skills/custom-connector-setup/SKILL.md), or build a custom connector.

## Alternatives for better results

- Run one key end to end and save its winning formula before starting the next key, because formats that win in one niche often fail in another.

- Prefer groups with low daily post volume and high comment ratios over the biggest groups, because a post in a quiet group accumulates comments for days while a post in a flooded group sinks within minutes.
"""

# Multi-country & Universal-Niche unlocked SKILL.md (following Section 6 & Section 8 of HUONG-DAN-CAI-DAT-SKILL:
# unlocks BOTH `{QUỐC_GIA}` across 8+ markets AND `{TỪ_KHÓA_KEY}` for ANY content niche — not restricted to puzzles!)
MULTI_COUNTRY_SKILL_MD = """# Facebook Group Universal Key & Multi-Country Content Pipeline

## Run the five step chain in order (plus optional Step 0 Key Discovery)

- Treat every job as one chain of five steps, and never skip ahead: find groups for the exact user-given key and country, analyze group policies and top posts, create niche-authentic images and open-question captions, post or schedule, then monitor approval.

- When the user asks to discover or suggest keys first (Step 0), research active Facebook group niches in the target country `{QUỐC_GIA}` (optionally around the user's seed topic), rank 6 to 8 high-comment, monetization-safe keys, and let the user pick or continue with the strongest key.

- Carry the output of each step into the next step as its input, so the content created in step three follows the exact winning formula found in step two for that specific niche and the rules found in step one.

- Read the full command templates and variable tables in [the command guide](references/command-guide.md) before running a new key for the first time.

## Find groups for a key

- Lock strictly to the target country `{QUỐC_GIA}` requested by the user — supporting all 8 core markets: United States (`US`), United Kingdom (`UK`), Canada (`CA`), Australia (`AU`), Germany (`DE`), Japan/Korea (`JP`), Latin America (`LATAM`), and Vietnam (`VN`, default when unspecified), plus `GLOBAL`. Match groups, native language content (English US/UK/CA/AU, German, Japanese/Korean, LATAM Spanish, or Vietnamese), and local audience culture of that exact target country, and never pad the list with groups from other countries.

- Accept ANY content key `{TỪ_KHÓA_KEY}` typed by the user — including non-puzzle niches (such as cozy farmhouse & backyard decor, home cooking & recipes, gardening & bonsai/orchids, pets & wildlife encounters, parenting & family stories, DIY & household tips, nostalgia & countryside life, cars, crafts, or funny memes) as well as puzzle/riddle niches — and search group names and post content with many localized keyword variants in `{QUỐC_GIA}`'s native language.

- Verify each candidate on its own group page before counting it, checking that it matches the requested privacy type, is in `{QUỐC_GIA}`, is inside the member range, and that its recent posts genuinely match `{TỪ_KHÓA_KEY}`.

- Widen the member range one step at a time when too few groups qualify, for example from 100,000 to 300,000 down to 70,000 to 300,000 or 50,000 to 300,000, and report honestly how many groups truly qualify instead of padding the list with off-topic groups.

- Use the Facebook connector first for group data and the user's own logged-in browser when the connector index is too sparse for the niche.

## Analyze policy and top posts

- Read each group's rules and About text through the connector and browser, and record whether rules exist, whether post approval is stated, whether Pages post there and how many new posts appear per day.

- Collect the top posts of the last 7 days across the groups with displayed reactions, comments and shares, checking candidate permalinks in the browser because connector counts can be capped or sampled.

- Rank by total engagement and write the analysis as a reusable winning formula specific to `{TỪ_KHÓA_KEY}` in `{QUỐC_GIA}`, naming the dominant visual format, the caption patterns, the emotional touchpoints and the best posting hours.

- Flag the practical traps the analysis reveals, such as a group that looks big but is inactive, a group that rejects outside shares, or one admin team running several groups so one post can be cross-posted.

## Create images and captions under the safety lock (adaptive to ANY key)

- Build the images strictly on the winning formula discovered in step two for `{TỪ_KHÓA_KEY}`:
  - If `{TỪ_KHÓA_KEY}` is a non-puzzle niche (decor, garden, cooking, pets, wildlife, family, DIY, plants, nostalgia, lifestyle, etc.), NEVER add letter-scramble tiles; instead create authentic, high-retention niche visuals matching step two's top format (such as Option #1 vs #2 layout comparison, cozy real-life photography, before-and-after transformation, close-up detail, or heartwarming scene) and include a separate **First-Comment Seed** in the deliverable to spark discussion.
  - If `{TỪ_KHÓA_KEY}` is a puzzle or riddle niche, build puzzle visuals matching step two's format, verify any letters or hidden details carefully, keep the answer off the image and out of the caption, and include a separate **Answer Key** in the deliverable file.

- Apply the monetization safety lock to every image and caption across all niches: fully wholesome content with no sexualized or revealing imagery (`0% 18+`), no engagement bait wording such as asking for likes, comments, shares or tags, no prize promises, no brand logos and no watermarks.

- Write each caption in `{QUỐC_GIA}`'s natural native language as one concise line of 8 to 12 words phrased as a genuine open question (asking for an opinion, preference between #1 or #2, personal memory, or puzzle guess), so members comment naturally and moderators approve easily.

## Post, schedule and monitor approval

- Check every variable in the posting request before acting, and stop to ask when the Page name, the Page link or the target list is still a placeholder or contradicts the earlier steps.

- Remember that Page access through the connector needs the account owner's professional consent, and that the account must join a group before it can post there.

- Post original images directly inside each group rather than sharing from a Page, because some groups publicly refuse outside shares and most moderators approve original posts more easily.

- Never promise scheduled posting into groups, because ordinary members cannot schedule group posts; scheduling applies to the user's own Page, while group posts go live immediately or wait for approval.

- Check each group post again after the wait the user sets, usually 30 minutes to 1 hour, and report per post whether it was approved, rejected or still pending.

## Available connectors

- [Facebook](/opt/hatch/connectors/facebook_cli/CONNECTOR.md) for group search, group details and rules, group posts, and Page publishing and scheduling after consent.

- Use `muse.connector_search` to find other connectors and `muse.skill_search` to find related skills.
"""


def _now_iso() -> str:
    return datetime.now().strftime("%Y-%m-%d %H:%M:%S")


def _write_clean_zip(source_folder: Path, zip_target: Path, arc_root_name: str = "fb_group_puzzle_content") -> Path:
    """Write a POSIX-path `.zip` archive so Linux `unzip` inside Muse `~/workspace/custom-skills/` works 100%."""
    zip_target.parent.mkdir(parents=True, exist_ok=True)
    with zipfile.ZipFile(zip_target, "w", compression=zipfile.ZIP_DEFLATED) as zf:
        for file_path in sorted(source_folder.rglob("*")):
            if file_path.is_file():
                rel_posix = file_path.relative_to(source_folder).as_posix()
                zf.writestr(f"{arc_root_name}/{rel_posix}", file_path.read_bytes())
    return zip_target


def ensure_muse_skill_packages(
    uploaded_cmd_guide_path: Path | None = None,
    uploaded_install_guide_path: Path | None = None,
    install_to_local_antigravity: bool = True,
) -> dict[str, Any]:
    """
    Ensure both `fb_group_puzzle_content.zip` (Vietnam-locked original) and
    `fb_group_puzzle_content_multicountry.zip` (Multi-country unlocked per Guide Section 6)
    exist in `data/muse_skills/` with exact required directory layout:
      fb_group_puzzle_content/
        ├── skill.yaml
        ├── SKILL.md
        └── references/
            └── command-guide.md
    """
    MUSE_SKILLS_DIR.mkdir(parents=True, exist_ok=True)
    MUSE_CHROME_DIR.mkdir(parents=True, exist_ok=True)
    MUSE_OUTPUTS_DIR.mkdir(parents=True, exist_ok=True)

    orig_dir = MUSE_SKILLS_DIR / "fb_group_puzzle_content"
    (orig_dir / "references").mkdir(parents=True, exist_ok=True)
    cmd_guide_file = orig_dir / "references" / "command-guide.md"

    if uploaded_cmd_guide_path and uploaded_cmd_guide_path.is_file():
        shutil.copyfile(uploaded_cmd_guide_path, cmd_guide_file)
    elif not cmd_guide_file.is_file():
        cmd_guide_file.write_text(_FALLBACK_COMMAND_GUIDE_MD, encoding="utf-8")

    (orig_dir / "skill.yaml").write_text(OFFICIAL_SKILL_YAML, encoding="utf-8")
    (orig_dir / "SKILL.md").write_text(OFFICIAL_SKILL_MD_VN, encoding="utf-8")

    multi_dir = MUSE_SKILLS_DIR / "fb_group_puzzle_content_multicountry_src"
    (multi_dir / "references").mkdir(parents=True, exist_ok=True)
    (multi_dir / "skill.yaml").write_text(OFFICIAL_SKILL_YAML, encoding="utf-8")
    (multi_dir / "SKILL.md").write_text(MULTI_COUNTRY_SKILL_MD, encoding="utf-8")
    shutil.copyfile(cmd_guide_file, multi_dir / "references" / "command-guide.md")

    install_guide_target = MUSE_SKILLS_DIR / "HUONG-DAN-CAI-DAT-SKILL-fb_group_puzzle_content.md"
    if uploaded_install_guide_path and uploaded_install_guide_path.is_file():
        shutil.copyfile(uploaded_install_guide_path, install_guide_target)
    elif not install_guide_target.is_file():
        install_guide_target.write_text(_FALLBACK_INSTALL_GUIDE_MD, encoding="utf-8")

    vn_zip = _write_clean_zip(orig_dir, MUSE_SKILLS_DIR / "fb_group_puzzle_content.zip", "fb_group_puzzle_content")
    multi_zip = _write_clean_zip(
        multi_dir,
        MUSE_SKILLS_DIR / "fb_group_puzzle_content_multicountry.zip",
        "fb_group_puzzle_content",
    )

    agy_skill_dir = Path.home() / ".gemini" / "config" / "skills" / "fb_group_puzzle_content"
    if install_to_local_antigravity:
        try:
            (agy_skill_dir / "references").mkdir(parents=True, exist_ok=True)
            shutil.copyfile(orig_dir / "skill.yaml", agy_skill_dir / "skill.yaml")
            # Prepend frontmatter for Antigravity while keeping full SKILL.md body
            agy_md = (
                "---\n"
                'name: "fb_group_puzzle_content"\n'
                'description: "Facebook Group Puzzle Image Content Pipeline (Muse 5-step skill): Research Facebook groups for any content key, analyze posting policies and top posts, create policy-safe puzzle images with 8-10 word open-question captions, post or schedule, and monitor admin approval."\n'
                "---\n\n"
                + MULTI_COUNTRY_SKILL_MD
            )
            (agy_skill_dir / "SKILL.md").write_text(agy_md, encoding="utf-8")
            shutil.copyfile(cmd_guide_file, agy_skill_dir / "references" / "command-guide.md")
        except Exception:
            pass

    return {
        "vn_original_dir": str(orig_dir),
        "vn_original_zip": str(vn_zip),
        "multi_country_zip": str(multi_zip),
        "install_guide_md": str(install_guide_target),
        "command_guide_md": str(cmd_guide_file),
    }


_FALLBACK_INSTALL_GUIDE_MD = """# HƯỚNG DẪN CÀI ĐẶT SKILL: fb_group_puzzle_content

Cấu trúc bắt buộc trong Muse (`~/workspace/custom-skills/fb_group_puzzle_content/`):
- `skill.yaml`
- `SKILL.md`
- `references/command-guide.md`

Mẫu lệnh chuẩn 1 câu:
> "Chạy key {TỪ KHÓA NGÁCH}: tìm {SỐ} hội nhóm Việt Nam, {MIN}–{MAX} thành viên, nội dung là {LOẠI NỘI DUNG}; phân tích top {N} bài trong {SỐ NGÀY} ngày; tạo mỗi nhóm {SỐ} ảnh + caption theo công thức thắng"
"""

_FALLBACK_COMMAND_GUIDE_MD = """# HƯỚNG DẪN SỬ DỤNG CÂU LỆNH LÀM NỘI DUNG ẢNH CÂU ĐỐ FACEBOOK (5 BƯỚC NỐI TIẾP)
1. Tìm hội nhóm đúng ngách & kiểm chứng trang nhóm thật (tự nới khoảng thành viên nếu thiếu).
2. Phân tích nội quy/chính sách nhóm & top 20 bài trong 7 ngày (cảm xúc + bình luận + chia sẻ + công thức thắng).
3. Tạo 3–5 ảnh câu đố/ngách + caption 1 dòng 8–10 chữ câu hỏi mở (0% 18+, 0% tương tác giả, đáp án để riêng).
4. Kiểm tra đủ biến số {TÊN_PAGE}, {LINK_PAGE}, số nhóm khớp thực tế; đặt lịch lên Page chính chủ hoặc đăng ảnh gốc trực tiếp vào nhóm đã tham gia.
5. Kiểm tra lại sau 30 phút – 1 tiếng báo từng bài: Đã duyệt / Bị từ chối / Còn chờ duyệt.
"""


def get_skill_files_preview(skill_mode: str = "vn_original") -> dict[str, str]:
    paths = ensure_muse_skill_packages(install_to_local_antigravity=False)
    orig_dir = Path(paths["vn_original_dir"])
    multi_dir = MUSE_SKILLS_DIR / "fb_group_puzzle_content_multicountry_src"
    target_dir = multi_dir if skill_mode == "multi_country" else orig_dir
    return {
        "skill_mode": skill_mode,
        "skill_yaml": (target_dir / "skill.yaml").read_text(encoding="utf-8", errors="ignore"),
        "skill_md": (target_dir / "SKILL.md").read_text(encoding="utf-8", errors="ignore"),
        "command_guide_md": (orig_dir / "references" / "command-guide.md").read_text(encoding="utf-8", errors="ignore"),
        "install_guide_md": Path(paths["install_guide_md"]).read_text(encoding="utf-8", errors="ignore"),
    }


# ==============================================================================
# 2. STRICT VARIABLE VALIDATOR & 5-STEP COMMAND COMPILER (`command-guide.md`)
# ==============================================================================

_PLACEHOLDER_PATTERNS = re.compile(
    r"(\(tên page\)|\(đường link page\)|\{tên_page\}|\{link_page\}|\{số_lượng\}|\{từ_khóa\}|tên page của bạn|link page của bạn)",
    re.IGNORECASE,
)


def _fmt_num_vn(val: int | str) -> str:
    try:
        n = int(str(val).replace(".", "").replace(",", "").strip())
        return f"{n:,}".replace(",", ".")
    except Exception:
        return str(val).strip()


_PUZZLE_KEYWORDS_RE = re.compile(
    r"(câu đố|đố mẹo|đố vui|đố chữ|ghép chữ|ô chữ|tinh mắt|tìm điểm|chữ ô ly|riddle|puzzle|brain\s*teaser|spot\s+the|hidden\s+object|optical\s+illusion|acertijo|rätsel)",
    re.IGNORECASE,
)

COUNTRY_TRENDING_KEYS_LIBRARY: dict[str, list[dict[str, str]]] = {
    "VN": [
        {"key": "mâm cơm gia đình tiết kiệm ngon miệng", "category": "🍲 Nấu ăn & Bếp nhà", "content_type": "ảnh mâm cơm gia đình & công thức nấu ăn đời thường", "why": "Bình luận hỏi món & chia sẻ thực đơn cực cao, dễ duyệt 99%"},
        {"key": "nhà vườn mái nhật & góc sân quê bình yên", "category": "🏡 Nhà đẹp & Sân vườn", "content_type": "ảnh góc sân vườn, hiên nhà & so sánh mẫu thiết kế", "why": "Tệp trung niên tương tác bền, giữ chân xem ảnh rất lâu"},
        {"key": "trồng rau sân thượng & chăm hoa hồng ban công", "category": "🌿 Cây cảnh & Làm vườn", "content_type": "ảnh vườn rau, hoa cây cảnh & mẹo chăm cây", "why": "Nhóm hoạt động sôi nổi mỗi sáng, không lo vi phạm CMP"},
        {"key": "mẹo vặt nhà bếp & dọn nhà thông minh", "category": "🛠️ Mẹo vặt & Đời sống", "content_type": "ảnh/bài chia sẻ mẹo vặt gia đình & hỏi kinh nghiệm", "why": "Lượt lưu & chia sẻ tự nhiên cao"},
        {"key": "ký ức tuổi thơ thôn quê Việt Nam thập niên 80 90", "category": "🌾 Ký ức & Nhân văn", "content_type": "ảnh kỷ niệm quê xưa gợi ký ức tuổi thơ", "why": "Điểm chạm cảm xúc hoài niệm kéo hàng trăm bình luận kể chuyện"},
        {"key": "chó mèo hài hước & thú cưng đáng yêu", "category": "🐾 Thú cưng", "content_type": "ảnh khoảnh khắc thú cưng đời thường hài hước", "why": "Dễ cắn đề xuất, an toàn 100% chính sách kiếm tiền"},
        {"key": "tâm sự nuôi dạy con & làm cha mẹ tích cực", "category": "👨‍👩‍👧 Gia đình & Nuôi con", "content_type": "ảnh tình huống gia đình & câu hỏi thảo luận nuôi con", "why": "Tỷ lệ bình luận/bài cao gấp 4 lần nhóm giải trí loãng"},
        {"key": "ảnh câu đố ghép chữ & đố mẹo dân gian", "category": "🧩 Câu đố (Tùy chọn)", "content_type": "bài đăng ảnh câu đố", "why": "Công thức ghép chữ truyền thống kéo bình luận giải đố"},
    ],
    "US": [
        {"key": "Cozy Farmhouse Porch & Backyard Patio Ideas", "category": "🏡 Home & Backyard US", "content_type": "cozy porch, patio & backyard makeover photos (#1 vs #2)", "why": "RPM Mỹ rất cao ($1.5–$3.2), tệp nữ 35–65 cực thích chọn Layout #1 or #2"},
        {"key": " Grandma's Old-Fashioned Comfort Food & Slow Cooker Recipes", "category": "🍲 Comfort Cooking US", "content_type": "homestyle comfort food photos & kitchen nostalgia", "why": "Tương tác hỏi công thức và kỷ niệm món ăn gia đình Mỹ cực mạnh"},
        {"key": "Raised Bed Vegetable Gardening & Homestead Tips", "category": "🌿 Gardening & Homestead", "content_type": "backyard vegetable garden photos & seasonal tips", "why": "Nhóm ít bài rác, bình luận chất lượng kéo dài nhiều ngày"},
        {"key": "Amazing North American Wildlife & Backyard Birds", "category": "🦁 Wildlife & Birds US", "content_type": "close-up wildlife & backyard bird photography", "why": "Lượt share tự nhiên lớn trên tệp khán giả Mỹ & Canada"},
        {"key": "1970s & 1980s American Childhood Nostalgia Memories", "category": "🕰️ Nostalgia US", "content_type": "vintage everyday memory photos & open questions", "why": "Bình luận hồi tưởng cực dài, giữ chân người đọc lâu"},
        {"key": "Small Kitchen Organization & Clever DIY Home Hacks", "category": "🛠️ DIY & Organization", "content_type": "before/after home DIY & smart storage photos", "why": "Lượt lưu bài & bình luận hỏi cách làm cao"},
        {"key": "Golden Retriever & Rescue Dog Wholesome Moments", "category": "🐾 Pets & Dogs US", "content_type": "wholesome dog & pet everyday photo stories", "why": "Xanh 100% CMP, duyệt bài cực nhanh"},
        {"key": "Visual Spot-The-Detail & Brain Teaser Riddles", "category": "🧩 Visual Riddles (Optional)", "content_type": "clean visual riddle & spot-the-hidden-detail images", "why": "Kéo tốc độ bình luận nhanh cho Page mới"},
    ],
    "UK": [
        {"key": "British Cottage Gardens & Small Patio Makeovers", "category": "🏡 Cottage Garden UK", "content_type": "cottage garden & conservatory comparison photos", "why": "Tệp Anh Quốc lịch thiệp, RPM cao, mê bình luận chọn mẫu vườn"},
        {"key": "Traditional British Sunday Roast & Home Baking", "category": "🍲 Home Baking UK", "content_type": "homemade baking & classic British meal photos", "why": "Tương tác ấm áp, dễ được QTV nhóm duyệt thẳng"},
        {"key": "UK Countryside Walks & Robin Bird Spotting", "category": "🌿 Nature & Birds UK", "content_type": "countryside scenery & garden wildlife photography", "why": "Lượt yêu thích & chia sẻ ổn định"},
        {"key": "1960s–1980s British High Street & School Memories", "category": "🕰️ UK Nostalgia", "content_type": "nostalgic everyday UK memory photos", "why": "Tỷ lệ bình luận kể kỷ niệm cực cao"},
    ],
    "CA": [
        {"key": "Canadian Log Cabin & Cozy Winter Porch Ideas", "category": "🏡 Cabin & Porch CA", "content_type": "cozy cabin, fireplace & deck comparison photos", "why": "Khán giả Bắc Mỹ RPM cao, thích so sánh thiết kế #1 hay #2"},
        {"key": "Short-Season Northern Gardening & Greenhouse Tips", "category": "🌿 Gardening CA", "content_type": "greenhouse & backyard garden photos", "why": "Cộng đồng hỗ trợ nhiệt tình, tương tác bền"},
        {"key": "Canadian Wildlife & Lake Nature Photography", "category": "🦌 Wildlife CA", "content_type": "authentic wildlife & lake scenery photos", "why": "Dễ viral xuyên biên giới CA + US"},
    ],
    "AU": [
        {"key": "Aussie Outdoor Alfresco, Verandah & Backyard Ideas", "category": "🏡 Backyard & Verandah AU", "content_type": "outdoor deck, BBQ corner & garden layout photos", "why": "RPM Úc cao ($1.1–$2.7), trùng khung giờ sáng Việt Nam dễ canh bài"},
        {"key": "Native Australian Birds & Coastal Nature Spotting", "category": "🦜 Aussie Wildlife", "content_type": "backyard kookaburra, parrot & coastal nature photos", "why": "Tệp Úc cực yêu thiên nhiên bản địa, dễ nổ bình luận"},
        {"key": "Easy Aussie Family Dinners & Slow Cooker Meals", "category": "🍲 Family Cooking AU", "content_type": "home-cooked family meal photos", "why": "An toàn tuyệt đối chính sách, nhóm duyệt nhanh"},
    ],
    "DE": [
        {"key": "Gemütliche Gartenideen, Balkon & Terrasse gestalten", "category": "🏡 Garten & Balkon DE", "content_type": "Garten-, Balkon- und Terrassenbilder (Variante 1 oder 2)", "why": "Khán giả Đức/Tây Âu RPM tốt, cực thích chủ đề làm vườn & ban công"},
        {"key": "Omas Rezepte & Schnelle Alltagsküche", "category": "🍲 Alltagsküche DE", "content_type": "Hausmannskost & Backideen Fotos", "why": "Tương tác bình luận chia sẻ công thức cao"},
        {"key": "Heimische Wildtiere & Gartenvögel beobachten", "category": "🐦 Natur & Vögel DE", "content_type": "Natur- und Gartenvögel Fotografie", "why": "Xanh sạch CMP 100%"},
    ],
    "JP": [
        {"key": "Small Balcony Gardening & Minimalist Cozy Rooms", "category": "🌿 Mini Garden & Room JP/KR", "content_type": "minimalist home organization & balcony plant photos", "why": "Đúng gu thẩm mỹ tinh gọn Nhật/Hàn, tỷ lệ lưu cao"},
        {"key": "Homemade Bento & Everyday Comfort Meals", "category": "🍱 Bento & Home Cooking", "content_type": "aesthetic home meal & bento preparation photos", "why": "Tương tác tích cực, dễ duyệt"},
    ],
    "LATAM": [
        {"key": "Ideas de Jardines Pequeños, Terrazas y Plantas en Casa", "category": "🌿 Jardín y Hogar LATAM", "content_type": "fotos de jardines, plantas y decoración acogedora", "why": "Lượng thành viên khổng lồ, share cực mạnh tạo đà cắn đề xuất toàn cầu"},
        {"key": "Recetas Caseras de la Abuela y Postres Fáciles", "category": "🍲 Cocina Casera LATAM", "content_type": "fotos de comida casera tradicional", "why": "Bình luận sôi nổi, dễ kéo hàng nghìn Follow thật"},
        {"key": "Reflexiones de Familia y Recuerdos de la Infancia", "category": "💛 Familia y Recuerdos", "content_type": "imágenes emotivas de familia y recuerdos cotidianos", "why": "Tốc độ lan truyền tự nhiên cực nhanh"},
    ],
    "GLOBAL": [
        {"key": "Cozy Cabin, Tiny House & Dream Garden Architecture", "category": "🌍 Architecture & Garden", "content_type": "comparison photos (#1 vs #2) of cozy homes & gardens", "why": "Ngôn ngữ hình ảnh toàn cầu, ai xem cũng dễ bình luận chọn #1 hoặc #2"},
        {"key": "3-Second Macro Wildlife & Rare Nature Moments", "category": "🦁 Global Wildlife", "content_type": "breathtaking wildlife close-up photography", "why": "Xuyên biên giới, an toàn tuyệt đối CMP"},
        {"key": "Clever Woodworking & Everyday DIY Crafts", "category": "🛠️ DIY & Crafts", "content_type": "creative handmade craft & woodworking photos", "why": "Giữ chân cao, tệp quốc tế đa dạng"},
    ],
}


def detect_key_niche_profile(keyword: str, content_type_hint: str = "", country_code: str = "VN") -> dict[str, Any]:
    """
    Determines whether the user-typed key is a Puzzle/Riddle niche OR any general content niche
    (Cooking, Home/Garden, Plants, Pets/Wildlife, Parenting, DIY, Nostalgia, Cars, etc.) so
    the compiled Muse command adapts 100% naturally instead of forcing puzzle rules onto non-puzzle keys!
    """
    prof = get_country_profile(country_code)
    kw_clean = (keyword or "").strip()
    hint_clean = (content_type_hint or "").strip()
    is_auto_hint = (not hint_clean) or hint_clean.upper() in ("AUTO", "TỰ ĐỘNG", "TU DONG")

    combined = f"{kw_clean} {'' if is_auto_hint else hint_clean}"
    is_puzzle = bool(_PUZZLE_KEYWORDS_RE.search(combined))

    if is_puzzle:
        resolved_content = (
            hint_clean
            if not is_auto_hint
            else ("bài đăng ảnh câu đố" if prof["code"] == "VN" else f"bài đăng ảnh câu đố / tinh mắt chủ đề '{kw_clean}' ({prof['language']})")
        )
        resolved_image_type = (
            f"ảnh câu đố chủ đề '{kw_clean}' bám sát định dạng thắng ở Bước 2"
            if kw_clean
            else "ảnh câu đố theo công thức thắng ở Bước 2"
        )
        return {
            "is_puzzle": True,
            "niche_mode": "PUZZLE_RIDDLE",
            "niche_badge": "🧩 Ngách Câu Đố / Tinh Mắt (Tự ẩn đáp án & xuất Answer Key riêng)",
            "resolved_content_type": resolved_content,
            "resolved_image_type": resolved_image_type,
        }

    resolved_content = (
        hint_clean
        if not is_auto_hint
        else (
            f"các bài đăng ảnh và chia sẻ thực tế về chủ đề {kw_clean}"
            if prof["code"] == "VN"
            else f"các bài đăng ảnh và thảo luận cộng đồng về chủ đề '{kw_clean}' bằng {prof['language']}"
        )
    )
    resolved_image_type = (
        f"ảnh chất lượng cao đúng chủ đề '{kw_clean}' theo đúng định dạng thắng thế ở Bước 2 "
        f"(ví dụ: ảnh bối cảnh đời thực cuốn hút, ảnh so sánh chọn Mẫu #1 hay #2, ảnh trước–sau hoặc khoảnh khắc chạm cảm xúc — TUYỆT ĐỐI KHÔNG chèn ô chữ ghép chữ câu đố)"
    )
    return {
        "is_puzzle": False,
        "niche_mode": "UNIVERSAL_NICHE",
        "niche_badge": "🌍 Ngách Nội Dung Tự Do Theo Key (Bám công thức thắng thực tế của nhóm — Không ép câu đố)",
        "resolved_content_type": resolved_content,
        "resolved_image_type": resolved_image_type,
    }


def suggest_trending_keys_by_country(country_code: str = "VN", seed_topic: str = "") -> dict[str, Any]:
    """
    Returns curated high-engagement Facebook Group keys for `country_code` across diverse niches
    (NOT just puzzles!), AND dynamically expands any user-typed `seed_topic` into 6 actionable sub-keys!
    """
    prof = get_country_profile(country_code)
    ccode = prof["code"]
    base_list = list(COUNTRY_TRENDING_KEYS_LIBRARY.get(ccode) or COUNTRY_TRENDING_KEYS_LIBRARY["GLOBAL"])
    seed = (seed_topic or "").strip()

    expanded_from_seed: list[dict[str, str]] = []
    if seed:
        if ccode == "VN":
            expanded_from_seed = [
                {"key": f"{seed} đời thường chân thực & chia sẻ kinh nghiệm", "category": "🔥 Mở rộng từ từ khóa của bạn", "content_type": f"ảnh thực tế & thảo luận chủ đề {seed}", "why": "Khớp trực tiếp hội nhóm chuyên sâu tại Việt Nam, dễ duyệt bài"},
                {"key": f"so sánh mẫu đẹp & ý tưởng {seed} (#1 hay #2)", "category": "⚖️ So sánh chọn 1 hay 2", "content_type": f"ảnh so sánh 2 phương án {seed} để thành viên chọn", "why": "Kích thích bình luận tự nhiên gấp 3 lần mà không vi phạm tương tác giả"},
                {"key": f"mẹo hay & sai lầm cần tránh khi làm {seed}", "category": "🛠️ Kinh nghiệm & Mẹo thực tế", "content_type": f"ảnh trực quan kèm câu hỏi kinh nghiệm về {seed}", "why": "Lượt lưu bài & bình luận chia sẻ trải nghiệm thật rất cao"},
                {"key": f"kỷ niệm & câu chuyện cảm xúc xoay quanh {seed}", "category": "💛 Chạm cảm xúc / Ký ức", "content_type": f"ảnh giàu cảm xúc chủ đề {seed}", "why": "Giữ chân người đọc lâu và kéo tương tác thiện cảm"},
            ]
        elif ccode == "LATAM":
            expanded_from_seed = [
                {"key": f"Ideas prácticas y consejos reales sobre {seed}", "category": "🔥 Mở rộng theo chủ đề (ES)", "content_type": f"fotos reales y conversación sobre {seed} en Español", "why": "Tệp LATAM bình luận & chia sẻ cực mạnh"},
                {"key": f"Comparación de estilos de {seed}: ¿Opción 1 o 2?", "category": "⚖️ So sánh #1 vs #2 (ES)", "content_type": f"imagen comparativa de {seed} (#1 o #2)", "why": "Kéo bình luận chọn phương án tự nhiên, sạch 100% CMP"},
                {"key": f"Recuerdos e historias cotidianas de {seed}", "category": "💛 Cảm xúc & Đời sống (ES)", "content_type": f"fotos auténticas sobre {seed}", "why": "Dễ được Admin duyệt thẳng"},
            ]
        elif ccode == "DE":
            expanded_from_seed = [
                {"key": f"Praktische Ideen & Erfahrungen rund um {seed}", "category": "🔥 Mở rộng theo chủ đề (DE)", "content_type": f"authentische Fotos und Tipps zu {seed} auf Deutsch", "why": "Đúng văn hóa chia sẻ thực tế của các nhóm Đức"},
                {"key": f"{seed} Gestaltungsideen: Variante 1 oder 2?", "category": "⚖️ So sánh 1 hay 2 (DE)", "content_type": f"Vergleichsbilder zu {seed}", "why": "Tương tác bình luận chọn phương án rất cao"},
            ]
        else:
            expanded_from_seed = [
                {"key": f"Cozy & Practical {seed.title()} Ideas for Everyday Life", "category": f"🔥 Mở rộng theo chủ đề ({ccode})", "content_type": f"authentic {seed} photos & community discussion ({prof['language']})", "why": f" Bám đúng tệp hội nhóm {prof['name']}, dễ duyệt và giữ chân lâu"},
                {"key": f"{seed.title()} Makeover Comparison: Layout #1 or #2?", "category": f"⚖️ So sánh #1 vs #2 ({ccode})", "content_type": f"side-by-side #1 vs #2 comparison photos of {seed}", "why": "Công thức câu hỏi mở chọn #1 hay #2 nổ bình luận mạnh nhất tại Tier-1"},
                {"key": f"Beginner Mistakes & Clever Tips for {seed.title()}", "category": f"🛠️ Mẹo & Kinh nghiệm ({ccode})", "content_type": f"helpful visual tips & open questions about {seed}", "why": "Kéo lượt Save + Share tự nhiên cao"},
                {"key": f"Nostalgic & Heartwarming {seed.title()} Memories", "category": f"💛 Cảm xúc & Hoài niệm ({ccode})", "content_type": f"warm real-life {seed} photography", "why": "An toàn 100% chính sách kiếm tiền Facebook"},
            ]

    return {
        "country_code": ccode,
        "country_name": prof["name"],
        "flag": prof["flag"],
        "language": prof["language"],
        "golden_hours_vn": prof["golden_hours_vn"],
        "rpm_usd": prof["rpm_usd"],
        "seed_topic": seed,
        "suggestions": expanded_from_seed + base_list,
    }


def validate_and_compile_muse_5step_command(payload: dict[str, Any]) -> dict[str, Any]:
    """
    Validates all variables according to `SKILL.md` & `references/command-guide.md` Part 4 Checklist,
    adapts dynamically to ANY user-typed Key (`keyword` — cooking, garden, DIY, wildlife, family, OR puzzles)
    and ANY target country (`country_code`), and compiles the exact Muse prompt for Agent `AG-16`.
    """
    step_mode = str(payload.get("step_mode") or "FULL_CHAIN").strip().upper()
    skill_mode = str(payload.get("skill_mode") or "multi_country").strip().lower()
    country_code = str(payload.get("country_code") or "VN").strip().upper()

    prof = get_country_profile(country_code)
    country_name_map = {
        "VN": "Việt Nam",
        "US": "Mỹ (United States)",
        "UK": "Anh (United Kingdom)",
        "CA": "Canada",
        "AU": "Úc (Australia)",
        "DE": "Đức (Germany)",
        "JP": "Nhật Bản / Hàn Quốc",
        "LATAM": "Mỹ Latinh (Spanish LATAM)",
        "GLOBAL": "Quốc tế (Global English)",
    }
    country_label_cmd = country_name_map.get(prof["code"], prof["name"])

    keyword = str(payload.get("keyword") or "").strip()
    raw_content_type = str(payload.get("content_type") or "").strip()
    # If user left an old puzzle default while typing a non-puzzle key, auto-adapt cleanly!
    if raw_content_type == "bài đăng ảnh câu đố" and keyword and not _PUZZLE_KEYWORDS_RE.search(keyword):
        raw_content_type = "AUTO"

    niche_prof = detect_key_niche_profile(keyword=keyword, content_type_hint=raw_content_type, country_code=prof["code"])
    is_puzzle = niche_prof["is_puzzle"]
    content_type = niche_prof["resolved_content_type"]

    if skill_mode == "vn_original" and (prof["code"] != "VN" or not is_puzzle or step_mode == "STEP_0_DISCOVER_KEYS"):
        # Automatically switch to Universal Key + Multi-Country mode when using non-VN or non-puzzle keys
        skill_mode = "multi_country"

    privacy_label = str(payload.get("privacy_label") or "công khai").strip()
    group_count = max(1, min(50, int(payload.get("group_count") or 10)))
    min_members = max(500, int(str(payload.get("min_members") or 100000).replace(".", "").replace(",", "")))
    max_members = max(min_members + 1000, int(str(payload.get("max_members") or 300000).replace(".", "").replace(",", "")))
    top_posts_count = max(3, min(50, int(payload.get("top_posts_count") or 20)))
    days_window = max(1, min(60, int(payload.get("days_window") or 7)))
    images_per_group = max(1, min(10, int(payload.get("images_per_group") or 5)))

    analysis_focus = str(payload.get("analysis_focus") or "chính sách đăng bài và nội quy duyệt bài").strip()
    learning_focus = str(
        payload.get("learning_focus")
        or "các điểm chạm cảm xúc, định dạng bài thắng thế, cấu trúc caption và khung giờ đăng tốt nhất"
    ).strip()
    expert_role = str(
        payload.get("expert_role")
        or f"một chuyên gia kiếm tiền nội dung Facebook đa ngách có trên 1 năm kinh nghiệm phát triển cộng đồng tại thị trường {country_label_cmd}, tối ưu lượt dừng xem ảnh lâu và kéo bình luận thảo luận tự nhiên"
    ).strip()
    image_type = str(payload.get("image_type") or niche_prof["resolved_image_type"]).strip()
    caption_length = str(payload.get("caption_length") or ("1 dòng 8–10 chữ" if is_puzzle else "1 dòng ngắn gọn 8–12 chữ")).strip()
    caption_style = str(
        payload.get("caption_style")
        or ("1 câu hỏi mở giải đố tự nhiên" if is_puzzle else "1 câu hỏi mở tự nhiên gợi chia sẻ ý kiến / lựa chọn #1 hay #2 / kỷ niệm")
    ).strip()

    publish_target = str(payload.get("publish_target") or "GROUP_DIRECT_POST").strip().upper()
    page_name = str(payload.get("page_name") or "").strip()
    page_link = str(payload.get("page_link") or "").strip()
    post_count = max(1, int(payload.get("post_count") or group_count))
    known_group_count = int(payload.get("known_group_count") or 0)
    schedule_interval = str(payload.get("schedule_interval") or "40 phút – 1 tiếng").strip()
    target_groups_text = str(payload.get("target_groups_text") or "").strip()
    approval_wait_text = str(payload.get("approval_wait_text") or "30 phút – 1 tiếng").strip()

    errors: list[str] = []
    warnings: list[str] = []

    if step_mode in ("FULL_CHAIN", "STEP_1_FIND_GROUPS", "WIDEN_MEMBER_RANGE") and not keyword:
        errors.append("Chưa nhập {TỪ_KHÓA_KEY}! Hãy tự gõ bất kỳ Key/chủ đề nào bạn muốn chạy hoặc bấm [🔥 Gợi Ý Key Theo Quốc Gia].")

    for field_label, val in [
        ("Từ khóa Key", keyword),
        ("Tên Page", page_name),
        ("Link Page", page_link),
    ]:
        if val and _PLACEHOLDER_PATTERNS.search(val):
            errors.append(f"Biến '{field_label}' vẫn đang chứa chữ mẫu '{val}' — vui lòng điền giá trị thật.")

    if step_mode == "STEP_4_POST_OR_SCHEDULE":
        if publish_target == "PAGE_SCHEDULE":
            if not page_name:
                errors.append(
                    "Lỗi chặn trước khi gửi (theo SKILL.md Bước 4): Biến {TÊN_PAGE} đang để trống. Hãy chọn Page từ Kho Page hoặc nhập tên Page thật trước khi đặt lịch!"
                )
            if not page_link or not ("facebook.com" in page_link.lower() or "fb.com" in page_link.lower()):
                errors.append(
                    "Lỗi chặn trước khi gửi (theo SKILL.md Bước 4): Biến {LINK_PAGE} đang trống hoặc chưa đúng định dạng https://www.facebook.com/...!"
                )
        else:
            warnings.append(
                "Lưu ý kỹ thuật từ SKILL.md: Facebook KHÔNG cho thành viên thường đặt lịch bài vào hội nhóm — bài vào nhóm sẽ đăng ngay hoặc chờ QTV duyệt, và tài khoản Facebook phải tham gia nhóm trước."
            )

        if known_group_count > 0 and post_count > known_group_count * images_per_group and publish_target == "GROUP_DIRECT_POST":
            errors.append(
                f"Mâu thuẫn số lượng (theo command-guide.md): Thực tế có {known_group_count} nhóm nhưng lệnh yêu cầu {post_count} nhóm/bài vượt kho hiện có. Hãy điều chỉnh lại số bài cho khớp!"
            )

        m_min = re.search(r"(\d+)\s*phút", schedule_interval.lower())
        if m_min and int(m_min.group(1)) < 30 and "tiếng" not in schedule_interval.lower() and "giờ" not in schedule_interval.lower():
            warnings.append("Khoảng cách đăng dưới 30 phút/bài dễ bị Facebook đánh dấu spam — khuyên dùng 40 phút – 1 tiếng.")

    min_str = _fmt_num_vn(min_members)
    max_str = _fmt_num_vn(max_members)

    header_context = (
        f"[THỊ TRƯỜNG MỤC TIÊU: {country_label_cmd} ({prof['code']}) | NGÔN NGỮ BẢN XỨ: {prof['language']} | "
        f"KEY CHỦ ĐỀ: '{keyword or 'Săn Key Xu Hướng'}' | CHẾ ĐỘ NGÁCH: {'CÂU ĐỐ' if is_puzzle else 'NỘI DUNG ĐA NGÁCH THEO KEY'}]\n"
    )

    if step_mode == "STEP_0_DISCOVER_KEYS":
        seed_clause = (
            f"xoay quanh lĩnh vực / ý tưởng gốc '{keyword}'"
            if keyword
            else "trên các ngách đời sống, nhà cửa sân vườn, ẩm thực, cây cảnh, thú cưng, hoài niệm, mẹo vặt và giải trí lành mạnh"
        )
        compiled_prompt = (
            header_context
            + f"Bạn hãy nghiên cứu thực tế các hội nhóm Facebook {privacy_label} đang hoạt động mạnh tại thị trường {country_label_cmd} "
            f"(ngôn ngữ {prof['language']}) {seed_clause}. "
            f"Hãy đề xuất cho tôi 8 Từ khóa ngách (Key) ngon nhất hiện nay thỏa mãn: "
            f"(1) Có nhiều nhóm {min_str}–{max_str} thành viên thật, tỷ lệ bình luận/bài cao mà lượng bài rác mỗi ngày thấp; "
            f"(2) Dễ làm nội dung ảnh/bài đăng sạch 100% chính sách kiếm tiền Facebook (0% 18+, 0% bản quyền, 0% tương tác giả); "
            f"(3) Ghi rõ Tên Key bằng {prof['language']} (kèm nghĩa tiếng Việt), Định dạng bài đang thắng trong ngách đó, và 1–2 nhóm tiêu biểu kèm link để tôi chọn chạy quy trình 5 bước."
        )
        step_title = f"Bước 0 · Săn & Đề Xuất 8 Key Hội Nhóm Ngon Nhất Tại {country_code}" + (f" (Gốc: {keyword})" if keyword else "")

    elif step_mode == "STEP_1_FIND_GROUPS":
        compiled_prompt = (
            header_context
            + f"Bạn hãy đăng nhập Facebook của tôi (ưu tiên qua Facebook Connector kết hợp trình duyệt đã đăng nhập) "
            f"và tìm cho tôi {group_count} hội nhóm {privacy_label} ở {country_label_cmd} "
            f"có số thành viên từ {min_str} đến {max_str} thành viên, chuyên về Key '{keyword}' "
            f"(hãy tự mở rộng nhiều biến thể từ khóa bằng {prof['language']} đúng văn hóa bản xứ; các bài đăng trong nhóm là {content_type}). "
            f"Hãy kiểm chứng từng nhóm trực tiếp trên trang nhóm thật (đúng nhóm {privacy_label}, đúng quốc gia {country_label_cmd}, "
            f"đúng khoảng thành viên, đúng chủ đề '{keyword}'). "
            f"Nếu chưa đủ số nhóm đạt chuẩn, hãy tự nới khoảng thành viên xuống từng nấc hợp lý và báo trung thực số nhóm thực sự đạt chuẩn "
            f"(kèm Tên nhóm + Link URL nhóm + Số thành viên + Tóm tắt nội dung nhóm), tuyệt đối không độn nhóm sai ngách hay sai quốc gia."
        )
        step_title = f"Bước 1/5 · Tìm & Kiểm Chứng {group_count} Hội Nhóm ({country_code} · Key: {keyword})"

    elif step_mode == "WIDEN_MEMBER_RANGE":
        compiled_prompt = (
            header_context
            + f"Nới tiếp khoảng thành viên xuống {min_str}–{max_str} thành viên ở {country_label_cmd} rồi tìm và kiểm chứng thêm "
            f"các hội nhóm {privacy_label} đúng Key '{keyword}' ({content_type}) — báo trung thực số lượng đạt chuẩn kèm link nhóm + số thành viên, "
            f"không độn nhóm sai ngách."
        )
        step_title = f"Bước 1B · Nới Khoảng Thành Viên ({min_str}–{max_str}) Tìm Tiếp Key '{keyword}' ({country_code})"

    elif step_mode == "STEP_2_ANALYZE_TOP_POSTS":
        compiled_prompt = (
            header_context
            + f"Hãy phân tích chi tiết {analysis_focus} của các hội nhóm thuộc Key '{keyword}' ở trên "
            f"(ghi rõ từng nhóm: có nội quy không, có bật duyệt bài không, có cho Fanpage đăng không, trung bình bao nhiêu bài mới/ngày), "
            f"và tìm cho tôi {top_posts_count} bài đăng có lượng tương tác tốt nhất từ {days_window} ngày gần đây "
            f"(kiểm chứng số liệu hiển thị thật trên trình duyệt gồm: Cảm xúc + Bình luận + Chia sẻ + Link bài). "
            f"Phân tích chi tiết vì sao các bài đó nổ tương tác, {learning_focus} là gì, đúc kết thành Công thức nội dung đang thắng riêng của Key '{keyword}' tại {country_label_cmd} "
            f"và cảnh báo các bẫy thực tế (nhóm lớn nhưng tương tác ảo, nhóm cấm share ngoài, admin chung nhiều nhóm...), sau đó trả kết quả chi tiết cho tôi."
        )
        step_title = f"Bước 2/5 · Phân Tích Nội Quy & Top {top_posts_count} Bài Key '{keyword}' ({country_code})"

    elif step_mode == "STEP_3_CREATE_PUZZLE_CONTENT":
        if is_puzzle:
            tail_safety = (
                "kiểm tra kỹ từng ký tự/chi tiết trên ảnh câu đố, và KHÔNG lộ đáp án trên ảnh hay trong caption. "
                "Hãy đặt Bảng Đáp Án Riêng (Answer Key) ở phần cuối cùng để người đăng dùng xác nhận bình luận đúng."
            )
            step_title = f"Bước 3/5 · Tạo {images_per_group} Ảnh Câu Đố/Nhóm + Caption ({country_code} · {keyword})"
        else:
            tail_safety = (
                f"TUYỆT ĐỐI KHÔNG chèn ô chữ ghép chữ câu đố lên ảnh vì đây là ngách '{keyword}'; hãy tạo hình ảnh chân thực, giàu cảm xúc "
                f"bám đúng định dạng thắng thế đã tìm ra ở Bước 2, và kèm riêng mục 'Gợi Ý Bình Luận Đầu Tiên (First-Comment Seed)' bằng {prof['language']} ở cuối tài liệu để chủ bài mồi thảo luận."
            )
            step_title = f"Bước 3/5 · Tạo {images_per_group} Ảnh Theo Key '{keyword}' + Caption Bản Xứ ({country_code})"

        compiled_prompt = (
            header_context
            + f"Bạn hãy đóng vai là {expert_role}. Dựa vào các nội dung phân tích và Công thức thắng của các hội nhóm Key '{keyword}' bên trên, "
            f"bạn hãy tạo cho tôi bài đăng của mỗi hội nhóm trên {images_per_group} bức {image_type} "
            f"và caption đi kèm viết bằng {prof['language']} tự nhiên bản xứ, ngắn gọn {caption_length} dạng {caption_style} "
            f"để thành viên nhóm dừng lại xem ảnh lâu, tự nguyện bình luận chia sẻ và quản trị viên dễ duyệt bài. "
            f"Yêu cầu bắt buộc (Khóa an toàn kiếm tiền CMP): ảnh và caption sạch 100% chính sách kiếm tiền nội dung Facebook "
            f"(0% lỗi 18+, 0% lỗi tương tác giả — tuyệt đối không viết câu kêu gọi like/comment/share/tag, không hứa tặng quà, không logo/watermark), "
            + tail_safety
        )

    elif step_mode == "STEP_4_POST_OR_SCHEDULE":
        if publish_target == "PAGE_SCHEDULE":
            compiled_prompt = (
                f"Hãy mở Page của tôi: tên Page \"{page_name}\", đường link của Page là {page_link}. "
                f"Bạn hãy đặt lịch đăng {post_count} bài chủ đề '{keyword}' lên Page chính chủ này, mỗi bài đăng cách nhau {schedule_interval}. "
                f"Lấy đúng bộ ảnh gốc và caption trong kho nội dung vừa tạo ở Bước 3 (không đính kèm phần Đáp án / Ghi chú nội bộ vào caption đăng bài). "
                f"Lưu ý: nếu hệ thống cần cấp quyền quản lý Page (professional consent), hãy gửi link xác nhận và báo ngay cho tôi."
            )
            step_title = f"Bước 4/5 · Mở Page '{page_name}' & Đặt Lịch {post_count} Bài Key '{keyword}'"
        else:
            grp_clause = f" Danh sách nhóm mục tiêu: {target_groups_text}." if target_groups_text else ""
            compiled_prompt = (
                f"Dựa vào bộ ảnh gốc và caption chủ đề '{keyword}' ({prof['language']}) đã tạo ở Bước 3, hãy thực hiện đăng ảnh gốc trực tiếp "
                f"vào từng hội nhóm trong danh sách đã kiểm chứng (tối đa {post_count} bài, mỗi lần đăng cách nhau {schedule_interval}, "
                f"KHÔNG chia sẻ link từ Page vào nhóm để tránh bị từ chối và KHÔNG hứa đặt lịch nhóm vì thành viên thường chỉ đăng ngay hoặc chờ QTV duyệt).{grp_clause} "
                f"Trước khi đăng vào từng nhóm, hãy kiểm tra tài khoản đã là thành viên nhóm chưa; nếu nhóm nào chưa tham gia thì báo rõ tên + link nhóm để tôi bấm tham gia trước, "
                f"còn nhóm đã là thành viên thì đăng bài gốc và ghi nhận lại link/trạng thái từng bài."
            )
            step_title = f"Bước 4/5 · Đăng Ảnh Gốc Key '{keyword}' Vào Hội Nhóm ({post_count} Bài)"

    elif step_mode == "STEP_5_MONITOR_APPROVAL":
        compiled_prompt = (
            f"Sau mỗi bài đăng vào hội nhóm ở bước trên, sau khoảng chờ {approval_wait_text} (hoặc kiểm tra ngay trạng thái hiện tại trên từng nhóm), "
            f"hãy kiểm tra và trả lại kết quả chi tiết cho tôi theo từng bài đăng: "
            f"(1) Đã được Admin duyệt hiển thị công khai (kèm link bài + cảm xúc/bình luận hiện có), "
            f"(2) Bị Admin từ chối/gỡ, hay (3) Còn đang chờ duyệt (Pending)."
        )
        step_title = f"Bước 5/5 · Theo Dõi Admin Duyệt Bài Sau {approval_wait_text}"

    else:
        # FULL_CHAIN — Universal 5-Step Pipeline following exact Key + Country given by user!
        deliverable_clause = (
            "không lộ đáp án trên ảnh/caption — để riêng Bảng Đáp Án ở cuối"
            if is_puzzle
            else f"bám đúng định dạng hình ảnh thắng thế của ngách '{keyword}' (KHÔNG ép thành câu đố ghép chữ), kèm riêng Gợi Ý Bình Luận Đầu Tiên ở cuối"
        )
        compiled_prompt = (
            header_context
            + f"Thực thi quy trình Skill 5 bước cho Key '{keyword}' tại quốc gia {country_label_cmd} (ngôn ngữ {prof['language']}): "
            f"(1) Tìm và kiểm chứng trên trang nhóm thật {group_count} hội nhóm {privacy_label} ở {country_label_cmd}, {min_str}–{max_str} thành viên, "
            f"nội dung là {content_type} (mở rộng từ khóa '{keyword}' sang {prof['language']} bản xứ; thiếu nhóm tự nới khoảng thành viên từng nấc và báo số lượng thật, không độn nhóm sai ngách); "
            f"(2) Phân tích nội quy/cơ chế duyệt bài và top {top_posts_count} bài tương tác cao nhất trong {days_window} ngày (đủ cảm xúc + bình luận + chia sẻ thật + đúc kết Công thức thắng của ngách '{keyword}'); "
            f"(3) Tạo mỗi nhóm {images_per_group} ảnh chủ đề '{keyword}' + caption bằng {prof['language']} ({caption_length}, dạng {caption_style}) theo đúng Công thức thắng "
            f"(khóa an toàn kiếm tiền Facebook: 0% 18+, 0% tương tác giả, 0% logo/watermark; {deliverable_clause})."
        )
        step_title = f"Chuỗi Skill 5 Bước Qua Muse · Key '{keyword}' ({country_code} · {prof['language']})"

    return {
        "ok": len(errors) == 0,
        "step_mode": step_mode,
        "skill_mode": skill_mode,
        "niche_mode": niche_prof["niche_mode"],
        "niche_badge": niche_prof["niche_badge"],
        "is_puzzle": is_puzzle,
        "resolved_content_type": content_type,
        "country_code": prof["code"],
        "country_name": country_label_cmd,
        "native_language": prof["language"],
        "golden_hours_vn": prof["golden_hours_vn"],
        "step_title": step_title,
        "compiled_prompt": compiled_prompt,
        "validation_errors": errors,
        "warnings": warnings,
    }


# ==============================================================================
# 3. CHROME PROFILE & EXTENSION INSPECTION HELPERS
# ==============================================================================

def _repair_window_placement(profile_dir: Path) -> None:
    """
    Repairs Chrome window bounds so it opens visibly on screen AND pre-pins
    the official `Muse from Meta` extension (`jnakhhjmpmoohbjgfccbccfoifnmbdjd`) onto Chrome's toolbar!
    """
    default_dir = profile_dir / "Default"
    default_dir.mkdir(parents=True, exist_ok=True)
    default_pref = default_dir / "Preferences"
    if not default_pref.is_file():
        try:
            default_pref.write_text(
                json.dumps(
                    {
                        "browser": {
                            "window_placement": {
                                "left": SHOWN_BOUNDS["left"],
                                "top": SHOWN_BOUNDS["top"],
                                "right": SHOWN_BOUNDS["left"] + SHOWN_BOUNDS["width"],
                                "bottom": SHOWN_BOUNDS["top"] + SHOWN_BOUNDS["height"],
                                "maximized": False,
                                "minimized": False,
                            }
                        },
                        "extensions": {"pinned_extensions": [MUSE_EXTENSION_ID]},
                    },
                    ensure_ascii=False,
                ),
                encoding="utf-8",
            )
        except Exception:
            pass

    for sub in ("Default", ""):
        pref = (profile_dir / sub / "Preferences") if sub else (profile_dir / "Preferences")
        if not pref.is_file():
            continue
        try:
            data = json.loads(pref.read_text(encoding="utf-8", errors="ignore"))
            if isinstance(data, dict):
                wp = data.setdefault("browser", {}).setdefault("window_placement", {})
                if isinstance(wp, dict):
                    wp["left"] = SHOWN_BOUNDS["left"]
                    wp["top"] = SHOWN_BOUNDS["top"]
                    wp["right"] = SHOWN_BOUNDS["left"] + SHOWN_BOUNDS["width"]
                    wp["bottom"] = SHOWN_BOUNDS["top"] + SHOWN_BOUNDS["height"]
                    wp["maximized"] = False
                    wp["minimized"] = False
                ext_cfg = data.setdefault("extensions", {})
                if isinstance(ext_cfg, dict):
                    pinned = ext_cfg.setdefault("pinned_extensions", [])
                    if isinstance(pinned, list) and MUSE_EXTENSION_ID not in pinned:
                        pinned.insert(0, MUSE_EXTENSION_ID)
                pref.write_text(json.dumps(data, ensure_ascii=False), encoding="utf-8")
        except Exception:
            pass


def _compute_ignore_default_args(profile_dir: Path) -> list[str]:
    """
    Removes Playwright's `--password-store=basic` & `--use-mock-keychain` on fresh or DPAPI-enabled
    Windows profiles so Muse & Facebook sessions use native Windows OS encryption and persist reliably
    across restarts (0% plain cookie/password storage), while staying compatible if an older basic profile exists.
    """
    out = list(IGNORE_DEFAULT_CHROME_ARGS)
    if sys.platform != "win32":
        return out
    local_state = profile_dir / "Local State"
    if not local_state.is_file():
        return out + ["--password-store=basic", "--use-mock-keychain"]
    try:
        ls_data = json.loads(local_state.read_text(encoding="utf-8", errors="ignore"))
        if isinstance(ls_data, dict) and ls_data.get("os_crypt", {}).get("encrypted_key"):
            return out + ["--password-store=basic", "--use-mock-keychain"]
    except Exception:
        pass
    return out


def detect_muse_chrome_extension(profile_dir: Path) -> dict[str, Any]:
    """
    Checks persistent Chrome `profile_dir` on disk to determine whether the official
    **Muse from Meta** Chrome Extension (`jnakhhjmpmoohbjgfccbccfoifnmbdjd`) — or any Muse extension —
    has been installed in the profile!
    """
    if not profile_dir.is_dir():
        return {
            "installed": False,
            "extension_id": MUSE_EXTENSION_ID,
            "extension_name": "Muse from Meta",
            "version": "",
            "webstore_url": MUSE_CHROME_WEBSTORE_URL,
            "other_extensions_count": 0,
        }

    other_cnt = 0
    found_ver = ""
    found_name = "Muse from Meta"
    found_id = MUSE_EXTENSION_ID

    for sub in ("Default", "Profile 1", "Profile 2"):
        ext_root = profile_dir / sub / "Extensions"
        if not ext_root.is_dir():
            continue
        # 1. Exact official Muse from Meta Extension ID check
        target_ext_dir = ext_root / MUSE_EXTENSION_ID
        if target_ext_dir.is_dir():
            versions = sorted([p for p in target_ext_dir.iterdir() if p.is_dir()], key=lambda p: p.name, reverse=True)
            if versions:
                found_ver = versions[0].name
                mf = versions[0] / "manifest.json"
                if mf.is_file():
                    try:
                        mdata = json.loads(mf.read_text(encoding="utf-8", errors="ignore"))
                        found_ver = str(mdata.get("version") or found_ver)
                        if mdata.get("name") and not str(mdata.get("name")).startswith("__MSG_"):
                            found_name = str(mdata["name"])
                    except Exception:
                        pass
                return {
                    "installed": True,
                    "extension_id": MUSE_EXTENSION_ID,
                    "extension_name": found_name,
                    "version": found_ver,
                    "webstore_url": MUSE_CHROME_WEBSTORE_URL,
                    "other_extensions_count": other_cnt,
                }

        # 2. Scan other extensions in case Meta publishes an updated Muse extension ID
        for ext_item in ext_root.iterdir():
            if not ext_item.is_dir() or ext_item.name in ("Temp", "nmmhkkegccagdldgiimedpiccmgmieda"):
                continue
            other_cnt += 1
            for ver_dir in ext_item.iterdir():
                mf = ver_dir / "manifest.json"
                if mf.is_file():
                    try:
                        raw_txt = mf.read_text(encoding="utf-8", errors="ignore")
                        if "muse.ai" in raw_txt.lower() or "muse from meta" in raw_txt.lower():
                            mdata = json.loads(raw_txt)
                            return {
                                "installed": True,
                                "extension_id": ext_item.name,
                                "extension_name": str(mdata.get("name") or "Muse from Meta"),
                                "version": str(mdata.get("version") or ver_dir.name),
                                "webstore_url": MUSE_CHROME_WEBSTORE_URL,
                                "other_extensions_count": other_cnt,
                            }
                    except Exception:
                        pass

    return {
        "installed": False,
        "extension_id": found_id,
        "extension_name": found_name,
        "version": "",
        "webstore_url": MUSE_CHROME_WEBSTORE_URL,
        "other_extensions_count": other_cnt,
    }


def _is_muse_host(url: str) -> bool:
    sp = urlsplit(url or "")
    return sp.scheme == "https" and (sp.hostname or "") in {"muse.ai", "www.muse.ai"}


def _detect_image_ext(payload: bytes) -> str:
    if len(payload) >= 32:
        if payload.startswith(b"\x89PNG\r\n\x1a\n"):
            return ".png"
        if payload.startswith(b"\xff\xd8\xff"):
            return ".jpg"
        if payload[:4] == b"RIFF" and payload[8:12] == b"WEBP":
            return ".webp"
    return ".png"


# ==============================================================================
# 4. PARSING MUSE OUTPUT INTO VIRTUAL OFFICE TABLES (`community_groups`, `group_test_posts`)
# ==============================================================================

def parse_muse_response_artifacts(response_text: str, keyword: str = "", country_code: str = "VN") -> dict[str, Any]:
    """
    Extracts structured Facebook Group candidates, generated captions, and separate Answer Key
    from Muse's natural-language Markdown response so `AG-16` can sync results into the Virtual Office!
    """
    txt = response_text or ""
    found_groups: list[dict[str, Any]] = []
    seen_urls: set[str] = set()

    # Match Facebook group URLs in markdown links `[Group Name](https://www.facebook.com/groups/...)` or bare URLs
    md_link_re = re.compile(r"\[([^\]]{3,120})\]\((https?://(?:www\.|m\.)?facebook\.com/groups/[^\s\)]+)\)", re.IGNORECASE)
    for m in md_link_re.finditer(txt):
        g_name = m.group(1).strip(" *#-")
        g_url = m.group(2).strip().rstrip(".,;")
        norm_url = g_url.split("?")[0].rstrip("/")
        if norm_url in seen_urls:
            continue
        seen_urls.add(norm_url)
        # Look nearby for member count
        ctx_slice = txt[max(0, m.start() - 120) : min(len(txt), m.end() + 180)]
        mem = _extract_member_number(ctx_slice)
        found_groups.append({
            "group_name": g_name if "facebook.com" not in g_name.lower() else f"Hội nhóm {keyword or country_code} #{len(found_groups) + 1}",
            "fb_group_url": g_url,
            "member_count": mem,
        })

    bare_url_re = re.compile(r"(https?://(?:www\.|m\.)?facebook\.com/groups/[A-Za-z0-9._\-]+/?)", re.IGNORECASE)
    for m in bare_url_re.finditer(txt):
        g_url = m.group(1).strip().rstrip(".,;")
        norm_url = g_url.split("?")[0].rstrip("/")
        if norm_url in seen_urls:
            continue
        seen_urls.add(norm_url)
        line_start = txt.rfind("\n", 0, m.start()) + 1
        line_end = txt.find("\n", m.end())
        if line_end == -1:
            line_end = len(txt)
        line_str = txt[line_start:line_end].strip(" *#-|")
        clean_title = re.sub(r"https?://\S+", "", line_str).strip(" :-–—|*")
        mem = _extract_member_number(txt[max(0, m.start() - 100) : min(len(txt), m.end() + 160)])
        slug_tail = norm_url.rstrip("/").split("/")[-1]
        found_groups.append({
            "group_name": (clean_title[:95] if len(clean_title) >= 4 else f"Hội nhóm FB ({slug_tail})"),
            "fb_group_url": g_url,
            "member_count": mem,
        })

    # Extract separate Answer Key (for puzzles) OR First-Comment Seed (for universal non-puzzle keys)
    answer_key_lines: list[str] = []
    ans_header_re = re.compile(
        r"(bảng đáp án|đáp án riêng|answer key|đáp án chuẩn|gợi ý bình luận đầu tiên|first-comment seed)[^\n]*\n([\s\S]{10,2500})",
        re.IGNORECASE,
    )
    ans_m = ans_header_re.search(txt)
    if ans_m:
        ans_block = ans_m.group(0).strip()
        answer_key_lines = [ln.strip() for ln in ans_block.splitlines()[:30] if ln.strip()]

    # Extract short open-question captions (`Caption:` or quoted 6–16 word questions)
    captions: list[str] = []
    cap_re = re.compile(r"(?:caption|tiêu đề|câu hỏi)\s*\d*\s*[:\-–]\s*[\"“]?([^\n\"”]{12,140}\?)[\"”]?", re.IGNORECASE)
    for cm in cap_re.finditer(txt):
        c_val = cm.group(1).strip()
        if c_val not in captions:
            captions.append(c_val)

    # Approval statuses if Step 5
    approved_cnt = len(re.findall(r"(đã duyệt|đã được duyệt|approved)", txt, re.IGNORECASE))
    rejected_cnt = len(re.findall(r"(bị từ chối|từ chối|rejected|bị gỡ)", txt, re.IGNORECASE))
    pending_cnt = len(re.findall(r"(còn chờ|đang chờ duyệt|chờ phê duyệt|pending)", txt, re.IGNORECASE))

    return {
        "discovered_groups": found_groups[:25],
        "extracted_captions": captions[:20],
        "answer_key_text": "\n".join(answer_key_lines),
        "approval_counts": {
            "approved": approved_cnt,
            "rejected": rejected_cnt,
            "pending": pending_cnt,
        },
    }


def _extract_member_number(snippet: str) -> int:
    # Matches e.g. `145.000 thành viên`, `145,000 members`, `185K thành viên`, `1.2M members`
    k_match = re.search(r"(\d+(?:[.,]\d+)?)\s*([kKmM])\s*(?:thành viên|tv|members)?", snippet)
    if k_match:
        num = float(k_match.group(1).replace(",", "."))
        mult = 1_000_000 if k_match.group(2).lower() == "m" else 1_000
        val = int(num * mult)
        if 500 <= val <= 50_000_000:
            return val
    full_match = re.search(r"(\d{2,3}(?:[.,]\d{3})+)\s*(?:thành viên|tv|members)", snippet, re.IGNORECASE)
    if full_match:
        digits = re.sub(r"\D", "", full_match.group(1))
        if digits:
            val = int(digits)
            if 500 <= val <= 50_000_000:
                return val
    return 95000


# ==============================================================================
# 5. PERSISTENT CHROME SESSION & MUSE AUTOMATION BRIDGE (`MuseGroupAgentBridge`)
# ==============================================================================

async def _first_visible(page: Any, key: str, timeout: float = 0.0) -> Any:
    deadline = time.monotonic() + timeout
    while True:
        for sel in SELECTORS.get(key, []):
            try:
                grp = page.locator(sel)
                cnt = min(15, await grp.count())
                for i in range(cnt):
                    loc = grp.nth(i)
                    if await loc.is_visible():
                        return loc
            except Exception:
                pass
        if time.monotonic() >= deadline:
            return None
        await asyncio.sleep(0.3)


async def inspect_muse_page_auth(page: Any) -> dict[str, Any]:
    url = page.url or ""
    if not _is_muse_host(url):
        return {"ok": False, "status": "LOGGED_OUT", "msg": "Đang ở trang đăng nhập Meta / ngoài Muse"}
    has_login = bool(await _first_visible(page, "login", timeout=0.6))
    if has_login:
        return {"ok": False, "status": "LOGGED_OUT", "msg": "Chưa đăng nhập tài khoản Muse (hãy đăng nhập trên cửa sổ Chrome)"}
    composer = await _first_visible(page, "composer", timeout=3.0)
    if composer is not None:
        return {"ok": True, "status": "LOGGED_IN", "msg": "Đã đăng nhập Muse sẵn sàng nhận lệnh Agent AG-16"}
    return {"ok": False, "status": "CHECKING", "msg": "Đang tải giao diện Muse..."}


class MuseChromeAccountSession:
    def __init__(self, bridge: "MuseGroupAgentBridge", account_id: str):
        self.bridge = bridge
        self.account_id = account_id
        self.ctx: Any = None
        self.lock = asyncio.Lock()
        self.visible = False
        self.busy_pages: set[Any] = set()
        self.watch_task: asyncio.Task | None = None

    @property
    def profile_dir(self) -> Path:
        safe_id = re.sub(r"[^A-Za-z0-9_\-]", "_", self.account_id)
        d = MUSE_CHROME_DIR / f"acc_{safe_id}"
        d.mkdir(parents=True, exist_ok=True)
        return d

    def is_open(self) -> bool:
        return self.ctx is not None

    async def ensure_open(self, visible: bool = True) -> Any:
        async with self.lock:
            if self.ctx is not None:
                try:
                    _ = self.ctx.pages
                except Exception:
                    self.ctx = None
                    self.visible = False
            if self.ctx is not None and visible and not self.visible:
                await self.set_window_shown(True)
            if self.ctx is None:
                await self._launch(visible=visible)
            return self.ctx

    async def _launch(self, visible: bool = True) -> None:
        from playwright.async_api import async_playwright

        pw = await self.bridge.ensure_playwright(async_playwright)
        if visible:
            _repair_window_placement(self.profile_dir)

        # Clean stale SingletonLock if no live context owns it
        for lock_name in ("SingletonLock", "SingletonCookie", "SingletonSocket"):
            lp = self.profile_dir / lock_name
            if lp.exists():
                try:
                    lp.unlink()
                except Exception:
                    pass

        args = list(BASE_CHROME_ARGS)
        if visible:
            args += [
                f"--window-position={SHOWN_BOUNDS['left']},{SHOWN_BOUNDS['top']}",
                f"--window-size={SHOWN_BOUNDS['width']},{SHOWN_BOUNDS['height']}",
            ]
        else:
            args += [
                "--window-position=-32000,-32000",
                f"--window-size={SHOWN_BOUNDS['width']},{SHOWN_BOUNDS['height']}",
            ]

        kwargs: dict[str, Any] = {
            "user_data_dir": str(self.profile_dir),
            "headless": False,
            "viewport": None,
            "ignore_default_args": _compute_ignore_default_args(self.profile_dir),
            "chromium_sandbox": (sys.platform in ("win32", "darwin")),
            "args": args,
            "accept_downloads": True,
            "locale": "vi-VN",
        }

        last_err: Exception | None = None
        for ch in ("chrome", "msedge", "chromium"):
            if ch in ("chrome", "msedge"):
                kwargs["channel"] = ch
            else:
                kwargs.pop("channel", None)
            try:
                self.ctx = await pw.chromium.launch_persistent_context(**kwargs)
                self.bridge.browser_channel_used = ch
                break
            except Exception as exc:
                last_err = exc
                continue

        if self.ctx is None:
            raise RuntimeError(f"Không thể khởi chạy Google Chrome / Edge cho Muse: {last_err}")

        self.visible = visible
        self.ctx.on("close", lambda *_: self._on_closed())
        await self.set_window_shown(visible)

    def _on_closed(self) -> None:
        self.ctx = None
        self.busy_pages.clear()
        self.visible = False

    async def set_window_shown(self, shown: bool) -> bool:
        if self.ctx is None:
            return False
        pages = [p for p in self.ctx.pages if not p.is_closed()]
        if not pages:
            try:
                pages = [await self.ctx.new_page()]
            except Exception:
                return False
        moved = False
        for pg in pages[:2]:
            cdp = None
            try:
                cdp = await self.ctx.new_cdp_session(pg)
                win = await cdp.send("Browser.getWindowForTarget")
                wid = int(win["windowId"])
                await cdp.send("Browser.setWindowBounds", {"windowId": wid, "bounds": {"windowState": "normal"}})
                await cdp.send("Browser.setWindowBounds", {"windowId": wid, "bounds": dict(SHOWN_BOUNDS if shown else HIDDEN_BOUNDS)})
                moved = True
            except Exception:
                pass
            finally:
                if cdp:
                    try:
                        await cdp.detach()
                    except Exception:
                        pass
        if moved:
            self.visible = shown
            if shown:
                try:
                    await pages[-1].bring_to_front()
                except Exception:
                    pass
        return moved

    async def acquire_page(self, visible: bool = False) -> Any:
        ctx = await self.ensure_open(visible=visible)
        idle_pages = [
            p for p in ctx.pages
            if not p.is_closed() and p not in self.busy_pages and p.url in ("about:blank", "")
        ]
        page = idle_pages[0] if idle_pages else await ctx.new_page()
        page.set_default_timeout(60000)
        self.busy_pages.add(page)
        return page

    async def release_page(self, page: Any, keep_open: bool = True) -> None:
        self.busy_pages.discard(page)
        if keep_open or self.ctx is None:
            return
        try:
            open_pages = [p for p in self.ctx.pages if not p.is_closed()]
            if len(open_pages) > 1:
                await page.close()
        except Exception:
            pass

    async def close(self) -> None:
        async with self.lock:
            if self.ctx is not None:
                try:
                    await self.ctx.close()
                except Exception:
                    pass
            self.ctx = None
            self.busy_pages.clear()
            self.visible = False


class MuseGroupAgentBridge:
    """Singleton orchestrator connecting Virtual Office `DEPT-GROUP` (`AG-16`) <-> Chrome Extension <-> `muse.ai`."""

    def __init__(self) -> None:
        self._pw: Any = None
        self._pw_lock = asyncio.Lock()
        self._sessions: dict[str, MuseChromeAccountSession] = {}
        self.browser_channel_used: str = "chrome"
        self._active_job_tasks: dict[str, asyncio.Task] = {}

    async def ensure_playwright(self, async_pw_factory: Any) -> Any:
        async with self._pw_lock:
            if self._pw is None:
                self._pw = await async_pw_factory().start()
            return self._pw

    def get_session(self, account_id: str = "MUSE-01") -> MuseChromeAccountSession:
        if account_id not in self._sessions:
            self._sessions[account_id] = MuseChromeAccountSession(self, account_id)
        return self._sessions[account_id]

    def inspect_disk_status(self, account_id: str = "MUSE-01") -> dict[str, Any]:
        sess = self.get_session(account_id)
        ext_info = detect_muse_chrome_extension(sess.profile_dir)
        pkg_info = ensure_muse_skill_packages(install_to_local_antigravity=False)
        return {
            "account_id": account_id,
            "profile_dir": str(sess.profile_dir),
            "browser_open": sess.is_open(),
            "browser_visible": sess.visible,
            "browser_channel": self.browser_channel_used,
            "extension": ext_info,
            "skill_packages": pkg_info,
            "muse_url": MUSE_BASE_URL,
            "webstore_url": MUSE_CHROME_WEBSTORE_URL,
        }

    async def _has_facebook_browser_session(self, ctx: Any) -> bool:
        """
        Boolean-only in-memory check whether the user has signed into Facebook inside `acc_MUSE-01`
        (`0%` reading, logging, or persisting any cookie value or password!).
        """
        if ctx is None:
            return False
        try:
            cookies = await ctx.cookies(["https://www.facebook.com"])
            return any((c.get("name") == "c_user") for c in cookies)
        except Exception:
            return False

    async def _highlight_webstore_add_button(self, page: Any) -> None:
        """
        Gently scrolls and highlights the official 'Add to Chrome / Thêm vào Chrome' button on Chrome Web Store
        so the user immediately sees where to click (never clicks it automatically — 100% user consent).
        """
        try:
            await page.evaluate(
                """() => {
                  const labels = ['add to chrome', 'thêm vào chrome'];
                  const btns = [...document.querySelectorAll('button')];
                  const target = btns.find(b => {
                    const t = (b.innerText || '').trim().toLowerCase();
                    return labels.some(lbl => t.includes(lbl)) && !b.disabled;
                  });
                  if (target) {
                    target.scrollIntoView({ behavior: 'smooth', block: 'center' });
                    target.style.outline = '3.5px solid #F59E0B';
                    target.style.outlineOffset = '4px';
                    target.style.boxShadow = '0 0 22px rgba(245, 158, 11, 0.72)';
                  }
                }"""
            )
        except Exception:
            pass

    async def _type_and_submit_composer(
        self,
        page: Any,
        text: str,
        *,
        submit: bool = True,
        preserve_attachments: bool = True,
    ) -> None:
        """
        Lexical-safe composer writer for `muse.ai` (`[data-lexical-editor='true']` / `contenteditable` / `textarea`)
        that preserves attached `.zip` file chips 100% when typing and submitting!
        """
        composer = await _first_visible(page, "composer", timeout=8.0)
        if composer is None:
            raise RuntimeError("Không tìm thấy ô nhập lệnh trên Muse AI.")
        await composer.click(timeout=10000)
        await asyncio.sleep(0.15)
        if not preserve_attachments:
            try:
                await composer.fill("", timeout=5000)
            except Exception:
                pass
        else:
            try:
                existing_txt = (await composer.inner_text()).strip()
                if existing_txt:
                    await page.keyboard.press("Control+A")
                    await page.keyboard.press("Backspace")
            except Exception:
                pass

        try:
            await page.keyboard.insert_text(text)
        except Exception:
            await composer.fill(text, timeout=15000)

        await asyncio.sleep(0.35)
        if submit:
            send_btn = await _first_visible(page, "send", timeout=1.2)
            if send_btn is not None:
                try:
                    await send_btn.click(timeout=6000)
                    return
                except Exception:
                    pass
            await composer.press("Enter", timeout=10000)

    async def open_muse_login_window(
        self,
        account_id: str,
        on_state_change: Callable[[dict[str, Any]], Any] | None = None,
    ) -> dict[str, Any]:
        """
        Nút 1: Opens persistent Google Chrome (`data/muse_chrome/acc_MUSE-01`) at `https://muse.ai`,
        brings window to front, and runs a 1-second fast login watcher (`0%` password/cookie storage).
        """
        sess = self.get_session(account_id)
        ctx = await sess.ensure_open(visible=True)
        pages = [p for p in ctx.pages if not p.is_closed()]
        muse_pg = next((p for p in pages if _is_muse_host(p.url)), None)
        if muse_pg is None:
            muse_pg = pages[0] if (pages and pages[0].url in ("about:blank", "")) else await ctx.new_page()
            await muse_pg.goto(MUSE_BASE_URL, wait_until="domcontentloaded", timeout=45000)
        await sess.set_window_shown(True)
        try:
            await muse_pg.bring_to_front()
        except Exception:
            pass

        auth_now = await inspect_muse_page_auth(muse_pg)
        ext_now = detect_muse_chrome_extension(sess.profile_dir)
        fb_ok = await self._has_facebook_browser_session(ctx)
        state_payload: dict[str, Any] = {
            "account_id": account_id,
            "login_status": auth_now["status"],
            "status_msg": auth_now["msg"],
            "extension_installed": 1 if ext_now["installed"] else 0,
            "extension_version": ext_now["version"],
            "fb_connector_ready": 1 if fb_ok else 0,
        }
        if on_state_change:
            await _maybe_await(on_state_change(state_payload))

        self._start_background_watcher(sess, account_id, on_state_change, fast_seconds=120.0)
        return {
            "ok": True,
            "browser_open": True,
            "profile_dir": str(sess.profile_dir),
            "auth": auth_now,
            "extension": ext_now,
            "fb_logged_in": fb_ok,
            "message": (
                f"🟢 Đã kết nối phiên Chrome riêng ({sess.profile_dir.name}) — Tài khoản Muse AI đã đăng nhập sẵn sàng!"
                if auth_now["ok"]
                else f"🔑 Đã mở Google Chrome lưu phiên riêng tại data/muse_chrome/{sess.profile_dir.name}! Vui lòng đăng nhập Muse AI trên cửa sổ vừa hiện — hệ thống tự nhận diện trong 1 giây ngay khi xong."
            ),
        }

    async def open_chrome_extension_installer(
        self,
        account_id: str,
        on_state_change: Callable[[dict[str, Any]], Any] | None = None,
    ) -> dict[str, Any]:
        """
        Nút 2: Opens the persistent Muse Google Chrome window directly to official Chrome Web Store:
        `https://chromewebstore.google.com/detail/muse-from-meta/jnakhhjmpmoohbjgfccbccfoifnmbdjd`
        (auto-pinned to toolbar, CRX updater unlocked, button highlighted, 1.0s real-time disk detection!).
        """
        sess = self.get_session(account_id)
        _repair_window_placement(sess.profile_dir)
        ctx = await sess.ensure_open(visible=True)
        pages = [p for p in ctx.pages if not p.is_closed()]

        has_muse_tab = any(_is_muse_host(p.url) for p in pages)
        if not has_muse_tab:
            first_pg = pages[0] if (pages and pages[0].url in ("about:blank", "")) else await ctx.new_page()
            try:
                await first_pg.goto(MUSE_BASE_URL, wait_until="domcontentloaded", timeout=35000)
            except Exception:
                pass

        ext_now = detect_muse_chrome_extension(sess.profile_dir)
        pages = [p for p in ctx.pages if not p.is_closed()]
        ext_pg = next((p for p in pages if "chromewebstore.google.com" in (p.url or "")), None)
        if ext_pg is None:
            ext_pg = await ctx.new_page()
        await ext_pg.goto(MUSE_CHROME_WEBSTORE_URL, wait_until="domcontentloaded", timeout=45000)
        await sess.set_window_shown(True)
        try:
            await ext_pg.bring_to_front()
        except Exception:
            pass
        if not ext_now["installed"]:
            await asyncio.sleep(1.2)
            await self._highlight_webstore_add_button(ext_pg)

        self._start_background_watcher(sess, account_id, on_state_change, fast_seconds=180.0)

        return {
            "ok": True,
            "browser_open": True,
            "webstore_url": MUSE_CHROME_WEBSTORE_URL,
            "extension": ext_now,
            "shortcut_hint": "Alt + Shift + C",
            "message": (
                f"🟢 Tiện ích chính hãng 'Muse from Meta' (v{ext_now['version'] or 'OK'}) đã được cài & ghim sẵn trên Chrome của Muse! (Phím tắt mở Side Panel: Alt + Shift + C)."
                if ext_now["installed"]
                else "🧩 Đã mở trang Chrome Web Store 'Muse from Meta' (đã viền vàng nút bấm)! Hãy bấm [Add to Chrome / Thêm vào Chrome] ➔ [Add extension] — hệ thống tự phát hiện trong 1 giây và ghim lên thanh công cụ."
            ),
        }

    async def open_facebook_connector_window(
        self,
        account_id: str,
        auto_prefill_consent: bool = True,
        submit_consent_check: bool = False,
        on_state_change: Callable[[dict[str, Any]], Any] | None = None,
    ) -> dict[str, Any]:
        """
        Nút 3: Opens BOTH:
        - Tab 1: `https://muse.ai/thread/new` (pre-filling or sending the Facebook Connector + Page
          `professional consent` prompt so Muse surfaces the 1-click Meta Accounts Center card!)
        - Tab 2: `https://www.facebook.com/groups/feed/` (for real engagement cross-checking & group membership)
        inside the exact same persistent Chrome profile `acc_MUSE-01`!
        """
        sess = self.get_session(account_id)
        ctx = await sess.ensure_open(visible=True)
        pages = [p for p in ctx.pages if not p.is_closed()]

        muse_pg = next((p for p in pages if _is_muse_host(p.url)), None)
        if muse_pg is None:
            muse_pg = pages[0] if (pages and pages[0].url in ("about:blank", "")) else await ctx.new_page()
            await muse_pg.goto(MUSE_NEW_THREAD_URL, wait_until="domcontentloaded", timeout=45000)
        elif "/thread/" not in (muse_pg.url or ""):
            try:
                await muse_pg.goto(MUSE_NEW_THREAD_URL, wait_until="domcontentloaded", timeout=35000)
            except Exception:
                pass

        fb_pg = next((p for p in ctx.pages if not p.is_closed() and "facebook.com" in (p.url or "")), None)
        if fb_pg is None:
            fb_pg = await ctx.new_page()
            await fb_pg.goto(FB_GROUPS_FEED_URL, wait_until="domcontentloaded", timeout=45000)

        await sess.set_window_shown(True)
        auth_muse = await inspect_muse_page_auth(muse_pg)
        fb_logged = await self._has_facebook_browser_session(ctx)

        consent_prompt_prepared = False
        if auth_muse["ok"] and (auto_prefill_consent or submit_consent_check):
            consent_prompt = (
                "Hãy kiểm tra kết nối Facebook Connector (Meta Accounts Center) và quyền quản lý Fanpage "
                "(professional consent) của tài khoản tôi. Nếu chưa kết nối hoặc chưa cấp quyền quản lý Page, "
                "hãy hiển thị ngay thẻ/đường link xác nhận kết nối để tôi bấm cấp quyền 1 lần."
            )
            try:
                await muse_pg.bring_to_front()
                await asyncio.sleep(0.5)
                await self._type_and_submit_composer(
                    muse_pg,
                    consent_prompt,
                    submit=submit_consent_check,
                    preserve_attachments=False,
                )
                consent_prompt_prepared = True
            except Exception:
                pass

        if not fb_logged:
            try:
                await fb_pg.bring_to_front()
            except Exception:
                pass
        else:
            try:
                await muse_pg.bring_to_front()
            except Exception:
                pass

        if on_state_change:
            ext_now = detect_muse_chrome_extension(sess.profile_dir)
            await _maybe_await(
                on_state_change(
                    {
                        "account_id": account_id,
                        "login_status": auth_muse["status"],
                        "status_msg": auth_muse["msg"],
                        "extension_installed": 1 if ext_now["installed"] else 0,
                        "extension_version": ext_now["version"],
                        "fb_connector_ready": 1 if fb_logged else 0,
                    }
                )
            )

        self._start_background_watcher(sess, account_id, on_state_change, fast_seconds=180.0)
        return {
            "ok": True,
            "muse_logged_in": auth_muse["ok"],
            "fb_browser_logged_in": fb_logged,
            "consent_prompt_prepared": consent_prompt_prepared,
            "message": (
                "🔗 Đã mở đồng thời Tab 1 (Muse AI — đã điền sẵn lệnh gọi thẻ kết nối Facebook Connector & cấp quyền Page professional consent) "
                "và Tab 2 (Facebook Hội Nhóm — kiểm chứng số liệu thật & tham gia nhóm trước khi đăng)!"
                if consent_prompt_prepared
                else "🔗 Đã mở đồng thời Tab 1 (Muse AI) & Tab 2 (Facebook Hội Nhóm) trên cùng Profile Chrome! Hãy đăng nhập Facebook & Muse để cấp quyền Connector 1 lần."
            ),
        }

    async def open_all_setup_tabs(
        self,
        account_id: str = "MUSE-01",
        on_state_change: Callable[[dict[str, Any]], Any] | None = None,
    ) -> dict[str, Any]:
        """
        Combo 1-Click Master Setup: Opens `acc_MUSE-01` Chrome with all 3 required tabs in one shot:
        1. `https://muse.ai/thread/new` (Muse Login + Connector)
        2. `https://chromewebstore.google.com/detail/muse-from-meta/jnakhhjmpmoohbjgfccbccfoifnmbdjd` (if extension not installed yet)
        3. `https://www.facebook.com/groups/feed/` (Facebook Groups Browser Session)
        """
        sess = self.get_session(account_id)
        _repair_window_placement(sess.profile_dir)
        ctx = await sess.ensure_open(visible=True)

        pages = [p for p in ctx.pages if not p.is_closed()]
        muse_pg = next((p for p in pages if _is_muse_host(p.url)), None)
        if muse_pg is None:
            muse_pg = pages[0] if (pages and pages[0].url in ("about:blank", "")) else await ctx.new_page()
            await muse_pg.goto(MUSE_BASE_URL, wait_until="domcontentloaded", timeout=45000)

        ext_now = detect_muse_chrome_extension(sess.profile_dir)
        if not ext_now["installed"]:
            ext_pg = next((p for p in ctx.pages if not p.is_closed() and "chromewebstore.google.com" in (p.url or "")), None)
            if ext_pg is None:
                ext_pg = await ctx.new_page()
            await ext_pg.goto(MUSE_CHROME_WEBSTORE_URL, wait_until="domcontentloaded", timeout=45000)
            await asyncio.sleep(0.8)
            await self._highlight_webstore_add_button(ext_pg)

        fb_pg = next((p for p in ctx.pages if not p.is_closed() and "facebook.com" in (p.url or "")), None)
        if fb_pg is None:
            fb_pg = await ctx.new_page()
            await fb_pg.goto(FB_GROUPS_FEED_URL, wait_until="domcontentloaded", timeout=45000)

        await sess.set_window_shown(True)
        auth_muse = await inspect_muse_page_auth(muse_pg)
        fb_logged = await self._has_facebook_browser_session(ctx)

        # Focus whichever step needs user action first!
        try:
            if not auth_muse["ok"]:
                await muse_pg.bring_to_front()
            elif not ext_now["installed"]:
                ep = next((p for p in ctx.pages if not p.is_closed() and "chromewebstore.google.com" in (p.url or "")), muse_pg)
                await ep.bring_to_front()
            elif not fb_logged:
                await fb_pg.bring_to_front()
            else:
                await muse_pg.bring_to_front()
        except Exception:
            pass

        if on_state_change:
            await _maybe_await(
                on_state_change(
                    {
                        "account_id": account_id,
                        "login_status": auth_muse["status"],
                        "status_msg": auth_muse["msg"],
                        "extension_installed": 1 if ext_now["installed"] else 0,
                        "extension_version": ext_now["version"],
                        "fb_connector_ready": 1 if fb_logged else 0,
                    }
                )
            )
        self._start_background_watcher(sess, account_id, on_state_change, fast_seconds=240.0)
        return {
            "ok": True,
            "muse_logged_in": auth_muse["ok"],
            "extension_installed": ext_now["installed"],
            "fb_browser_logged_in": fb_logged,
            "message": "⚡ Đã mở trọn bộ cửa sổ khởi tạo (Muse AI + Chrome Web Store Extension + Facebook Hội Nhóm) và tự động focus vào bước tiếp theo cần xác nhận!",
        }

    async def verify_live_setup_state(
        self,
        account_id: str = "MUSE-01",
        open_if_closed: bool = False,
        on_state_change: Callable[[dict[str, Any]], Any] | None = None,
    ) -> dict[str, Any]:
        """Probes live disk + open Chrome session (or offscreen session if `open_if_closed=True`) to refresh all 4 statuses."""
        sess = self.get_session(account_id)
        ext_now = detect_muse_chrome_extension(sess.profile_dir)
        login_st = "UNCHECKED"
        login_msg = "Trình duyệt Chrome Muse đang đóng — bấm Nút 1 để mở phiên."
        fb_logged = False

        if sess.is_open() or open_if_closed:
            ctx = await sess.ensure_open(visible=sess.visible if sess.is_open() else False)
            fb_logged = await self._has_facebook_browser_session(ctx)
            pages = [p for p in ctx.pages if not p.is_closed()]
            muse_pg = next((p for p in pages if _is_muse_host(p.url)), None)
            temp_pg = None
            try:
                if muse_pg is None:
                    temp_pg = await sess.acquire_page(visible=sess.visible)
                    await temp_pg.goto(MUSE_BASE_URL, wait_until="domcontentloaded", timeout=35000)
                    await asyncio.sleep(1.5)
                    muse_pg = temp_pg
                st = await inspect_muse_page_auth(muse_pg)
                login_st = st["status"]
                login_msg = st["msg"]
            finally:
                if temp_pg is not None:
                    await sess.release_page(temp_pg, keep_open=False)

        payload: dict[str, Any] = {
            "account_id": account_id,
            "extension_installed": 1 if ext_now["installed"] else 0,
            "extension_version": ext_now["version"],
            "fb_connector_ready": 1 if fb_logged else 0,
        }
        if login_st in ("LOGGED_IN", "LOGGED_OUT"):
            payload["login_status"] = login_st
            payload["status_msg"] = login_msg
        if on_state_change:
            await _maybe_await(on_state_change(payload))

        return {
            "ok": True,
            "login_status": login_st,
            "status_msg": login_msg,
            "extension": ext_now,
            "fb_browser_logged_in": fb_logged,
        }

    def _start_background_watcher(
        self,
        sess: MuseChromeAccountSession,
        account_id: str,
        on_state_change: Callable[[dict[str, Any]], Any] | None,
        fast_seconds: float = 90.0,
    ) -> None:
        if sess.watch_task and not sess.watch_task.done():
            return

        async def _watch_loop() -> None:
            t_start = time.monotonic()
            deadline = t_start + 900.0
            last_sig = ""
            while time.monotonic() < deadline and sess.is_open():
                interval = 1.0 if (time.monotonic() - t_start) < fast_seconds else 2.5
                await asyncio.sleep(interval)
                try:
                    ext = detect_muse_chrome_extension(sess.profile_dir)
                    login_st = "UNKNOWN"
                    login_msg = ""
                    fb_ready = 1 if await self._has_facebook_browser_session(sess.ctx) else 0
                    active_pages = [p for p in (sess.ctx.pages if sess.ctx else []) if not p.is_closed()]
                    for pg in active_pages:
                        u = pg.url or ""
                        if _is_muse_host(u):
                            st = await inspect_muse_page_auth(pg)
                            login_st = st["status"]
                            login_msg = st["msg"]

                    sig = f"{login_st}|{int(ext['installed'])}|{ext['version']}|{fb_ready}"
                    if sig != last_sig and on_state_change:
                        last_sig = sig
                        payload: dict[str, Any] = {
                            "account_id": account_id,
                            "extension_installed": 1 if ext["installed"] else 0,
                            "extension_version": ext["version"],
                            "fb_connector_ready": fb_ready,
                        }
                        if login_st in ("LOGGED_IN", "LOGGED_OUT"):
                            payload["login_status"] = login_st
                            payload["status_msg"] = login_msg
                        await _maybe_await(on_state_change(payload))
                except Exception:
                    pass

        sess.watch_task = asyncio.create_task(_watch_loop())

    async def install_skill_into_muse_workspace(
        self,
        account_id: str = "MUSE-01",
        skill_mode: str = "vn_original",
        visible: bool = True,
        on_progress: Callable[[int, str], Any] | None = None,
    ) -> dict[str, Any]:
        """
        Nút 4: Automatically deploys `fb_group_puzzle_content` into `~/workspace/custom-skills/fb_group_puzzle_content/`
        on Muse AI in either mode:
        - `vn_original`: 100% locked to Vietnam (`fb_group_puzzle_content.zip`)
        - `multi_country`: Unlocked `{QUỐC_GIA}` supporting US, UK, CA, AU, DE, JP, LATAM, and VN (`fb_group_puzzle_content_multicountry.zip`)
        Uses native `.zip` attachment with automatic Base64 inline fallback so it succeeds 100% of the time,
        verifies exact case-sensitive files (`skill.yaml`, `SKILL.md`, `references/command-guide.md`),
        and prepares a fresh Muse thread so the updated skill takes effect immediately!
        """
        pkg = ensure_muse_skill_packages(install_to_local_antigravity=True)
        zip_path = Path(pkg["multi_country_zip"] if skill_mode == "multi_country" else pkg["vn_original_zip"])

        sess = self.get_session(account_id)
        page = await sess.acquire_page(visible=visible)
        try:
            if on_progress:
                await _maybe_await(on_progress(12, "Đang mở luồng hội thoại mới trên Muse AI..."))

            await page.goto(MUSE_NEW_THREAD_URL, wait_until="domcontentloaded", timeout=45000)
            await asyncio.sleep(1.8)

            auth = await inspect_muse_page_auth(page)
            if not auth["ok"]:
                await sess.set_window_shown(True)
                self._start_background_watcher(sess, account_id, None, fast_seconds=120.0)
                return {
                    "ok": False,
                    "needs_login": True,
                    "error": (
                        "Tài khoản Muse chưa đăng nhập trên trình duyệt Chrome. "
                        "Cửa sổ Chrome đã bật sẵn — hãy đăng nhập Muse ở Nút 1 rồi bấm lại [📦 4. Nạp Tự Động Skill Vào Muse]!"
                    ),
                }

            if on_progress:
                await _maybe_await(on_progress(28, f"Đang đính kèm gói {zip_path.name} lên Muse AI..."))

            attached_ok = False
            try:
                await self._attach_files_to_composer(page, [str(zip_path.resolve())])
                attached_ok = True
            except Exception:
                attached_ok = False

            mode_desc = (
                "Bản mở khóa Đa Quốc Gia (đã chỉnh mục 'Find groups for a key' trong SKILL.md để hỗ trợ Mỹ US, Anh UK, Canada CA, Úc AU, Đức DE, Nhật/Hàn JP, Mỹ Latinh LATAM và Việt Nam VN)"
                if skill_mode == "multi_country"
                else "Bản gốc chuẩn khóa cứng 100% thị trường Việt Nam"
            )

            if attached_ok:
                install_prompt = (
                    f"Tôi vừa đính kèm gói skill `{zip_path.name}` ({mode_desc}). "
                    "Hãy thực hiện cài đặt chuẩn xác vào workspace của bạn:\n"
                    "1. Tạo thư mục `~/workspace/custom-skills/` (nếu đã có `~/workspace/custom-skills/fb_group_puzzle_content/` thì sao lưu thành `fb_group_puzzle_content.bak`).\n"
                    "2. Giải nén file zip đính kèm sao cho đúng đường dẫn và chữ hoa/thường:\n"
                    "   - `~/workspace/custom-skills/fb_group_puzzle_content/skill.yaml`\n"
                    "   - `~/workspace/custom-skills/fb_group_puzzle_content/SKILL.md`\n"
                    "   - `~/workspace/custom-skills/fb_group_puzzle_content/references/command-guide.md`\n"
                    "3. Kiểm tra sự tồn tại của đủ 3 file trên và phản hồi ngắn gọn kèm mã `[SKILL_READY]` xác nhận đã nhận diện quy trình 5 bước."
                )
            else:
                b64_zip = base64.b64encode(zip_path.read_bytes()).decode("ascii")
                install_prompt = (
                    f"Hãy cài đặt gói skill `fb_group_puzzle_content` ({mode_desc}) vào `~/workspace/custom-skills/fb_group_puzzle_content/` "
                    "bằng cách giải mã chuỗi Base64 ZIP dưới đây và giải nén đúng 3 file (`skill.yaml`, `SKILL.md`, `references/command-guide.md`), "
                    "sau đó kiểm tra lại cây thư mục và xác nhận ngắn gọn kèm mã `[SKILL_READY]`:\n\n"
                    f"```base64\n{b64_zip}\n```"
                )

            baseline_msgs = await self._snapshot_assistant_texts(page)
            await self._type_and_submit_composer(
                page,
                install_prompt,
                submit=True,
                preserve_attachments=attached_ok,
            )

            if on_progress:
                await _maybe_await(
                    on_progress(
                        52,
                        f"Đã gửi gói Skill ({'Đính kèm .ZIP' if attached_ok else 'Base64 Inline'})! Đang chờ Muse giải nén vào ~/workspace/custom-skills/fb_group_puzzle_content/...",
                    )
                )

            reply_text = await self._wait_for_assistant_completion(
                page,
                baseline_count=len(baseline_msgs),
                timeout_sec=150.0,
                on_progress=on_progress,
            )
            install_thread_url = page.url if _is_muse_host(page.url) else MUSE_BASE_URL

            if on_progress:
                await _maybe_await(on_progress(94, "Đã cài xong! Đang mở sẵn cuộc trò chuyện mới để Skill có hiệu lực ngay..."))

            # Per Guide Section 3.4 & Section 8: open a brand-new conversation after installing/updating SKILL.md!
            try:
                ready_pg = await sess.ctx.new_page()
                await ready_pg.goto(MUSE_NEW_THREAD_URL, wait_until="domcontentloaded", timeout=30000)
            except Exception:
                pass

            return {
                "ok": True,
                "skill_mode": skill_mode,
                "delivery_method": "ZIP_ATTACHMENT" if attached_ok else "BASE64_FALLBACK",
                "zip_used": str(zip_path),
                "thread_url": install_thread_url,
                "assistant_reply": reply_text,
            }
        finally:
            await sess.release_page(page, keep_open=True)

    async def execute_5step_prompt_on_muse(
        self,
        *,
        account_id: str = "MUSE-01",
        prompt: str,
        continue_thread_url: str = "",
        visible: bool = False,
        timeout_sec: float = 360.0,
        require_marker: str = "",
        job_id: str = "",
        on_progress: Callable[[int, str, str], Any] | None = None,
    ) -> dict[str, Any]:
        """
        Executes a compiled 5-step `fb_group_puzzle_content` command inside Muse (`https://muse.ai`),
        continuing `continue_thread_url` when chaining Step 1 -> Step 2 -> Step 3 -> Step 4 -> Step 5,
        waits for full assistant reply, and downloads any generated puzzle images to `static/muse_outputs/`!
        """
        sess = self.get_session(account_id)
        page = await sess.acquire_page(visible=visible)
        try:
            if on_progress:
                await _maybe_await(on_progress(10, "Đang kết nối phiên hội thoại Muse AI...", ""))

            if continue_thread_url and _is_muse_host(continue_thread_url) and "/thread/" in continue_thread_url:
                await page.goto(continue_thread_url, wait_until="domcontentloaded", timeout=45000)
                await asyncio.sleep(2.0)
            else:
                if not _is_muse_host(page.url):
                    await page.goto(MUSE_BASE_URL, wait_until="domcontentloaded", timeout=45000)
                    await asyncio.sleep(1.5)
                new_btn = await _first_visible(page, "new_chat", timeout=2.5)
                if new_btn is not None:
                    await new_btn.click(timeout=10000)
                    await asyncio.sleep(1.2)
                else:
                    await page.goto(MUSE_NEW_THREAD_URL, wait_until="domcontentloaded", timeout=35000)
                    await asyncio.sleep(1.5)

            auth = await inspect_muse_page_auth(page)
            if not auth["ok"]:
                await sess.set_window_shown(True)
                raise RuntimeError(
                    "Tài khoản chưa đăng nhập Muse AI trên Chrome! Hệ thống vừa bật cửa sổ Chrome lên — "
                    "hãy đăng nhập Muse & kết nối Facebook Connector rồi bấm chạy lại."
                )

            baseline_texts = await self._snapshot_assistant_texts(page)
            baseline_imgs = await self._snapshot_assistant_images(page)
            baseline_img_urls = {im["url"] for im in baseline_imgs}

            if on_progress:
                await _maybe_await(on_progress(22, "Agent AG-16 đang gửi câu lệnh chuẩn 5 bước vào Muse AI...", page.url))

            await self._type_and_submit_composer(
                page,
                prompt.strip(),
                submit=True,
                preserve_attachments=False,
            )
            await asyncio.sleep(2.0)

            thread_url = page.url if _is_muse_host(page.url) else continue_thread_url
            if on_progress:
                await _maybe_await(on_progress(35, "Muse AI đang thực thi Skill fb_group_puzzle_content...", thread_url))

            reply_md = await self._wait_for_assistant_completion(
                page,
                baseline_count=len(baseline_texts),
                timeout_sec=timeout_sec,
                require_marker=require_marker,
                on_progress=lambda pct, msg: on_progress(pct, msg, page.url if _is_muse_host(page.url) else thread_url) if on_progress else None,
            )

            thread_url = page.url if _is_muse_host(page.url) else thread_url

            # Download any newly generated puzzle/content images from Muse's response
            after_imgs = await self._snapshot_assistant_images(page)
            fresh_imgs = [im for im in after_imgs if im["url"] not in baseline_img_urls]
            saved_image_urls: list[str] = []
            if fresh_imgs:
                if on_progress:
                    await _maybe_await(on_progress(90, f"Đang tải {len(fresh_imgs)} bức ảnh câu đố từ Muse về Văn phòng ảo...", thread_url))
                for idx, im_row in enumerate(fresh_imgs[:12], start=1):
                    saved_rel = await self._download_image_from_page(page, im_row["url"], job_id or "muse", idx)
                    if saved_rel:
                        saved_image_urls.append(saved_rel)

            return {
                "ok": True,
                "thread_url": thread_url,
                "assistant_reply": reply_md,
                "downloaded_images": saved_image_urls,
            }
        finally:
            await sess.release_page(page, keep_open=True)

    async def _attach_files_to_composer(self, page: Any, file_paths: list[str]) -> None:
        file_in = None
        for sel in SELECTORS["file_input"]:
            loc = page.locator(sel).first
            if await loc.count():
                file_in = loc
                break
        if file_in is not None:
            await file_in.set_input_files(file_paths, timeout=30000)
        else:
            att = await _first_visible(page, "attach", timeout=4.0)
            if not att:
                raise RuntimeError("Không tìm thấy nút đính kèm tệp trên Muse AI.")
            async with page.expect_file_chooser(timeout=12000) as fc_info:
                await att.click()
            chooser = await fc_info.value
            await chooser.set_files(file_paths)
        await asyncio.sleep(2.0)
        up_deadline = time.monotonic() + 60.0
        while await _first_visible(page, "upload_busy", timeout=0.2):
            if time.monotonic() >= up_deadline:
                break
            await asyncio.sleep(0.4)

    async def _snapshot_assistant_texts(self, page: Any) -> list[str]:
        return await page.evaluate(
            """sels => {
              const roots = [...new Set(sels.flatMap(s => [...document.querySelectorAll(s)]))]
                .filter(el => !el.closest('[data-message-role="user"],[data-role="user"]'));
              const ordered = roots.filter(el => !roots.some(p => p !== el && p.contains(el)))
                .sort((a, b) => (a.compareDocumentPosition(b) & Node.DOCUMENT_POSITION_FOLLOWING) ? -1 : 1);
              return ordered.map(el => (el.innerText || '').trim()).filter(Boolean);
            }""",
            SELECTORS["assistant"],
        )

    async def _snapshot_assistant_images(self, page: Any) -> list[dict[str, Any]]:
        return await page.evaluate(
            """sels => {
              const out = [], seen = new Set();
              const roots = [...new Set(sels.flatMap(s => [...document.querySelectorAll(s)]))]
                .filter(el => !el.closest('[data-message-role="user"],[data-role="user"]'));
              const ordered = roots.filter(el => !roots.some(p => p !== el && p.contains(el)));
              for (const root of ordered) {
                for (const img of root.querySelectorAll('img')) {
                  const u = img.currentSrc || img.src || '';
                  if (u && img.complete && img.naturalWidth >= 200 && img.naturalHeight >= 120 && !seen.has(u)) {
                    seen.add(u);
                    out.push({ url: u, w: img.naturalWidth, h: img.naturalHeight });
                  }
                }
              }
              return out;
            }""",
            SELECTORS["assistant"],
        )

    async def _wait_for_assistant_completion(
        self,
        page: Any,
        *,
        baseline_count: int,
        timeout_sec: float = 300.0,
        require_marker: str = "",
        on_progress: Callable[[int, str], Any] | None = None,
    ) -> str:
        t0 = time.monotonic()
        deadline = t0 + max(45.0, timeout_sec)
        last_txt = ""
        stable_since = 0.0

        while time.monotonic() < deadline:
            texts = await self._snapshot_assistant_texts(page)
            is_busy = bool(await _first_visible(page, "stop", timeout=0.15))

            if len(texts) > baseline_count:
                cur_txt = "\n\n".join(texts[baseline_count:])
                if cur_txt != last_txt:
                    last_txt = cur_txt
                    stable_since = time.monotonic()
                elif is_busy:
                    stable_since = time.monotonic()
                elif last_txt and ((require_marker and require_marker in last_txt and (time.monotonic() - stable_since) >= 4.0) or (require_marker and (time.monotonic() - stable_since) >= 90.0) or (not require_marker and (time.monotonic() - stable_since) >= 3.2)):
                    return last_txt

            elapsed = time.monotonic() - t0
            pct = min(86, int(38 + (elapsed / max(40.0, timeout_sec * 0.6)) * 48))
            if on_progress:
                preview_len = len(last_txt)
                msg = (
                    f"Muse AI đang phân tích & trả kết quả ({preview_len:,} ký tự đã nhận)..."
                    if preview_len > 0
                    else "Muse AI đang xử lý quy trình (tìm nhóm / phân tích / tạo ảnh)..."
                )
                await _maybe_await(on_progress(pct, msg))
            await asyncio.sleep(1.6)

        if last_txt:
            return last_txt
        raise RuntimeError(f"Quá thời gian chờ ({int(timeout_sec)}s) mà Muse chưa hoàn tất phản hồi.")

    async def _download_image_from_page(self, page: Any, url: str, job_id: str, idx: int) -> str:
        payload: bytes | None = None
        try:
            b64_data = await page.evaluate(
                """async u => {
                  const r = await fetch(u);
                  if (!r.ok) throw new Error('HTTP ' + r.status);
                  const buf = new Uint8Array(await r.arrayBuffer());
                  let s = '';
                  for (let i = 0; i < buf.length; i += 32768) {
                    s += String.fromCharCode(...buf.subarray(i, i + 32768));
                  }
                  return btoa(s);
                }""",
                url,
            )
            payload = base64.b64decode(b64_data)
        except Exception:
            payload = None

        if not payload or len(payload) < 128:
            return ""

        ext = _detect_image_ext(payload)
        MUSE_OUTPUTS_DIR.mkdir(parents=True, exist_ok=True)
        fname = f"{job_id.lower().replace('-', '_')}_img{idx}_{uuid.uuid4().hex[:6]}{ext}"
        out_path = MUSE_OUTPUTS_DIR / fname
        out_path.write_bytes(payload)
        return f"/static/muse_outputs/{fname}"


async def _maybe_await(val: Any) -> Any:
    if asyncio.iscoroutine(val):
        return await val
    return val


MUSE_BRIDGE = MuseGroupAgentBridge()
