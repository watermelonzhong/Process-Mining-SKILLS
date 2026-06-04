# Process-Mining-Skill 增强设计规格

> 基于 superpowers-zh 方法论（brainstorming -> writing-plans -> subagent-driven-development -> verification-before-completion）

**日期**: 2026-06-03
**状态**: 部分完成（preprocessing / discovery / variant-analysis / performance 已设计定稿）

## 目标

将 process-mining-skill 从单体技能重构为模块化子技能架构，引入：
1. superpowers-zh 验证门控模式
2. DISCO 式高速公路流程图（单指标驱动视觉通道）
3. LaTeX PDF 报告输出
4. 子智能体并行分析编排

## 架构

```
process-mining-skill/
├── SKILL.md                    ← 主编排器
├── sub-skills/
│   ├── preprocessing/          ← ✅ 已设计定稿
│   ├── discovery/              ← ✅ 已设计定稿
│   ├── variant-analysis/       ← ✅ 已设计定稿
│   ├── performance/            ← ✅ 已设计定稿
│   ├── conformance/            ← ⏳ 待设计
│   ├── enhancement/            ← ⏳ 待设计
│   └── reporting/              ← ⏳ 待设计（LaTeX PDF）
├── references/                 ← 共享参考文档
└── templates/                  ← LaTeX 模板（用户后续提供）
```

## 编排流程

```
预处理 (串行)
    ↓
┌─ 流程发现 ─────┐
├─ 变体分析 ─────┤  ← 4 个子智能体并行
├─ 性能分析 ─────┤
└─ 一致性检查 ───┘
    ↓
流程增强 (串行)
    ↓
PDF 报告生成 (串行)
```

## 已完成定稿的子技能

### preprocessing
- 三种输入模式（仅日志/日志+明细/已合并）
- 重复检测：区分日志记录错误（同活动+同时间戳，删除）和重复执行（同活动+不同时间戳，保留标记）
- 验证门控 7 项

### discovery
- DISCO 式高速公路流程图
- 单指标驱动线条粗细+颜色深浅，统一色系（藏蓝/橙红）
- 6 项可选边标注指标（频次类 3 项 + 时长类 3 项）
- 默认仅 Absolute frequency
- 抽象度自动计算（不暴露给用户）
- 节点大小统一，颜色中性灰

### variant-analysis
- 约束条件优先过滤
- Top 1-5 变体覆盖率
- 离群变体识别（<=2次）
- 最长链路变体识别
- 可选变体对比

### performance
- 时间维度：流转对耗时、Lead Time 分布、返工分析
- 资源维度：负载分布、交接矩阵
- 可与 discovery 协作但独立可运行

## 待完成

1. conformance 子技能设计
2. enhancement 子技能设计
3. reporting 子技能设计（LaTeX PDF，模板由用户提供）
4. 各子技能 Python 代码实现（TDD 驱动）
5. 主编排器的子智能体分派逻辑
6. 整合测试

## 设计决策记录

| 决策 | 选择 | 原因 |
|------|------|------|
| 架构 | 模块化子技能（方案C） | 逐个击破，灵活组合 |
| 线条粗细+颜色 | 由第一个指标统一驱动 | 避免视觉混乱，色系统一 |
| 边标注内容 | 用户多选 | 灵活适配不同分析场景 |
| 返工定义 | 跨节点回退，非相邻重复 | 语义准确区分 |
| PDF 方案 | LaTeX 模板 | 排版质量最高，用户后续提供模板 |
| 抽象度 | 算法自动计算 | PDF 不支持交互式滑块 |
| 并行 | 4 分析子智能体并行 | 天然独立，缩短总耗时 |
