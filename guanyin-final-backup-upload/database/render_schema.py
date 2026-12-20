#!/usr/bin/env python3
"""Render a high-resolution ER diagram to database/schema.png."""
from pathlib import Path
from PIL import Image, ImageDraw, ImageFont

OUT = Path(__file__).resolve().parent / "schema.png"
FONT_CANDIDATES = [
    Path(r"C:\Windows\Fonts\NotoSansTC-VF.ttf"),
    Path(r"C:\Windows\Fonts\msjh.ttc"),
    Path("/usr/share/fonts/opentype/noto/NotoSansCJK-Regular.ttc"),
]
FONT_PATH = next((candidate for candidate in FONT_CANDIDATES if candidate.exists()), None)
if FONT_PATH is None:
    raise SystemExit("找不到支援繁體中文的字型，請安裝 Noto Sans TC 或微軟正黑體。")

# Draw at 2x native resolution and keep all pixels in the delivered PNG.
SCALE = 2
WIDTH, HEIGHT = 1680, 1200
BG = "#F4F7FB"
INK = "#17324D"
MUTED = "#29445E"
BLUE = "#2161A6"
GREEN = "#26735A"
GOLD = "#A65E0A"
WHITE = "#FFFFFF"
LINE = "#7790A8"


def font(size: int) -> ImageFont.FreeTypeFont:
    loaded = ImageFont.truetype(str(FONT_PATH), size=size * SCALE)
    # Noto Sans TC is a variable font; a medium weight keeps fine strokes clear
    # in browser previews without making the diagram look heavy.
    if hasattr(loaded, "set_variation_by_axes"):
        loaded.set_variation_by_axes([550])
    return loaded


def pt(x: int, y: int) -> tuple[int, int]:
    return x * SCALE, y * SCALE


def box(rect: tuple[int, int, int, int]) -> tuple[int, int, int, int]:
    return tuple(value * SCALE for value in rect)


def card(draw: ImageDraw.ImageDraw, rect: tuple[int, int, int, int], title: str,
         rows: list[tuple[str, str]], accent: str, *, row_height: int = 39,
         label_column: int | None = None, compact: bool = False,
         title_size: int = 27) -> None:
    x1, y1, x2, y2 = rect
    draw.rounded_rectangle(box(rect), radius=18 * SCALE, fill=WHITE,
                           outline="#C8D5E2", width=2 * SCALE)
    draw.rounded_rectangle(box((x1, y1, x2, y1 + 58)), radius=18 * SCALE, fill=accent)
    draw.rectangle(box((x1, y1 + 38, x2, y1 + 58)), fill=accent)
    draw.text(pt(x1 + 22, y1 + 10), title, font=font(title_size), fill=WHITE)
    y = y1 + 75
    if label_column is None:
        label_column = 220 if x2 - x1 >= 400 else 188
    for key, label in rows:
        draw.text(pt(x1 + 20, y), key, font=font(15 if compact else 17), fill=INK)
        draw.text(pt(x1 + label_column, y + 2), label, font=font(12 if compact else 15), fill=MUTED)
        y += row_height


def main() -> None:
    image = Image.new("RGB", (WIDTH * SCALE, HEIGHT * SCALE), BG)
    draw = ImageDraw.Draw(image)
    draw.text(pt(64, 35), "觀音區地方知識資料庫｜ER Schema", font=font(38), fill=INK)
    draw.text(pt(67, 91), "MySQL／MariaDB · InnoDB · UTF-8 · 6 張資料表", font=font(20), fill=MUTED)

    # Draw relationship connectors behind cards.
    # documents has a self-reference for parent_doc_id.
    draw.line([pt(1095, 232), pt(1160, 232), pt(1160, 286), pt(1095, 286)], fill=LINE, width=3 * SCALE)
    draw.text(pt(1010, 286), "parent 1:N", font=font(15), fill=BLUE)
    # categories and documents each have a one-to-many relation to the bridge.
    draw.line([pt(450, 139), pt(450, 119), pt(1450, 119), pt(1450, 139)], fill=LINE, width=3 * SCALE)
    draw.text(pt(1110, 91), "categories 1:N doc_categories", font=font(15), fill=BLUE)
    draw.line([pt(1120, 418), pt(1280, 418)], fill=LINE, width=3 * SCALE)
    draw.text(pt(1152, 384), "1:N", font=font(17), fill=BLUE)
    # documents has one-to-many images, subtitles, and frames.
    draw.line([pt(620, 680), pt(620, 770), pt(260, 770), pt(260, 820)], fill=LINE, width=3 * SCALE)
    draw.text(pt(415, 739), "1:N", font=font(17), fill=BLUE)
    draw.line([pt(880, 680), pt(880, 820)], fill=LINE, width=3 * SCALE)
    draw.text(pt(895, 744), "1:N", font=font(17), fill=BLUE)
    draw.line([pt(1120, 522), pt(1162, 522), pt(1162, 714), pt(1280, 714)], fill=LINE, width=3 * SCALE)
    draw.text(pt(1172, 545), "1:N", font=font(17), fill=BLUE)

    card(draw, (55, 140, 460, 445), "categories｜分類", [
        ("category_id", "PK · BIGINT"),
        ("category_name", "UNIQUE · VARCHAR"),
        ("parent_id", "FK → categories"),
    ], GREEN, row_height=47, label_column=220)

    card(draw, (560, 140, 1120, 680), "documents｜文章與影片", [
        ("doc_id", "PK · VARCHAR"),
        ("parent_doc_id", "FK · 自關聯"),
        ("doc_type", "網頁或影片"),
        ("title / source_url", "標題與來源"),
        ("source_name / author", "網站及作者"),
        ("content", "LONGTEXT"),
        ("crawl_status / reason", "狀態與原因"),
        ("crawled_at / published_at", "DATETIME"),
        ("video_id / duration", "影片識別與時長"),
        ("transcription / notes", "逐字稿與備註"),
        ("frame_extraction_status", "畫格狀態"),
        ("其他欄位", "詳見 database.sql"),
    ], BLUE, row_height=38, label_column=300)

    card(draw, (1280, 140, 1625, 445), "doc_categories｜多重分類", [
        ("doc_id", "PK · FK → documents"),
        ("category_id", "PK · FK → categories"),
        ("複合主鍵", "doc_id + category_id"),
    ], GOLD, row_height=47, label_column=188, compact=True, title_size=19)

    card(draw, (55, 820, 460, 1080), "images｜圖片", [
        ("image_id", "PK · BIGINT"),
        ("doc_id", "FK → documents"),
        ("file_name / image_url", "檔案及來源"),
        ("caption / alt_text", "圖說及替代文字"),
        ("download_status", "狀態與 SHA-256 雜湊"),
    ], GREEN, row_height=36, label_column=220)

    card(draw, (560, 820, 1040, 1120), "subtitles｜字幕", [
        ("seg_id", "PK · BIGINT"),
        ("doc_id", "FK → documents"),
        ("segment_source", "平台／ASR／重點摘要"),
        ("segment_no", "來源內序號"),
        ("start_time / end_time", "DECIMAL 秒數"),
        ("subtitle_text", "LONGTEXT 文字"),
    ], BLUE, row_height=34, label_column=300)

    card(draw, (1280, 590, 1625, 890), "frames｜代表畫面", [
        ("frame_id", "PK · BIGINT"),
        ("doc_id", "FK → documents"),
        ("time_point", "DECIMAL 秒數"),
        ("file_name", "畫格檔案"),
        ("description", "畫面描述"),
        ("source_video", "YouTube 影片 ID"),
    ], GOLD, row_height=34, label_column=200, compact=True, title_size=23)

    draw.text(pt(1060, 1075), "連線標示一對多關係；資料表使用 InnoDB 外鍵。", font=font(18), fill=MUTED)
    draw.text(pt(1060, 1110), "frames 來自影片重點截圖；categories 以 parent_id 分上下兩層。", font=font(17), fill=MUTED)

    OUT.parent.mkdir(parents=True, exist_ok=True)
    image.save(OUT, format="PNG", optimize=True, dpi=(240, 240))
    print(OUT)


if __name__ == "__main__":
    main()

