import os
import sys
import json
import time
import shutil
import socket
import sqlite3
import subprocess
import urllib.request
from PIL import Image, ImageEnhance, ImageFilter, ImageDraw

sys.stdout.reconfigure(encoding="utf-8")

BASE_URL = "http://127.0.0.1:28790"
TOOL_DIR = r"d:\Tool khác\Tool Hani\HaHanhNhi-XuongSanXuatFilmViet"
TOOL_EXE = os.path.join(TOOL_DIR, "HaHanhNhi-XuongSanXuatFilmViet.exe")
DB_PATH = os.path.join(TOOL_DIR, "data", "muse_studio.db")
REFS_DIR = os.path.join(TOOL_DIR, "data", "refs")
STORYBOARD_DIR = os.path.join(TOOL_DIR, "San_Pham_Hoan_Chinh_3_Tap", "Storyboard_Tap_01_40_Keyframes")
EP1_KF_DIR = r"C:\Users\ADMIN\AppData\Local\XuongPhim\output\family_drama_batches\batch_20261124_124536_827071\series_001_BATCH_20261124_124536_827071\ep_001\keyframes"
ARTIFACT_DIR = r"C:\Users\ADMIN\.gemini\antigravity\brain\58cb4600-e762-40c2-a79e-c5c106e33c9e"
SCRATCH_DIR = os.path.join(ARTIFACT_DIR, "scratch")

os.makedirs(STORYBOARD_DIR, exist_ok=True)
os.makedirs(EP1_KF_DIR, exist_ok=True)
os.makedirs(SCRATCH_DIR, exist_ok=True)

def log(msg):
    print(f"[{time.strftime('%H:%M:%S')}] {msg}", flush=True)

def lift_high_key(im, gamma=0.45, bright=1.22, sat=0.58, contrast=0.96):
    lut = [min(255, int(((i / 255.0) ** gamma) * 255.0)) for i in range(256)] * 3
    out = im.point(lut)
    out = ImageEnhance.Brightness(out).enhance(bright)
    out = ImageEnhance.Color(out).enhance(sat)
    out = ImageEnhance.Contrast(out).enhance(contrast)
    return out

def prepare_all_rpng_refs():
    log("Preparing High-Key 'Rạp Phim Ngôn Tình' Waist-Up Actor & Bokeh Location References...")
    ACTOR_CROPS = {
        "hoa":   ("actor_wardrobe_clean_ong_hoa_que.png",          (0.18, 0.01, 0.82, 0.52), 1.12),
        "mai":   ("actor_wardrobe_clean_ba_mai_que.png",           (0.18, 0.02, 0.82, 0.54), 1.10),
        "khang": ("actor_wardrobe_clean_07ae48a1d3bee90ea4de.png", (0.18, 0.01, 0.82, 0.52), 1.15),
        "tuyen": ("actor_wardrobe_clean_2e66e04dab230b23dbd7.png", (0.18, 0.01, 0.82, 0.52), 1.14),
        "lan":   ("actor_wardrobe_clean_2227faa8f8bf1fd44725.png", (0.18, 0.01, 0.82, 0.52), 1.15),
        "huy":   ("actor_wardrobe_clean_d1c101ee51c76cde5b0d.png", (0.18, 0.01, 0.82, 0.52), 1.15),
    }
    cropped_actors = {}
    for k, (fn, (lp, tp, rp, bp), b_boost) in ACTOR_CROPS.items():
        im = Image.open(os.path.join(REFS_DIR, fn)).convert("RGB")
        w, h = im.size
        c = im.crop((int(w * lp), int(h * tp), int(w * rp), int(h * bp))).resize((540, 960), Image.Resampling.LANCZOS)
        c = ImageEnhance.Brightness(c).enhance(b_boost)
        c = ImageEnhance.Contrast(c).enhance(1.04)
        c.save(os.path.join(REFS_DIR, f"rpng_actor_{k}.png"), "PNG")
        cropped_actors[k] = c

    DUO_SPECS = {
        "hoa_mai":   ("hoa", 12, "mai", 42),
        "khang_hoa": ("khang", 0, "hoa", 20),
        "khang_mai": ("khang", 0, "mai", 48),
        "tuyen_huy": ("tuyen", 28, "huy", 4),
        "tuyen_lan": ("tuyen", 20, "lan", 10),
        "lan_huy":   ("lan", 14, "huy", 4),
    }
    for d_key, (k1, y1, k2, y2) in DUO_SPECS.items():
        duo = Image.new("RGB", (1080, 960), (242, 236, 226))
        duo.paste(cropped_actors[k1], (0, y1))
        duo.paste(cropped_actors[k2], (540, y2))
        duo.save(os.path.join(REFS_DIR, f"rpng_duo_{d_key}.png"), "PNG")

    LOC_SPECS = {
        "banquet":   ("BATCH_20_A599_LOC_01_SANH_TIEC_BIET_THU_HO_muse_loc_v3.png", (0.05, 0.52, 0.52, 0.72), 0.42, 1.22, 0.55, 10.0),
        "foyer":     ("BATCH_20_A599_LOC_03_PHONG_KHACH_BIET_THU_muse_loc_v3.png",  (0.05, 0.22, 0.55, 0.56), 0.48, 1.24, 0.62, 9.0),
        "lounge":    ("BATCH_20_A599_LOC_03_PHONG_KHACH_BIET_THU_muse_loc_v3.png",  (0.10, 0.24, 0.65, 0.58), 0.48, 1.24, 0.62, 9.0),
        "courtyard": ("BATCH_20_A599_LOC_04_SAN_TRUOC_BIET_THU_HO_muse_loc_v3.png", (0.12, 0.35, 0.88, 0.72), 0.62, 1.20, 0.82, 6.0),
    }
    for l_key, (fn, (lp, tp, rp, bp), gam, br, sat, blur_r) in LOC_SPECS.items():
        im = Image.open(os.path.join(REFS_DIR, fn)).convert("RGB")
        w, h = im.size
        c = im.crop((int(w * lp), int(h * tp), int(w * rp), int(h * bp))).resize((540, 960), Image.Resampling.LANCZOS)
        c = lift_high_key(c, gamma=gam, bright=br, sat=sat)
        c = c.filter(ImageFilter.GaussianBlur(radius=blur_r))
        c.save(os.path.join(REFS_DIR, f"rpng_loc_{l_key}.png"), "PNG")

REF_HOA   = "rpng_actor_hoa.png"
REF_MAI   = "rpng_actor_mai.png"
REF_KHANG = "rpng_actor_khang.png"
REF_TUYEN = "rpng_actor_tuyen.png"
REF_LAN   = "rpng_actor_lan.png"
REF_HUY   = "rpng_actor_huy.png"

DUO_HOA_MAI   = "rpng_duo_hoa_mai.png"
DUO_KHANG_HOA = "rpng_duo_khang_hoa.png"
DUO_KHANG_MAI = "rpng_duo_khang_mai.png"
DUO_TUYEN_HUY = "rpng_duo_tuyen_huy.png"
DUO_TUYEN_LAN = "rpng_duo_tuyen_lan.png"
DUO_LAN_HUY   = "rpng_duo_lan_huy.png"

LOC_BANQUET   = "rpng_loc_banquet.png"
LOC_FOYER     = "rpng_loc_foyer.png"
LOC_LOUNGE    = "rpng_loc_lounge.png"
LOC_COURTYARD = "rpng_loc_courtyard.png"

DESC_TUYEN = "the 58-year-old haughty wealthy Vietnamese matriarch (Bà Tuyền, exact face/high chignon hair/white pearl necklace/burgundy-red lace áo dài from Reference)"
DESC_HOA   = "the 63-year-old humble dignified Vietnamese countryside father (Ông Hòa, exact face/salt-and-pepper hair/simple worn short-sleeve grey cotton button-down shirt from Reference, NO suit jacket, NO tie)"
DESC_MAI   = "the 60-year-old humble kind-hearted Vietnamese countryside mother (Bà Mai, exact face/low bun hair/plain grey short-sleeve collared blouse from Reference, ZERO jewelry, ZERO pearls)"
DESC_KHANG = "the 35-year-old handsome upright Vietnamese architect (Minh Khang, exact face/dark navy tailored suit jacket with emerald satin lapels and bow tie from Reference)"
DESC_LAN   = "the 32-year-old haughty wealthy Vietnamese wife (Ngọc Lan, exact face/long straight dark hair/dark navy silk button-down blouse and high-waisted charcoal trousers from Reference)"
DESC_HUY   = "the 26-year-old arrogant wealthy young Vietnamese man (Gia Huy, exact face/tailored navy double-breasted suit jacket with gold buttons over burgundy shirt from Reference)"

RPNG_STYLE_HEADER = (
    "Photorealistic 9:16 vertical High-Key Commercial Short-Drama Waist-Up Medium Shot (60mm f/2.0 portrait lens, ReelShort / Douyin commercial drama visual style). "
    "FRAMING & SCALE LOCK: Frame characters strictly from WAIST / HIP BELT UP (0% floor visible, 0% lower legs or shoes visible; characters fill 75% of the vertical frame height with 1:1 realistic human head and eye-level proportions — NEVER draw any person oversized or miniature). "
    "LIGHTING & BOKEN: Bright high-key studio softbox commercial lighting with luminous porcelain-peach skin tones, crisp eye catchlights, zero dark shadows on faces, and a softly blurred f/2.0 creamy bokeh luxury champagne-cream wall background matching Reference Image #3. "
)

RPNG_NIGHT_HEADER = (
    "Photorealistic 9:16 vertical High-Key Commercial Short-Drama Waist-Up Nighttime Medium Shot (60mm f/2.0 portrait lens, ReelShort / Douyin commercial drama visual style). "
    "FRAMING & SCALE LOCK: Frame characters strictly from WAIST / HIP BELT UP (characters fill 75% of the vertical frame height with 1:1 realistic human head and eye-level proportions). "
    "LIGHTING & BOKEH: Bright commercial softbox key light illuminating clear porcelain-peach facial skin tones with crisp eye catchlights against a softly blurred f/2.0 warm glowing villa courtyard bokeh background matching Reference Image #3. "
)

ZERO_TEXT_TAIL = " All mouths naturally closed at 0.0s ready for speech. STRICT ZERO-TEXT RULE: 0% text, 0% letters, 0% subtitles, 0% logos or watermarks anywhere."

# Each entry: (sc_idx, cama_refs, cama_prompt, camb_speaker_ref, camb_crop_box, camb_prompt_detail)
# Notice camb_crop_box = (left_pct, top_pct, right_pct, bottom_pct) of Cam A to create the exact Image 5 -> Image 6 Axial Punch-In guide!
EP1_RPNG_SPECS = [
    # SCENE 01
    (1,
     [(REF_TUYEN, "Reference Image #1 — Bà Đặng Bích Tuyền"), (DUO_HOA_MAI, "Reference Image #2 — Ông Vũ Văn Hòa (trái) & Bà Lê Thị Mai (phải)"), (LOC_BANQUET, "Reference Image #3 — Phông nền sảnh tiệc kem sáng xóa phông")],
     RPNG_STYLE_HEADER + f"HERO ACTION AT WAIST LEVEL: At waist height in the lower foreground is a white banquet table edge holding a rustic woven bamboo countryside gift basket with green bananas, oranges, and a brown kraft-paper lotus tea packet. On the LEFT (waist-up), {DESC_TUYEN} (Reference Image #1) disdainfully uses two fingers to push the woven bamboo basket toward the table edge. On the RIGHT at the exact same eye level (waist-up), {DESC_HOA} (LEFT of Reference Image #2) and {DESC_MAI} (RIGHT of Reference Image #2) reach their hands out in hurt shock to steady the bamboo basket." + ZERO_TEXT_TAIL,
     REF_TUYEN, (0.0, 0.04, 0.72, 0.76),
     f"Chest-up 85mm f/1.8 Axial Cut-In on {DESC_TUYEN} (Reference Image #2) on the left with her fingers pulling back from the woven bamboo gift basket at the bottom edge and a cold upper-class sneer, keeping the soft-blurred shoulder of Ông Hòa on the far right edge."),

    # SCENE 02
    (2,
     [(REF_MAI, "Reference Image #1 — Bà Lê Thị Mai"), (DUO_KHANG_HOA, "Reference Image #2 — Vũ Minh Khang (trái) & Ông Vũ Văn Hòa (phải)"), (LOC_FOYER, "Reference Image #3 — Phông nền sảnh kem sáng xóa phông")],
     RPNG_STYLE_HEADER + f"HERO ACTION AT CHEST LEVEL: Framed from waist up at identical realistic human scale, on the LEFT {DESC_MAI} (Reference Image #1) holds up a rustic brown kraft-paper lotus tea box tied with hemp twine at chest height with both hands, offering it warmly to her son {DESC_KHANG} (LEFT of Reference Image #2) in the CENTER, while {DESC_HOA} (RIGHT of Reference Image #2) stands close beside them on the RIGHT holding a woven bamboo fruit basket at waist height." + ZERO_TEXT_TAIL,
     REF_MAI, (0.0, 0.04, 0.70, 0.76),
     f"Chest-up 85mm f/1.8 Axial Cut-In on {DESC_MAI} (Reference Image #2) in her plain grey blouse holding the brown kraft-paper lotus tea box tied with hemp twine at chest level with a gentle maternal smile, with the soft-blurred dark-navy suit sleeve of Minh Khang on the right edge."),

    # SCENE 03
    (3,
     [(REF_HUY, "Reference Image #1 — Đặng Gia Huy"), (REF_TUYEN, "Reference Image #2 — Bà Đặng Bích Tuyền"), (LOC_LOUNGE, "Reference Image #3 — Phông nền sảnh kem sáng xóa phông")],
     RPNG_STYLE_HEADER + f"HERO ACTION AT CHEST LEVEL: Framed from waist up side-by-side at realistic 1:1 scale, on the LEFT {DESC_HUY} (Reference Image #1) holds a crystal glass of red wine at chest height in one hand and points his other index finger mockingly toward the left with an arrogant sneer. Right beside him on the RIGHT, {DESC_TUYEN} (Reference Image #2) stands waist-up with arms folded across her burgundy lace áo dài, curling her lip in haughty disdain." + ZERO_TEXT_TAIL,
     REF_HUY, (0.0, 0.03, 0.74, 0.77),
     f"Chest-up 85mm f/1.8 Axial Cut-In on {DESC_HUY} (Reference Image #2) holding his crystal red wine glass at chest level and pointing his index finger mockingly with a smug sneer, with Bà Tuyền's burgundy lace shoulder softly visible on the right edge."),

    # SCENE 04
    (4,
     [(REF_LAN, "Reference Image #1 — Đặng Ngọc Lan"), (REF_KHANG, "Reference Image #2 — Vũ Minh Khang"), (LOC_FOYER, "Reference Image #3 — Phông nền sảnh kem sáng xóa phông")],
     RPNG_STYLE_HEADER + f"HERO ACTION AT CHEST LEVEL: Framed from waist up at identical eye level, on the LEFT {DESC_KHANG} (Reference Image #2) turns toward his wife gesturing gently with his open hand at chest height, while on the RIGHT {DESC_LAN} (Reference Image #1) turns her shoulders coldly half-away, raising her left wrist to chest height to check her luxury wristwatch with impatient annoyance." + ZERO_TEXT_TAIL,
     REF_LAN, (0.28, 0.03, 1.0, 0.75),
     f"Chest-up 85mm f/1.8 Axial Cut-In on {DESC_LAN} (Reference Image #2) on the right looking down at her wristwatch at chest level with cold dismissive impatience, keeping only a soft-blurred sliver of Minh Khang's dark navy suit shoulder on the far left edge."),

    # SCENE 05
    (5,
     [(REF_TUYEN, "Reference Image #1 — Bà Đặng Bích Tuyền"), (REF_MAI, "Reference Image #2 — Bà Lê Thị Mai"), (LOC_LOUNGE, "Reference Image #3 — Phông nền sảnh kem sáng xóa phông")],
     RPNG_STYLE_HEADER + f"HERO ACTION AT WAIST LEVEL: Framed from waist up across a high marble bar counter at waist height where a rustic brown kraft-paper lotus tea packet sits next to a red wine bottle. On the LEFT, {DESC_MAI} (Reference Image #2, in plain grey blouse, zero jewelry) stands waist-up at realistic eye level (158cm vs 163cm) with hands clasped humbly. On the RIGHT, {DESC_TUYEN} (Reference Image #1, in burgundy lace áo dài and white pearls) stands waist-up with arms folded, looking down at the lotus tea packet with cold contempt." + ZERO_TEXT_TAIL,
     REF_TUYEN, (0.26, 0.03, 1.0, 0.75),
     f"Chest-up 85mm f/1.8 Axial Cut-In on {DESC_TUYEN} (Reference Image #2) on the right with her arms folded over her burgundy lace áo dài and white pearl necklace, chin raised in cold upper-class scorn, with the blurred grey shoulder of Bà Mai on the far left edge."),

    # SCENE 06
    (6,
     [(REF_KHANG, "Reference Image #1 — Vũ Minh Khang"), (DUO_LAN_HUY, "Reference Image #2 — Đặng Ngọc Lan (trái) & Đặng Gia Huy (phải)"), (LOC_BANQUET, "Reference Image #3 — Phông nền sảnh tiệc kem sáng xóa phông")],
     RPNG_STYLE_HEADER + f"HERO ACTION AT CHEST LEVEL: Three-layer depth framing from waist up (exact style of Chinese vertical short-drama): In sharp focus in the CENTER FOREGROUND (waist-up), {DESC_KHANG} (Reference Image #1) stands firmly with his hand raised protectively at chest level, jaw clenched in righteous anger. In the softly blurred f/2.0 background behind his shoulders stand {DESC_LAN} (LEFT of Reference Image #2) and {DESC_HUY} (RIGHT of Reference Image #2) holding a red wine glass." + ZERO_TEXT_TAIL,
     REF_KHANG, (0.14, 0.03, 0.86, 0.75),
     f"Chest-up 85mm f/1.8 Axial Cut-In on {DESC_KHANG} (Reference Image #2) in the center foreground, his jaw clenched and brow furrowed with protective anger, with the softly blurred figures in the creamy bokeh background behind him."),

    # SCENE 07
    (7,
     [(REF_LAN, "Reference Image #1 — Đặng Ngọc Lan"), (REF_TUYEN, "Reference Image #2 — Bà Đặng Bích Tuyền"), (LOC_BANQUET, "Reference Image #3 — Phông nền sảnh tiệc kem sáng xóa phông")],
     RPNG_STYLE_HEADER + f"HERO ACTION AT CHEST LEVEL: Framed from waist up at identical eye level behind a high wooden podium top at waist height holding a closed dark leather project dossier. On the LEFT, {DESC_LAN} (Reference Image #1) rests one hand on the leather dossier while raising a crystal champagne flute at chest height alongside {DESC_TUYEN} (Reference Image #2) on the RIGHT, both beaming with smug pride." + ZERO_TEXT_TAIL,
     REF_LAN, (0.04, 0.03, 0.80, 0.76),
     f"Chest-up 85mm f/1.8 Axial Cut-In focusing tightly on {DESC_LAN} (Reference Image #2) raising her crystal champagne flute at chest height with a smug self-satisfied smile beside Bà Tuyền's shoulder on the right."),

    # SCENE 08
    (8,
     [(REF_KHANG, "Reference Image #1 — Vũ Minh Khang"), (REF_LAN, "Reference Image #2 — Đặng Ngọc Lan"), (LOC_BANQUET, "Reference Image #3 — Phông nền sảnh tiệc kem sáng xóa phông")],
     RPNG_STYLE_HEADER + f"HERO ACTION AT WAIST LEVEL: Framed from waist up behind a white marble counter at waist height where a white architectural floorplan blueprint (pure geometric lines only, 0% text) is unrolled. On the LEFT (waist-up), {DESC_KHANG} (Reference Image #1) presses his open palm firmly down onto the blueprint on the counter, leaning slightly toward {DESC_LAN} (Reference Image #2) standing waist-up on the RIGHT at realistic eye level with arms crossed." + ZERO_TEXT_TAIL,
     REF_KHANG, (0.0, 0.03, 0.72, 0.76),
     f"Chest-up 85mm f/1.8 Axial Cut-In on {DESC_KHANG} (Reference Image #2) on the left pressing his hand down toward the white blueprint at the bottom edge, his eyes burning with hurt betrayal, keeping a soft-blurred sliver of Ngọc Lan's dark navy sleeve on the right edge."),

    # SCENE 09
    (9,
     [(REF_LAN, "Reference Image #1 — Đặng Ngọc Lan"), (REF_KHANG, "Reference Image #2 — Vũ Minh Khang"), (LOC_BANQUET, "Reference Image #3 — Phông nền sảnh tiệc kem sáng xóa phông")],
     RPNG_STYLE_HEADER + f"HERO ACTION AT CHEST LEVEL: Framed from waist up across the high marble counter with the white architectural blueprint at the bottom edge. On the LEFT stands {DESC_KHANG} (Reference Image #2, waist-up), while on the RIGHT {DESC_LAN} (Reference Image #1, waist-up at the same eye level) points her right hand proudly to her own chest in arrogant claim of ownership while her left hand pushes the blueprint edge aside." + ZERO_TEXT_TAIL,
     REF_LAN, (0.28, 0.03, 1.0, 0.75),
     f"Chest-up 85mm f/1.8 Axial Cut-In on {DESC_LAN} (Reference Image #2) on the right with her chin tilted up haughtily and her hand pointing to her own chest in cold ungrateful arrogance, with a soft-blurred sliver of Minh Khang's dark suit shoulder on the far left edge."),

    # SCENE 10
    (10,
     [(REF_HOA, "Reference Image #1 — Ông Vũ Văn Hòa"), (DUO_KHANG_MAI, "Reference Image #2 — Vũ Minh Khang (trái) & Bà Lê Thị Mai (phải)"), (LOC_BANQUET, "Reference Image #3 — Phông nền sảnh tiệc kem sáng xóa phông")],
     RPNG_STYLE_HEADER + f"HERO ACTION AT CHEST LEVEL: Framed from waist up in a dignified 3-person line at realistic 1:1 human height: In the CENTER FOREGROUND stands {DESC_HOA} (Reference Image #1, in his simple worn grey short-sleeve cotton shirt, zero jacket/tie) with solemn paternal authority, flanked closely at waist-up by {DESC_KHANG} (LEFT of Reference Image #2) on the left and {DESC_MAI} (RIGHT of Reference Image #2, in plain grey blouse) on the right." + ZERO_TEXT_TAIL,
     REF_HOA, (0.16, 0.03, 0.84, 0.75),
     f"Chest-up 85mm f/1.8 Axial Cut-In on {DESC_HOA} (Reference Image #2) in the center in his simple worn grey cotton shirt, his weathered face calm, razor-sharp, and radiating quiet authority, flanked by the blurred shoulders of Minh Khang on the left and Bà Mai on the right."),

    # SCENE 11 (Critical Scale Lock Scene!)
    (11,
     [(REF_LAN, "Reference Image #1 — Đặng Ngọc Lan"), (DUO_HOA_MAI, "Reference Image #2 — Ông Vũ Văn Hòa (trái) & Bà Lê Thị Mai (phải)"), (LOC_BANQUET, "Reference Image #3 — Phông nền sảnh tiệc kem sáng xóa phông")],
     RPNG_STYLE_HEADER + f"STRICT 1:1 SAME-FLOOR EYE-LEVEL HEIGHT LOCK: All three adults stand on the exact same floor plane framed from WAIST UP — Ông Hòa (170cm) on the right is at the EXACT SAME HEAD HEIGHT AND EYE LEVEL as Ngọc Lan (168cm) on the left, and Bà Mai (158cm) reaches Ông Hòa's eyebrow level (NEVER draw Ngọc Lan taller than Ông Hòa!). On the LEFT (waist-up), {DESC_LAN} (Reference Image #1) stands with her arms folded across her chest and waves one hand dismissively with an insolent sneer toward {DESC_HOA} (LEFT of Reference Image #2) and {DESC_MAI} (RIGHT of Reference Image #2) standing waist-up on the RIGHT." + ZERO_TEXT_TAIL,
     REF_LAN, (0.0, 0.03, 0.68, 0.75),
     f"Chest-up 85mm f/1.8 Axial Cut-In on {DESC_LAN} (Reference Image #2) on the left with her arms folded and one hand gesturing dismissively with an insolent sneer, keeping only a soft-blurred sliver of Ông Hòa's grey cotton shirt shoulder on the far right edge (do NOT move Ông Hòa in front of the lens)."),

    # SCENE 12
    (12,
     [(REF_TUYEN, "Reference Image #1 — Bà Đặng Bích Tuyền"), (DUO_HOA_MAI, "Reference Image #2 — Ông Vũ Văn Hòa (trái) & Bà Lê Thị Mai (phải)"), (LOC_BANQUET, "Reference Image #3 — Phông nền sảnh tiệc kem sáng xóa phông")],
     RPNG_STYLE_HEADER + f"HERO ACTION AT CHEST LEVEL: Three-layer depth framing from waist up at realistic 1:1 human height: In sharp focus in the CENTER FOREGROUND (waist-up), {DESC_TUYEN} (Reference Image #1, in burgundy lace áo dài and white pearls) extends her right arm straight out at shoulder height, pointing commandingly toward the right side of the frame. Behind her in the softly blurred f/2.0 background stand {DESC_HOA} (LEFT of Reference Image #2) and {DESC_MAI} (RIGHT of Reference Image #2) at matching adult head height." + ZERO_TEXT_TAIL,
     REF_TUYEN, (0.12, 0.03, 0.88, 0.76),
     f"Chest-up 85mm f/1.8 Axial Cut-In on {DESC_TUYEN} (Reference Image #2) in the center foreground in her burgundy lace áo dài and white pearl necklace with her arm extended pointing commandingly to the right in cold cruelty, with the softly blurred figures of Ông Hòa and Bà Mai in the bokeh background."),

    # SCENE 13 (Climax #1)
    (13,
     [(REF_KHANG, "Reference Image #1 — Vũ Minh Khang"), (DUO_HOA_MAI, "Reference Image #2 — Ông Vũ Văn Hòa (trái) & Bà Lê Thị Mai (phải)"), (LOC_BANQUET, "Reference Image #3 — Phông nền sảnh tiệc kem sáng xóa phông")],
     RPNG_STYLE_HEADER + f"HERO ACTION AT WAIST LEVEL: Framed from waist up at the white banquet table edge where the rustic woven bamboo countryside gift basket sits at waist height. In the FOREGROUND CENTER (waist-up), {DESC_KHANG} (Reference Image #1) grips the woven bamboo basket handle firmly at chest/waist level with his right hand to protect it, standing like a shield directly in front of {DESC_HOA} (LEFT of Reference Image #2) and {DESC_MAI} (RIGHT of Reference Image #2) visible behind his shoulders at realistic adult height." + ZERO_TEXT_TAIL,
     REF_KHANG, (0.12, 0.03, 0.86, 0.76),
     f"Chest-up 85mm f/1.8 Axial Cut-In on {DESC_KHANG} (Reference Image #2) gripping the woven bamboo gift basket handle at the lower edge of the frame, his eyes blazing with righteous fury and filial devotion, with his parents softly blurred behind his shoulders."),

    # SCENE 14
    (14,
     [(REF_HUY, "Reference Image #1 — Đặng Gia Huy"), (REF_KHANG, "Reference Image #2 — Vũ Minh Khang"), (LOC_BANQUET, "Reference Image #3 — Phông nền sảnh tiệc kem sáng xóa phông")],
     RPNG_STYLE_HEADER + f"HERO ACTION AT CHEST LEVEL: Framed from waist up side-by-side at identical eye level: On the LEFT, {DESC_HUY} (Reference Image #1) holds up a dark hardbound project folder at chest height (clean dark cover with one bold black diagonal marker line, 0% letters) and taps it smugly with a boastful grin toward {DESC_KHANG} (Reference Image #2) standing waist-up on the RIGHT." + ZERO_TEXT_TAIL,
     REF_HUY, (0.0, 0.03, 0.72, 0.75),
     f"Chest-up 85mm f/1.8 Axial Cut-In on {DESC_HUY} (Reference Image #2) on the left holding the dark hardbound project folder at chest height and tapping it with a brazen boastful grin, keeping only a soft-blurred sliver of Minh Khang's dark navy suit shoulder on the far right edge."),

    # SCENE 15 (Critical Side-by-Side Axial Lock Scene!)
    (15,
     [(REF_HOA, "Reference Image #1 — Ông Vũ Văn Hòa"), (REF_HUY, "Reference Image #2 — Đặng Gia Huy"), (LOC_BANQUET, "Reference Image #3 — Phông nền sảnh tiệc kem sáng xóa phông")],
     RPNG_STYLE_HEADER + f"HERO ACTION AT WAIST LEVEL: Framed from waist up behind a wooden architectural display counter at waist height holding a white architectural blueprint and a rectangular wooden timber sample block. On the LEFT (waist-up), {DESC_HOA} (Reference Image #1, in his simple worn grey cotton shirt) stands upright and points one steady weathered index finger down at the wooden timber sample block on the counter. On the RIGHT (waist-up at identical eye level), {DESC_HUY} (Reference Image #2) looks down at the timber block in stunned silence." + ZERO_TEXT_TAIL,
     REF_HOA, (0.0, 0.03, 0.72, 0.76),
     f"Chest-up 85mm f/1.8 Axial Cut-In on {DESC_HOA} (Reference Image #2) on the left in his simple worn grey shirt pointing his finger down toward the wooden timber block at the lower edge with piercing master-craftsman authority, keeping the exact same camera axis and only a soft-blurred sliver of Gia Huy's navy suit sleeve on the far right edge (do NOT rotate the camera or move Gia Huy in front of the lens)."),

    # SCENE 16 (Climax #2)
    (16,
     [(REF_KHANG, "Reference Image #1 — Vũ Minh Khang"), (DUO_HOA_MAI, "Reference Image #2 — Ông Vũ Văn Hòa (trái) & Bà Lê Thị Mai (phải)"), (LOC_BANQUET, "Reference Image #3 — Phông nền sảnh tiệc kem sáng xóa phông")],
     RPNG_STYLE_HEADER + f"HERO ACTION AT WAIST LEVEL: Framed from waist up at a glass-top counter where a rolled white architectural blueprint tube and lanyard badge rest at waist height. On the LEFT/CENTER (waist-up), {DESC_KHANG} (Reference Image #1) presses his right hand firmly onto the rolled white blueprint tube on the table while placing his left arm protectively around the shoulder of {DESC_HOA} (LEFT of Reference Image #2) and {DESC_MAI} (RIGHT of Reference Image #2) standing beside him at realistic 1:1 head height." + ZERO_TEXT_TAIL,
     REF_KHANG, (0.04, 0.03, 0.78, 0.75),
     f"Chest-up 85mm f/1.8 Axial Cut-In on {DESC_KHANG} (Reference Image #2) with his right hand pressing the rolled white blueprint at the bottom edge and his left arm around his father Ông Hòa beside him, his expression ice-cold and resolute."),

    # SCENE 17
    (17,
     [(REF_TUYEN, "Reference Image #1 — Bà Đặng Bích Tuyền"), (REF_LAN, "Reference Image #2 — Đặng Ngọc Lan"), (LOC_BANQUET, "Reference Image #3 — Phông nền sảnh tiệc kem sáng xóa phông")],
     RPNG_STYLE_HEADER + f"HERO ACTION AT CHEST LEVEL: Framed from waist up side-by-side at realistic 1:1 eye level: On the LEFT, {DESC_TUYEN} (Reference Image #1, in burgundy lace áo dài and white pearls) stands with her left hand on her waist and her right arm extended at chest height pointing furiously toward the left exit. Right beside her on the RIGHT, {DESC_LAN} (Reference Image #2) stands waist-up with her arms crossed in cold defiance." + ZERO_TEXT_TAIL,
     REF_TUYEN, (0.0, 0.03, 0.74, 0.75),
     f"Chest-up 85mm f/1.8 Axial Cut-In on {DESC_TUYEN} (Reference Image #2) on the left in her burgundy lace áo dài pointing her finger furiously toward the left with a venomous glare, with Ngọc Lan's dark navy silk shoulder softly visible on the right edge."),

    # SCENE 18 (Critical Scale & Axial Lock Scene!)
    (18,
     [(REF_MAI, "Reference Image #1 — Bà Lê Thị Mai"), (REF_LAN, "Reference Image #2 — Đặng Ngọc Lan"), (LOC_FOYER, "Reference Image #3 — Phông nền sảnh kem sáng xóa phông")],
     RPNG_STYLE_HEADER + f"STRICT 1:1 SAME-FLOOR EYE-LEVEL HEIGHT LOCK: Both women stand on the exact same floor plane framed from WAIST UP — Bà Mai (158cm) on the left reaches the eyebrow/temple level of Ngọc Lan (168cm) on the right (NEVER draw Ngọc Lan oversized or Bà Mai miniature!). On the LEFT (waist-up), {DESC_MAI} (Reference Image #1, in her plain grey blouse, zero jewelry) cradles the woven bamboo countryside gift basket against her chest with both hands, looking with heartbroken moral sorrow toward {DESC_LAN} (Reference Image #2) standing waist-up on the RIGHT." + ZERO_TEXT_TAIL,
     REF_MAI, (0.0, 0.03, 0.70, 0.75),
     f"Chest-up 85mm f/1.8 Axial Cut-In on {DESC_MAI} (Reference Image #2) on the left in her humble grey blouse hugging the woven bamboo gift basket against her chest with heartbroken dignity, keeping the exact same camera axis and only a soft-blurred sliver of Ngọc Lan's dark navy sleeve on the far right edge (do NOT move Ngọc Lan in front of the lens)."),

    # SCENE 19 (Identity Twist)
    (19,
     [(REF_HOA, "Reference Image #1 — Ông Vũ Văn Hòa"), (REF_KHANG, "Reference Image #2 — Vũ Minh Khang"), (LOC_COURTYARD, "Reference Image #3 — Phông nền sân biệt thự xóa phông")],
     RPNG_NIGHT_HEADER + f"HERO ACTION AT CHEST LEVEL: Framed from waist up outside the illuminated villa courtyard beside a glossy black luxury sedan window edge. On the LEFT (waist-up), {DESC_HOA} (Reference Image #1, in his simple worn grey cotton shirt) holds a black smartphone to his right ear, his posture and piercing gaze radiating the supreme authority of a hidden timber syndicate chairman. Beside him on the RIGHT (waist-up at realistic height), {DESC_KHANG} (Reference Image #2) holds his glowing smartphone respectfully." + ZERO_TEXT_TAIL,
     REF_HOA, (0.0, 0.03, 0.72, 0.75),
     f"Chest-up 85mm f/1.8 Axial Cut-In on {DESC_HOA} (Reference Image #2) on the left in his simple grey cotton shirt pressing the black smartphone to his right ear, his eyes narrowing with supreme chairman authority against the warm glowing courtyard bokeh, with Minh Khang's dark suit shoulder on the right edge."),

    # SCENE 20 (Cliffhanger Ending)
    (20,
     [(REF_KHANG, "Reference Image #1 — Vũ Minh Khang"), (REF_LAN, "Reference Image #2 — Đặng Ngọc Lan"), (LOC_COURTYARD, "Reference Image #3 — Phông nền sân biệt thự xóa phông")],
     RPNG_NIGHT_HEADER + f"HERO ACTION AT CHEST LEVEL: Three-layer depth framing from waist up in the illuminated villa courtyard: In sharp focus in the FOREGROUND LEFT/CENTER (waist-up), {DESC_KHANG} (Reference Image #1) rests his hand on the open black luxury car door frame, turning his head back to look over his shoulder with a piercing, resolute gaze. In the softly blurred f/2.2 warm porch background on the RIGHT stands {DESC_LAN} (Reference Image #2) looking back alone." + ZERO_TEXT_TAIL,
     REF_KHANG, (0.04, 0.03, 0.76, 0.75),
     f"Chest-up 85mm f/1.8 Axial Cut-In on {DESC_KHANG} (Reference Image #2) with his hand resting on the black car door frame, looking back over his shoulder with a piercing, emotionally charged, uncompromising gaze against the creamy warm courtyard bokeh."),
]

def is_port_open():
    try:
        with socket.create_connection(("127.0.0.1", 28790), timeout=3):
            return True
    except Exception:
        return False

def ensure_server_running():
    if is_port_open():
        return
    log("Starting HaHanhNhi-XuongSanXuatFilmViet.exe on port 28790...")
    env = os.environ.copy()
    env["MUSE_STUDIO_DATA"] = os.path.join(TOOL_DIR, "data")
    env["MUSE_STUDIO_OUTPUT"] = os.path.join(os.environ.get("LOCALAPPDATA", r"C:\Users\ADMIN\AppData\Local"), "XuongPhim", "output")
    subprocess.Popen([TOOL_EXE], cwd=TOOL_DIR, env=env)
    for _ in range(30):
        time.sleep(2)
        if is_port_open():
            time.sleep(2)
            log("✅ Tool server online at http://127.0.0.1:28790!")
            return

def configure_5_workers():
    ensure_server_running()
    conn = sqlite3.connect(DB_PATH)
    conn.execute("UPDATE accounts SET enabled=1, img_threads=1, vid_threads=1 WHERE id IN (1, 2, 3, 10, 11)")
    conn.commit()
    conn.close()
    for aid in [1, 2, 3, 10, 11]:
        req = urllib.request.Request(
            f"{BASE_URL}/api/accounts/{aid}",
            data=json.dumps({"enabled": 1, "img_threads": 1, "vid_threads": 1}).encode("utf-8"),
            headers={"Content-Type": "application/json"},
            method="PATCH"
        )
        try:
            urllib.request.urlopen(req, timeout=10).read()
        except Exception:
            pass
    log("Configured all 5 Muse accounts (muse 1..5, 1 clean tab per account = 5 parallel workers).")

def queue_stage1_cama():
    conn = sqlite3.connect(DB_PATH)
    cur = conn.cursor()
    cur.execute("UPDATE tasks SET status='draft' WHERE status IN ('queued', 'running', 'error')")
    cur.execute("DELETE FROM tasks WHERE name LIKE 'T01-DC-%'")
    now = time.time()

    for sc_idx, cama_refs, cama_prompt, camb_speaker_ref, camb_crop_box, camb_detail in EP1_RPNG_SPECS:
        name_a = f"T01-DC-S{sc_idx:02d}-CamA"
        refs_a_json = json.dumps([{"file": fn, "name": lbl} for fn, lbl in cama_refs], ensure_ascii=False)
        cur.execute("""
            INSERT INTO tasks (project_id, stt, name, type, prompt, ratio, count, refs, status, progress, message, attempts, created_at, updated_at)
            VALUES (2, ?, ?, 'image', ?, '9:16', 1, ?, 'queued', 0, 'Đang tạo Cam A chuẩn Rạp Phim Ngôn Tình...', 0, ?, ?)
        """, (sc_idx * 2 - 1, name_a, cama_prompt, refs_a_json, now, now))

        name_b = f"T01-DC-S{sc_idx:02d}-CamB"
        cur.execute("""
            INSERT INTO tasks (project_id, stt, name, type, prompt, ratio, count, refs, status, progress, message, attempts, created_at, updated_at)
            VALUES (2, ?, ?, 'image', '', '9:16', 1, '[]', 'draft', 0, 'Chờ Cam A hoàn tất để cắt khung dẫn hướng...', 0, ?, ?)
        """, (sc_idx * 2, name_b, now, now))

    conn.commit()
    conn.close()
    log("Queued all 20 Stage-1 Cam A tasks ('Rạp Phim Ngôn Tình' High-Key Waist-Up 60mm)!")

def wait_for_tasks(task_prefix_filter):
    while True:
        ensure_server_running()
        conn = sqlite3.connect(DB_PATH)
        cur = conn.cursor()
        cur.execute(f"""
            UPDATE tasks
            SET status='queued', thread_url=NULL, account_id=NULL, attempts=0, error=NULL
            WHERE name LIKE '{task_prefix_filter}' AND status='error'
        """)
        if cur.rowcount > 0:
            log(f"Auto-requeued {cur.rowcount} failed tasks matching {task_prefix_filter}.")
        conn.commit()
        rows = cur.execute(f"SELECT id, name, status, outputs FROM tasks WHERE name LIKE '{task_prefix_filter}' ORDER BY id").fetchall()
        conn.close()

        done_cnt = sum(1 for r in rows if r[2] == "done")
        run_cnt  = sum(1 for r in rows if r[2] == "running")
        que_cnt  = sum(1 for r in rows if r[2] == "queued")
        log(f"Progress [{task_prefix_filter}]: {done_cnt}/{len(rows)} done | running={run_cnt} | queued={que_cnt}")
        if done_cnt >= len(rows):
            return rows
        time.sleep(8)

def prepare_and_queue_stage2_camb(cama_rows):
    log("All 20 Cam A completed! Cropping Optical Axial Punch-In Guides (Image 5 -> Image 6 method) for Cam B...")
    cama_files = {}
    for tid, name, status, outputs_json in cama_rows:
        outs = json.loads(outputs_json or "[]")
        if outs and os.path.exists(outs[0].get("path", "")):
            cama_files[name] = outs[0]["path"]

    AXIAL_LOCK_PREFIX = (
        "Photorealistic 9:16 vertical High-Key Commercial Short-Drama 85mm f/1.8 Axial Cut-In Close-Up (exact optical zoom-in from Reference Image #1, ReelShort / Douyin commercial drama style). "
        "STRICT 100% CAMERA AXIS, POSE, POSITION, LIGHTING & BACKGROUND LOCK TO REFERENCE IMAGE #1: "
        "Keep 100% the exact same camera axis, character left/right placement, head orientation, hand gesture, prop, bright high-key softbox porcelain skin lighting, and creamy f/1.8 champagne bokeh background from Reference Image #1 — "
        "do NOT rotate the camera into an angled OTS shot, do NOT move any adjacent person in front of the lens, do NOT change standing/sitting posture. "
    )

    conn = sqlite3.connect(DB_PATH)
    cur = conn.cursor()
    now = time.time()

    for sc_idx, cama_refs, cama_prompt, camb_speaker_ref, (lp, tp, rp, bp), camb_detail in EP1_RPNG_SPECS:
        na = f"T01-DC-S{sc_idx:02d}-CamA"
        nb = f"T01-DC-S{sc_idx:02d}-CamB"
        pa = cama_files.get(na, "")
        out_a = os.path.join(STORYBOARD_DIR, f"Canh_{sc_idx:02d}_CamA_KhongGian.png")
        if pa:
            shutil.copy2(pa, out_a)
            shutil.copy2(pa, os.path.join(EP1_KF_DIR, f"SHOT_{sc_idx:02d}_muse.png"))
            shutil.copy2(pa, os.path.join(EP1_KF_DIR, f"SHOT_{sc_idx:02d}_9x16_preview.png"))

        # Crop the exact Chest-Up 9:16 Axial Punch-In Guide from Cam A
        im_a = Image.open(out_a).convert("RGB")
        w, h = im_a.size
        crop_guide = im_a.crop((int(w * lp), int(h * tp), int(w * rp), int(h * bp))).resize((540, 960), Image.Resampling.LANCZOS)
        anchor_fn = f"rpng_cama_axial_s{sc_idx:02d}.png"
        crop_guide.save(os.path.join(REFS_DIR, anchor_fn), "PNG")

        refs_b = [
            {"file": anchor_fn, "name": f"Reference Image #1 — Khung cắt dẫn hướng đồng trục 85mm từ Cam A Cảnh {sc_idx:02d} (KHÓA 100% TRỤC MÁY, VỊ TRÍ, ÁNH SÁNG & HẬU CẢNH)"},
            {"file": camb_speaker_ref, "name": f"Reference Image #2 — Khóa độ nét gương mặt nhân vật chính Cảnh {sc_idx:02d}"}
        ]
        prompt_b = AXIAL_LOCK_PREFIX + camb_detail + ZERO_TEXT_TAIL
        cur.execute("""
            UPDATE tasks
            SET prompt=?, refs=?, status='queued', progress=0, message='Đang đẩy cận đồng trục 85mm từ Cam A...',
                thread_url=NULL, account_id=NULL, attempts=0, error=NULL, outputs='[]', updated_at=?
            WHERE name=?
        """, (prompt_b, json.dumps(refs_b, ensure_ascii=False), now, nb))

    conn.commit()
    conn.close()
    log("Queued all 20 Stage-2 Cam B tasks (85mm f/1.8 Axial Punch-In locked to Cam A)!")

def assemble_final_boards(camb_rows):
    camb_files = {}
    for tid, name, status, outputs_json in camb_rows:
        outs = json.loads(outputs_json or "[]")
        if outs and os.path.exists(outs[0].get("path", "")):
            camb_files[name] = outs[0]["path"]

    pairs = []
    for sc_idx in range(1, 21):
        nb = f"T01-DC-S{sc_idx:02d}-CamB"
        pb = camb_files.get(nb, "")
        out_a = os.path.join(STORYBOARD_DIR, f"Canh_{sc_idx:02d}_CamA_KhongGian.png")
        out_b = os.path.join(STORYBOARD_DIR, f"Canh_{sc_idx:02d}_CamB_CanCanh_OTS.png")
        if pb:
            shutil.copy2(pb, out_b)
            shutil.copy2(pb, os.path.join(EP1_KF_DIR, f"SHOT_{sc_idx:02d}_T2_muse.png"))
        pairs.append((sc_idx, out_a, out_b))

    w, h = 270, 480
    for part_no, chunk in [(1, pairs[:10]), (2, pairs[10:])]:
        sheet = Image.new("RGB", (4 * w, 5 * (h + 36)), (18, 18, 22))
        draw = ImageDraw.Draw(sheet)
        for idx, (sc_idx, pa, pb) in enumerate(chunk):
            r, pair_col = divmod(idx, 2)
            x_a = (pair_col * 2) * w
            x_b = (pair_col * 2 + 1) * w
            y_top = r * (h + 36)
            if os.path.exists(pa):
                ima = Image.open(pa).convert("RGB").resize((w - 6, h), Image.Resampling.LANCZOS)
                sheet.paste(ima, (x_a + 3, y_top + 32))
            if os.path.exists(pb):
                imb = Image.open(pb).convert("RGB").resize((w - 6, h), Image.Resampling.LANCZOS)
                sheet.paste(imb, (x_b + 3, y_top + 32))
            draw.text((x_a + 8, y_top + 8), f"CANH {sc_idx:02d} - CAM A (60mm Trung Canh)", fill=(100, 230, 255))
            draw.text((x_b + 8, y_top + 8), f"CANH {sc_idx:02d} - CAM B (85mm Day Can Dong Truc)", fill=(255, 220, 100))
        for dst_dir in [STORYBOARD_DIR, ARTIFACT_DIR, SCRATCH_DIR]:
            sheet.save(os.path.join(dst_dir, f"Bang_Storyboard_Tap01_RPNG_Phan{part_no}.jpg"), quality=92)
        log(f"Saved RPNG Storyboard Sheet Part {part_no}!")

if __name__ == "__main__":
    prepare_all_rpng_refs()
    configure_5_workers()
    queue_stage1_cama()
    cama_rows = wait_for_tasks("T01-DC-S%-CamA")
    prepare_and_queue_stage2_camb(cama_rows)
    camb_rows = wait_for_tasks("T01-DC-S%-CamB")
    assemble_final_boards(camb_rows)
    log("🎉 ALL 40/40 'RẠP PHIM NGÔN TÌNH' HIGH-KEY MULTI-CAM KEYFRAMES COMPLETED!")
