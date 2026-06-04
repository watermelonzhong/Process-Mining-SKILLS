# 输出物规范和解读指南

## 输出文件清单

每次分析至少输出以下文件，按序号命名确保可追溯：

| 序号 | 文件名 | 内容 | 必须 |
|------|--------|------|------|
| 01 | `preprocess_report.txt` | 数据质量报告（行数、缺失值、时间范围、案例数、活动数） | ✓ |
| 02 | `activity_frequency.xlsx` | 每个活动的出现频次和占比 | ✓ |
| 03 | `dfg_frequency.png` | 频次标注的 DFG 流程图 | ✓ |
| 04 | `dfg_performance.png` | 耗时标注的 DFG 流程图 | — |
| 05 | `petri_net.png` | Petri Net 模型图 | — |
| 06 | `model_quality.xlsx` | Fitness / Precision / Generalization / Simplicity | — |
| 07 | `variant_frequency.xlsx` | 变体频次、占比、累计占比 | ✓ |
| 08 | `variant_pareto.png` | 变体帕累托图 | ✓ |
| 09 | `nonconforming_cases.xlsx` | 不合规案例及偏差详情 | — |
| 10 | `bottleneck_analysis.xlsx` | 流转对耗时统计 | — |
| 11 | `lead_time_distribution.png` | Lead Time 分布直方图 | — |
| 12 | `resource_workload.xlsx` / `.png` | 资源负载分析 | — |
| 13 | `handover_matrix.xlsx` | 交接矩阵 | — |
| 14 | `results.json` | 分析结果结构化数据（用于报告生成） | — |
| 15 | `analysis_report.html` | 综合分析报告（单文件 HTML） | ✓ |

## 解读模板

### 预处理报告解读

```
【数据概况】
- 原始行数: X,XXX，去重后: X,XXX
- 时间范围: YYYY-MM-DD ~ YYYY-MM-DD（共 N 天/N 月）
- 案例总数: X,XXX，平均每个案例 N.N 个事件
- 活动种类: XX 种，资源人数: XX 人（如有）
```

### 流程发现解读模板

```
【流程发现 - 核心发现】
1. 流程从「{start_activity}」开始，到「{end_activity}」结束
2. 最常见的路径是: A → B → C → D（覆盖 XX% 案例）
3. 流量最大的活动是「{most_frequent}」（XX% 的案例经过）
4. 耗时最长的流转是「X → Y」（平均耗时 XX 小时）
5. （如有模型评估）Fitness = X.XX → [优秀/可接受/需改进]
```

### 变体分析解读模板

```
【变体分析 - 核心发现】
1. XX,XXX 个案例中共有 XX 种不同的执行路径
2. Top 3 变体覆盖了 XX% 的案例 → [高度标准化 / 存在一定差异 / 流程分化严重]
3. 有 XX 种离群变体（出现 ≤ 2 次），占比 X% → [偶然异常 / 需要关注]
4. 最常见变体: A → B → C → D (XX 次)
5. 主要差异点在于: [描述 2-3 处关键分叉]
```

### 一致性检查解读模板

```
【一致性检查 - 核心发现】
1. 整体适应度 (Fitness): X.XX → [符合 / 轻微偏离 / 严重偏离]
2. XX% 的案例完全符合参考模型
3. 主要不合规模式:
   - XX% 案例缺少「{活动}」
   - XX% 案例多了「{活动}」
   - XX% 案例顺序颠倒 ({A} 和 {B})
```

### 流程增强解读模板

```
【瓶颈分析】
- Top 3 瓶颈流转: [X → Y (P95=XXh)] [...]
- 端到端 Lead Time: 中位数 XXh, P95 XXh
- 主要等待集中在 [审批/交接/排队] 环节
- （如有资源数据）负载最重的 3 人/部门: [XX], [YY], [ZZ]

【改进建议】
1. [优先] 减少 XX 到 YY 的等待时间（可通过自动分配/提醒触发）
2. 合并/并行化 XX 和 YY 活动（两者无依赖关系）
3. 对高频简单案例设置快速通道（Top 1 变体占 XX%）
```

## 指标业务翻译表

| 技术指标 | 业务含义 | 什么时候重要 |
|---------|---------|-------------|
| Fitness < 0.9 | 很多人不按流程走 | 合规审计 |
| Precision < 0.6 | 流程太灵活，啥都能做 | 标准化推进 |
| Generalization < 0.6 | 流程太死，稍微变一下就违规 | 流程设计评估 |
| 变体数 > 案例数 × 0.3 | 几乎没有标准流程，每个人做法不同 | RPA 可行性评估 |
| P95 Lead Time > 中位数 × 3 | 存在严重的长尾延迟 | 客户体验优化 |
| 交接次数 > 活动数 × 0.5 | 流程在部门间频繁传递 | 组织效率诊断 |

## 综合报告 JSON 字段规范

`generate_report.py` 接受一个完整的 `results` 字典。以下为完整字段定义（所有字段均为可选，缺字段时报告自动隐藏对应章节）：

```json
{
  "title": "报告标题（显示在 H1 和 browser tab）",
  "subtitle": "副标题（可选，如数据来源描述）",

  "data_overview": {
    "total_events":     15000,
    "total_cases":      3200,
    "unique_activities": 18,
    "avg_events_per_case": 4.7,
    "time_range": "2024-01-01 ~ 2024-03-31",
    "unique_resources": 12
  },

  "discovery": {
    "start_activities": ["活动1", "活动2"],
    "end_activities":   ["活动N"],
    "most_frequent_activity": "审批",
    "most_frequent_count": 4100,
    "most_frequent_pct": 85.3,
    "dfg_frequency_img": "output/dfg_frequency.png",
    "dfg_performance_img": "output/dfg_performance.png",
    "petri_net_img": "output/petri_net.png",
    "top_paths": [
      {"path": "A → B → C", "count": 1800, "pct": 56.3}
    ],
    "model_quality": {
      "fitness": 0.96,
      "precision": 0.78,
      "generalization": 0.82,
      "simplicity": 0.71
    }
  },

  "variants": {
    "total_variants": 47,
    "top3_coverage_pct": 78.5,
    "outlier_count": 15,
    "outlier_pct": 0.5,
    "variant_pareto_img": "output/variant_pareto.png",
    "top_variants": [
      {"rank": 1, "path": "A → B → C → D → E", "count": 1800, "pct": 56.3}
    ]
  },

  "conformance": {
    "fitness": 0.92,
    "precision": 0.75,
    "generalization": 0.80,
    "fully_conformant_pct": 82.0,
    "nonconforming_patterns": [
      {"pattern": "缺少「审批」环节", "pct": 12.0}
    ]
  },

  "enhancement": {
    "lead_time_median_h": 48.5,
    "lead_time_p95_h": 320.0,
    "top_bottlenecks": [
      {"from": "审批", "to": "下单", "mean_h": 24.3, "p95_h": 96.0}
    ],
    "lead_time_distribution_img": "output/lead_time_distribution.png",
    "resource_workload_img": "output/resource_workload.png",
    "social_network_img": "output/social_network.png",
    "top_resources": [
      {"name": "张三", "event_count": 3200, "unique_activities": 8}
    ],
    "handover_count": 8500
  },

  "recommendations": [
    {"priority": "P0", "text": "紧急/高优先改进项"},
    {"priority": "P1", "text": "中等优先改进项"},
    {"priority": "P2", "text": "长期优化项"}
  ]
}
```

### 字段触发规则

| 条件 | 报告行为 |
|------|---------|
| `conformance` 缺失或为空 | 隐藏"一致性检查"章节和 TOC 链接 |
| `enhancement` 缺失或为空 | 隐藏"流程增强"章节和 TOC 链接 |
| `recommendations` 缺失或为空 | 隐藏"改进建议"章节和 TOC 链接 |
| 任一 `*_img` 值为空或文件不存在 | 对应图片区域不渲染 |
| `model_quality` 缺失 | 跳过模型质量评估表 |
| `top_paths` 缺失 | 跳过高频路径表 |
