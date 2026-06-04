---
name: performance
description: 流程性能与瓶颈分析子技能。从时间和资源两个维度定位瓶颈，统计Lead Time分布、流转对耗时、返工分析、资源负载和交接分析。当用户想找流程瓶颈、分析哪里慢、谁在干什么时使用。
---

# 性能与瓶颈分析 (Performance Analysis)

## 定位

从时间维度和资源维度定位流程瓶颈。可独立运行，也可接收 discovery 子技能输出的循环/返工路径以增强分析。

## 交互流程

### Step 1：自动执行分析

无需用户额外输入，自动计算以下全部指标。

### Step 2：输出摘要

```
性能分析摘要：

  时间维度
  ─────────────────────────────
  Lead Time:
    中位数: 48.5h    P95: 320.0h    最大: 720.0h

  Top 5 瓶颈流转 (按平均耗时):
    1. 审批 -> 下单    mean: 24.3h  median: 18.1h  max: 96.0h
    2. 收货 -> 付款    mean: 18.7h  median: 12.2h  max: 88.5h
    3. ...

  返工分析:
    最常见返工模式: 审批 -> 驳回 -> 审批 (1,200 次, 涉及 850 案例)

  资源维度（如有 Resource 列）
  ─────────────────────────────
  资源负载 Top 3:  张三(3,200事件) / 李四(2,800) / 王五(1,900)
  总交接次数:       8,500
```

### Step 3（可选）：深入分析

```
是否要深入某个具体分析？
  [A] 按时间段拆开看（如按周几/小时/月份看负载变化）
  [B] 深入某个瓶颈流转的根因
  [C] 分析特定资源的详细活动分布
  [D] 不需要深入
```

## 分析方法

### 时间维度

#### 流转对耗时统计

```python
def calc_transition_times(df):
    """计算每个案例内相邻活动间的时间差"""
    df = df.sort_values(["CaseID", "Timestamp"]).copy()
    df["next_ts"] = df.groupby("CaseID")["Timestamp"].shift(-1)
    df["next_activity"] = df.groupby("CaseID")["Activity"].shift(-1)
    df = df.dropna(subset=["next_ts"])
    df["wait_hours"] = (df["next_ts"] - df["Timestamp"]).dt.total_seconds() / 3600
    return df

transitions = calc_transition_times(df)

bottleneck = transitions.groupby(["Activity", "next_activity"]).agg(
    count=("wait_hours", "count"),
    mean_hours=("wait_hours", "mean"),
    median_hours=("wait_hours", "median"),
    max_hours=("wait_hours", "max"),
    total_hours=("wait_hours", "sum"),
).reset_index().sort_values("mean_hours", ascending=False)
```

#### Lead Time 分布

```python
case_duration = df.groupby("CaseID").agg(
    start=("Timestamp", "min"),
    end=("Timestamp", "max"),
    events=("Activity", "count"),
).reset_index()

case_duration["lead_time_hours"] = (
    (case_duration["end"] - case_duration["start"]).dt.total_seconds() / 3600
)

print(f"Lead Time: mean={case_duration['lead_time_hours'].mean():.1f}h, "
      f"median={case_duration['lead_time_hours'].median():.1f}h, "
      f"P95={case_duration['lead_time_hours'].quantile(0.95):.1f}h, "
      f"max={case_duration['lead_time_hours'].max():.1f}h")
```

#### 返工分析

检查跨节点的循环模式（如 A -> B -> A），即同一个案例中离开某活动后又回到该活动（中间经过至少一个不同活动）。

```python
def find_rework_loops(df):
    """发现跨节点的返工循环"""
    reworks = []
    for case_id, group in df.groupby("CaseID"):
        acts = group["Activity"].tolist()
        seen = {}
        for i, act in enumerate(acts):
            if act in seen:
                # 中间是否有不同活动？
                middle = acts[seen[act]:i]
                if len(set(middle) - {act}) > 0:
                    reworks.append({
                        "CaseID": case_id,
                        "activity": act,
                        "loop": acts[seen[act]:i+1]
                    })
            seen[act] = i
    return reworks
```

### 资源维度

仅当数据包含 Resource 列时执行。

#### 资源负载

```python
resource_load = df.groupby("Resource").agg(
    activity_count=("Activity", "count"),
    unique_activities=("Activity", "nunique"),
    cases_handled=("CaseID", "nunique"),
).reset_index().sort_values("activity_count", ascending=False)
```

#### 交接分析

```python
df_sorted = df.sort_values(["CaseID", "Timestamp"])
df_sorted["next_resource"] = df_sorted.groupby("CaseID")["Resource"].shift(-1)
handovers = df_sorted.dropna(subset=["next_resource"])
handovers = handovers[handovers["Resource"] != handovers["next_resource"]]
ho_counts = handovers.groupby(["Resource", "next_resource"]).size().reset_index(name="count")

print(f"总交接次数: {ho_counts['count'].sum()}")
```

## 与 discovery 子技能的协作

performance 可接收 discovery 输出的循环/返工路径，统计返工耗时和频次。但两个子技能可独立运行——如果没有 discovery 结果，performance 自行从原始数据计算流转耗时和返工。

## 输出

| 文件 | 说明 |
|------|------|
| `{output_dir}/bottleneck_analysis.xlsx` | 流转对耗时排行（count/mean/median/max/total） |
| `{output_dir}/lead_time_distribution.png` | Lead Time 分布直方图 |
| `{output_dir}/resource_workload.xlsx` | 资源负载详情（如有 Resource） |
| `{output_dir}/resource_workload.png` | 资源负载横向条图（如有 Resource） |
| `{output_dir}/handover_matrix.xlsx` | 交接矩阵（如有 Resource） |

## 验证门控

- [ ] 流转对耗时表至少包含 count / mean / median / max 四列
- [ ] Lead Time 分布图已生成且文件大小 > 0
- [ ] P95 > 中位数（否则数据异常）
- [ ] 如有 Resource 列，资源负载表非空
- [ ] 如有 Resource 列，交接次数 > 0
