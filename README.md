# Consumer Loan Recovery and Loss Performance Analytics

An end-to-end consumer lending analytics project built with Python, SQL Server, and Power BI.

The project analyzes loan portfolio performance after origination, with a focus on principal recovery, interest income, charged-off exposure, collection recovery, and management resource allocation.

## Project Overview

The project uses public Lending Club consumer loan data and follows this workflow:

```text
Lending Club raw data
→ Python data preparation
→ SQL Server data storage and reporting tables
→ Power BI dashboard and What-if analysis
```

The analysis addresses four questions:

1. How much principal and interest was recovered?
2. Which loan segments had higher charged-off exposure?
3. How effective was post-charge-off recovery?
4. Which loan purposes should receive management resources first?

The final analysis population contains **729,475 fully observed and finalized loans**.

## Business Context

A loan portfolio cannot be evaluated using the charged-off rate alone.

A segment may generate more interest income while also carrying a higher level of unrecovered principal. The dashboard therefore combines portfolio size, recovery, income, loss exposure, and collection performance in one reporting model.

The reporting flow is:

```text
Portfolio performance
→ Charge-off and recovery
→ Management priority and resource allocation
```

## Tools

- Python
- pandas
- NumPy
- SQL Server
- pyodbc
- Power BI
- DAX

## Repository Structure

```text
consumer-loan-recovery-analytics/
│
├── src/
│   ├── prepare_analysis_data.py
│   └── load_csv_to_sql.py
│
├── sql/
│   ├── build_powerbi_summary_tables.sql
│   └── showcase_queries.sql
│
├── powerbi/
│   └── Power BI report file
│
├── .gitignore
└── README.md
```

## Data Source

The project uses the public Lending Club consumer loan dataset.

The original dataset contains **2,260,668 loan records**.

The raw dataset is not included in this repository because of its file size. To run the project locally, place the downloaded ZIP file at:

```text
data/raw/archive.zip
```

The preparation script searches the ZIP archive for `loan.csv`.

## Analysis Population

The main analysis population applies the following conditions:

```text
Complete observation flag = 1
AND Finalized flag = 1
AND Policy exception flag = 0
```

Finalized loan statuses include:

- Fully Paid
- Charged Off

The analysis excludes:

- Loans without a complete observation period
- Loans that had not reached a finalized status
- Loans marked as outside the credit policy

### Population Summary

| Stage | Loan Count |
|---|---:|
| Original dataset | 2,260,668 |
| Complete observation | 736,202 |
| Complete observation and finalized | 732,224 |
| Policy exception loans excluded | 2,749 |
| Final analysis population | 729,475 |
| Fully Paid | 620,195 |
| Charged Off | 109,280 |

## Python Data Preparation

The preparation script reads the source CSV in chunks of 100,000 rows to reduce memory usage.

Main processing steps:

- Select the required source fields
- Parse issue and payment dates
- Convert loan terms into numeric months
- Calculate expected maturity dates
- Standardize loan status
- Identify policy exception loans
- Create complete observation and finalized flags
- Convert financial fields to numeric values
- Correct small floating-point errors in late fees
- Calculate recovery and loss proxy fields
- Produce audit and validation outputs

The processed dataset is saved to:

```text
data/processed/loan_analysis_population.csv
```

Audit outputs are saved to:

```text
data/audit/
```

### Main Derived Measures

#### Uncollected Principal Proxy

```text
Uncollected Principal Proxy
= MAX(Funded Amount - Total Principal Received, 0)
```

#### Net Recovery

```text
Net Recovery
= Recoveries - Collection Recovery Fee
```

#### Estimated Unrecovered Principal

```text
Estimated Unrecovered Principal
= MAX(Uncollected Principal Proxy - Net Recovery, 0)
```

#### Net Cash Recovery

```text
Net Cash Recovery
= Principal Received
+ Interest Received
+ Late Fees Received
+ Recoveries
- Collection Recovery Fee
```

These measures are analytical proxies derived from the available public fields. They are not official accounting or regulatory loss measures.

## SQL Server Workflow

The processed CSV is loaded into SQL Server with `pyodbc`.

The loading script uses Windows Authentication:

```text
Trusted_Connection=yes
```

No SQL Server password is stored in the Python code.

Default local settings:

```text
Server: localhost
Database: LoanRecovery
Schema: dbo
Staging table: stg_貸款績效
```

The loading process:

1. Confirms that the processed CSV exists
2. Validates the expected column structure
3. Detects ODBC Driver 18 or 17 for SQL Server
4. Recreates the staging table
5. Loads the data in batches of 10,000 rows
6. Creates database indexes
7. Verifies row counts and funded amount totals

## SQL Files

### `build_powerbi_summary_tables.sql`

Contains the SQL used to prepare the reporting tables required by the Power BI model.

### `showcase_queries.sql`

Contains SQL queries used to validate the dataset and review selected analysis results.

## Power BI Dashboard

The report contains three main analytical pages.

### 1. Loan Portfolio Performance

This page reviews portfolio scale, principal recovery, interest income, and unrecovered principal exposure.

Main indicators include:

- Loan count
- Funded amount
- Principal recovery rate
- Interest income rate
- Estimated unrecovered principal
- Charged-off loan ratio

Main analysis dimensions include:

- Issue year
- Loan grade
- Loan term
- Loan purpose

### 2. Charge-Off and Recovery Performance

This page focuses on charged-off exposure and collection performance.

Main analysis areas include:

- Charged-off loan count
- Charged-off funded amount
- Collection recoveries
- Collection recovery fees
- Net recovery rate
- Estimated unrecovered principal
- Recovery performance by loan grade
- Recovery performance by loan purpose

Exposure size and recovery efficiency are presented separately. A segment with a high recovery amount does not necessarily have a high recovery rate.

### 3. Risk Priority and Resource Allocation

This page converts the analysis into a management prioritization tool.

The priority score uses three factors:

1. Exposure size
2. Charged-off risk
3. Recovery difficulty

Power BI What-if parameters allow users to adjust the weight of each factor. The report then recalculates:

- Priority score
- Resource ranking
- Suggested resource share
- Suggested resource points
- Management action category

This page is a multi-criteria decision tool. It is not a machine learning model, default prediction model, or credit scoring model.

## Key Metrics

| Metric | Result |
|---|---:|
| Loan count | 729,475 |
| Funded amount | USD 9.62 billion |
| Principal recovered | USD 8.73 billion |
| Principal recovery rate | 90.76% |
| Interest income | USD 1.68 billion |
| Interest income rate | 17.43% |
| Collection recoveries | USD 112.14 million |
| Collection recovery fees | USD 17.22 million |
| Net recovery | USD 94.92 million |
| Estimated unrecovered principal | USD 794.12 million |
| Estimated unrecovered principal rate | 8.26% |
| Charged-off loan count | 109,280 |
| Charged-off loan ratio | 14.98% |

## Loan Term Comparison

### Full Analysis Population

| Loan Term | Loan Count | Charged-Off Count | Charged-Off Rate |
|---|---:|---:|---:|
| 36 months | 666,444 | 93,301 | 14.00% |
| 60 months | 63,031 | 15,979 | 25.35% |

### Comparable Issue Period: 2010–2013

| Loan Term | Charged-Off Rate | Principal Recovery Rate | Interest Income Rate | Estimated Unrecovered Principal Rate |
|---|---:|---:|---:|---:|
| 36 months | 12.39% | 93.06% | 16.80% | 6.22% |
| 60 months | 25.16% | 82.27% | 34.31% | 15.81% |

The 60-month loans generated a higher cumulative interest income rate, but also had a lower principal recovery rate and a higher estimated unrecovered principal rate.

This shows a clear trade-off between income and credit performance.

## Running the Project Locally

### 1. Prepare the Folder Structure

```text
consumer-loan-recovery-analytics/
│
├── data/
│   ├── raw/
│   │   └── archive.zip
│   ├── processed/
│   └── audit/
│
├── src/
├── sql/
└── powerbi/
```

The `data` folder is excluded from GitHub through `.gitignore`.

### 2. Install Python Packages

```bash
pip install pandas numpy pyodbc
```

A Microsoft SQL Server ODBC driver is also required:

- ODBC Driver 18 for SQL Server, or
- ODBC Driver 17 for SQL Server

### 3. Prepare the Analysis Dataset

Run the following command from the repository root:

```bash
python src/prepare_analysis_data.py
```

Expected output:

```text
data/processed/loan_analysis_population.csv
```

Validation files are written to:

```text
data/audit/
```

### 4. Create the SQL Server Database

Create a local database in SQL Server:

```sql
CREATE DATABASE LoanRecovery;
```

### 5. Load the Processed CSV

Run:

```bash
python src/load_csv_to_sql.py
```

The script creates and loads:

```text
dbo.stg_貸款績效
```

The expected row count is:

```text
729,475
```

### 6. Prepare the Reporting Tables

Run the following file in SQL Server Management Studio:

```text
sql/build_powerbi_summary_tables.sql
```

### 7. Run Validation Queries

Use:

```text
sql/showcase_queries.sql
```

to review the prepared data and selected analysis outputs.

### 8. Open the Power BI Report

Open the `.pbix` file in the `powerbi` folder.

Update the SQL Server data source if your local server or database name differs from the default settings.

## Project Limitations

### Charged Off

`Charged Off` means the loan was written off as a loss. It does not necessarily represent the exact date when the borrower first defaulted.

Recoveries may still occur after charge-off.

### Interest Income Rate

The interest income rate is calculated as:

```text
Cumulative Interest Received ÷ Funded Amount
```

It is not:

- Annualized return
- Return on investment
- Net profit margin
- Risk-adjusted return

### Estimated Unrecovered Principal

Estimated unrecovered principal is a proxy calculated from public Lending Club fields.

It is not:

- Official accounting loss
- Expected Credit Loss
- Regulatory capital loss
- Formal Loss Given Default

  ## Power BI Dashboards

The interactive Power BI dashboards can be accessed through the links below.

| Dashboard                               | Link                                      |
| --------------------------------------- | ----------------------------------------- |
| 00｜Consumer Loan Analytics Hub          | [View Dashboard](https://reurl.cc/aEakn9) |
| 01｜Credit Risk Monitoring Dashboard     | [View Dashboard](https://reurl.cc/5X8G5v) |
| 02｜Loan Portfolio Performance Dashboard | [View Dashboard](https://reurl.cc/KEXpbq) |

> The dashboards open in a web browser. No file download is required.


### Causality

The dashboard presents differences, relationships, trends, and improvement signals.

It does not establish that a specific loan grade, loan purpose, or lending policy directly caused a change in loss or recovery performance.

## Repository Security

This repository does not include:

- API keys
- Passwords
- Access tokens
- Private keys
- `.env` files
- SQL Server credentials
- Raw Lending Club data
- Full processed datasets
- Local Windows user paths

The Python scripts use project-relative paths so they are not tied to one computer.

## Author

Winnie Li
