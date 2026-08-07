# Consumer Loan Analytics Dashboard

A consumer loan portfolio analytics project developed with **Python, SQL Server, and Power BI**.
The project analyzes loan performance, credit risk, recovery effectiveness, and risk-based resource allocation using Lending Club loan data.

---

## Interactive Power BI Dashboards

Click any dashboard preview below to open the interactive Power BI report in your browser.

### 00｜Consumer Loan Analytics Hub

[![Consumer Loan Analytics Hub](images/00_consumer_loan_analytics_hub.png)](https://reurl.cc/aEakn9)

[Open Interactive Dashboard](https://reurl.cc/aEakn9)

The main navigation page provides direct access to the credit risk monitoring and loan portfolio performance dashboards.

---

### 01｜Credit Risk Monitoring Dashboard

[![Credit Risk Monitoring Dashboard](images/01_credit_risk_monitoring_dashboard.png)](https://reurl.cc/5X8G5v)

[Open Interactive Dashboard](https://reurl.cc/5X8G5v)

This dashboard monitors default risk across credit grades, loan terms, debt-to-income ratios, revolving credit utilization, loan purposes, and origination years.

---

### 02｜Loan Portfolio Performance Dashboard

[![Loan Portfolio Performance Dashboard](images/02_loan_portfolio_performance_dashboard.png)](https://reurl.cc/KEXpbq)

[Open Interactive Dashboard](https://reurl.cc/KEXpbq)

This dashboard evaluates portfolio size, loan performance, recovery efficiency, estimated unrecovered principal, and risk-based resource allocation.

> The dashboards are published as Power BI web reports. No file download is required.

---

## Project Overview

The objective of this project is to transform raw consumer loan records into a structured portfolio management and credit risk monitoring solution.

The analysis focuses on four business questions:

1. How is the loan portfolio performing over time?
2. Which borrower and loan characteristics are associated with higher default risk?
3. Which loan purposes require greater risk management attention?
4. How can credit policy thresholds affect approval volume and portfolio risk?

---

## Business Objectives

* Monitor portfolio size, loan quality, and credit risk trends.
* Identify high-risk borrower and loan segments.
* Compare risk across credit grades, loan terms, DTI levels, and loan purposes.
* Evaluate post-default recovery performance.
* Estimate unrecovered principal exposure.
* Prioritize risk management resources using portfolio exposure and loss indicators.
* Simulate potential credit policy adjustments through What-If parameters.

---

## Key Business Insights

### 1. Credit grade remains a major risk differentiator

Lower credit grades generally show higher default rates. However, the analysis also evaluates portfolio exposure because a high-risk segment may have limited financial impact when its loan volume is small.

### 2. Portfolio growth increases absolute risk exposure

Even when default rates or unrecovered principal rates improve, an expanding loan portfolio can still increase the total dollar amount exposed to credit losses.

### 3. Risk management should consider both probability and materiality

Loan purposes are evaluated using default risk, recovery performance, and portfolio exposure. This prevents management resources from being allocated only according to default rate.

---

## Dashboard Structure

### Credit Risk Monitoring

The credit risk dashboard includes:

* Default rate by credit grade
* Default rate by loan purpose
* Risk comparison by 36-month and 60-month terms
* Debt-to-income ratio analysis
* Revolving credit utilization analysis
* Interest rate segment analysis
* Annual and vintage-based risk trends
* Credit grade and DTI policy simulations

### Loan Portfolio Performance

The portfolio performance dashboard includes:

* Total loan count
* Total funded amount
* Average loan amount
* Outstanding principal
* Weighted average interest rate
* Finalized loan default rate
* Annual origination trends
* Interest income and estimated loss indicators
* Recovery effectiveness
* Loan purpose exposure
* Risk management priority matrix
* Top-N risk monitoring list

---

## Data Processing Workflow

```text
Lending Club Raw Data
        ↓
Python Data Cleaning
        ↓
Cleaned CSV Files
        ↓
SQL Server Staging Table
        ↓
Fact and Dimension Tables
        ↓
Power BI Data Model
        ↓
DAX Measures and Dashboards
```

### Python

Python is used to:

* Import and combine raw loan files
* Standardize column names and data types
* Clean missing and invalid values
* Filter loans with sufficient observation periods
* Exclude loans outside the selected credit policy scope
* Generate analysis-ready CSV files

### SQL Server

SQL Server is used to:

* Load cleaned data into staging tables
* Create fact and dimension tables
* Prepare summary tables for Power BI
* Validate portfolio totals and risk indicators
* Support reusable analytical queries

### Power BI

Power BI is used to:

* Build the semantic data model
* Create DAX measures
* Develop interactive filters and drill-down analysis
* Visualize portfolio performance and risk trends
* Create What-If policy simulations
* Publish interactive web dashboards

---

## Data Scope

| Item                 | Description                                                      |
| -------------------- | ---------------------------------------------------------------- |
| Data Source          | Lending Club public consumer loan data                           |
| Original Records     | Approximately 2.26 million loans                                 |
| Main Analysis Sample | Approximately 729,000 finalized loans                            |
| Loan Grades          | A to G                                                           |
| Loan Terms           | 36 months and 60 months                                          |
| Main Outcomes        | Fully Paid and Charged Off                                       |
| Main Dimensions      | Year, grade, term, purpose, state, DTI and revolving utilization |

To reduce observation-period bias, the main risk analysis focuses on loans with sufficient time to reach a finalized repayment outcome.

---

## Core Metrics

### Finalized Loan Default Rate

```text
Charged-Off Loan Count
────────────────────────
Finalized Loan Count
```

Measures the proportion of finalized loans that were charged off.

### Net Recovery Rate

```text
Recoveries − Collection Recovery Fees
────────────────────────────────────────
Charged-Off Loan Amount
```

Measures the net amount recovered after collection-related fees.

### Estimated Unrecovered Principal

```text
Charged-Off Loan Amount × (1 − Net Recovery Rate)
```

Used as a proxy for the principal amount that remains unrecovered after charge-off.

### Loan Purpose Exposure Share

```text
Funded Amount for Selected Loan Purpose
────────────────────────────────────────
Total Funded Amount
```

Measures the financial materiality of each loan purpose within the portfolio.

---

## Risk Management Framework

Loan purposes are classified using a combination of:

* Default exposure
* Recovery effectiveness
* Portfolio exposure share
* Estimated unrecovered principal

The resulting management categories include:

| Category                      | Management Interpretation                             |
| ----------------------------- | ----------------------------------------------------- |
| Priority Improvement          | High risk with weak recovery performance              |
| Strengthen Front-End Controls | Elevated default risk requiring stricter underwriting |
| Selective Management          | Risk exists but financial exposure is limited         |
| Relatively Stable             | Lower risk or stronger recovery performance           |

A dynamic priority score is also used to rank loan purposes by exposure, default risk, and recovery difficulty.

---

## Repository Structure

```text
consumer-loan-analytics/
│
├── README.md
├── requirements.txt
│
├── src/
│   ├── prepare_analysis_data.py
│   └── load_csv_to_sql.py
│
├── sql/
│   ├── build_powerbi_summary_tables.sql
│   └── showcase_queries.sql
│
├── images/
│   ├── 00_consumer_loan_analytics_hub.png
│   ├── 01_credit_risk_monitoring_dashboard.png
│   └── 02_loan_portfolio_performance_dashboard.png
│
├── powerbi/
│   └── README.md
│
└── docs/
    └── project_handover_summary.md
```

---

## Technology Stack

| Category        | Tools                                  |
| --------------- | -------------------------------------- |
| Data Processing | Python, pandas                         |
| Database        | Microsoft SQL Server                   |
| Data Modeling   | Star schema, fact and dimension tables |
| Visualization   | Microsoft Power BI                     |
| BI Development  | Power Query, DAX                       |
| Version Control | Git, GitHub                            |

---

## Skills Demonstrated

* Data cleaning and preprocessing
* SQL staging and dimensional modeling
* Fact and dimension table design
* DAX measure development
* Credit risk analysis
* Loan portfolio performance analysis
* Business-oriented dashboard design
* What-If scenario simulation
* Risk prioritization and management recommendations
* End-to-end analytical workflow development

---

## Notes

* The interactive dashboards are provided through Power BI web links.
* The original dataset and full PBIX files are not stored directly in this repository because of file size considerations.
* The analysis is intended as a portfolio project and does not represent lending or investment advice.

---

## Author

**Winnie Li**

Data Analytics Portfolio Project
Python · SQL Server · Power BI
