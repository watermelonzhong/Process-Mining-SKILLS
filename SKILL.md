---
name: process-mining-skill
description: 流程挖掘增强分析。从事件日志出发，覆盖数据预处理、流程发现(DISCO式流程图)、变体分析、性能瓶颈分析和一致性检查，输出可视化流程图与量化分析报告。当用户需要分析业务流程、ERP/CRM事件日志、流程合规检查、瓶颈定位或流程优化时使用。
---

# 流程挖掘增强分析 (Process Mining)

## 架构

本技能采用模块化子技能架构。主编排器负责分派和汇总，6 个子技能各司其职：

```
process-mining-skill/
├── SKILL.md                    ← 主编排器（你正在读）
├── sub-skills/
│   ├── preprocessing/          ← 数据预处理
│   ├── discovery/              ← 流程发现 + DISCO 流程图
│   ├── variant-analysis/       ← 变体分析
│   ├── performance/            ← 性能与瓶颈分析
│   ├── conformance/            ← 一致性检查（待实现）
│   └── enhancement/            ← 耗时分析（待实现）
├── references/                 ← 共享参考文档
└── templates/                  ← LaTeX 模板
```

## 编排流程

```
预处理 (串行，必须先执行)
    ↓
┌─ 流程发现 ─────┐
├─ 变体分析 ─────┤  ← 4 个子智能体可并行分派
├─ 性能分析 ─────┤
└─ 一致性检查 ───┘
    ↓
耗时分析 (串行，依赖前 4 项结果)
    ↓
PDF 报告生成 (串行)
```

## 使用方式

根据用户需求，加载对应子技能：

| 用户需求 | 加载的子技能 |
|---------|-------------|
| 数据清洗、格式检查 | `sub-skills/preprocessing/SKILL.md` |
| 想看流程长什么样 | `sub-skills/discovery/SKILL.md` |
| 想看流程有多少种走法 | `sub-skills/variant-analysis/SKILL.md` |
| 想找瓶颈/慢在哪 | `sub-skills/performance/SKILL.md` |

## 子智能体分派

当需要执行多个独立分析时，采用 `subagent-driven-development` 模式：

1. 先串行执行 preprocessing
2. 将 discovery / variant-analysis / performance 分派为并行子智能体
3. 汇总结果后进入 enhancement 和 reporting

每个子技能加载后，遵循其自身的 SKILL.md 中的验证门控。

## 输入规范

### 事件日志必须包含的字段

| 字段 | 说明 | 示例 |
|------|------|------|
| `CaseID` | 案例/流程实例唯一标识 | `ORD-2024-001` |
| `Timestamp` | 事件发生时间戳 | `2024-03-15 09:32:00` |
| `Activity` | 活动名称 | `审核订单` |

### 可选字段

| 字段 | 说明 | 用途 |
|------|------|------|
| `Resource` | 执行者/部门 | 资源分析、社交网络分析 |
| `attributes...` | 自定义属性 | 决策挖掘、规则挖掘 |

### 支持的输入模式

| 模式 | 调用方式 | 说明 |
|------|---------|------|
| 仅事件日志 | `preprocess(log_data)` | 直接清洗 |
| 日志 + 明细 | `preprocess(log_data, detail_data)` | 按 CaseID 左连接后清洗 |
| 已合并数据 | `preprocess(merged_data)` | 自动检测，走直接清洗 |

### 支持的文件格式

CSV（推荐，编码 UTF-8）、XES、XLSX、Parquet。

## 核心设计原则

1. **数据质量优先于算法** — 垃圾进垃圾出，预处理必须充分
2. **从简到繁** — 先用 DFG 给业务方一个直观的图，再深入到 Petri Net
3. **量化一切** — 频次、耗时、占比，所有结论必须附数字
4. **可复现性** — 所有分析步骤留存代码，方便数据更新后重新跑
5. **业务语言翻译** — 技术指标必须翻译成业务含义
6. **验证门控** — 每个子技能完成条件必须全部通过才能进入下一步

## 依赖安装

```bash
pip install -r assets/requirements.txt
```

如果 graphviz 布局引擎报错，需要在系统层面安装 Graphviz：
- macOS: `brew install graphviz`
- Ubuntu: `sudo apt install graphviz`
- Windows: `winget install graphviz` 或从 https://graphviz.org/download/ 下载安装包
