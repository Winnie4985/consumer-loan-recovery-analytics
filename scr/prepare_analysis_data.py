from __future__ import annotations

import sys
import zipfile
from pathlib import Path

import numpy as np
import pandas as pd


# ============================================================
# 1. 專案路徑與固定參數
# ============================================================

PROJECT_DIR = Path(__file__).resolve().parent.parent

ZIP_PATH = PROJECT_DIR / "data" / "raw" / "archive.zip"
PROCESSED_DIR = PROJECT_DIR / "data" / "processed"
AUDIT_DIR = PROJECT_DIR / "data" / "audit"

OUTPUT_CSV = PROCESSED_DIR / "loan_analysis_population.csv"

# 本專題已確認的觀察截止月份
OBSERVATION_MONTH = pd.Period("2019-02", freq="M")

CHUNK_SIZE = 100_000


# ============================================================
# 2. 本次保留的原始欄位
# ============================================================

SOURCE_COLUMNS = [
    "issue_d",
    "term",
    "grade",
    "sub_grade",
    "purpose",
    "loan_status",
    "funded_amnt",
    "int_rate",
    "installment",
    "total_pymnt",
    "total_rec_prncp",
    "total_rec_int",
    "total_rec_late_fee",
    "recoveries",
    "collection_recovery_fee",
    "out_prncp",
    "last_pymnt_d",
    "last_pymnt_amnt",
    "debt_settlement_flag",
    "settlement_status",
    "settlement_amount",
    "settlement_percentage",
    "settlement_term",
]


NUMERIC_COLUMNS = [
    "funded_amnt",
    "int_rate",
    "installment",
    "total_pymnt",
    "total_rec_prncp",
    "total_rec_int",
    "total_rec_late_fee",
    "recoveries",
    "collection_recovery_fee",
    "out_prncp",
    "last_pymnt_amnt",
    "settlement_amount",
    "settlement_percentage",
    "settlement_term",
]


MONEY_COLUMNS = [
    "funded_amnt",
    "installment",
    "total_pymnt",
    "total_rec_prncp",
    "total_rec_int",
    "total_rec_late_fee",
    "recoveries",
    "collection_recovery_fee",
    "out_prncp",
    "last_pymnt_amnt",
    "settlement_amount",
]


OUTPUT_COLUMNS = [
    "loan_key",
    "issue_date",
    "issue_year",
    "issue_month",
    "term_months",
    "expected_maturity_date",
    "grade",
    "sub_grade",
    "purpose",
    "int_rate",
    "installment",
    "normalized_loan_status",
    "charged_off_flag",
    "funded_amnt",
    "total_pymnt",
    "total_rec_prncp",
    "total_rec_int",
    "total_rec_late_fee",
    "recoveries",
    "collection_recovery_fee",
    "out_prncp",
    "last_pymnt_date",
    "last_pymnt_amnt",
    "debt_settlement_flag",
    "settlement_status",
    "settlement_amount",
    "settlement_percentage",
    "settlement_term",
    "policy_exception_flag",
    "complete_observation_flag",
    "finalized_flag",
    "analysis_population_flag",
    "late_fee_cleaned_flag",
    "has_recovery_flag",
    "loss_floor_adjusted_flag",
    "uncollected_principal_proxy",
    "net_recovery",
    "net_loss_amount_proxy",
    "net_cash_recovery_amount",
    "payment_reconciliation_difference",
]


# ============================================================
# 3. 工具函數
# ============================================================

def find_loan_csv(zip_file: zipfile.ZipFile) -> str:
    """在 ZIP 內尋找 loan.csv。"""
    candidates = [
        name
        for name in zip_file.namelist()
        if name.lower().endswith("loan.csv")
    ]

    if not candidates:
        raise FileNotFoundError("archive.zip 內找不到 loan.csv。")

    return candidates[0]


def parse_month(series: pd.Series) -> pd.Series:
    """
    將 Jan-2018 之類的月份文字轉為 datetime。
    無法轉換時變成 NaT。
    """
    return pd.to_datetime(
        series,
        format="%b-%Y",
        errors="coerce",
    )


def add_group_summary(
    accumulator: dict[tuple[int, int], dict[str, float]],
    data: pd.DataFrame,
) -> None:
    """累積核貸年度 × 期數的分析摘要。"""
    if data.empty:
        return

    grouped = (
        data.groupby(
            ["issue_year", "term_months"],
            dropna=False,
        )
        .agg(
            loan_count=("loan_key", "count"),
            fully_paid_count=(
                "normalized_loan_status",
                lambda x: int((x == "Fully Paid").sum()),
            ),
            charged_off_count=(
                "normalized_loan_status",
                lambda x: int((x == "Charged Off").sum()),
            ),
            funded_amount=("funded_amnt", "sum"),
            principal_recovered=("total_rec_prncp", "sum"),
            interest_income=("total_rec_int", "sum"),
            late_fee_income=("total_rec_late_fee", "sum"),
            recoveries=("recoveries", "sum"),
            collection_recovery_fee=(
                "collection_recovery_fee",
                "sum",
            ),
            net_recovery=("net_recovery", "sum"),
            net_loss_amount_proxy=(
                "net_loss_amount_proxy",
                "sum",
            ),
            net_cash_recovery_amount=(
                "net_cash_recovery_amount",
                "sum",
            ),
        )
        .reset_index()
    )

    for row in grouped.itertuples(index=False):
        key = (int(row.issue_year), int(row.term_months))

        if key not in accumulator:
            accumulator[key] = {
                "loan_count": 0,
                "fully_paid_count": 0,
                "charged_off_count": 0,
                "funded_amount": 0.0,
                "principal_recovered": 0.0,
                "interest_income": 0.0,
                "late_fee_income": 0.0,
                "recoveries": 0.0,
                "collection_recovery_fee": 0.0,
                "net_recovery": 0.0,
                "net_loss_amount_proxy": 0.0,
                "net_cash_recovery_amount": 0.0,
            }

        target = accumulator[key]

        for metric_name in target:
            target[metric_name] += float(
                getattr(row, metric_name)
            )


# ============================================================
# 4. 主程式
# ============================================================

def main() -> None:
    if not ZIP_PATH.exists():
        raise FileNotFoundError(
            f"找不到檔案：\n{ZIP_PATH}\n\n"
            "請確認 archive.zip 位於 data\\raw 資料夾。"
        )

    PROCESSED_DIR.mkdir(parents=True, exist_ok=True)
    AUDIT_DIR.mkdir(parents=True, exist_ok=True)

    # 避免重跑時將新資料接在舊檔案後面
    if OUTPUT_CSV.exists():
        OUTPUT_CSV.unlink()

    source_row_count = 0
    complete_observation_count = 0
    complete_and_finalized_count = 0
    complete_finalized_policy_exception_count = 0
    analysis_population_count = 0

    fully_paid_count = 0
    charged_off_count = 0

    late_fee_cleaned_count = 0
    loss_floor_adjusted_count = 0
    nonzero_out_prncp_count = 0

    total_funded_amount = 0.0
    charged_off_funded_amount = 0.0
    total_principal_recovered = 0.0
    total_interest_income = 0.0
    total_late_fee_income = 0.0
    total_recoveries = 0.0
    total_collection_recovery_fee = 0.0
    total_net_recovery = 0.0
    total_net_loss_amount_proxy = 0.0
    total_net_cash_recovery_amount = 0.0

    reconciliation_abs_sum = 0.0
    reconciliation_abs_max = 0.0
    reconciliation_count = 0

    by_year_term: dict[
        tuple[int, int],
        dict[str, float],
    ] = {}

    first_output_chunk = True
    source_row_offset = 0

    with zipfile.ZipFile(ZIP_PATH, mode="r") as zip_file:
        csv_member = find_loan_csv(zip_file)

        print(f"讀取 ZIP：{ZIP_PATH}")
        print(f"讀取 CSV：{csv_member}")
        print(f"觀察截止月份：{OBSERVATION_MONTH}")
        print("-" * 70)

        with zip_file.open(csv_member, mode="r") as csv_file:
            reader = pd.read_csv(
                csv_file,
                usecols=lambda column: column in SOURCE_COLUMNS,
                chunksize=CHUNK_SIZE,
                low_memory=False,
            )

            for chunk_number, chunk in enumerate(
                reader,
                start=1,
            ):
                chunk.columns = [
                    column.strip()
                    for column in chunk.columns
                ]

                source_row_count += len(chunk)

                # ------------------------------------------------
                # A. 建立來源追蹤鍵
                # ------------------------------------------------

                chunk["loan_key"] = np.arange(
                    source_row_offset + 1,
                    source_row_offset + len(chunk) + 1,
                    dtype=np.int64,
                )

                source_row_offset += len(chunk)

                # ------------------------------------------------
                # B. 日期與期數清理
                # ------------------------------------------------

                chunk["issue_date"] = parse_month(
                    chunk["issue_d"]
                )

                chunk["last_pymnt_date"] = parse_month(
                    chunk["last_pymnt_d"]
                )

                chunk["term_months"] = pd.to_numeric(
                    chunk["term"]
                    .astype("string")
                    .str.extract(r"(\d+)", expand=False),
                    errors="coerce",
                ).astype("Int64")

                issue_period = (
                    chunk["issue_date"]
                    .dt.to_period("M")
                )

                expected_maturity_period = (
                    issue_period
                    + chunk["term_months"]
                )

                chunk["expected_maturity_date"] = (
                    expected_maturity_period
                    .dt.to_timestamp()
                )

                chunk["issue_year"] = (
                    chunk["issue_date"]
                    .dt.year
                    .astype("Int64")
                )

                chunk["issue_month"] = (
                    chunk["issue_date"]
                    .dt.month
                    .astype("Int64")
                )

                # ------------------------------------------------
                # C. 標準化貸款狀態與政策外旗標
                # ------------------------------------------------

                original_status = (
                    chunk["loan_status"]
                    .astype("string")
                    .str.strip()
                )

                chunk["policy_exception_flag"] = (
                    original_status
                    .str.startswith(
                        "Does not meet the credit policy",
                        na=False,
                    )
                    .astype("int8")
                )

                chunk["normalized_loan_status"] = np.select(
                    [
                        original_status.str.contains(
                            "Fully Paid",
                            regex=False,
                            na=False,
                        ),
                        original_status.str.contains(
                            "Charged Off",
                            regex=False,
                            na=False,
                        ),
                    ],
                    [
                        "Fully Paid",
                        "Charged Off",
                    ],
                    default=original_status.fillna("Unknown"),
                )

                chunk["complete_observation_flag"] = (
                    expected_maturity_period.notna()
                    & (
                        expected_maturity_period
                        <= OBSERVATION_MONTH
                    )
                ).astype("int8")

                chunk["finalized_flag"] = (
                    chunk["normalized_loan_status"]
                    .isin(
                        [
                            "Fully Paid",
                            "Charged Off",
                        ]
                    )
                    .astype("int8")
                )

                chunk["analysis_population_flag"] = (
                    (
                        chunk["complete_observation_flag"] == 1
                    )
                    & (
                        chunk["finalized_flag"] == 1
                    )
                    & (
                        chunk["policy_exception_flag"] == 0
                    )
                ).astype("int8")

                chunk["charged_off_flag"] = (
                    chunk["normalized_loan_status"]
                    .eq("Charged Off")
                    .astype("int8")
                )

                # ------------------------------------------------
                # D. 數值欄位轉型
                # ------------------------------------------------

                for column in NUMERIC_COLUMNS:
                    chunk[column] = pd.to_numeric(
                        chunk[column],
                        errors="coerce",
                    )

                # 核心財務欄位理論上都有值；保守起見以 0 補齊
                core_financial_columns = [
                    "funded_amnt",
                    "total_pymnt",
                    "total_rec_prncp",
                    "total_rec_int",
                    "total_rec_late_fee",
                    "recoveries",
                    "collection_recovery_fee",
                    "out_prncp",
                    "last_pymnt_amnt",
                ]

                chunk[core_financial_columns] = (
                    chunk[core_financial_columns]
                    .fillna(0)
                )

                # ------------------------------------------------
                # E. 修正遲延費浮點誤差
                # ------------------------------------------------

                late_fee_error_mask = (
                    chunk["total_rec_late_fee"]
                    .between(
                        -0.000001,
                        0,
                        inclusive="left",
                    )
                )

                chunk["late_fee_cleaned_flag"] = (
                    late_fee_error_mask.astype("int8")
                )

                chunk.loc[
                    late_fee_error_mask,
                    "total_rec_late_fee",
                ] = 0

                # ------------------------------------------------
                # F. 建立回收與損失代理欄位
                # ------------------------------------------------

                chunk["uncollected_principal_proxy"] = (
                    chunk["funded_amnt"]
                    - chunk["total_rec_prncp"]
                ).clip(lower=0)

                chunk["net_recovery"] = (
                    chunk["recoveries"]
                    - chunk["collection_recovery_fee"]
                )

                raw_net_loss = (
                    chunk["uncollected_principal_proxy"]
                    - chunk["net_recovery"]
                )

                chunk["loss_floor_adjusted_flag"] = (
                    (raw_net_loss < 0).astype("int8")
                )

                chunk["net_loss_amount_proxy"] = (
                    raw_net_loss.clip(lower=0)
                )

                chunk["net_cash_recovery_amount"] = (
                    chunk["total_rec_prncp"]
                    + chunk["total_rec_int"]
                    + chunk["total_rec_late_fee"]
                    + chunk["recoveries"]
                    - chunk["collection_recovery_fee"]
                )

                chunk["payment_reconciliation_difference"] = (
                    chunk["total_pymnt"]
                    - (
                        chunk["total_rec_prncp"]
                        + chunk["total_rec_int"]
                        + chunk["total_rec_late_fee"]
                        + chunk["recoveries"]
                    )
                )

                chunk["has_recovery_flag"] = (
                    (chunk["recoveries"] > 0)
                    .astype("int8")
                )

                # 減少浮點尾數，但保留足夠驗證精度
                for column in MONEY_COLUMNS:
                    chunk[column] = chunk[column].round(6)

                derived_money_columns = [
                    "uncollected_principal_proxy",
                    "net_recovery",
                    "net_loss_amount_proxy",
                    "net_cash_recovery_amount",
                    "payment_reconciliation_difference",
                ]

                chunk[derived_money_columns] = (
                    chunk[derived_money_columns]
                    .round(6)
                )

                # ------------------------------------------------
                # G. 累積母體檢查數字
                # ------------------------------------------------

                complete_mask = (
                    chunk["complete_observation_flag"] == 1
                )

                finalized_mask = (
                    chunk["finalized_flag"] == 1
                )

                policy_exception_mask = (
                    chunk["policy_exception_flag"] == 1
                )

                analysis_mask = (
                    chunk["analysis_population_flag"] == 1
                )

                complete_observation_count += int(
                    complete_mask.sum()
                )

                complete_and_finalized_count += int(
                    (
                        complete_mask
                        & finalized_mask
                    ).sum()
                )

                complete_finalized_policy_exception_count += int(
                    (
                        complete_mask
                        & finalized_mask
                        & policy_exception_mask
                    ).sum()
                )

                analysis_population_count += int(
                    analysis_mask.sum()
                )

                analysis_data = chunk.loc[
                    analysis_mask,
                    OUTPUT_COLUMNS,
                ].copy()

                if analysis_data.empty:
                    print(
                        f"完成第 {chunk_number:>3} 批｜"
                        f"來源累計 {source_row_count:>10,} 筆｜"
                        "本批無主分析資料"
                    )
                    continue

                # ------------------------------------------------
                # H. 累積核心指標與品質檢查
                # ------------------------------------------------

                fully_paid_count += int(
                    analysis_data[
                        "normalized_loan_status"
                    ]
                    .eq("Fully Paid")
                    .sum()
                )

                charged_off_count += int(
                    analysis_data[
                        "normalized_loan_status"
                    ]
                    .eq("Charged Off")
                    .sum()
                )

                late_fee_cleaned_count += int(
                    analysis_data[
                        "late_fee_cleaned_flag"
                    ].sum()
                )

                loss_floor_adjusted_count += int(
                    analysis_data[
                        "loss_floor_adjusted_flag"
                    ].sum()
                )

                nonzero_out_prncp_count += int(
                    (
                        analysis_data["out_prncp"] != 0
                    ).sum()
                )

                total_funded_amount += float(
                    analysis_data["funded_amnt"].sum()
                )

                charged_off_funded_amount += float(
                    analysis_data.loc[
                        analysis_data[
                            "normalized_loan_status"
                        ].eq("Charged Off"),
                        "funded_amnt",
                    ].sum()
                )

                total_principal_recovered += float(
                    analysis_data[
                        "total_rec_prncp"
                    ].sum()
                )

                total_interest_income += float(
                    analysis_data[
                        "total_rec_int"
                    ].sum()
                )

                total_late_fee_income += float(
                    analysis_data[
                        "total_rec_late_fee"
                    ].sum()
                )

                total_recoveries += float(
                    analysis_data["recoveries"].sum()
                )

                total_collection_recovery_fee += float(
                    analysis_data[
                        "collection_recovery_fee"
                    ].sum()
                )

                total_net_recovery += float(
                    analysis_data["net_recovery"].sum()
                )

                total_net_loss_amount_proxy += float(
                    analysis_data[
                        "net_loss_amount_proxy"
                    ].sum()
                )

                total_net_cash_recovery_amount += float(
                    analysis_data[
                        "net_cash_recovery_amount"
                    ].sum()
                )

                reconciliation_absolute = (
                    analysis_data[
                        "payment_reconciliation_difference"
                    ]
                    .abs()
                )

                reconciliation_abs_sum += float(
                    reconciliation_absolute.sum()
                )

                reconciliation_count += len(
                    reconciliation_absolute
                )

                reconciliation_abs_max = max(
                    reconciliation_abs_max,
                    float(
                        reconciliation_absolute.max()
                    ),
                )

                add_group_summary(
                    by_year_term,
                    analysis_data,
                )

                # ------------------------------------------------
                # I. 分批寫出主分析資料
                # ------------------------------------------------

                analysis_data.to_csv(
                    OUTPUT_CSV,
                    mode="w" if first_output_chunk else "a",
                    header=first_output_chunk,
                    index=False,
                    encoding="utf-8-sig",
                )

                first_output_chunk = False

                print(
                    f"完成第 {chunk_number:>3} 批｜"
                    f"來源累計 {source_row_count:>10,} 筆｜"
                    f"主分析累計 "
                    f"{analysis_population_count:>9,} 筆"
                )

    # ========================================================
    # 5. 輸出分析母體摘要
    # ========================================================

    charged_off_count_rate = (
        charged_off_count / analysis_population_count
        if analysis_population_count > 0
        else None
    )

    charged_off_amount_rate = (
        charged_off_funded_amount / total_funded_amount
        if total_funded_amount > 0
        else None
    )

    summary_rows = [
        ["observation_month", str(OBSERVATION_MONTH)],
        ["source_row_count", source_row_count],
        [
            "complete_observation_count",
            complete_observation_count,
        ],
        [
            "complete_and_finalized_count_including_policy",
            complete_and_finalized_count,
        ],
        [
            "complete_finalized_policy_exception_count",
            complete_finalized_policy_exception_count,
        ],
        [
            "analysis_population_count",
            analysis_population_count,
        ],
        ["fully_paid_count", fully_paid_count],
        ["charged_off_count", charged_off_count],
        [
            "charged_off_count_rate",
            charged_off_count_rate,
        ],
        ["total_funded_amount", total_funded_amount],
        [
            "charged_off_funded_amount",
            charged_off_funded_amount,
        ],
        [
            "charged_off_amount_rate",
            charged_off_amount_rate,
        ],
    ]

    pd.DataFrame(
        summary_rows,
        columns=["metric", "value"],
    ).to_csv(
        AUDIT_DIR
        / "analysis_population_summary.csv",
        index=False,
        encoding="utf-8-sig",
    )

    # ========================================================
    # 6. 輸出年度 × 期數摘要
    # ========================================================

    year_term_rows = []

    for (
        issue_year,
        term_months,
    ), values in sorted(by_year_term.items()):
        funded_amount = values["funded_amount"]

        year_term_rows.append(
            {
                "issue_year": issue_year,
                "term_months": term_months,
                **values,
                "charged_off_count_rate": (
                    values["charged_off_count"]
                    / values["loan_count"]
                    if values["loan_count"] > 0
                    else None
                ),
                "principal_recovery_rate": (
                    values["principal_recovered"]
                    / funded_amount
                    if funded_amount > 0
                    else None
                ),
                "interest_income_rate": (
                    values["interest_income"]
                    / funded_amount
                    if funded_amount > 0
                    else None
                ),
                "net_loss_rate_proxy": (
                    values["net_loss_amount_proxy"]
                    / funded_amount
                    if funded_amount > 0
                    else None
                ),
            }
        )

    year_term_df = pd.DataFrame(year_term_rows)

    year_term_df.to_csv(
        AUDIT_DIR
        / "analysis_population_by_year_term.csv",
        index=False,
        encoding="utf-8-sig",
    )

    # ========================================================
    # 7. 輸出期數摘要
    # ========================================================

    term_df = (
        year_term_df.groupby(
            "term_months",
            as_index=False,
        )
        .agg(
            loan_count=("loan_count", "sum"),
            fully_paid_count=("fully_paid_count", "sum"),
            charged_off_count=(
                "charged_off_count",
                "sum",
            ),
            funded_amount=("funded_amount", "sum"),
            principal_recovered=(
                "principal_recovered",
                "sum",
            ),
            interest_income=("interest_income", "sum"),
            late_fee_income=("late_fee_income", "sum"),
            recoveries=("recoveries", "sum"),
            collection_recovery_fee=(
                "collection_recovery_fee",
                "sum",
            ),
            net_recovery=("net_recovery", "sum"),
            net_loss_amount_proxy=(
                "net_loss_amount_proxy",
                "sum",
            ),
            net_cash_recovery_amount=(
                "net_cash_recovery_amount",
                "sum",
            ),
        )
    )

    term_df["charged_off_count_rate"] = (
        term_df["charged_off_count"]
        / term_df["loan_count"]
    )

    term_df["principal_recovery_rate"] = (
        term_df["principal_recovered"]
        / term_df["funded_amount"]
    )

    term_df["interest_income_rate"] = (
        term_df["interest_income"]
        / term_df["funded_amount"]
    )

    term_df["net_loss_rate_proxy"] = (
        term_df["net_loss_amount_proxy"]
        / term_df["funded_amount"]
    )

    term_df.to_csv(
        AUDIT_DIR
        / "analysis_population_by_term.csv",
        index=False,
        encoding="utf-8-sig",
    )

    # ========================================================
    # 8. 輸出財務與品質檢查
    # ========================================================

    principal_recovery_rate = (
        total_principal_recovered
        / total_funded_amount
        if total_funded_amount > 0
        else None
    )

    interest_income_rate = (
        total_interest_income
        / total_funded_amount
        if total_funded_amount > 0
        else None
    )

    net_loss_rate_proxy = (
        total_net_loss_amount_proxy
        / total_funded_amount
        if total_funded_amount > 0
        else None
    )

    mean_abs_reconciliation_difference = (
        reconciliation_abs_sum
        / reconciliation_count
        if reconciliation_count > 0
        else None
    )

    financial_rows = [
        ["total_funded_amount", total_funded_amount],
        [
            "total_principal_recovered",
            total_principal_recovered,
        ],
        [
            "principal_recovery_rate",
            principal_recovery_rate,
        ],
        [
            "total_interest_income",
            total_interest_income,
        ],
        [
            "interest_income_rate",
            interest_income_rate,
        ],
        [
            "total_late_fee_income",
            total_late_fee_income,
        ],
        ["total_recoveries", total_recoveries],
        [
            "total_collection_recovery_fee",
            total_collection_recovery_fee,
        ],
        ["total_net_recovery", total_net_recovery],
        [
            "total_net_loss_amount_proxy",
            total_net_loss_amount_proxy,
        ],
        [
            "net_loss_rate_proxy",
            net_loss_rate_proxy,
        ],
        [
            "total_net_cash_recovery_amount",
            total_net_cash_recovery_amount,
        ],
        [
            "mean_absolute_payment_reconciliation_difference",
            mean_abs_reconciliation_difference,
        ],
        [
            "maximum_absolute_payment_reconciliation_difference",
            reconciliation_abs_max,
        ],
        [
            "nonzero_out_prncp_count_in_analysis_population",
            nonzero_out_prncp_count,
        ],
        [
            "late_fee_cleaned_count_in_analysis_population",
            late_fee_cleaned_count,
        ],
        [
            "loss_floor_adjusted_count_in_analysis_population",
            loss_floor_adjusted_count,
        ],
    ]

    pd.DataFrame(
        financial_rows,
        columns=["metric", "value"],
    ).to_csv(
        AUDIT_DIR
        / "financial_and_quality_check.csv",
        index=False,
        encoding="utf-8-sig",
    )

    # ========================================================
    # 9. 終端輸出
    # ========================================================

    print("=" * 70)
    print("分析資料建立完成")
    print(f"來源總筆數：{source_row_count:,}")
    print(
        "完整觀察筆數："
        f"{complete_observation_count:,}"
    )
    print(
        "完整觀察＋已定案（含政策外）："
        f"{complete_and_finalized_count:,}"
    )
    print(
        "排除政策外貸款："
        f"{complete_finalized_policy_exception_count:,}"
    )
    print(
        "主分析母體："
        f"{analysis_population_count:,}"
    )
    print(f"Fully Paid：{fully_paid_count:,}")
    print(f"Charged Off：{charged_off_count:,}")
    print(
        "Charged Off 件數占比："
        f"{charged_off_count_rate:.2%}"
    )
    print(f"輸出資料：{OUTPUT_CSV}")
    print(f"檢查報告：{AUDIT_DIR}")
    print("=" * 70)

    # 已事先用使用者上傳資料驗證的正確值
    expected_values = {
        "source_row_count": 2_260_668,
        "complete_observation_count": 736_202,
        "complete_and_finalized_count": 732_224,
        "policy_exception_count": 2_749,
        "analysis_population_count": 729_475,
        "fully_paid_count": 620_195,
        "charged_off_count": 109_280,
    }

    actual_values = {
        "source_row_count": source_row_count,
        "complete_observation_count": (
            complete_observation_count
        ),
        "complete_and_finalized_count": (
            complete_and_finalized_count
        ),
        "policy_exception_count": (
            complete_finalized_policy_exception_count
        ),
        "analysis_population_count": (
            analysis_population_count
        ),
        "fully_paid_count": fully_paid_count,
        "charged_off_count": charged_off_count,
    }

    mismatches = {
        key: {
            "expected": expected_values[key],
            "actual": actual_values[key],
        }
        for key in expected_values
        if expected_values[key] != actual_values[key]
    }

    if mismatches:
        print("\n警告：結果與已驗證數字不一致：")

        for key, values in mismatches.items():
            print(
                f"- {key}: "
                f"預期 {values['expected']:,}，"
                f"實際 {values['actual']:,}"
            )

        print(
            "請先不要進入 SQL，先檢查資料檔案或程式是否被修改。"
        )
    else:
        print(
            "\n所有母體筆數均與已驗證結果一致，"
            "可以進入下一階段。"
        )


if __name__ == "__main__":
    try:
        main()
    except Exception as exc:
        print("\n程式執行失敗：")
        print(exc)
        sys.exit(1)
