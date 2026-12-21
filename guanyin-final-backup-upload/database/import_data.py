#!/usr/bin/env python3
"""Import output/index.jsonl and available video captions into MySQL 8.

Install the connector with ``python -m pip install mysql-connector-python``.
Set MYSQL_HOST, MYSQL_PORT, MYSQL_USER, MYSQL_PASSWORD and MYSQL_DATABASE,
or pass the matching command-line options.  The target database must already
have the schema from database.sql applied.

Run from the project root:
    python database/import_data.py
"""
from __future__ import annotations

import argparse
import json
import os
import re
import sys
from datetime import datetime, timedelta, timezone
from decimal import Decimal, InvalidOperation
from pathlib import Path
from typing import Any

try:
    import mysql.connector
except ImportError as exc:  # pragma: no cover - environment dependent
    raise SystemExit(
        "缺少 mysql-connector-python，請先執行："
        "python -m pip install mysql-connector-python"
    ) from exc

ROOT = Path(__file__).resolve().parent.parent
DEFAULT_INDEX = ROOT / "output" / "index.jsonl"
DEFAULT_VIDEO_ROOT = ROOT / "output" / "videos"

# All DATETIME values are stored as Taiwan local time (UTC+8).
TAIWAN_TZ = timezone(timedelta(hours=8))
# Top-level category; every topic from index.jsonl becomes its child.
ROOT_CATEGORY = "觀音區地方知識"
# Group decision: rename the catch-all topic so it is not confused with the root.
TOPIC_RENAMES = {"地方知識": "公共機關與綜合資訊"}
# Group decision: per-document topic corrections (doc_id -> topics).
DOC_TOPIC_OVERRIDES = {"page016": ["自然景觀與生態"]}  # 大堀溪（溪流）


def doc_topics(row: dict[str, Any]) -> list[str]:
    """Topics of one index.jsonl row after the group's renames and corrections."""
    doc_id = str(row.get("id") or "").strip()
    raw = DOC_TOPIC_OVERRIDES.get(doc_id)
    if raw is None:
        raw = row.get("topic") if isinstance(row.get("topic"), list) else [row.get("topic")]
    names = []
    for topic in raw:
        name = str(topic or "").strip()
        if name:
            names.append(TOPIC_RENAMES.get(name, name))
    return names

# Highlight screenshots: output/videos/<doc_id>/highlights/hl_<no>_<HH>-<MM>-<SS>.jpg
HIGHLIGHT_IMAGE_RE = re.compile(r"hl_(\d+)_(\d{2})-(\d{2})-(\d{2})\.(?:jpg|jpeg|png|webp)$", re.IGNORECASE)

DOCUMENT_COLUMNS = (
    "doc_id", "parent_doc_id", "doc_type", "title", "source_url", "source_name",
    "content", "crawl_status", "crawl_reason", "crawled_at", "published_at", "author",
    "depth", "source_type", "final_url", "http_status", "parser_note", "video_id",
    "duration_seconds", "caption_available", "caption_note", "transcription",
    "transcription_available", "transcription_language", "transcription_source",
    "transcription_note", "downloaded_audio", "frame_extraction_status",
    "frame_extraction_note", "local_video_file", "duplicate_group",
)


def parse_datetime(value: Any, *, date_only: bool = False) -> datetime | None:
    if value is None or not str(value).strip():
        return None
    raw = str(value).strip()
    try:
        parsed = datetime.fromisoformat(raw.replace("Z", "+00:00"))
    except ValueError:
        # Unknown / malformed dates are kept as SQL NULL rather than aborting import.
        return None
    if parsed.tzinfo is None:
        # Naive timestamps from this crawler denote UTC by project convention.
        parsed = parsed.replace(tzinfo=timezone.utc)
    # MySQL DATETIME has no timezone field; store every time as Taiwan time (UTC+8).
    parsed = parsed.astimezone(TAIWAN_TZ).replace(tzinfo=None)
    if date_only:
        return parsed.replace(hour=0, minute=0, second=0, microsecond=0)
    return parsed


def parse_int(value: Any) -> int | None:
    if value is None or str(value).strip() == "":
        return None
    try:
        return int(value)
    except (TypeError, ValueError):
        return None


def parse_decimal(value: Any) -> Decimal | None:
    if value is None or str(value).strip() == "":
        return None
    try:
        number = Decimal(str(value))
        return number if number.is_finite() else None
    except (InvalidOperation, TypeError, ValueError):
        return None


def as_bool(value: Any) -> bool:
    if isinstance(value, str):
        return value.strip().lower() in {"1", "true", "yes", "y"}
    return bool(value)


def read_jsonl(path: Path) -> list[dict[str, Any]]:
    rows: list[dict[str, Any]] = []
    with path.open("r", encoding="utf-8-sig") as stream:
        for line_no, line in enumerate(stream, 1):
            if not line.strip():
                continue
            try:
                value = json.loads(line)
            except json.JSONDecodeError as exc:
                raise ValueError(f"{path}:{line_no}: JSON 格式錯誤：{exc}") from exc
            if not isinstance(value, dict):
                raise ValueError(f"{path}:{line_no}: 每一行必須是 JSON 物件")
            rows.append(value)
    return rows


def load_highlights(video_root: Path) -> dict[str, list[dict[str, Any]]]:
    """Read editor-reviewed/available highlight exports, if present."""
    found: dict[str, list[dict[str, Any]]] = {}
    if not video_root.exists():
        return found
    # Use a non-recursive glob per video directory, avoiding unrelated JSON files.
    for directory in sorted(video_root.iterdir()):
        if not directory.is_dir():
            continue
        for path in sorted(directory.glob("*_highlights.json")):
            try:
                value = json.loads(path.read_text(encoding="utf-8-sig"))
            except (OSError, json.JSONDecodeError) as exc:
                print(f"警告：略過無法讀取的重點檔 {path}：{exc}", file=sys.stderr)
                continue
            key = str(value.get("video_id") or directory.name)
            found[key] = [x for x in value.get("highlights", []) if isinstance(x, dict)]
    return found


def highlight_start(cue: str, cue_map: dict[str, Decimal | None]) -> Decimal | None:
    match = re.fullmatch(r"c?(\d+)", str(cue or "").strip(), flags=re.IGNORECASE)
    return cue_map.get(f"c{int(match.group(1)):03d}") if match else None


def normalize_document(row: dict[str, Any]) -> dict[str, Any]:
    values: dict[str, Any] = {
        "doc_id": str(row.get("id") or "").strip(),
        "parent_doc_id": str(row.get("parent_id") or "").strip() or None,
        "doc_type": row.get("type") if row.get("type") in {"webpage", "video"} else "webpage",
        "title": str(row.get("title") or "").strip() or None,
        "source_url": str(row.get("source_url") or "").strip() or None,
        "source_name": str(row.get("source_name") or "").strip() or None,
        "content": row.get("content") or None,
        "crawl_status": str(row.get("crawl_status") or "").strip() or None,
        "crawl_reason": str(row.get("crawl_reason") or "").strip() or None,
        "crawled_at": parse_datetime(row.get("crawled_at")),
        "published_at": parse_datetime(row.get("published_at"), date_only=True),
        "author": str(row.get("author") or "").strip() or None,
        "depth": parse_int(row.get("depth")) or 0,
        "source_type": str(row.get("source_type") or "").strip() or None,
        "final_url": str(row.get("final_url") or "").strip() or None,
        "http_status": parse_int(row.get("http_status")),
        "parser_note": str(row.get("parser_note") or "").strip() or None,
        "video_id": str(row.get("video_id") or "").strip() or None,
        "duration_seconds": parse_decimal(row.get("duration_seconds")),
        "caption_available": as_bool(row.get("caption_available")),
        "caption_note": str(row.get("caption_note") or "").strip() or None,
        "transcription": row.get("transcription") or None,
        "transcription_available": as_bool(row.get("transcription_available")),
        "transcription_language": str(row.get("transcription_language") or "").strip() or None,
        "transcription_source": str(row.get("transcription_source") or "").strip() or None,
        "transcription_note": str(row.get("transcription_note") or "").strip() or None,
        "downloaded_audio": as_bool(row.get("downloaded_audio")),
        "frame_extraction_status": str(row.get("frame_extraction_status") or "").strip() or None,
        "frame_extraction_note": str(row.get("frame_extraction_note") or "").strip() or None,
        "local_video_file": str(row.get("local_video_file") or "").strip() or None,
        "duplicate_group": str(row.get("duplicate_group") or "").strip() or None,
    }
    return values


def import_all(connection: Any, rows: list[dict[str, Any]], video_root: Path) -> dict[str, int]:
    # Keep every document's parent available before writing its self-reference.
    rows = [row for row in rows if str(row.get("id") or "").strip()]
    ids = {str(row["id"]).strip() for row in rows}
    for row in rows:
        parent = str(row.get("parent_id") or "").strip()
        if parent and parent not in ids:
            print(f"警告：文件 {row['id']} 的父文件 {parent} 不存在，將父 ID 設為 NULL", file=sys.stderr)
            row["parent_id"] = ""

    cursor = connection.cursor()
    try:
        # Stable IDs and replace-in-place semantics make reruns idempotent.
        cursor.execute("SET FOREIGN_KEY_CHECKS = 0")
        for table in ("frames", "subtitles", "images", "doc_categories", "documents", "categories"):
            cursor.execute(f"DELETE FROM `{table}`")
        # Restart numbering at 1 so reruns give the same IDs (category_id, image_id, ...).
        # Note: ALTER TABLE commits implicitly, so a failed import leaves these tables empty
        # instead of rolling back to the old data; just rerun the import.
        for table in ("frames", "subtitles", "images", "categories"):
            cursor.execute(f"ALTER TABLE `{table}` AUTO_INCREMENT = 1")
        cursor.execute("SET FOREIGN_KEY_CHECKS = 1")

        category_names = sorted({name for row in rows for name in doc_topics(row)})
        # Two-level hierarchy: one root category with every topic under it,
        # so categories.parent_id can be used for a Self Join.
        cursor.execute(
            "INSERT INTO categories (category_name, parent_id) VALUES (%s, NULL)", (ROOT_CATEGORY,)
        )
        root_category_id = cursor.lastrowid
        for name in category_names:
            if name == ROOT_CATEGORY:
                continue
            cursor.execute(
                "INSERT INTO categories (category_name, parent_id) VALUES (%s, %s)",
                (name, root_category_id),
            )
        cursor.execute("SELECT category_id, category_name FROM categories")
        category_ids = {name: category_id for category_id, name in cursor.fetchall()}

        placeholders = ", ".join(["%s"] * len(DOCUMENT_COLUMNS))
        columns = ", ".join(f"`{column}`" for column in DOCUMENT_COLUMNS)
        document_sql = f"INSERT INTO documents ({columns}) VALUES ({placeholders})"
        document_values = [normalize_document(row) for row in rows]
        if document_values:
            # Insert with a NULL parent first so source row order never affects FK checks.
            cursor.executemany(
                document_sql,
                [tuple(None if c == "parent_doc_id" else item[c] for c in DOCUMENT_COLUMNS)
                 for item in document_values],
            )
            cursor.executemany(
                "UPDATE documents SET parent_doc_id = %s WHERE doc_id = %s",
                [(item["parent_doc_id"], item["doc_id"])
                 for item in document_values if item["parent_doc_id"]],
            )

        category_links: set[tuple[str, int]] = set()
        for row in rows:
            for name in doc_topics(row):
                if name in category_ids:
                    category_links.add((str(row["id"]).strip(), category_ids[name]))
        if category_links:
            cursor.executemany(
                "INSERT INTO doc_categories (doc_id, category_id) VALUES (%s, %s)",
                sorted(category_links),
            )

        image_values: set[tuple[Any, ...]] = set()
        for row in rows:
            doc_id = str(row["id"]).strip()
            for image in row.get("images") or []:
                if not isinstance(image, dict):
                    continue
                # Prevent accidental duplicate rows if a damaged JSONL repeats an image.
                value = (
                    doc_id,
                    str(image.get("file") or "").strip() or None,
                    str(image.get("source_url") or "").strip() or None,
                    str(image.get("caption") or "").strip() or None,
                    str(image.get("alt") or "").strip() or None,
                    str(image.get("download_status") or "").strip() or None,
                    str(image.get("sha256") or "").strip() or None,
                )
                image_values.add(value)
        if image_values:
            cursor.executemany(
                """INSERT INTO images
                   (doc_id, file_name, image_url, caption, alt_text, download_status, sha256)
                   VALUES (%s, %s, %s, %s, %s, %s, %s)""",
                sorted(image_values, key=lambda value: (value[0], value[2] or "", value[1] or "")),
            )

        transcript_values: set[tuple[Any, ...]] = set()
        highlight_by_video = load_highlights(video_root)
        for row in rows:
            doc_id = str(row["id"]).strip()
            video_id = str(row.get("video_id") or "").strip()
            if row.get("type") != "video":
                continue
            cue_map: dict[str, Decimal | None] = {}
            # Platform captions are imported from the structured, source-specific export.
            subtitle_path = video_root / doc_id / f"{doc_id}_subtitles.json"
            if subtitle_path.is_file():
                try:
                    subtitle_json = json.loads(subtitle_path.read_text(encoding="utf-8-sig"))
                except (OSError, json.JSONDecodeError) as exc:
                    print(f"警告：略過字幕檔 {subtitle_path}：{exc}", file=sys.stderr)
                else:
                    for number, cue in enumerate(subtitle_json.get("cues", []), 1):
                        if not isinstance(cue, dict) or not str(cue.get("text") or "").strip():
                            continue
                        start = parse_decimal(cue.get("start"))
                        end = parse_decimal(cue.get("end"))
                        segment_key = str(cue.get("id") or f"c{number:03d}")
                        cue_map[segment_key] = start
                        transcript_values.add((doc_id, "platform", number, start, end, str(cue["text"]).strip()))

            # The crawler stores Whisper segments in index.jsonl.
            segments = row.get("transcription_segments") or []
            for number, segment in enumerate(segments, 1):
                if not isinstance(segment, dict) or not str(segment.get("text") or "").strip():
                    continue
                transcript_values.add((
                    doc_id,
                    "transcription",
                    number,
                    parse_decimal(segment.get("start_seconds")),
                    parse_decimal(segment.get("end_seconds")),
                    str(segment["text"]).strip(),
                ))

            # Highlight notes are useful searchable segments, with their timestamp linked to the source cue.
            highlights = highlight_by_video.get(video_id, [])
            for number, highlight in enumerate(highlights, 1):
                title = str(highlight.get("title") or "").strip()
                summary = str(highlight.get("summary") or "").strip()
                text = f"{title}：{summary}" if title and summary else title or summary
                if not text:
                    continue
                start = highlight_start(str(highlight.get("cue") or ""), cue_map)
                transcript_values.add((doc_id, "highlight", number, start, None, text))

        if transcript_values:
            cursor.executemany(
                """INSERT INTO subtitles
                   (doc_id, segment_source, segment_no, start_time, end_time, subtitle_text)
                   VALUES (%s, %s, %s, %s, %s, %s)""",
                sorted(transcript_values, key=lambda value: (value[0], value[1], value[2])),
            )

        frame_values: set[tuple[Any, ...]] = set()
        for row in rows:
            doc_id = str(row["id"]).strip()
            for frame in row.get("video_frames") or []:
                if not isinstance(frame, dict):
                    continue
                value = (
                    doc_id,
                    parse_decimal(frame.get("seconds")),
                    str(frame.get("file") or "").strip() or None,
                    str(frame.get("description") or "").strip() or None,
                    str(frame.get("source_video") or "").strip() or None,
                )
                frame_values.add(value)

        # Highlight screenshots (output/videos/<doc_id>/highlights/hl_NN_HH-MM-SS.jpg)
        # are the representative frames; highlight NN in *_highlights.json describes frame NN.
        for row in rows:
            doc_id = str(row["id"]).strip()
            if row.get("type") != "video":
                continue
            video_id = str(row.get("video_id") or "").strip() or None
            highlight_dir = video_root / doc_id / "highlights"
            if not highlight_dir.is_dir():
                continue
            notes = highlight_by_video.get(video_id or "", [])
            for path in sorted(highlight_dir.iterdir()):
                match = HIGHLIGHT_IMAGE_RE.fullmatch(path.name)
                if not match:
                    continue
                number, hours, minutes, seconds = (int(part) for part in match.groups())
                note = notes[number - 1] if 0 < number <= len(notes) else {}
                title = str(note.get("title") or "").strip()
                summary = str(note.get("summary") or "").strip()
                description = f"{title}：{summary}" if title and summary else title or summary or None
                frame_values.add((
                    doc_id,
                    Decimal(hours * 3600 + minutes * 60 + seconds),
                    path.relative_to(video_root.parent).as_posix(),
                    description,
                    video_id,
                ))
        if frame_values:
            cursor.executemany(
                """INSERT INTO frames (doc_id, time_point, file_name, description, source_video)
                   VALUES (%s, %s, %s, %s, %s)""",
                sorted(frame_values, key=lambda value: (value[0], value[1] or Decimal("0"), value[2] or "")),
            )

        connection.commit()
        counts: dict[str, int] = {}
        for table in ("categories", "documents", "doc_categories", "images", "subtitles", "frames"):
            cursor.execute(f"SELECT COUNT(*) FROM `{table}`")
            counts[table] = int(cursor.fetchone()[0])
        return counts
    except Exception:
        connection.rollback()
        raise
    finally:
        cursor.close()


def write_counts(path: Path, counts: dict[str, int], *, database: str, host: str, port: int) -> None:
    labels = {
        "categories": "categories（分類）",
        "documents": "documents（文章與影片）",
        "doc_categories": "doc_categories（文件分類關聯）",
        "images": "images（圖片）",
        "subtitles": "subtitles（字幕與逐字稿）",
        "frames": "frames（影片代表畫面）",
    }
    lines = [
        "MySQL 實際查詢筆數",
        f"資料庫：{database}",
        f"MySQL 連線：{host}:{port}",
        f"查詢時間：{datetime.now().astimezone().isoformat(timespec='seconds')}",
        "",
    ]
    lines.extend(f"SELECT COUNT(*) FROM {table}: {counts[table]} 筆 — {labels[table]}" for table in labels)
    lines += ["", "各表數字由 import_data.py 連線匯入完成後直接執行 SELECT COUNT(*) 取得。"]
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text("\n".join(lines) + "\n", encoding="utf-8")


def main() -> None:
    parser = argparse.ArgumentParser(description="匯入爬蟲索引及影片字幕到 MySQL")
    parser.add_argument("--index", type=Path, default=DEFAULT_INDEX, help="output/index.jsonl 路徑")
    parser.add_argument("--video-root", type=Path, default=DEFAULT_VIDEO_ROOT, help="影片字幕與重點 JSON 資料夾")
    parser.add_argument("--host", default=os.getenv("MYSQL_HOST", "127.0.0.1"))
    parser.add_argument("--port", type=int, default=int(os.getenv("MYSQL_PORT", "3306")))
    parser.add_argument("--user", default=os.getenv("MYSQL_USER", "root"))
    parser.add_argument("--password", default=os.getenv("MYSQL_PASSWORD", ""))
    parser.add_argument("--database", default=os.getenv("MYSQL_DATABASE", "guanyin_knowledge"))
    parser.add_argument("--counts", type=Path, default=ROOT / "database" / "table_counts.txt")
    args = parser.parse_args()

    if not args.index.is_file():
        parser.error(f"找不到索引檔：{args.index}")
    rows = read_jsonl(args.index)
    config = {
        "host": args.host,
        "port": args.port,
        "user": args.user,
        "password": args.password,
        "database": args.database,
        "charset": "utf8mb4",
        "collation": "utf8mb4_unicode_ci",
        "autocommit": False,
    }
    try:
        connection = mysql.connector.connect(**config)
        try:
            counts = import_all(connection, rows, args.video_root)
        finally:
            connection.close()
    except mysql.connector.Error as exc:
        raise SystemExit(f"MySQL 匯入失敗：{exc}") from exc
    write_counts(args.counts, counts, database=args.database, host=args.host, port=args.port)
    print(f"匯入完成：{len(rows)} 筆文件索引；筆數已寫入 {args.counts}")
    for table, count in counts.items():
        print(f"{table}: {count}")


if __name__ == "__main__":
    main()

