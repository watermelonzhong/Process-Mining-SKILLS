---
name: preprocessing
description: 流程挖掘数据预处理子技能。当用户提供事件日志文件(CSV/XES/XLSX)需要清洗、验证、标准化时使用。负责三字段完整性检查、时间戳解析、重复检测、案例质量检查。
---

# 数据预处理

## 输入模式

支持三种输入模式，自动检测：

| 用户输入 | 调用方式 | 内部行为 |
|---------|---------|---------|
| 只有 `log_data` | `preprocess(log_data)` | 直接清洗 |
| `log_data` + `detail_data` | `preprocess(log_data, detail_data)` | 按 CaseID 左连接后清洗 |
| 已合并 `merged_data` | `preprocess(merged_data)` | 自动检测已含属性列，走直接清洗 |

**自动检测逻辑**：如果 log_data 中 CaseID 不唯一（一个案例出现多次），判定为事件日志模式；如果同时传了 `detail_data` 且 CaseID 唯一，说明是分离模式，执行合并。

## 清洗步骤

### 1. 列名映射

自动识别并统一常见列名变体：

| 标准列名 | 识别的变体 |
|---------|-----------|
| `CaseID` | caseid, case_id, case, id |
| `Timestamp` | timestamp, time, datetime, date, event_time |
| `Activity` | activity, event, action, task, step |
| `Resource` | resource, user, person, executor, role |

### 2. 必填列验证

CaseID / Timestamp / Activity 三列缺一不可。缺失时直接报错退出。

### 3. 时间戳解析

- 自动推断格式，不依赖已弃用的 `infer_datetime_format`
- 解析失败的行 → 删除并警告
- 未来日期检查：Timestamp > 当前时间 → 标记警告

### 4. Activity 清洗

- 去首尾空格
- 统一连续空白符（多个空格 → 单个）
- 空值行 → 删除

### 5. 重复检测

```python
# 完全重复行（所有列值相同）→ 无条件删除
df = df.drop_duplicates()

# 相邻重复活动 → 按时间戳区分处理
# 同活动 + 同时间戳 → 日志记录问题 → 删除
# 同活动 + 不同时间戳 → 保留 → 标记为重复执行

df["_prev_act"] = df.groupby("CaseID")["Activity"].shift(1)
df["_prev_ts"]  = df.groupby("CaseID")["Timestamp"].shift(1)

log_errors = (df["Activity"] == df["_prev_act"]) & (df["Timestamp"] == df["_prev_ts"])
df = df[~log_errors]

repetitions = (df["Activity"] == df["_prev_act"]) & (df["Timestamp"] != df["_prev_ts"])
df["is_repetition"] = repetitions

# 清理临时列
df = df.drop(columns=["_prev_act", "_prev_ts"])
```

### 6. 排序

按 CaseID + Timestamp 升序排列。

### 7. 案例质量检查

- 每个 CaseID 至少 2 个事件（不足则删除该案例）
- Resource 列空值统一填充为 `"Unknown"`

## 输出

| 文件 | 内容 |
|------|------|
| `{output_dir}/preprocessed_log.csv` | 清洗后事件日志 |
| `{output_dir}/01_preprocess_report.txt` | 预处理报告 |

## 验证门控

预处理完成时，以下条件必须全部通过：

- [ ] CaseID / Timestamp / Activity 三列无空值
- [ ] Timestamp 全部解析成功，无 NaT，无未来日期
- [ ] 每个 CaseID >= 2 条记录
- [ ] 数据已按 CaseID + Timestamp 排序
- [ ] 无完全重复行
- [ ] 相邻重复活动已按时间戳区分处理
- [ ] 输出文件存在且行数 > 0

## 预处理报告模板

```
========================================
  数据预处理报告
========================================
  处理时间: YYYY-MM-DD HH:MM:SS
  输入文件: xxx.csv
----------------------------------------
  最终行数:     XX,XXX
  案例总数:     X,XXX
  活动种类:     XX
  时间范围:     YYYY-MM-DD ~ YYYY-MM-DD
  平均每案例事件数: X.X
  中位每案例事件数: X
  资源人数:     XX （如有）
----------------------------------------
  异常标记:
    日志记录错误（同活动+同时间戳，已删除）: XX 条
    相邻重复执行（同活动+不同时间戳，已保留标记）: XX 条 (占 X.X%)
----------------------------------------
  Activity 频次 Top 10:
  [表格]
========================================
```
