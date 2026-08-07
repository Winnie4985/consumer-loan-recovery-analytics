from __future__ import annotations

import sys
import time
from pathlib import Path
from typing import Any

import numpy as np
import pandas as pd
import pyodbc


# ============================================================
# 1. 連線與檔案設定
# ============================================================

PROJECT_DIR = Path(__file__).resolve().parent.parent

CSV_PATH = (
    PROJECT_DIR
    / "data"
    / "processed"
    / "loan_analysis_population.csv"
)

SERVER_NAME = "localhost"
DATABASE_NAME = "LoanRecovery"
SCHEMA_NAME = "dbo"
TABLE_NAME = "stg_貸款績效"

# 每批讀取與寫入筆數。
# 如果電腦記憶體較小，可改成 5000。
CHUNK_SIZE = 10_000

# True：刪除舊表後重新完整載入。
# 本專題目前採全量更新，因此保持 True。
RECREATE_TABLE = True

EXPECTED_ROW_COUNT = 729_475


# ============================================================
# 2. 正式 CSV 預期欄位
# ============================================================

EXPECTED_COLUMNS = [
    "貸款流水編號",
    "核貸日期",
    "核貸年度",
    "核貸月份",
    "貸款期數_月",
    "預定到期日",
    "信用等級",
    "信用子等級",
    "貸款用途",
    "年利率",
    "每月應繳金額",
    "標準化貸款狀態",
    "呆帳轉銷旗標",
    "實際撥款金額",
    "累計付款總額",
    "累計回收本金",
    "累計利息收入",
    "累計遲延費收入",
    "催收回收總額",
    "催收費用",
    "剩餘未償本金",
    "最後付款日期",
    "最後付款金額",
    "債務和解旗標",
    "債務和解狀態",
    "債務和解金額",
    "債務和解比例",
    "債務和解期數",
    "政策外貸款旗標",
    "完整觀察旗標",
    "已定案旗標",
    "主分析母體旗標",
    "遲延費修正旗標",
    "有催收回收旗標",
    "淨損失下限修正旗標",
    "未回收本金代理值",
    "淨催收回收",
    "淨損失金額代理值",
    "淨現金回收金額",
    "付款組成調節差異",
]


DATE_COLUMNS = [
    "核貸日期",
    "預定到期日",
    "最後付款日期",
]


INTEGER_COLUMNS = [
    "貸款流水編號",
    "核貸年度",
    "核貸月份",
    "貸款期數_月",
    "債務和解期數",
    "呆帳轉銷旗標",
    "政策外貸款旗標",
    "完整觀察旗標",
    "已定案旗標",
    "主分析母體旗標",
    "遲延費修正旗標",
    "有催收回收旗標",
    "淨損失下限修正旗標",
]


NUMERIC_COLUMNS = [
    "年利率",
    "每月應繳金額",
    "實際撥款金額",
    "累計付款總額",
    "累計回收本金",
    "累計利息收入",
    "累計遲延費收入",
    "催收回收總額",
    "催收費用",
    "剩餘未償本金",
    "最後付款金額",
    "債務和解金額",
    "債務和解比例",
    "未回收本金代理值",
    "淨催收回收",
    "淨損失金額代理值",
    "淨現金回收金額",
    "付款組成調節差異",
]


# ============================================================
# 3. SQL Server 建表語法
# ============================================================

CREATE_TABLE_SQL = f"""
IF OBJECT_ID(N'[{SCHEMA_NAME}].[{TABLE_NAME}]', N'U') IS NOT NULL
BEGIN
    DROP TABLE [{SCHEMA_NAME}].[{TABLE_NAME}];
END;

CREATE TABLE [{SCHEMA_NAME}].[{TABLE_NAME}]
(
    [貸款流水編號] BIGINT NOT NULL,
    [核貸日期] DATE NULL,
    [核貸年度] SMALLINT NULL,
    [核貸月份] TINYINT NULL,
    [貸款期數_月] SMALLINT NULL,
    [預定到期日] DATE NULL,

    [信用等級] NVARCHAR(2) NULL,
    [信用子等級] NVARCHAR(5) NULL,
    [貸款用途] NVARCHAR(60) NULL,

    [年利率] DECIMAL(12, 6) NULL,
    [每月應繳金額] DECIMAL(19, 6) NULL,

    [標準化貸款狀態] NVARCHAR(30) NULL,
    [呆帳轉銷旗標] BIT NOT NULL,

    [實際撥款金額] DECIMAL(19, 6) NULL,
    [累計付款總額] DECIMAL(19, 6) NULL,
    [累計回收本金] DECIMAL(19, 6) NULL,
    [累計利息收入] DECIMAL(19, 6) NULL,
    [累計遲延費收入] DECIMAL(19, 6) NULL,
    [催收回收總額] DECIMAL(19, 6) NULL,
    [催收費用] DECIMAL(19, 6) NULL,
    [剩餘未償本金] DECIMAL(19, 6) NULL,

    [最後付款日期] DATE NULL,
    [最後付款金額] DECIMAL(19, 6) NULL,

    [債務和解旗標] NVARCHAR(5) NULL,
    [債務和解狀態] NVARCHAR(50) NULL,
    [債務和解金額] DECIMAL(19, 6) NULL,
    [債務和解比例] DECIMAL(19, 6) NULL,
    [債務和解期數] SMALLINT NULL,

    [政策外貸款旗標] BIT NOT NULL,
    [完整觀察旗標] BIT NOT NULL,
    [已定案旗標] BIT NOT NULL,
    [主分析母體旗標] BIT NOT NULL,
    [遲延費修正旗標] BIT NOT NULL,
    [有催收回收旗標] BIT NOT NULL,
    [淨損失下限修正旗標] BIT NOT NULL,

    [未回收本金代理值] DECIMAL(19, 6) NULL,
    [淨催收回收] DECIMAL(19, 6) NULL,
    [淨損失金額代理值] DECIMAL(19, 6) NULL,
    [淨現金回收金額] DECIMAL(19, 6) NULL,
    [付款組成調節差異] DECIMAL(19, 6) NULL
);
"""


CREATE_INDEX_SQL = f"""
CREATE UNIQUE CLUSTERED INDEX
    [IX_{TABLE_NAME}_貸款流水編號]
ON [{SCHEMA_NAME}].[{TABLE_NAME}]
(
    [貸款流水編號]
);

CREATE NONCLUSTERED INDEX
    [IX_{TABLE_NAME}_年度期數]
ON [{SCHEMA_NAME}].[{TABLE_NAME}]
(
    [核貸年度],
    [貸款期數_月]
);

CREATE NONCLUSTERED INDEX
    [IX_{TABLE_NAME}_信用等級]
ON [{SCHEMA_NAME}].[{TABLE_NAME}]
(
    [信用等級]
);

CREATE NONCLUSTERED INDEX
    [IX_{TABLE_NAME}_貸款用途]
ON [{SCHEMA_NAME}].[{TABLE_NAME}]
(
    [貸款用途]
);

CREATE NONCLUSTERED INDEX
    [IX_{TABLE_NAME}_貸款狀態]
ON [{SCHEMA_NAME}].[{TABLE_NAME}]
(
    [標準化貸款狀態]
);
"""


# ============================================================
# 4. 連線與資料轉換函數
# ============================================================

def select_odbc_driver() -> str:
    """
    自動選擇電腦上已安裝的 SQL Server ODBC Driver。
    優先使用 Driver 18，其次 Driver 17。
    """
    installed_drivers = pyodbc.drivers()

    preferred_drivers = [
        "ODBC Driver 18 for SQL Server",
        "ODBC Driver 17 for SQL Server",
    ]

    for driver in preferred_drivers:
        if driver in installed_drivers:
            return driver

    raise RuntimeError(
        "找不到 ODBC Driver 18 或 17 for SQL Server。\n"
        f"目前偵測到的 Driver：{installed_drivers}"
    )


def build_connection_string(driver: str) -> str:
    """
    使用 Windows Authentication 連接本機 SQL Server。
    不需要在程式中寫帳號或密碼。
    """
    return (
        f"DRIVER={{{driver}}};"
        f"SERVER={SERVER_NAME};"
        f"DATABASE={DATABASE_NAME};"
        "Trusted_Connection=yes;"
        "TrustServerCertificate=yes;"
    )


def validate_csv_header() -> None:
    """確認 CSV 存在，且中文欄位完整。"""
    if not CSV_PATH.exists():
        raise FileNotFoundError(
            f"找不到分析資料：\n{CSV_PATH}\n\n"
            "請先執行 02_prepare_analysis_data.py。"
        )

    header = pd.read_csv(
        CSV_PATH,
        nrows=0,
        encoding="utf-8-sig",
    )

    actual_columns = header.columns.tolist()

    missing_columns = [
        column
        for column in EXPECTED_COLUMNS
        if column not in actual_columns
    ]

    extra_columns = [
        column
        for column in actual_columns
        if column not in EXPECTED_COLUMNS
    ]

    if missing_columns or extra_columns:
        error_lines = ["CSV 欄位與程式預期不一致。"]

        if missing_columns:
            error_lines.append(
                "缺少欄位："
                + "、".join(missing_columns)
            )

        if extra_columns:
            error_lines.append(
                "多出欄位："
                + "、".join(extra_columns)
            )

        error_lines.append(
            "請確認你已重新執行中文欄位版 "
            "02_prepare_analysis_data.py。"
        )

        raise ValueError("\n".join(error_lines))


def normalize_chunk(chunk: pd.DataFrame) -> pd.DataFrame:
    """
    將 CSV 文字資料轉為 SQL Server 可接受的日期、整數及數值型別。
    """
    chunk = chunk[EXPECTED_COLUMNS].copy()

    for column in DATE_COLUMNS:
        chunk[column] = pd.to_datetime(
            chunk[column],
            errors="coerce",
        )

    for column in INTEGER_COLUMNS:
        chunk[column] = pd.to_numeric(
            chunk[column],
            errors="coerce",
        )

    for column in NUMERIC_COLUMNS:
        chunk[column] = pd.to_numeric(
            chunk[column],
            errors="coerce",
        )

    return chunk


def to_python_value(value: Any) -> Any:
    """
    將 pandas / numpy 型別轉為 pyodbc 可寫入的 Python 原生型別。
    """
    if pd.isna(value):
        return None

    if isinstance(value, pd.Timestamp):
        return value.to_pydatetime()

    if isinstance(value, np.generic):
        return value.item()

    return value


def dataframe_to_rows(
    chunk: pd.DataFrame,
) -> list[tuple[Any, ...]]:
    """將 DataFrame 轉為 pyodbc executemany 使用的資料列。"""
    return [
        tuple(to_python_value(value) for value in row)
        for row in chunk.itertuples(
            index=False,
            name=None,
        )
    ]


def build_insert_sql() -> str:
    """產生中文欄位的 INSERT 語法。"""
    column_sql = ", ".join(
        f"[{column}]"
        for column in EXPECTED_COLUMNS
    )

    placeholder_sql = ", ".join(
        "?"
        for _ in EXPECTED_COLUMNS
    )

    return (
        f"INSERT INTO [{SCHEMA_NAME}].[{TABLE_NAME}] "
        f"({column_sql}) "
        f"VALUES ({placeholder_sql});"
    )


# ============================================================
# 5. 主程式
# ============================================================

def main() -> None:
    start_time = time.time()

    print("=" * 72)
    print("步驟 1：檢查 CSV")
    validate_csv_header()
    print(f"CSV：{CSV_PATH}")
    print("中文欄位檢查通過。")

    print("-" * 72)
    print("步驟 2：偵測 ODBC Driver")
    driver = select_odbc_driver()
    print(f"使用 Driver：{driver}")

    print("-" * 72)
    print("步驟 3：連接 SQL Server")
    connection_string = build_connection_string(driver)

    connection = pyodbc.connect(
        connection_string,
        autocommit=False,
    )

    cursor = connection.cursor()

    cursor.execute(
        """
        SELECT
            @@SERVERNAME AS [伺服器名稱],
            DB_NAME() AS [目前資料庫],
            SUSER_SNAME() AS [登入帳號];
        """
    )

    server_name, database_name, login_name = cursor.fetchone()

    print(f"伺服器：{server_name}")
    print(f"資料庫：{database_name}")
    print(f"登入帳號：{login_name}")

    print("-" * 72)
    print("步驟 4：建立 Staging Table")

    if RECREATE_TABLE:
        cursor.execute(CREATE_TABLE_SQL)
        connection.commit()
        print(
            f"已重新建立 "
            f"[{SCHEMA_NAME}].[{TABLE_NAME}]。"
        )
    else:
        cursor.execute(
            f"""
            IF OBJECT_ID(
                N'[{SCHEMA_NAME}].[{TABLE_NAME}]',
                N'U'
            ) IS NULL
            BEGIN
                THROW 50001,
                N'資料表不存在，請將 RECREATE_TABLE 改為 True。',
                1;
            END;
            """
        )
        cursor.execute(
            f"TRUNCATE TABLE "
            f"[{SCHEMA_NAME}].[{TABLE_NAME}];"
        )
        connection.commit()
        print(
            f"已清空 "
            f"[{SCHEMA_NAME}].[{TABLE_NAME}]。"
        )

    print("-" * 72)
    print("步驟 5：分批載入 CSV")

    insert_sql = build_insert_sql()

    # fast_executemany 對大量 INSERT 有明顯加速效果
    cursor.fast_executemany = True

    loaded_row_count = 0

    reader = pd.read_csv(
        CSV_PATH,
        encoding="utf-8-sig",
        chunksize=CHUNK_SIZE,
        low_memory=False,
    )

    for chunk_number, chunk in enumerate(
        reader,
        start=1,
    ):
        normalized_chunk = normalize_chunk(chunk)
        rows = dataframe_to_rows(normalized_chunk)

        cursor.executemany(insert_sql, rows)
        connection.commit()

        loaded_row_count += len(rows)

        print(
            f"完成第 {chunk_number:>3} 批｜"
            f"本批 {len(rows):>7,} 筆｜"
            f"累計 {loaded_row_count:>9,} 筆"
        )

    print("-" * 72)
    print("步驟 6：建立索引")

    cursor.execute(CREATE_INDEX_SQL)
    connection.commit()

    print("索引建立完成。")

    print("-" * 72)
    print("步驟 7：驗證 SQL 資料")

    cursor.execute(
        f"""
        SELECT COUNT(*)
        FROM [{SCHEMA_NAME}].[{TABLE_NAME}];
        """
    )

    sql_row_count = int(cursor.fetchone()[0])

    cursor.execute(
        f"""
        SELECT
            [標準化貸款狀態],
            COUNT(*) AS [貸款件數]
        FROM [{SCHEMA_NAME}].[{TABLE_NAME}]
        GROUP BY [標準化貸款狀態]
        ORDER BY [標準化貸款狀態];
        """
    )

    status_results = cursor.fetchall()

    cursor.execute(
        f"""
        SELECT
            SUM([實際撥款金額]) AS [放款總額]
        FROM [{SCHEMA_NAME}].[{TABLE_NAME}];
        """
    )

    total_funded_amount = cursor.fetchone()[0]

    print(f"SQL 資料筆數：{sql_row_count:,}")

    for status, count in status_results:
        print(f"{status}：{int(count):,}")

    print(f"放款總額：{total_funded_amount:,.2f}")

    if sql_row_count != EXPECTED_ROW_COUNT:
        raise RuntimeError(
            "SQL 資料筆數不正確。\n"
            f"預期：{EXPECTED_ROW_COUNT:,}\n"
            f"實際：{sql_row_count:,}"
        )

    elapsed_seconds = time.time() - start_time

    print("=" * 72)
    print("SQL 載入完成")
    print(
        f"資料表：[{SCHEMA_NAME}].[{TABLE_NAME}]"
    )
    print(f"總筆數：{sql_row_count:,}")
    print(f"執行時間：約 {elapsed_seconds / 60:.1f} 分鐘")
    print("=" * 72)

    cursor.close()
    connection.close()


if __name__ == "__main__":
    try:
        main()
    except Exception as exc:
        print("\n程式執行失敗：")
        print(exc)
        sys.exit(1)
