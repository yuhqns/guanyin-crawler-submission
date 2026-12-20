# 觀音區資料庫匯入

這個資料夾是資料庫建置與資料匯入成果。Schema 使用 MySQL／MariaDB 與 `utf8mb4`（支援 XAMPP 常見版本），共 6 張表：`categories`、`documents`、`doc_categories`、`images`、`subtitles`、`frames`。`doc_categories` 用來正規化索引中一篇文件可以有多個 `topic` 的情形。

## 建立資料庫

先啟動 XAMPP 的 MySQL（MariaDB）及 Apache，再開啟瀏覽器到 `http://localhost/phpmyadmin/`，或點 XAMPP 控制面板 MySQL 那列的 **Admin**。在 phpMyAdmin：

1. 點上方 **匯入（Import）**。
2. 選擇本專案的 `database/database.sql`。
3. 按頁面下方 **匯入／執行（Go）**。

成功後左側應會出現 `guanyin_knowledge` 資料庫與資料表。

這會建立 `guanyin_knowledge` 資料庫及所有主鍵、外鍵、索引。

## 匯入 JSONL 與影片資料

```powershell
python -m pip install -r database/requirements.txt
$env:MYSQL_HOST = "127.0.0.1"
$env:MYSQL_PORT = "3306"
$env:MYSQL_USER = "root"
$env:MYSQL_PASSWORD = "你的 MySQL 密碼"
python database/import_data.py
```

XAMPP 常見預設連線是 host `127.0.0.1`、port `3306`、user `root`、密碼空白。如果你在 XAMPP 為 root 設了密碼，請將它填入 `MYSQL_PASSWORD`。程式預設讀取 `output/index.jsonl`、`output/videos/<文件ID>/*_subtitles.json` 及 `*_highlights.json`，匯入文件、分類關聯、圖片、平台字幕、Whisper 逐字稿、重點摘要，以及索引內實際存在的影片畫格。重跑會先清空這六張表再完整匯入，避免重複累加。資料庫和索引筆數不一致時，應以程式匯入完成後的 `SELECT COUNT(*)` 結果為準。

所有時間一律轉成台灣時間（UTC+8）再存入 MySQL `DATETIME`（爬蟲原始資料沒標時區的，視為 UTC 再加 8 小時）；分類分兩層：最上層「觀音區地方知識」，其餘主題的 `parent_id` 都指向它；`frames` 匯入 `output/videos/<文件ID>/highlights/` 裡的重點截圖，時間點取自檔名、說明取自 `*_highlights.json`；空字串、不合法日期和缺少的欄位以 `NULL` 表示。圖檔下載失敗的候選仍保留在 `images`，讓來源與下載狀態可供查詢；精確重複的圖片列會去重。多個主題拆成多筆 `doc_categories` 關聯。

若本機已有 `mysql` CLI，也可查詢筆數：

```sql
USE guanyin_knowledge;
SELECT 'categories' AS table_name, COUNT(*) AS row_count FROM categories
UNION ALL SELECT 'documents', COUNT(*) FROM documents
UNION ALL SELECT 'doc_categories', COUNT(*) FROM doc_categories
UNION ALL SELECT 'images', COUNT(*) FROM images
UNION ALL SELECT 'subtitles', COUNT(*) FROM subtitles
UNION ALL SELECT 'frames', COUNT(*) FROM frames;
```

`table_counts.txt` 只會由成功連線、寫入完成後的匯入程式產生正式筆數，避免把 JSONL 行數誤當成 MySQL 實際筆數。
