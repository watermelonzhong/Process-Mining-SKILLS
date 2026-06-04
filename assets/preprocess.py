"""
流程挖掘 — 数据预处理脚本
用途：读取原始事件日志 CSV，执行标准化清洗和验证
用法：python preprocess.py input.csv [output.csv]
"""
import sys
import pandas as pd
import numpy as np
from datetime import datetime
import warnings
warnings.filterwarnings("ignore")

# ── 配置（按需修改） ──
CONFIG = {
    "case_col": "CaseID",
    "activity_col": "Activity",
    "timestamp_col": "Timestamp",
    "resource_col": None,     # 如数据中有 Resource 列，填列名
    "timestamp_format": None,  # None = 自动推断；否则填格式如 "%Y-%m-%d %H:%M:%S"
    "encoding": "utf-8",
    "drop_duplicates": True,
    "min_events_per_case": 2,
}

# ── 主流程 ──
def preprocess(input_path: str, output_path: str = None) -> pd.DataFrame:
    print(f"[1/6] 加载数据: {input_path}")
    df = pd.read_csv(input_path, encoding=CONFIG["encoding"])
    print(f"      原始行数: {len(df):,}")
    print(f"      原始列: {list(df.columns)}")

    # 列名映射（兼容大小写和下划线变体）
    col_map = {}
    for col in df.columns:
        col_lower = col.strip().lower().replace(" ", "_").replace("-", "_")
        if col_lower in ("caseid", "case_id", "case", "id"):
            col_map[col] = "CaseID"
        elif col_lower in ("timestamp", "time", "datetime", "date", "event_time"):
            col_map[col] = "Timestamp"
        elif col_lower in ("activity", "event", "action", "task", "step"):
            col_map[col] = "Activity"
        elif col_lower in ("resource", "user", "person", "executor", "role"):
            col_map[col] = "Resource"
    df = df.rename(columns=col_map)

    # 验证必填列
    required = ["CaseID", "Timestamp", "Activity"]
    missing = [c for c in required if c not in df.columns]
    if missing:
        print(f"\n[ERROR] 缺少必填列: {missing}")
        print(f"当前列: {list(df.columns)}")
        print("请指定 CONFIG 中的列名映射后重试。")
        sys.exit(1)

    # 只保留必要列 + Resource
    keep = ["CaseID", "Timestamp", "Activity"]
    if "Resource" in df.columns:
        keep.append("Resource")
    df = df[keep].copy()

    print(f"\n[2/6] 时间戳解析...")
    before = len(df)
    if CONFIG["timestamp_format"]:
        df["Timestamp"] = pd.to_datetime(df["Timestamp"], format=CONFIG["timestamp_format"])
    else:
        df["Timestamp"] = pd.to_datetime(df["Timestamp"], infer_datetime_format=True)
    na_ts = df["Timestamp"].isna().sum()
    if na_ts > 0:
        print(f"      警告: {na_ts} 行无法解析时间戳，将被删除")
        df = df.dropna(subset=["Timestamp"])
    print(f"      时间范围: {df['Timestamp'].min()} ~ {df['Timestamp'].max()}")

    print(f"\n[3/6] 清洗 Activity...")
    df["Activity"] = df["Activity"].astype(str).str.strip()
    na_act = (df["Activity"] == "") | (df["Activity"].isna())
    if na_act.sum() > 0:
        print(f"      删除 {na_act.sum()} 行空活动名")
        df = df[~na_act]
    before_unify = df["Activity"].nunique()
    df["Activity"] = df["Activity"].str.replace(r"\s+", " ", regex=True)  # 合并连续空格
    after_unify = df["Activity"].nunique()
    if before_unify != after_unify:
        print(f"      统一空白符: {before_unify} → {after_unify} 种活动")

    if "Resource" in df.columns:
        df["Resource"] = df["Resource"].astype(str).str.strip()
        na_res = (df["Resource"] == "") | (df["Resource"].isna()) | (df["Resource"] == "nan")
        if na_res.sum() > 0:
            df.loc[na_res, "Resource"] = "Unknown"

    print(f"\n[4/6] 去重与排序...")
    before = len(df)
    if CONFIG["drop_duplicates"]:
        df = df.drop_duplicates()
    print(f"      去重: {before} → {len(df)} 行 (删除 {before - len(df)})")
    df = df.sort_values(["CaseID", "Timestamp"]).reset_index(drop=True)

    print(f"\n[5/6] 案例质量检查...")
    case_events = df.groupby("CaseID").size()
    short_cases = case_events[case_events < CONFIG["min_events_per_case"]]
    if len(short_cases) > 0:
        print(f"      删除 {len(short_cases)} 个单事件案例 (事件数 < {CONFIG['min_events_per_case']})")
        df = df[~df["CaseID"].isin(short_cases.index)]

    # 去除完全重复的相邻事件（同一案例内连续相同活动）
    df["_prev_act"] = df.groupby("CaseID")["Activity"].shift(1)
    adjacent_dupes = (df["Activity"] == df["_prev_act"]).sum()
    if adjacent_dupes > 0:
        print(f"      发现 {adjacent_dupes} 个相邻重复事件（已保留第一个）")
        df = df[df["Activity"] != df["_prev_act"]]
    df = df.drop(columns=["_prev_act"])

    print(f"\n[6/6] 生成报告...")
    report = f"""
========================================
  数据预处理报告
========================================
  处理时间: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}
  输入文件: {input_path}
----------------------------------------
  最终行数:     {len(df):,}
  案例总数:     {df['CaseID'].nunique():,}
  活动种类:     {df['Activity'].nunique():,}
  时间范围:     {df['Timestamp'].min()} ~ {df['Timestamp'].max()}
  平均每案例事件数: {df.groupby('CaseID').size().mean():.1f}
  中位每案例事件数: {df.groupby('CaseID').size().median():.0f}
"""
    if "Resource" in df.columns:
        report += f"  资源人数:     {df['Resource'].nunique():,}\n"
    report += f"""----------------------------------------
  Activity 频次 Top 10:
{df['Activity'].value_counts().head(10).to_string()}
========================================
"""
    print(report)

    if output_path:
        df.to_csv(output_path, index=False, encoding="utf-8-sig")
        print(f"\n已输出清洗后数据: {output_path}")

    with open("output/01_preprocess_report.txt", "w", encoding="utf-8") as f:
        f.write(report)

    return df


if __name__ == "__main__":
    if len(sys.argv) < 2:
        print("用法: python preprocess.py <input.csv> [output.csv]")
        print("示例: python preprocess.py data/raw_event_log.csv data/clean_log.csv")
        sys.exit(1)

    input_path = sys.argv[1]
    output_path = sys.argv[2] if len(sys.argv) > 2 else None
    import os
    os.makedirs("output", exist_ok=True)
    preprocess(input_path, output_path)
