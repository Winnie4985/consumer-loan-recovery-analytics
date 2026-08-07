-- ============================================================
-- Power BI 彙總表建置腳本 (v2 - 修正型別宣告問題)
-- 用途：讓Power BI只匯入聚合後的小表，不用扛226萬筆明細
-- 執行方式：DB Browser for SQLite → Execute SQL 分頁 → 貼上執行
-- 前提：train_model.py 已執行過，model_scores / model_coefficients 已有資料
--
-- 重要說明：SQLite 的 CREATE TABLE AS SELECT 不會保留計算欄位(SUM/ROUND等)
-- 的型別，會導致 ODBC 驅動把數值欄位誤判為文字，Power BI 只能選「計數」
-- 不能選「加總」。以下全部改用「明確宣告型別」的寫法。
-- ============================================================

DROP TABLE IF EXISTS smry_page1_overview;
CREATE TABLE smry_page1_overview (
    total_loan_count INTEGER,
    total_loan_amount REAL,
    resolved_default_rate REAL,
    overall_default_rate REAL,
    avg_int_rate REAL
);
INSERT INTO smry_page1_overview
SELECT
    COUNT(*),
    ROUND(SUM(loan_amnt), 0),
    ROUND(100.0 * SUM(CASE WHEN in_model_scope=1 AND is_default=1 THEN 1 ELSE 0 END)
        / SUM(CASE WHEN in_model_scope=1 THEN 1 ELSE 0 END), 2),
    ROUND(100.0 * SUM(CASE WHEN in_model_scope=1 AND is_default=1 THEN 1 ELSE 0 END)
        / COUNT(*), 2),
    ROUND(AVG(int_rate), 2)
FROM fact_loan;


DROP TABLE IF EXISTS smry_page1_yearly;
CREATE TABLE smry_page1_yearly (
    issue_year INTEGER,
    loan_count INTEGER,
    total_amount REAL,
    resolved_default_rate REAL,
    overall_default_rate REAL
);
INSERT INTO smry_page1_yearly
SELECT
    d.issue_year,
    COUNT(f.loan_id),
    ROUND(SUM(f.loan_amnt), 0),
    ROUND(100.0 * SUM(CASE WHEN f.in_model_scope=1 AND f.is_default=1 THEN 1 ELSE 0 END)
        / NULLIF(SUM(CASE WHEN f.in_model_scope=1 THEN 1 ELSE 0 END), 0), 2),
    ROUND(100.0 * SUM(CASE WHEN f.in_model_scope=1 AND f.is_default=1 THEN 1 ELSE 0 END)
        / COUNT(*), 2)
FROM fact_loan f JOIN dim_date d ON f.date_key = d.date_key
GROUP BY d.issue_year;


DROP TABLE IF EXISTS smry_page1_year_grade;
CREATE TABLE smry_page1_year_grade (
    issue_year INTEGER,
    grade TEXT,
    loan_count INTEGER,
    total_amount REAL
);
INSERT INTO smry_page1_year_grade
SELECT
    d.issue_year, g.grade,
    COUNT(f.loan_id),
    ROUND(SUM(f.loan_amnt), 0)
FROM fact_loan f
JOIN dim_date d ON f.date_key = d.date_key
JOIN dim_grade g ON f.grade_key = g.grade_key
GROUP BY d.issue_year, g.grade;


DROP TABLE IF EXISTS smry_page2_calibration;
CREATE TABLE smry_page2_calibration (
    decile INTEGER,
    loan_count INTEGER,
    avg_predicted_prob REAL,
    actual_default_rate REAL
);
INSERT INTO smry_page2_calibration
SELECT
    decile, COUNT(*),
    ROUND(AVG(predicted_prob) * 100, 2),
    ROUND(100.0 * SUM(is_default) / COUNT(*), 2)
FROM (
    SELECT f.is_default, ms.predicted_prob,
        NTILE(10) OVER (ORDER BY ms.predicted_prob) AS decile
    FROM model_scores ms JOIN fact_loan f ON f.loan_id = ms.loan_id
    WHERE ms.is_test_set = 1
)
GROUP BY decile ORDER BY decile;


DROP TABLE IF EXISTS smry_page2_grade_term;
CREATE TABLE smry_page2_grade_term (
    grade TEXT,
    term_months INTEGER,
    loan_count INTEGER,
    default_rate REAL
);
INSERT INTO smry_page2_grade_term
SELECT
    g.grade, f.term_months, COUNT(*),
    ROUND(100.0 * SUM(f.is_default) / COUNT(*), 2)
FROM fact_loan f JOIN dim_grade g ON f.grade_key = g.grade_key
WHERE f.in_model_scope = 1
GROUP BY g.grade, f.term_months;


DROP VIEW IF EXISTS smry_page2_odds_ratio;
DROP TABLE IF EXISTS smry_page2_odds_ratio;
CREATE TABLE smry_page2_odds_ratio (
    feature_label TEXT,
    odds_ratio REAL,
    coefficient REAL
);
INSERT INTO smry_page2_odds_ratio
SELECT
    REPLACE(REPLACE(feature_name, 'num__', ''), 'cat__', ''),
    ROUND(odds_ratio, 3),
    ROUND(coefficient, 4)
FROM model_coefficients
ORDER BY odds_ratio DESC;


DROP TABLE IF EXISTS smry_page3_threshold_curve;
CREATE TABLE smry_page3_threshold_curve (
    prob_threshold REAL,
    approval_rate REAL,
    approved_amount_pct REAL,
    approved_default_rate REAL
);
INSERT INTO smry_page3_threshold_curve
WITH bucketed AS (
    SELECT ROUND(ms.predicted_prob, 2) AS prob_bucket,
        COUNT(*) AS bucket_count,
        SUM(f.is_default) AS bucket_default_count,
        SUM(f.loan_amnt) AS bucket_amount
    FROM model_scores ms JOIN fact_loan f ON f.loan_id = ms.loan_id
    WHERE ms.is_test_set = 1
    GROUP BY prob_bucket
),
totals AS (SELECT SUM(bucket_count) AS total_count, SUM(bucket_amount) AS total_amount FROM bucketed)
SELECT
    b.prob_bucket,
    ROUND(100.0 * SUM(b.bucket_count) OVER (ORDER BY b.prob_bucket) / t.total_count, 2),
    ROUND(100.0 * SUM(b.bucket_amount) OVER (ORDER BY b.prob_bucket) / t.total_amount, 2),
    ROUND(100.0 * SUM(b.bucket_default_count) OVER (ORDER BY b.prob_bucket)
        / NULLIF(SUM(b.bucket_count) OVER (ORDER BY b.prob_bucket), 0), 2)
FROM bucketed b CROSS JOIN totals t
ORDER BY b.prob_bucket;


-- ---------- 確認建置結果 ----------
SELECT 'smry_page1_overview' AS table_name, COUNT(*) AS row_count FROM smry_page1_overview
UNION ALL
SELECT 'smry_page1_yearly', COUNT(*) FROM smry_page1_yearly
UNION ALL
SELECT 'smry_page1_year_grade', COUNT(*) FROM smry_page1_year_grade
UNION ALL
SELECT 'smry_page2_calibration', COUNT(*) FROM smry_page2_calibration
UNION ALL
SELECT 'smry_page2_grade_term', COUNT(*) FROM smry_page2_grade_term
UNION ALL
SELECT 'smry_page2_odds_ratio', COUNT(*) FROM smry_page2_odds_ratio
UNION ALL
SELECT 'smry_page3_threshold_curve', COUNT(*) FROM smry_page3_threshold_curve;
