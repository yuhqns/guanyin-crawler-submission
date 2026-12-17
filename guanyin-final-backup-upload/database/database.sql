-- MySQL 8.0 schema for the Guanyin District local knowledge collection.
-- Run from the project root with: mysql -u <user> -p < database/database.sql
CREATE DATABASE IF NOT EXISTS guanyin_knowledge
  CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci;
USE guanyin_knowledge;

CREATE TABLE IF NOT EXISTS categories (
    category_id BIGINT UNSIGNED NOT NULL AUTO_INCREMENT,
    category_name VARCHAR(100) NOT NULL,
    parent_id BIGINT UNSIGNED NULL,
    PRIMARY KEY (category_id),
    UNIQUE KEY uq_categories_name (category_name),
    CONSTRAINT fk_categories_parent FOREIGN KEY (parent_id)
        REFERENCES categories(category_id) ON DELETE SET NULL ON UPDATE CASCADE
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

CREATE TABLE IF NOT EXISTS documents (
    doc_id VARCHAR(64) NOT NULL,
    parent_doc_id VARCHAR(64) NULL,
    doc_type ENUM('webpage', 'video') NOT NULL,
    title TEXT NULL,
    source_url TEXT NULL,
    source_name VARCHAR(512) NULL,
    content LONGTEXT NULL,
    crawl_status VARCHAR(32) NULL,
    crawl_reason TEXT NULL,
    crawled_at DATETIME(6) NULL,
    published_at DATETIME NULL,
    author VARCHAR(512) NULL,
    depth INT UNSIGNED NOT NULL DEFAULT 0,
    source_type VARCHAR(32) NULL,
    final_url TEXT NULL,
    http_status SMALLINT UNSIGNED NULL,
    parser_note TEXT NULL,
    video_id VARCHAR(32) NULL,
    duration_seconds DECIMAL(12,3) NULL,
    caption_available BOOLEAN NOT NULL DEFAULT FALSE,
    caption_note TEXT NULL,
    transcription LONGTEXT NULL,
    transcription_available BOOLEAN NOT NULL DEFAULT FALSE,
    transcription_language VARCHAR(32) NULL,
    transcription_source VARCHAR(64) NULL,
    transcription_note TEXT NULL,
    downloaded_audio BOOLEAN NOT NULL DEFAULT FALSE,
    frame_extraction_status VARCHAR(32) NULL,
    frame_extraction_note TEXT NULL,
    local_video_file VARCHAR(512) NULL,
    duplicate_group VARCHAR(64) NULL,
    PRIMARY KEY (doc_id),
    KEY idx_documents_type (doc_type),
    KEY idx_documents_status (crawl_status),
    KEY idx_documents_video_id (video_id),
    CONSTRAINT fk_documents_parent FOREIGN KEY (parent_doc_id)
        REFERENCES documents(doc_id) ON DELETE SET NULL ON UPDATE CASCADE
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

-- topic is multi-valued in output/index.jsonl, so keep it normalized here.
CREATE TABLE IF NOT EXISTS doc_categories (
    doc_id VARCHAR(64) NOT NULL,
    category_id BIGINT UNSIGNED NOT NULL,
    PRIMARY KEY (doc_id, category_id),
    KEY idx_doc_categories_category (category_id),
    CONSTRAINT fk_doc_categories_document FOREIGN KEY (doc_id)
        REFERENCES documents(doc_id) ON DELETE CASCADE ON UPDATE CASCADE,
    CONSTRAINT fk_doc_categories_category FOREIGN KEY (category_id)
        REFERENCES categories(category_id) ON DELETE RESTRICT ON UPDATE CASCADE
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

CREATE TABLE IF NOT EXISTS images (
    image_id BIGINT UNSIGNED NOT NULL AUTO_INCREMENT,
    doc_id VARCHAR(64) NOT NULL,
    file_name VARCHAR(1024) NULL,
    image_url TEXT NULL,
    caption TEXT NULL,
    alt_text TEXT NULL,
    download_status VARCHAR(32) NULL,
    sha256 CHAR(64) NULL,
    PRIMARY KEY (image_id),
    KEY idx_images_doc (doc_id),
    CONSTRAINT fk_images_document FOREIGN KEY (doc_id)
        REFERENCES documents(doc_id) ON DELETE CASCADE ON UPDATE CASCADE
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

CREATE TABLE IF NOT EXISTS subtitles (
    seg_id BIGINT UNSIGNED NOT NULL AUTO_INCREMENT,
    doc_id VARCHAR(64) NOT NULL,
    segment_source ENUM('platform', 'transcription', 'highlight') NOT NULL,
    segment_no INT UNSIGNED NOT NULL,
    start_time DECIMAL(12,3) NULL,
    end_time DECIMAL(12,3) NULL,
    subtitle_text LONGTEXT NOT NULL,
    PRIMARY KEY (seg_id),
    UNIQUE KEY uq_subtitles_document_source_no (doc_id, segment_source, segment_no),
    KEY idx_subtitles_doc_start (doc_id, start_time),
    CONSTRAINT fk_subtitles_document FOREIGN KEY (doc_id)
        REFERENCES documents(doc_id) ON DELETE CASCADE ON UPDATE CASCADE
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

CREATE TABLE IF NOT EXISTS frames (
    frame_id BIGINT UNSIGNED NOT NULL AUTO_INCREMENT,
    doc_id VARCHAR(64) NOT NULL,
    time_point DECIMAL(12,3) NULL,
    file_name VARCHAR(1024) NULL,
    description TEXT NULL,
    source_video VARCHAR(512) NULL,
    PRIMARY KEY (frame_id),
    KEY idx_frames_doc_time (doc_id, time_point),
    CONSTRAINT fk_frames_document FOREIGN KEY (doc_id)
        REFERENCES documents(doc_id) ON DELETE CASCADE ON UPDATE CASCADE
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

