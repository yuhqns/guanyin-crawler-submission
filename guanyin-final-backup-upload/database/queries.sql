-- ============================================================
-- 觀音區地方知識資料庫：SQL 查詢
-- 資料庫：guanyin_knowledge（MySQL / MariaDB，utf8mb4）
-- 出題方向：讓觀音區的學生認識地方特色，也幫老師備課時快速找到教材
-- 每題前面註解：查詢目的（含用途標籤）、使用語法、講義單元
--   用途標籤：【備課】幫老師找教材　【學習】幫學生認識觀音　【資料品質】說明資料可信度與缺漏
-- ============================================================

USE guanyin_knowledge;


-- ============================================================
-- 第 0 部分：資料規模（作業說明指定）
-- ============================================================

-- Q00-1
-- 查詢目的：【資料品質】我們想要知道每張資料表有幾筆資料，以及全部總共幾筆
-- 使用語法：COUNT(*)、UNION ALL、子查詢
-- 講義單元：SQL 基礎（下）、SQL 進階（結合與子查詢）
SELECT 'categories' AS '資料表', COUNT(*) AS '筆數' FROM categories
UNION ALL SELECT 'documents',      COUNT(*) FROM documents
UNION ALL SELECT 'doc_categories', COUNT(*) FROM doc_categories
UNION ALL SELECT 'images',         COUNT(*) FROM images
UNION ALL SELECT 'subtitles',      COUNT(*) FROM subtitles
UNION ALL SELECT 'frames',         COUNT(*) FROM frames
UNION ALL SELECT '總計',
    (SELECT COUNT(*) FROM categories) + (SELECT COUNT(*) FROM documents)
  + (SELECT COUNT(*) FROM doc_categories) + (SELECT COUNT(*) FROM images)
  + (SELECT COUNT(*) FROM subtitles) + (SELECT COUNT(*) FROM frames);

-- Q00-2
-- 查詢目的：【資料品質】我們想要知道每張資料表有幾個欄位（information_schema 為作業說明指定的查法）
-- 使用語法：information_schema.COLUMNS、COUNT、GROUP BY、ORDER BY
-- 講義單元：SQL 基礎（下）
SELECT TABLE_NAME AS '資料表', COUNT(*) AS '欄位數'
FROM information_schema.COLUMNS
WHERE TABLE_SCHEMA = 'guanyin_knowledge'
GROUP BY TABLE_NAME
ORDER BY TABLE_NAME;


-- ============================================================
-- 第 1 部分：SQL 基礎（上）
-- ============================================================

-- Q01
-- 查詢目的：【備課】我們想要準備「海岸地景」單元，找出標題提到燈塔、沙丘或藻礁的文章，
--           並列出來源與發布日期，方便老師判斷哪篇適合當教材
-- 使用語法：SELECT、AS 別名、WHERE、LIKE、OR、ORDER BY
-- 講義單元：SQL 基礎（上）
SELECT doc_id AS '文件編號', title AS '標題', source_name AS '來源', published_at AS '發布日期'
FROM documents
WHERE title LIKE '%燈塔%'
   OR title LIKE '%沙丘%'
   OR title LIKE '%藻礁%'
ORDER BY doc_id;

-- Q02
-- 查詢目的：【資料品質】我們想要給學生可信的引用來源，列出網址屬於政府網站（gov.tw）的來源（不重複）
-- 使用語法：DISTINCT、WHERE、LIKE、ORDER BY
-- 講義單元：SQL 基礎（上）
SELECT DISTINCT source_name AS '政府網站來源'
FROM documents
WHERE source_url LIKE '%gov.tw%'
ORDER BY source_name;

-- Q03
-- 查詢目的：【學習】我們想要給學生觀音區的近期消息，列出 2024 年以後發布的文章，由新到舊
-- 使用語法：BETWEEN…AND、ORDER BY DESC
-- 講義單元：SQL 基礎（上）
SELECT doc_id AS '文件編號', LEFT(title, 30) AS '標題', source_name AS '來源', published_at AS '發布日期'
FROM documents
WHERE published_at BETWEEN '2024-01-01' AND '2026-12-31'
ORDER BY published_at DESC;

-- Q04
-- 查詢目的：【備課】老師上課想播「草漯沙丘」那一段影片，我們想要找出字幕或重點摘要提到「沙丘」的
--           時間點（秒），不用整支影片從頭看
-- 使用語法：LIKE、IN、ORDER BY 多欄
-- 講義單元：SQL 基礎（上）
SELECT doc_id AS '影片', segment_source AS '字幕來源', start_time AS '開始秒數', end_time AS '結束秒數',
       subtitle_text AS '內容'
FROM subtitles
WHERE subtitle_text LIKE '%沙丘%'
  AND segment_source IN ('platform', 'highlight')
ORDER BY doc_id, start_time;

-- Q05
-- 查詢目的：【備課】老師要教「蓮花」主題，我們想要知道有哪些「不同的網站」寫過蓮花，
--           讓老師可以比較不同來源的說法（同一網站只列一次）
-- 使用語法：DISTINCT、LIKE、AND、NOT、IS NULL、ORDER BY
-- 講義單元：SQL 基礎（上）
SELECT DISTINCT source_name AS '寫過蓮花的網站'
FROM documents
WHERE content LIKE '%蓮花%'
  AND crawl_status = 'success'
  AND NOT source_name IS NULL
ORDER BY source_name;


-- ============================================================
-- 第 2 部分：SQL 基礎（下）
-- ============================================================

-- Q06
-- 查詢目的：【學習】我們想要知道每個主題分類各有幾篇文章（作業說明指定）
-- 使用語法：COUNT、GROUP BY、ORDER BY（FROM 兩表 + WHERE 等值條件）
-- 講義單元：SQL 基礎（下）
SELECT C.category_name AS '分類', COUNT(*) AS '文章數'
FROM categories C, doc_categories R
WHERE C.category_id = R.category_id
GROUP BY C.category_name
ORDER BY COUNT(*) DESC;

-- Q07
-- 查詢目的：【備課】我們想要一份推薦閱讀清單：提供 3 篇以上觀音資料的網站前 5 名，
--           並列出它最新一篇的發布日期，讓老師知道哪個網站資料多、又夠新
-- 使用語法：IFNULL、COUNT、MAX、GROUP BY、HAVING、ORDER BY、LIMIT
-- 講義單元：SQL 基礎（下）
SELECT IFNULL(source_name, '未標示') AS '來源網站', COUNT(*) AS '文章數',
       IFNULL(MAX(published_at), '未標示') AS '最新一篇發布日'
FROM documents
GROUP BY source_name
HAVING COUNT(*) >= 3
ORDER BY COUNT(*) DESC
LIMIT 5;

-- Q08
-- 查詢目的：【備課】我們想要知道每個主題的教材有多豐富：各有幾篇文章、來自幾個「不同」網站、
--           資料年份從哪一年到哪一年，讓老師決定哪個主題資料夠用、哪個要自己再補
-- 使用語法：COUNT、COUNT(DISTINCT)、MIN、MAX、YEAR、GROUP BY（FROM 三表 + WHERE）
-- 講義單元：SQL 基礎（下）
SELECT C.category_name AS '主題', COUNT(*) AS '文章數',
       COUNT(DISTINCT D.source_name) AS '不同網站數',
       MIN(YEAR(D.published_at)) AS '最早年份', MAX(YEAR(D.published_at)) AS '最新年份'
FROM categories C, doc_categories R, documents D
WHERE C.category_id = R.category_id
  AND R.doc_id = D.doc_id
GROUP BY C.category_name
ORDER BY COUNT(*) DESC;

-- Q09
-- 查詢目的：【備課】我們想要一份影片重點畫面清單，時間寫成「第 X 分 Y 秒」，老師可以直接拖到那一段播放
-- 使用語法：CONCAT、FLOOR、%（取餘數）、LEFT、ORDER BY
-- 講義單元：SQL 基礎（下）
SELECT doc_id AS '影片',
       CONCAT('第 ', FLOOR(time_point / 60), ' 分 ', FLOOR(time_point) % 60, ' 秒') AS '時間',
       LEFT(description, 30) AS '畫面說明'
FROM frames
ORDER BY doc_id, time_point;

-- Q10-1
-- 查詢目的：【資料品質】我們想要知道各年份發布的文章數；沒有發布日期的歸為「未標示」
-- 使用語法：YEAR、IFNULL、COUNT、GROUP BY、ORDER BY
-- 講義單元：SQL 基礎（下）
SELECT IFNULL(YEAR(published_at), '未標示') AS '發布年份', COUNT(*) AS '文章數'
FROM documents
GROUP BY YEAR(published_at)
ORDER BY YEAR(published_at);

-- Q10-2
-- 查詢目的：【備課】我們想要找出「發布時間比爬取日早 3 年以上」的文章，提醒老師引用前
--           再確認內容（例如店家、活動、交通資訊可能已經改變）
-- 使用語法：DATE_ADD（INTERVAL -3 YEAR）、YEAR、相減、ORDER BY
-- 講義單元：SQL 基礎（下）
SELECT doc_id AS '文件編號', LEFT(title, 25) AS '標題', source_name AS '來源',
       published_at AS '發布日期',
       YEAR(crawled_at) - YEAR(published_at) AS '距爬取日約幾年'
FROM documents
WHERE published_at < DATE_ADD(crawled_at, INTERVAL -3 YEAR)
ORDER BY published_at;


-- ============================================================
-- 第 3 部分：NATURAL JOIN（影片示範、評分項目）
-- documents 與 images／frames 唯一的同名欄位是 doc_id
-- ============================================================

-- Q11-0
-- 查詢目的：【資料品質】我們想要確認 documents 與 images 之間只有 doc_id 一個同名欄位（NATURAL JOIN 只會用它結合）
-- 使用語法：information_schema.COLUMNS、自身結合、別名
-- 講義單元：SQL 進階（結合與子查詢）
SELECT D.COLUMN_NAME AS '兩表同名欄位'
FROM information_schema.COLUMNS D, information_schema.COLUMNS I
WHERE D.TABLE_SCHEMA = 'guanyin_knowledge' AND D.TABLE_NAME = 'documents'
  AND I.TABLE_SCHEMA = 'guanyin_knowledge' AND I.TABLE_NAME = 'images'
  AND D.COLUMN_NAME = I.COLUMN_NAME;

-- Q11
-- 查詢目的：【備課】老師做投影片要找圖，我們想要知道哪些文章已下載的圖片最多（前 10 名）
-- 使用語法：NATURAL JOIN、WHERE、GROUP BY、ORDER BY、LIMIT
-- 講義單元：SQL 進階（結合與子查詢）
SELECT doc_id AS '文件編號', LEFT(title, 25) AS '標題', COUNT(*) AS '已下載圖片數'
FROM documents NATURAL JOIN images
WHERE download_status = 'saved'
GROUP BY doc_id, title
ORDER BY COUNT(*) DESC, doc_id
LIMIT 10;

-- Q11-驗證
-- 查詢目的：【資料品質】我們想要用「FROM 兩表 + WHERE 等值條件」改寫 Q11 的結合，確認兩種寫法筆數相同
-- 使用語法：NATURAL JOIN、FROM 兩表 + WHERE、COUNT、UNION ALL
-- 講義單元：SQL 進階（結合與子查詢）
SELECT 'NATURAL JOIN' AS '寫法', COUNT(*) AS '筆數'
FROM documents NATURAL JOIN images
WHERE download_status = 'saved'
UNION ALL
SELECT 'FROM 兩表 + WHERE', COUNT(*)
FROM documents D, images I
WHERE D.doc_id = I.doc_id
  AND I.download_status = 'saved';

-- Q12
-- 查詢目的：【備課】我們想要一份上課播放清單：每個重點畫面配上影片標題、第幾分幾秒，
--           以及可以直接跳到那一秒的 YouTube 連結
-- 使用語法：NATURAL JOIN（documents、frames 以 doc_id 結合）、CONCAT、FLOOR、%、ORDER BY
-- 講義單元：SQL 進階（結合與子查詢）
SELECT LEFT(title, 12) AS '影片',
       CONCAT('第 ', FLOOR(time_point / 60), ' 分 ', FLOOR(time_point) % 60, ' 秒') AS '時間',
       LEFT(description, 20) AS '畫面說明',
       CONCAT('https://youtu.be/', video_id, '?t=', FLOOR(time_point)) AS '直接播放連結'
FROM documents NATURAL JOIN frames
WHERE doc_type = 'video'
ORDER BY doc_id, time_point;


-- ============================================================
-- 第 4 部分：Self Join（影片示範、評分項目）
-- ============================================================

-- Q13
-- 查詢目的：【學習】我們想要列出每個子分類與它的上層分類
--   同一張 categories 扮演兩個角色：C＝子分類，P＝上層分類（類似講義 employees 的 SupervisorID）
-- 使用語法：Self Join（兩個別名）、WHERE 等值條件、<> 排除自己配自己
-- 講義單元：SQL 進階（結合與子查詢）
SELECT C.category_id AS '子分類編號', C.category_name AS '子分類',
       P.category_id AS '上層編號', P.category_name AS '上層分類'
FROM categories C, categories P
WHERE C.parent_id = P.category_id
  AND C.category_id <> P.category_id
ORDER BY C.category_id;

-- Q14
-- 查詢目的：【資料品質】我們想要找出內容重複的文章（不同網址、同一內容），避免老師發給學生兩份一樣的資料
--   同一張 documents 扮演兩個角色：A＝先出現的文章，B＝重複的文章
-- 使用語法：Self Join、< 避免 (A,B)、(B,A) 重複出現
-- 講義單元：SQL 進階（結合與子查詢）
SELECT A.doc_id AS '文章A', B.doc_id AS '文章B', A.title AS '標題',
       A.source_url AS 'A網址', B.source_url AS 'B網址'
FROM documents A, documents B
WHERE A.duplicate_group = B.duplicate_group
  AND A.doc_id < B.doc_id;

-- Q15
-- 查詢目的：【學習】我們想要設計跨領域課程：哪兩個主題最常出現在「同一篇」文章裡
--   同一張 doc_categories 扮演兩個角色：A＝文章的一個主題，B＝同一篇文章的另一個主題
-- 使用語法：Self Join、< 避免主題組合重複、FROM 四表 + WHERE、COUNT、GROUP BY
-- 講義單元：SQL 進階（結合與子查詢）
SELECT X.category_name AS '主題一', Y.category_name AS '主題二', COUNT(*) AS '同時出現的文章數'
FROM doc_categories A, doc_categories B, categories X, categories Y
WHERE A.doc_id = B.doc_id
  AND A.category_id < B.category_id
  AND A.category_id = X.category_id
  AND B.category_id = Y.category_id
GROUP BY X.category_name, Y.category_name
ORDER BY COUNT(*) DESC;


-- ============================================================
-- 第 5 部分：UNION 與子查詢
-- ============================================================

-- Q16
-- 查詢目的：【備課】我們想要一份「燈塔」主題教材包：把網頁文章、影片重點摘要、影片截圖檔、
--           網頁圖片檔合在同一張表，用「類別」欄位標示資料來自哪裡（寫法同講義的 UNION 範例）
-- 使用語法：UNION、常數欄位、LIKE、CONCAT、FLOOR
-- 講義單元：SQL 進階（結合與子查詢）
SELECT '網頁文章' AS '類別', doc_id AS '編號', '—' AS '影片時間', LEFT(title, 30) AS '內容'
FROM documents
WHERE title LIKE '%燈塔%'
UNION
SELECT '影片重點摘要', doc_id, CONCAT('第 ', FLOOR(start_time / 60), ' 分'), LEFT(subtitle_text, 30)
FROM subtitles
WHERE subtitle_text LIKE '%燈塔%'
  AND segment_source = 'highlight'
UNION
SELECT '影片截圖', doc_id, CONCAT('第 ', FLOOR(time_point / 60), ' 分'), file_name
FROM frames
WHERE description LIKE '%燈塔%'
UNION
SELECT '網頁圖片', doc_id, '—', file_name
FROM images
WHERE download_status = 'saved'
  AND (caption LIKE '%燈塔%' OR alt_text LIKE '%燈塔%');

-- Q17
-- 查詢目的：【備課】我們想要找出屬於「歷史文化與信仰」、而且有圖片可以放進投影片的文章，
--           並算出每篇可用的圖片張數，圖片多的排前面
-- 使用語法：子查詢 IN（兩層巢狀）、EXISTS、SELECT 內的子查詢
-- 講義單元：SQL 進階（結合與子查詢）
SELECT doc_id AS '文件編號', LEFT(title, 25) AS '標題', source_name AS '來源',
       (SELECT COUNT(*) FROM images I
        WHERE I.doc_id = D.doc_id AND I.download_status = 'saved') AS '可用圖片數'
FROM documents D
WHERE doc_id IN (
        SELECT doc_id FROM doc_categories
        WHERE category_id = (
            SELECT category_id FROM categories
            WHERE category_name = '歷史文化與信仰'))
  AND EXISTS (
        SELECT * FROM images I
        WHERE I.doc_id = D.doc_id
          AND I.download_status = 'saved')
ORDER BY 4 DESC, doc_id;

-- Q18
-- 查詢目的：【學習】我們想要找出最長的一支影片，適合當作觀音區的完整導覽
-- 使用語法：子查詢、>= ALL、CONCAT、FLOOR
-- 講義單元：SQL 進階（結合與子查詢）
SELECT doc_id AS '影片', LEFT(title, 30) AS '標題',
       CONCAT(FLOOR(duration_seconds / 60), ' 分 ', FLOOR(duration_seconds) % 60, ' 秒') AS '長度'
FROM documents
WHERE doc_type = 'video'
  AND duration_seconds >= ALL (SELECT duration_seconds FROM documents WHERE doc_type = 'video');
