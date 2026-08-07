# Consumer Loan Analytics Dashboard

以 **Python、SQL Server 與 Power BI** 建置的消費貸款分析專案，將原始貸款資料轉換為信用風險監控、資產績效管理與授信政策模擬工具。

專案以金融機構的風控主管與放款審查團隊為使用情境，分析貸款組合中的：

- 信用風險分布
- 放款規模與資產曝險
- 催收回收成效
- 潛在未回收本金
- 授信門檻調整影響

---

## Interactive Power BI Dashboards

點擊下方儀表板圖片，即可在瀏覽器中開啟互動式 Power BI 報表。

> 報表已發布為 Power BI Web 版本，不需要下載 `.pbix` 檔案。

### 00｜Consumer Loan Analytics Hub

[![Consumer Loan Analytics Hub](images/00_consumer_loan_analytics_hub.png.jpg)](https://reurl.cc/aEakn9)

[開啟互動式儀表板](https://reurl.cc/aEakn9)

專案分析總入口，連結信用風險監控與貸款資產績效管理兩大分析模組。

---

### 01｜Credit Risk Monitoring Dashboard

[![Credit Risk Monitoring Dashboard](images/01_credit_risk_monitoring_dashboard.png.jpg)](https://reurl.cc/5X8G5v)

[開啟信用風險監控儀表板](https://reurl.cc/5X8G5v)

分析信用等級、貸款期數、DTI、循環信用使用率、利率區間與貸款用途的風險差異，並透過 What-If 參數模擬授信政策調整。

---

### 02｜Loan Portfolio Performance Dashboard

[![Loan Portfolio Performance Dashboard](images/02_loan_portfolio_performance_dashboard.jpg)](https://reurl.cc/KEXpbq)

[開啟貸款資產績效管理儀表板](https://reurl.cc/KEXpbq)

監控放款規模、資產品質、催收回收率、估計未回收本金與用途別風險管理優先順序。

---

## 專案概覽

| 項目 | 說明 |
|---|---|
| 專案名稱 | Consumer Loan Analytics Dashboard |
| 資料來源 | Kaggle Loan Analysis Dataset |
| 分析領域 | 消費金融、信用風險、貸款資產管理 |
| 核心工具 | Python、SQL Server、Power BI |
| Power BI 技術 | Power Query、DAX、Data Modeling、What-If Parameters |
| 目標使用者 | 風控主管、放款審查團隊、資產管理人員 |
| 最終產出 | 互動式信用風險與貸款資產管理儀表板 |

---

## 商業情境與核心痛點

金融機構在擴大放款規模時，除了關注核貸件數與利息收入，也必須同步監控違約風險與潛在損失。

本專案主要解決以下問題：

### 1. 整體不良率無法指出實際風險來源

貸款組合可能因信用等級、貸款期數、DTI 或用途結構改變，使整體不良率上升。只看平均值，無法辨識真正需要管理的客群。

### 2. 高不良率不一定等於最高財務衝擊

部分貸款用途雖然不良率較高，但放款規模有限；部分用途的不良率僅略高於平均，卻可能因曝險金額龐大而產生更高損失。

因此，風險管理必須同時考慮：

- 不良率
- 放款曝險
- 催收回收能力
- 估計未回收本金

### 3. 收緊授信政策會影響業務規模

降低 DTI 上限或排除較低信用等級，可以降低違約風險，但也會減少核貸件數與撥款金額。

本專案使用 What-If 分析量化風險下降與業務量減少之間的取捨。

---

## 專案目標

- 監控貸款資產規模與資產品質
- 辨識高風險信用等級與借款條件
- 比較不同貸款期數與用途的風險差異
- 衡量違約後的催收回收能力
- 估計未回收本金曝險
- 建立用途別風險管理優先順序
- 模擬信用等級與 DTI 核貸門檻
- 將分析結果轉換為管理建議

---

## 資料處理流程

```text
Kaggle Loan Dataset
        ↓
Python 資料清理與欄位標準化
        ↓
分析用 CSV
        ↓
SQL Server Staging Tables
        ↓
Fact Table 與 Dimension Tables
        ↓
Power BI Data Model
        ↓
DAX Measures
        ↓
Interactive Dashboards
```

### Python

Python 負責：

- 合併原始貸款資料
- 清理缺失值與異常值
- 轉換日期、百分比與數值欄位
- 建立完整觀察旗標
- 排除分析範圍外的貸款紀錄
- 產出 SQL Server 可使用的資料檔案

### SQL Server

SQL Server 負責：

- 建立 Staging Layer
- 驗證資料筆數與欄位品質
- 建立 Fact Table 與 Dimension Tables
- 建立 Power BI 使用的彙總資料
- 支援可重複執行的分析查詢

### Power BI

Power BI 負責：

- 建立星狀模型
- 撰寫 DAX 商業指標
- 建立互動式篩選與圖表
- 執行 What-If 情境模擬
- 呈現信用風險與資產績效結果

---

## 星狀模型架構

本專案採用 **Star Schema**，將貸款交易資料集中於事實表，並透過日期、信用等級、用途與地區等維度表進行分析。

![Image Placement - Power BI Data Model]

### 主要資料表

| 類型 | 資料表 | 用途 |
|---|---|---|
| Fact Table | `fact_貸款` | 儲存貸款金額、利率、狀態、DTI、回收金額等交易資料 |
| Dimension | `dim_日期` | 年、季、月與撥款日期分析 |
| Dimension | `dim_等級` | 信用等級 A 至 G |
| Dimension | `dim_用途` | 貸款用途分類 |
| Dimension | `dim_州` | 地區與州別分析 |

採用星狀模型可降低關聯複雜度、提升 DAX 可讀性，並讓不同報表頁面共用一致的分析維度。

---

## 核心指標

| 指標 | 商業意義 |
|---|---|
| 撥款總額 | 衡量貸款資產規模 |
| 加權平均利率 | 衡量貸款組合整體定價 |
| 已定案不良率 | 衡量已完成觀察貸款的轉銷比例 |
| 淨催收回收率 | 衡量違約貸款扣除催收費用後的回收能力 |
| 估計未回收本金 | 估計轉銷後仍無法回收的本金曝險 |
| 用途曝險占比 | 衡量不同貸款用途的資產集中程度 |
| 已定案率 | 評估樣本是否具備足夠觀察期間 |

### DAX 指標示例

```dax
已定案不良率 =
DIVIDE(
    [已轉銷件數],
    [已定案件數],
    0
)
```

```dax
呆帳估計未回收本金 =
[已轉銷撥款金額]
    * (1 - [淨催收回收率])
```

> 估計未回收本金為管理分析代理指標，不等同正式會計損失或 IFRS 9 預期信用損失。

---

## 核心商業洞察

### 1. 信用等級具備明顯的風險區隔能力

較低信用等級通常伴隨較高不良率，顯示信用等級具有基本風險排序能力。

但同一信用等級內仍可能因 DTI、貸款期數與循環信用使用率不同而產生顯著風險差異，因此不宜只以單一信用等級作為核貸標準。

**管理建議：**

- 建立「信用等級 × DTI」雙維度審查規則
- 對低信用等級且高 DTI 案件提高人工覆核比例
- 對高風險組合限制額度或貸款期數

### 2. 長期貸款可能形成較高且持續時間更長的風險曝險

60 期貸款的本金回收速度較慢，借款人的財務狀況也有較長時間可能發生變化。

當長期貸款集中於較低信用等級或高 DTI 客群時，可能形成疊加風險。

**管理建議：**

- 對 60 期貸款設定較嚴格的信用條件
- 限制低信用等級客群申請長期貸款
- 分別監控 36 期與 60 期貸款的 Vintage 表現

### 3. 風險管理應同時考慮風險率與財務重大性

高不良率但低曝險的用途，不一定需要配置最多風控資源。

真正需要優先管理的貸款用途，通常同時具備：

- 曝險金額高
- 轉銷件數高
- 回收率偏低
- 估計未回收本金高

**管理建議：**

- 優先處理高曝險且低回收用途
- 對高風險但低曝險用途採選擇性管理
- 依動態優先分數配置風控與催收資源

---

## What-If 授信政策模擬

儀表板提供兩項可調整的授信門檻：

### 信用等級門檻

模擬只保留指定信用等級以上的貸款案件，例如：

```text
A：僅保留 A 級
C：保留 A 至 C 級
G：保留 A 至 G 級
```

### DTI 門檻

模擬排除 DTI 高於指定上限的貸款案件。

### 模擬結果

政策調整後會重新計算：

- 保留貸款件數
- 保留率
- 撥款金額
- 已定案不良率
- 風險下降幅度
- 業務量減少幅度

此功能協助管理者評估授信風險與業務成長之間的取捨。

---

## 儀表板內容

### Credit Risk Monitoring Dashboard

- 信用等級不良率
- 貸款用途不良率
- 36 期與 60 期風險比較
- DTI 區間分析
- 循環信用使用率分析
- 利率區間分析
- 年度與 Vintage 風險趨勢
- 信用等級與 DTI What-If 模擬

### Loan Portfolio Performance Dashboard

- 貸款件數與撥款總額
- 平均貸款金額
- 剩餘本金
- 加權平均利率
- 已定案不良率
- 淨催收回收率
- 估計未回收本金
- 貸款用途曝險
- 風險管理分類
- 管理優先級與 Top-N 清單

---

## 如何使用

### 方法一：直接查看 Power BI Web 報表

- [Consumer Loan Analytics Hub](https://reurl.cc/aEakn9)
- [Credit Risk Monitoring Dashboard](https://reurl.cc/5X8G5v)
- [Loan Portfolio Performance Dashboard](https://reurl.cc/KEXpbq)

### 方法二：在本機執行資料流程

#### 1. Clone Repository

```bash
git clone https://github.com/Winnie4985/consumer-loan-recovery-analytics.git
cd consumer-loan-recovery-analytics
```

#### 2. 建立虛擬環境

```bash
python -m venv .venv
.venv\Scripts\activate
```

#### 3. 安裝套件

```bash
pip install -r requirements.txt
```

#### 4. 執行資料清理

```bash
python src/prepare_analysis_data.py
```

#### 5. 匯入 SQL Server

完成 SQL Server 連線設定後執行：

```bash
python src/load_csv_to_sql.py
```

#### 6. 建立分析資料表

依序執行：

```text
sql/build_powerbi_summary_tables.sql
sql/showcase_queries.sql
```

#### 7. 連接 Power BI

在 Power BI Desktop 中連接 SQL Server，匯入 Fact Table 與 Dimension Tables，建立模型關聯後重新整理報表。

---

## Repository Structure

```text
consumer-loan-recovery-analytics/
│
├── README.md
├── requirements.txt
├── .gitignore
│
├── src/
│   ├── prepare_analysis_data.py
│   └── load_csv_to_sql.py
│
├── sql/
│   ├── build_powerbi_summary_tables.sql
│   └── showcase_queries.sql
│
└── images/
    ├── 00_consumer_loan_analytics_hub.png.jpg
    ├── 01_credit_risk_monitoring_dashboard.png.jpg
    └── 02_loan_portfolio_performance_dashboard.jpg
```

---

## Technology Stack

| 分類 | 技術 |
|---|---|
| 資料處理 | Python、pandas |
| 資料庫 | Microsoft SQL Server |
| 資料建模 | Star Schema |
| 資料轉換 | SQL、Power Query |
| 商業指標 | DAX |
| 視覺化 | Power BI |
| 版本控制 | Git、GitHub |

---

## Project Limitations

- 資料為 Kaggle 公開歷史資料，不代表目前金融市場狀況。
- 本專案屬於描述性與管理型分析，不是正式信用評分模型。
- 資料特徵與不良率的關聯不代表因果關係。
- What-If 模擬未納入客戶行為改變、營運成本與風險定價。
- 公開 Repository 不包含原始資料與完整 `.pbix` 檔案。

---

## Author

**Winnie Li**

Data Analytics Portfolio Project

**Python · SQL Server · Power BI · DAX · Financial Risk Analytics**
