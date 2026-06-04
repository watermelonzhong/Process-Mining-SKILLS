# Process Mining Skill

基于事件日志的流程挖掘增强分析技能。覆盖数据预处理、流程发现（DISCO式流程图）、变体分析、性能瓶颈分析和一致性检查，输出可视化流程图与量化分析报告。

## 功能

| 模块 | 说明 |
|------|------|
| **数据预处理** | 列名映射、时间戳解析、去重、异常检测（重复事件/单事件案例） |
| **流程发现** | 构建 DFG 有向图，生成流程图（起点绿色/终点红色/中间白底黑字），边标签标注频次 |
| **变体分析** | 统计所有流程变体及帕累托分布，识别离群变体和最长链路 |
| **性能瓶颈分析** | Lead Time 分布、流转对耗时、返工检测、资源负载、交接分析 |
| **报告生成** | 聚合所有分析结果，生成单文件 HTML 报告（含嵌入式图表） |

## 目录结构

```
process-mining-skill/
├── SKILL.md                     # 技能主编排器
├── README.md                    # 本文件
├── assets/
│   ├── generate_report.py       # HTML 报告生成器
│   ├── preprocess.py            # 数据预处理模块
│   └── requirements.txt         # Python 依赖
├── sub-skills/
│   ├── preprocessing/           # 数据预处理子技能
│   ├── discovery/               # 流程发现子技能
│   ├── variant-analysis/        # 变体分析子技能
│   ├── performance/             # 性能瓶颈分析子技能
│   ├── conformance/             # 一致性检查（待实现）
│   └── enhancement/             # 耗时分析（待实现）
├── references/                  # 方法论与输出模板参考
├── docs/                        # 设计文档
└── templates/                   # LaTeX 模板目录
```

## 快速使用

### 1. 安装依赖

```bash
pip install -r assets/requirements.txt
```

> 如果需要 graphviz 布局引擎，请系统级安装 Graphviz：
> - Windows: `winget install graphviz` 或 https://graphviz.org/download/
> - macOS: `brew install graphviz`
> - Ubuntu: `sudo apt install graphviz`

### 2. 准备事件日志

CSV 文件需包含以下三列（UTF-8 编码）：

| 字段 | 说明 | 示例 |
|------|------|------|
| `CaseID` | 案例唯一标识 | `ORD-2024-001` |
| `Timestamp` | 事件时间戳 | `2024-03-15 09:32:00` |
| `Activity` | 活动名称 | `审核订单` |

可选字段：`Resource`（执行者/部门）用于资源负载分析。

### 3. 运行分析

将 `run_analysis.py` 放入你的项目，调整 `INPUT_FILE` 路径后运行：

```bash
python run_analysis.py
```

所有产出物将输出到 `pm_analysis/output/` 目录：

- `report.html` — 完整 HTML 分析报告
- `disco_process_map.png` — DFG 流程图
- `variant_pareto.png` — 变体帕累托图
- `lead_time_distribution.png` — Lead Time 分布图
- `resource_workload.png` — 资源负载图
- `*.xlsx` — 各维度明细数据

## 事件日志输入规范

### 必须字段

| 字段 | 说明 | 示例 |
|------|------|------|
| `CaseID` | 案例/流程实例唯一标识 | `ORD-2024-001` |
| `Timestamp` | 事件发生时间戳 | `2024-03-15 09:32:00` |
| `Activity` | 活动名称 | `审核订单` |

### 可选字段

| 字段 | 说明 | 用途 |
|------|------|------|
| `Resource` | 执行者/部门 | 资源分析、社交网络分析 |
| 自定义属性 | 业务属性列 | 决策挖掘、规则挖掘 |

### 支持的文件格式

CSV（推荐，UTF-8 编码）、XES、XLSX、Parquet

## 分析流程

```
数据预处理 (串行，必须先执行)
    ↓
┌─ 流程发现 ─────┐
├─ 变体分析 ─────┤  ← 可并行执行
├─ 性能分析 ─────┤
└─ 一致性检查 ───┘
    ↓
耗时分析 (串行)
    ↓
HTML 报告生成 (串行)
```

## 设计原则

1. **数据质量优先于算法** — 垃圾进垃圾出，预处理必须充分
2. **从简到繁** — 先用 DFG 给业务方一个直观的图，再深入到 Petri Net
3. **量化一切** — 频次、耗时、占比，所有结论必须附数字
4. **可复现性** — 所有分析步骤留存代码，方便数据更新后重新跑
5. **业务语言翻译** — 技术指标必须翻译成业务含义
6. **验证门控** — 每个子技能完成条件必须全部通过才能进入下一步

## License

MIT
