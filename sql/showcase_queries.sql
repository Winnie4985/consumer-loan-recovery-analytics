-- ============================================================
-- 信貸違約風險評分模型 - 10個展示查詢
-- 資料庫: loan_risk.db
-- ============================================================

-- 1. 資料品質檢查：各狀態類別筆數與是否納入建模範疇
SELECT
    loan_status_raw,
    in_model_scope,
    COUNT(f.loan_id) AS loan_count
FROM dim_status s
JOIN fact_loan f ON f.status_key = s.status_key
GROUP BY loan_status_raw, in_model_scope
ORDER BY loan_count DESC;


-- 2. 已定案違約率 vs 全體違約率（分母定義比較）
SELECT
    ROUND(100.0 * SUM(CASE WHEN in_model_scope=1 AND is_default=1 THEN 1 ELSE 0 END)
        / SUM(CASE WHEN in_model_scope=1 THEN 1 ELSE 0 END), 2) AS resolved_default_rate,
    ROUND(100.0 * SUM(CASE WHEN in_model_scope=1 AND is_default=1 THEN 1 ELSE 0 END)
        / COUNT(*), 2) AS overall_default_rate
FROM fact_loan;


-- 3. 年度放款規模與違約率趨勢
SELECT
    d.issue_year,
    COUNT(f.loan_id) AS loan_count,
    ROUND(SUM(f.loan_amnt), 0) AS total_amount,
    ROUND(100.0 * SUM(CASE WHEN f.in_model_scope=1 AND f.is_default=1 THEN 1 ELSE 0 END)
        / NULLIF(SUM(CASE WHEN f.in_model_scope=1 THEN 1 ELSE 0 END), 0), 2) AS resolved_default_rate
FROM fact_loan f
JOIN dim_date d ON f.date_key = d.date_key
GROUP BY d.issue_year
ORDER BY d.issue_year;


-- 4. 信用等級 x 貸款期數 交叉違約率
SELECT
    g.grade,
    f.term_months,
    COUNT(*) AS loan_count,
    ROUND(100.0 * SUM(f.is_default) / COUNT(*), 2) AS default_rate
FROM fact_loan f
JOIN dim_grade g ON f.grade_key = g.grade_key
WHERE f.in_model_scope = 1
GROUP BY g.grade, f.term_months
ORDER BY g.grade, f.term_months;


-- 5. Vintage cohort：核貸年度分組已定案違約率（train+test範圍內）
SELECT
    d.issue_year,
    g.grade,
    COUNT(*) AS loan_count,
    ROUND(100.0 * SUM(f.is_default) / COUNT(*), 2) AS default_rate
FROM fact_loan f
JOIN dim_date d ON f.date_key = d.date_key
JOIN dim_grade g ON f.grade_key = g.grade_key
WHERE f.dataset_split IN ('train', 'test')
GROUP BY d.issue_year, g.grade
ORDER BY g.grade, d.issue_year;


-- 6. 地區曝險排名（視窗函數 RANK）
SELECT
    st.state_code,
    COUNT(*) AS loan_count,
    ROUND(SUM(f.loan_amnt), 0) AS total_exposure,
    ROUND(100.0 * SUM(CASE WHEN f.in_model_scope=1 AND f.is_default=1 THEN 1 ELSE 0 END)
        / NULLIF(SUM(CASE WHEN f.in_model_scope=1 THEN 1 ELSE 0 END), 0), 2) AS default_rate,
    RANK() OVER (ORDER BY SUM(f.loan_amnt) DESC) AS exposure_rank
FROM fact_loan f
JOIN dim_state st ON f.state_key = st.state_key
GROUP BY st.state_code
ORDER BY exposure_rank
LIMIT 15;


-- 7. 模型分數校準表（Day3訓練完成後才有資料，結構先準備好）
SELECT
    NTILE(10) OVER (ORDER BY ms.predicted_prob) AS prob_decile,
    COUNT(*) AS loan_count,
    ROUND(AVG(ms.predicted_prob) * 100, 2) AS avg_predicted_prob,
    ROUND(100.0 * SUM(f.is_default) / COUNT(*), 2) AS actual_default_rate
FROM model_scores ms
JOIN fact_loan f ON ms.loan_id = f.loan_id
WHERE ms.is_test_set = 1
GROUP BY prob_decile
ORDER BY prob_decile;


-- 8. What-if 核貸門檻模擬（Day3後才有資料）
SELECT
    threshold.prob_threshold,
    ROUND(100.0 * SUM(CASE WHEN ms.predicted_prob <= threshold.prob_threshold THEN 1 ELSE 0 END)
        / COUNT(*), 2) AS approval_rate,
    ROUND(100.0 * SUM(CASE WHEN ms.predicted_prob <= threshold.prob_threshold AND f.is_default=1 THEN 1 ELSE 0 END)
        / NULLIF(SUM(CASE WHEN ms.predicted_prob <= threshold.prob_threshold THEN 1 ELSE 0 END), 0), 2) AS approved_default_rate
FROM model_scores ms
JOIN fact_loan f ON ms.loan_id = f.loan_id
CROSS JOIN (
    SELECT 0.08 AS prob_threshold UNION SELECT 0.15 UNION SELECT 0.25 UNION SELECT 0.40
) threshold
WHERE ms.is_test_set = 1
GROUP BY threshold.prob_threshold
ORDER BY threshold.prob_threshold;


-- 9. Power BI 整合 View
DROP VIEW IF EXISTS vw_powerbi_summary;
CREATE VIEW vw_powerbi_summary AS
SELECT
    f.loan_id, d.issue_year, d.issue_month,
    g.grade, g.sub_grade, st.state_code, p.purpose,
    f.loan_amnt, f.term_months, f.int_rate, f.dti, f.annual_inc,
    f.revol_util, f.emp_length_years, f.credit_history_months,
    f.is_default, f.in_model_scope, f.dataset_split,
    ms.predicted_prob, ms.risk_tier
FROM fact_loan f
JOIN dim_date d ON f.date_key = d.date_key
JOIN dim_grade g ON f.grade_key = g.grade_key
JOIN dim_state st ON f.state_key = st.state_key
JOIN dim_purpose p ON f.purpose_key = p.purpose_key
LEFT JOIN model_scores ms ON f.loan_id = ms.loan_id;


-- 10. Train/Test 樣本數與違約率分佈比較（驗證out-of-time切分沒有偏誤）
SELECT
    dataset_split,
    COUNT(*) AS loan_count,
    ROUND(100.0 * SUM(is_default) / COUNT(*), 2) AS default_rate
FROM fact_loan
WHERE in_model_scope = 1
GROUP BY dataset_split
ORDER BY dataset_split;
