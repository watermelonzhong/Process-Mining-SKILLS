# 流程挖掘方法详细指南

## 1. 流程发现 (Process Discovery)

### 1.1 DFG — Directly-Follows Graph

**最常用的入门方法。** 节点 = 活动，边 = 活动间直接跟随关系，边粗细 = 频次，边颜色 = 耗时。

**Python 代码**：

```python
import pm4py
import pandas as pd
from pm4py.visualization.dfg import visualizer as dfg_visualizer

# 从 CSV 加载
df = pd.read_csv("event_log.csv", parse_dates=["Timestamp"])
df = df.sort_values(["CaseID", "Timestamp"])

# 转换为 pm4py 事件日志
log = pm4py.format_dataframe(
    df,
    case_id="CaseID",
    activity_key="Activity",
    timestamp_key="Timestamp"
)

# 构建 DFG（带频次和耗时）
from pm4py.algo.discovery.dfg import algorithm as dfg_discovery
dfg, start_activities, end_activities = dfg_discovery.apply(log)
performance_dfg, start_activities, end_activities = dfg_discovery.apply(log, parameters={
    dfg_discovery.Variants.PERFORMANCE.value.Parameters.AGGREGATION_MEASURE: "mean"
})

# 可视化 — 频次 DFG
gviz_freq = dfg_visualizer.apply(
    dfg, log=log, variant=dfg_visualizer.Variants.FREQUENCY,
    parameters={"format": "png"}
)
dfg_visualizer.save(gviz_freq, "output/dfg_frequency.png")

# 可视化 — 耗时 DFG
gviz_perf = dfg_visualizer.apply(
    performance_dfg, log=log, variant=dfg_visualizer.Variants.PERFORMANCE,
    parameters={"format": "png"}
)
dfg_visualizer.save(gviz_perf, "output/dfg_performance.png")
```

### 1.2 Heuristic Miner

适合含噪声的真实日志。依赖于三个阈值参数过滤低频关系。

```python
from pm4py.algo.discovery.heuristics import algorithm as hm
from pm4py.visualization.heuristics_net import visualizer as hn_visualizer

# 发现启发式网络
heu_net = hm.apply_heu(log, parameters={
    hm.Variants.CLASSIC.value.Parameters.DEPENDENCY_THRESH: 0.5,  # 依赖度阈值
    hm.Variants.CLASSIC.value.Parameters.AND_MEASURE_THRESH: 0.65, # AND 关系阈值
    hm.Variants.CLASSIC.value.Parameters.LOOP_LENGTH_TWO_THRESH: 0.5,
})

# 可视化
gviz_heu = hn_visualizer.apply(heu_net, parameters={"format": "png"})
hn_visualizer.save(gviz_heu, "output/heuristics_net.png")
```

**调参指南**：
- `DEPENDENCY_THRESH`（0-1）：越高 → 边越少、图越干净；默认 0.5
- 日志噪声大时降低到 0.3-0.4；想要主干流程时提高到 0.7-0.8
- `AND_MEASURE_THRESH`：控制分叉→汇合的检测精度

### 1.3 Inductive Miner

**最稳健的发现算法**。保证生成合理的 Petri Net，即使日志包含噪音。

```python
from pm4py.algo.discovery.inductive import algorithm as inductive_miner
from pm4py.visualization.petri_net import visualizer as pn_visualizer

# 发现 Petri Net
net, initial_marking, final_marking = inductive_miner.apply(log)

# 可视化
gviz_pn = pn_visualizer.apply(
    net, initial_marking, final_marking,
    parameters={"format": "png"}
)
pn_visualizer.save(gviz_pn, "output/petri_net_inductive.png")

# 转为 BPMN
bpmn_model = pm4py.convert_to_bpmn(net, initial_marking, final_marking)
pm4py.save_vis_bpmn(bpmn_model, "output/model.bpmn")
```

**关于 BPMN 可视化**：
- `pm4py.save_vis_bpmn()` 生成 BPMN 的可视化图
- `pm4py.write_bpmn()` 导出 `.bpmn` 文件，可在 Camunda/Signavio 等工具中打开

### 1.4 模型质量评估

发现模型后必须评估四项指标：

```python
from pm4py.algo.evaluation import algorithm as evaluation

# 重放计算指标
results = evaluation.apply(
    log, net, initial_marking, final_marking,
    parameters={"format": "png"}
)

print(f"Fitness (适应度):       {results['fitness']['average_trace_fitness']:.3f}")
print(f"Precision (精确度):     {results['precision']:.3f}")
print(f"Generalization (泛化度): {results['generalization']:.3f}")
print(f"Simplicity (简洁度):    {results['simplicity']:.3f}")
```

**指标解读基准**：

| 指标 | 优秀 | 可接受 | 需改进 |
|------|------|--------|--------|
| Fitness | ≥ 0.95 | 0.85-0.95 | < 0.85 |
| Precision | ≥ 0.80 | 0.60-0.80 | < 0.60 |
| Generalization | ≥ 0.80 | 0.60-0.80 | < 0.60 |
| Simplicity | ≥ 0.70 | 0.50-0.70 | < 0.50 |

- Fitness 低 → 日志里有模型不允许的行为（可能违规）
- Precision 低 → 模型太宽容，允许了很多实际没发生的行为
- Generalization 低 → 模型过拟合，对未来变体覆盖不足

---

## 2. 变体分析 (Variant Analysis)

### 2.1 变体统计

```python
from pm4py.statistics.traces.generic.log import case_statistics
import pandas as pd

# 获取所有变体
variants = pm4py.get_variants_as_tuples(log)

# 计算变体频次
variant_freq = {}
for variant, cases in variants.items():
    variant_freq[variant] = len(cases)

# 排序输出
variant_df = pd.DataFrame([
    {"variant": " → ".join(v), "count": c, "pct": c/len(log)*100}
    for v, c in sorted(variant_freq.items(), key=lambda x: x[1], reverse=True)
])
variant_df["cum_pct"] = variant_df["pct"].cumsum()
variant_df.to_excel("output/variant_frequency.xlsx", index=False)

print(f"总变体数: {len(variant_df)}")
print(f"Top 5 变体覆盖: {variant_df['cum_pct'].iloc[4]:.1f}% 案例")
```

### 2.2 变体帕累托图

```python
import matplotlib.pyplot as plt
import matplotlib
matplotlib.use("Agg")

fig, ax1 = plt.subplots(figsize=(14, 6))

bars = ax1.bar(range(len(variant_df)), variant_df["count"], color="#4472C4")
ax1.set_xlabel("变体序号")
ax1.set_ylabel("案例数", color="#4472C4")

ax2 = ax1.twinx()
ax2.plot(range(len(variant_df)), variant_df["cum_pct"], color="#ED7D31", linewidth=2, marker="o")
ax2.set_ylabel("累计占比 (%)", color="#ED7D31")
ax2.axhline(y=80, color="gray", linestyle="--", alpha=0.5, label="80% 线")

# 标注 Top N
top_n = min(10, len(variant_df))
for i in range(top_n):
    ax1.annotate(f"{variant_df['variant'].iloc[i][:30]}...",
                 (i, variant_df['count'].iloc[i]),
                 fontsize=7, rotation=45, ha="left")

plt.title(f"流程变体分布 (共 {len(variant_df)} 种变体)")
plt.tight_layout()
plt.savefig("output/variant_pareto.png", dpi=150)
plt.close()
```

### 2.3 变体对比

比较两种变体之间的差异（针对 Top 2 变体或用户指定的两个变体）。

```python
def compare_variants(v1: tuple, v2: tuple):
    """返回两个变体的差异描述"""
    set1, set2 = set(v1), set(v2)
    only_in_1 = set1 - set2
    only_in_2 = set2 - set1

    # LCS 找顺序差异
    from difflib import SequenceMatcher
    sm = SequenceMatcher(None, v1, v2)

    diffs = []
    for tag, i1, i2, j1, j2 in sm.get_opcodes():
        if tag == "replace":
            diffs.append(f"  替换: {v1[i1:i2]} → {v2[j1:j2]}")
        elif tag == "delete":
            diffs.append(f"  删除: {v1[i1:i2]}")
        elif tag == "insert":
            diffs.append(f"  插入: {v2[j1:j2]}")
    return {
        "only_in_v1": only_in_1,
        "only_in_v2": only_in_2,
        "diffs": diffs,
        "similarity": sm.ratio()
    }

# 使用
top2 = variant_df.iloc[:2]
result = compare_variants(
    tuple(top2["variant"].iloc[0].split(" → ")),
    tuple(top2["variant"].iloc[1].split(" → "))
)
print(f"相似度: {result['similarity']:.2%}")
for d in result["diffs"]:
    print(d)
```

---

## 3. 一致性检查 (Conformance Checking)

### 3.1 Token-Based Replay

```python
from pm4py.algo.conformance.tokenreplay import algorithm as token_replay

# 假设已有参考模型 net, im, fm
replayed = token_replay.apply(
    log, net, initial_marking, final_marking,
    parameters={"format": "png"}
)

# 汇总每一条 trace 的 fitness
for i, trace_result in enumerate(replayed):
    if trace_result["trace_fitness"] < 1.0:
        trace = log[i]
        case_id = trace.attributes.get("CaseID", f"Trace_{i}")
        print(f"{case_id}: fitness={trace_result['trace_fitness']:.3f}, "
              f"missing={trace_result['missing_tokens']}, "
              f"remaining={trace_result['remaining_tokens']}")

# 导出不合规案例
nonconforming = []
for i, t in enumerate(replayed):
    if t["trace_fitness"] < 1.0:
        nonconforming.append({
            "case_id": log[i].attributes.get("CaseID", f"Trace_{i}"),
            "fitness": t["trace_fitness"],
            "missing_tokens": t["missing_tokens"],
            "remaining_tokens": t["remaining_tokens"],
        })
pd.DataFrame(nonconforming).to_excel("output/nonconforming_cases.xlsx", index=False)
```

### 3.2 Alignment-Based Conformance

更精确但计算量更大，适合中小规模日志（< 10 万案例）。

```python
from pm4py.algo.conformance.alignments.petri_net import algorithm as alignments

aligned = alignments.apply(log, net, initial_marking, final_marking)

# 汇总
fitness_list = []
for a in aligned:
    fitness_list.append(a.get("fitness", 0))

avg_fitness = sum(fitness_list) / len(fitness_list) if fitness_list else 0
print(f"Average Alignment Fitness: {avg_fitness:.3f}")
```

### 3.3 声明式规则检查

用 LTL 风格的规则，不需要完整模型。

```python
from pm4py.algo.conformance.declare import algorithm as declare_checker

# 定义规则
rules = {
    "precedence": [("提交申请", "审批")],      # "提交申请"必须在"审批"之前
    "response": [("审批", "通知结果")],         # "审批"后最终必须"通知结果"
    "not_coexistence": [("审批", "取消")],     # "审批"和"取消"不能同时出现
}

# 检查每条 rule
# 注：具体 API 因 pm4py 版本而异，建议参考 pm4py 官方文档最新用法
```

---

## 4. 流程增强 (Process Enhancement)

### 4.1 瓶颈分析（时间维度）

```python
import numpy as np

# 计算相邻活动间的流转耗时
def calc_transition_times(df: pd.DataFrame) -> pd.DataFrame:
    """计算每个案例内相邻活动间的时间差"""
    df = df.sort_values(["CaseID", "Timestamp"]).copy()
    df["next_ts"] = df.groupby("CaseID")["Timestamp"].shift(-1)
    df["next_activity"] = df.groupby("CaseID")["Activity"].shift(-1)
    df = df.dropna(subset=["next_ts"])
    df["wait_hours"] = (df["next_ts"] - df["Timestamp"]).dt.total_seconds() / 3600
    return df

transitions = calc_transition_times(df)

# 按流转对聚合
bottleneck = transitions.groupby(["Activity", "next_activity"]).agg(
    count=("wait_hours", "count"),
    mean_hours=("wait_hours", "mean"),
    median_hours=("wait_hours", "median"),
    p95_hours=("wait_hours", lambda x: np.percentile(x, 95)),
).reset_index().sort_values("mean_hours", ascending=False)

bottleneck.to_excel("output/bottleneck_analysis.xlsx", index=False)
print("Top 5 瓶颈流转：")
print(bottleneck.head(10).to_string())
```

### 4.2 Lead Time 分析

```python
case_duration = df.groupby("CaseID").agg(
    start=("Timestamp", "min"),
    end=("Timestamp", "max"),
    events=("Activity", "count"),
).reset_index()

case_duration["lead_time_hours"] = (
    (case_duration["end"] - case_duration["start"]).dt.total_seconds() / 3600
)

# 分布
print(f"Lead Time 统计:")
print(f"  均值:   {case_duration['lead_time_hours'].mean():.1f} h")
print(f"  中位数: {case_duration['lead_time_hours'].median():.1f} h")
print(f"  P95:    {case_duration['lead_time_hours'].quantile(0.95):.1f} h")
print(f"  最小:   {case_duration['lead_time_hours'].min():.1f} h")
print(f"  最大:   {case_duration['lead_time_hours'].max():.1f} h")

# 分布直方图
fig, ax = plt.subplots(figsize=(12, 5))
ax.hist(
    np.clip(case_duration["lead_time_hours"], 0,
            case_duration["lead_time_hours"].quantile(0.99)),
    bins=50, color="#4472C4", edgecolor="white", alpha=0.8
)
ax.axvline(case_duration["lead_time_hours"].median(), color="#ED7D31",
           linestyle="--", linewidth=2, label=f"中位数")
ax.set_xlabel("Lead Time (小时)")
ax.set_ylabel("案例数")
ax.set_title("案例端到端周期时间分布（已截尾 99%）")
ax.legend()
plt.tight_layout()
plt.savefig("output/lead_time_distribution.png", dpi=150)
plt.close()
```

### 4.3 资源分析

```python
# 资源负载
if "Resource" in df.columns:
    resource_load = df.groupby("Resource").agg(
        activity_count=("Activity", "count"),
        unique_activities=("Activity", "nunique"),
        cases_handled=("CaseID", "nunique"),
    ).reset_index().sort_values("activity_count", ascending=False)

    resource_load.to_excel("output/resource_workload.xlsx", index=False)

    # 可视化 — 横向条图
    fig, ax = plt.subplots(figsize=(10, 6))
    top_r = resource_load.head(15)
    ax.barh(range(len(top_r)), top_r["activity_count"], color="#4472C4")
    ax.set_yticks(range(len(top_r)))
    ax.set_yticklabels(top_r["Resource"])
    ax.set_xlabel("事件数")
    ax.set_title("资源工作负载 Top 15")
    ax.invert_yaxis()
    plt.tight_layout()
    plt.savefig("output/resource_workload.png", dpi=150)
    plt.close()

    # 交接分析
    df_sorted = df.sort_values(["CaseID", "Timestamp"])
    df_sorted["next_resource"] = df_sorted.groupby("CaseID")["Resource"].shift(-1)
    handovers = df_sorted.dropna(subset=["next_resource"])
    handovers = handovers[handovers["Resource"] != handovers["next_resource"]]
    ho_counts = handovers.groupby(["Resource", "next_resource"]).size().reset_index(name="count")
    ho_pivot = ho_counts.pivot_table(
        index="Resource", columns="next_resource", values="count", fill_value=0
    )
    ho_pivot.to_excel("output/handover_matrix.xlsx")
    print(f"总交接次数: {ho_counts['count'].sum()}")
```

### 4.4 决策规则挖掘

```python
from pm4py.algo.decision_mining import algorithm as decision_mining

# 找到 Petri Net 中的决策点（分叉节点）
# 提取决策点对应的案例属性，构建决策树
# 注：决策挖掘依赖具体模型和属性，需根据实际情况定制

# 简化版：找出分叉点的分支条件
def mine_decision_rule(df: pd.DataFrame, split_activity: str):
    """
    挖掘某分叉活动后续活动选择的规则。
    split_activity: 分叉活动名称
    """
    df = df.sort_values(["CaseID", "Timestamp"])
    df["next_act"] = df.groupby("CaseID")["Activity"].shift(-1)
    splits = df[df["Activity"] == split_activity].dropna(subset=["next_act"])
    dist = splits["next_act"].value_counts()
    print(f"活动「{split_activity}」后的流向分布:")
    for act, cnt in dist.items():
        print(f"  → {act}: {cnt} 次 ({cnt/len(splits)*100:.1f}%)")
    return splits

# 使用
mine_decision_rule(df, "审批")
```
