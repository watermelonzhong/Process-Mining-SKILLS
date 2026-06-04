"""
流程挖掘 — 综合报告生成器
用途：将分析结果组装为单文件 HTML 报告
用法：python generate_report.py <results.json> [output.html]
      或作为模块导入：from generate_report import build_report; build_report(data, "report.html")
"""
import json
import os
import base64
import sys
from datetime import datetime
from typing import Optional


def _img_to_b64(path: str) -> str:
    """将 PNG 图片转为 base64 data URI"""
    if not path or not os.path.exists(path):
        return ""
    with open(path, "rb") as f:
        return base64.b64encode(f.read()).decode()


def _badge(value: float, thresholds: tuple = (0.85, 0.60)) -> str:
    """根据阈值返回红/黄/绿 badge HTML"""
    if value >= thresholds[0]:
        color, label = "#22c55e", "优秀"
    elif value >= thresholds[1]:
        color, label = "#f59e0b", "可接受"
    else:
        color, label = "#ef4444", "需改进"
    return f'<span class="badge" style="background:{color}">{label} {value:.1%}</span>'


def build_report(data: dict, output_path: str, output_dir: str = "output") -> str:
    """
    根据分析结果字典生成 HTML 报告。

    data 结构示例（所有字段均为可选，缺字段则该节不显示）:
    {
        "title": "采购到付款流程分析",
        "subtitle": "基于 2024 Q1 ERP 事件日志",
        "data_overview": {
            "total_events": 15000,
            "total_cases": 3200,
            "unique_activities": 18,
            "time_range": "2024-01-01 ~ 2024-03-31",
            "avg_events_per_case": 4.7,
            "unique_resources": 12
        },
        "discovery": {
            "start_activities": ["创建采购申请"],
            "end_activities": ["付款完成", "订单取消"],
            "most_frequent_activity": "审批",
            "most_frequent_count": 4100,
            "most_frequent_pct": 85.3,
            "dfg_frequency_img": "output/dfg_frequency.png",
            "dfg_performance_img": "output/dfg_performance.png",
            "petri_net_img": "output/petri_net.png",
            "top_paths": [
                {"path": "创建 → 审批 → 下单 → 收货 → 付款", "count": 1800, "pct": 56.3}
            ],
            "model_quality": {"fitness": 0.96, "precision": 0.78, "generalization": 0.82, "simplicity": 0.71}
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
                {"pattern": "缺少「审批」环节", "pct": 12.0},
                {"pattern": "跳过了「收货确认」", "pct": 5.5}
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
                {"name": "张三", "event_count": 3200, "unique_activities": 8},
            ],
            "handover_count": 8500
        },
        "recommendations": [
            {"priority": "P0", "text": "审批环节等待时间过长（P95=96h），建议设置 24h 自动提醒"},
        ]
    }
    """
    ov = data.get("data_overview", {})
    disc = data.get("discovery", {})
    var = data.get("variants", {})
    conf = data.get("conformance", {})
    enh = data.get("enhancement", {})
    recs = data.get("recommendations", [])
    title = data.get("title", "流程挖掘分析报告")

    # ── 图片 base64 编码 ──
    def _b64(key, d):
        path = d.get(key, "")
        return _img_to_b64(path)

    dfg_freq_b64 = _b64("dfg_frequency_img", disc)
    dfg_perf_b64 = _b64("dfg_performance_img", disc)
    petri_b64 = _b64("petri_net_img", disc)
    pareto_b64 = _b64("variant_pareto_img", var)
    lt_dist_b64 = _b64("lead_time_distribution_img", enh)
    res_b64 = _b64("resource_workload_img", enh)
    sn_b64 = _b64("social_network_img", enh)

    # ── 构建 HTML ──
    html = f"""<!DOCTYPE html>
<html lang="zh-CN">
<head>
<meta charset="UTF-8">
<meta name="viewport" content="width=device-width, initial-scale=1.0">
<title>{title}</title>
<style>
  :root {{
    --ink: #1a1a1a; --paper: #fafaf8; --accent: #2563eb;
    --border: #e5e5e0; --muted: #6b7280; --surface: #f3f4f6;
    --green: #22c55e; --amber: #f59e0b; --red: #ef4444;
  }}
  * {{ margin:0; padding:0; box-sizing:border-box; }}
  body {{
    font-family: "Noto Sans SC", "Inter", -apple-system, sans-serif;
    background: var(--paper); color: var(--ink); line-height:1.7;
    max-width:1100px; margin:0 auto; padding:48px 32px 96px;
  }}
  h1 {{ font-family: "Noto Serif SC", "Playfair Display", serif; font-size:2.6rem; font-weight:700; letter-spacing:-0.02em; margin-bottom:4px; }}
  h2 {{ font-family: "Noto Serif SC", serif; font-size:1.7rem; font-weight:600; margin:48px 0 16px; padding-bottom:8px; border-bottom:2px solid var(--ink); }}
  h3 {{ font-size:1.15rem; font-weight:600; margin:24px 0 8px; color: var(--ink); }}
  .subtitle {{ color:var(--muted); font-size:1rem; margin-bottom:32px; }}
  .meta {{ color:var(--muted); font-size:0.85rem; margin-top:4px; }}

  /* ── KPI 卡片行 ── */
  .kpi-grid {{ display:grid; grid-template-columns:repeat(auto-fit, minmax(180px, 1fr)); gap:16px; margin:16px 0 32px; }}
  .kpi-card {{ background:var(--surface); border-radius:8px; padding:20px 24px; text-align:center; }}
  .kpi-card .nb {{ font-size:2.2rem; font-weight:700; font-family:"IBM Plex Mono","JetBrains Mono",monospace; color:var(--ink); }}
  .kpi-card .label {{ font-size:0.8rem; color:var(--muted); margin-top:4px; text-transform:uppercase; letter-spacing:0.05em; }}

  /* ── 表格 ── */
  table {{ width:100%; border-collapse:collapse; margin:12px 0 24px; font-size:0.9rem; }}
  th, td {{ text-align:left; padding:10px 14px; border-bottom:1px solid var(--border); }}
  th {{ font-weight:600; background:var(--surface); font-size:0.8rem; text-transform:uppercase; letter-spacing:0.04em; color:var(--muted); }}
  tr:hover td {{ background:#f8fafc; }}
  .num {{ text-align:right; font-family:"IBM Plex Mono",monospace; }}

  /* ── Badge ── */
  .badge {{ display:inline-block; padding:3px 10px; border-radius:12px; font-size:0.78rem; font-weight:600; color:#fff; }}

  /* ── 图片 ── */
  .chart {{ max-width:100%; height:auto; margin:16px 0; border:1px solid var(--border); border-radius:6px; background:#fff; }}
  .chart-row {{ display:grid; grid-template-columns:1fr 1fr; gap:20px; margin:16px 0; }}
  @media (max-width:800px) {{ .chart-row {{ grid-template-columns:1fr; }} }}

  /* ── 引用 / callout ── */
  .callout {{ background:var(--surface); border-left:4px solid var(--accent); padding:16px 20px; margin:20px 0; border-radius:0 6px 6px 0; font-size:0.92rem; }}

  /* ── 建议列表 ── */
  .rec-list {{ list-style:none; padding:0; }}
  .rec-list li {{ padding:12px 16px; margin:8px 0; background:var(--surface); border-radius:6px; display:flex; align-items:flex-start; gap:12px; }}
  .rec-prio {{ font-size:0.7rem; font-weight:700; padding:2px 8px; border-radius:4px; color:#fff; min-width:32px; text-align:center; }}
  .prio-P0 {{ background:var(--red); }}
  .prio-P1 {{ background:var(--amber); }}
  .prio-P2 {{ background:var(--accent); }}

  /* ── TOC ── */
  .toc {{ background:var(--surface); padding:20px 28px; border-radius:8px; margin:24px 0 40px; font-size:0.92rem; }}
  .toc a {{ color:var(--accent); text-decoration:none; }}
  .toc ol {{ padding-left:20px; }}
  .toc li {{ margin:4px 0; }}

  /* ── Print ── */
  @media print {{
    body {{ max-width:100%; padding:20px; }}
    h2 {{ break-before:page; }}
    .chart-row {{ grid-template-columns:1fr; }}
  }}
</style>
</head>
<body>

<h1>{title}</h1>
<p class="subtitle">{data.get("subtitle", "")}</p>


<!-- ──── 目录 ──── -->
<div class="toc">
  <strong>目录</strong>
  <ol>
    <li><a href="#s1">数据概览</a></li>
    <li><a href="#s2">流程发现</a></li>
    <li><a href="#s3">变体分析</a></li>
    {"<li><a href='#s4'>一致性检查</a></li>" if conf else ""}
    {"<li><a href='#s5'>耗时分析</a></li>" if enh else ""}
    {"<li><a href='#s6'>改进建议</a></li>" if recs else ""}
  </ol>
</div>
"""
    # ── 1. 数据概览 ──
    html += f"""
<h2 id="s1">1. 数据概览</h2>
<div class="kpi-grid">
  <div class="kpi-card"><div class="nb">{ov.get('total_events', '-'):,}</div><div class="label">事件总数</div></div>
  <div class="kpi-card"><div class="nb">{ov.get('total_cases', '-'):,}</div><div class="label">案例总数</div></div>
  <div class="kpi-card"><div class="nb">{ov.get('unique_activities', '-')}</div><div class="label">活动种类</div></div>
  <div class="kpi-card"><div class="nb">{ov.get('avg_events_per_case', '-')}</div><div class="label">平均事件/案例</div></div>
  {"<div class='kpi-card'><div class='nb'>" + f"{ov.get('unique_resources', '-'):,}" + "</div><div class='label'>参与人数</div></div>" if ov.get('unique_resources') else ""}
</div>
<table>
  <tr><td>时间范围</td><td>{ov.get('time_range', '-')}</td></tr>
</table>
"""

    # ── 2. 流程发现 ──
    html += f"""
<h2 id="s2">2. 流程发现</h2>
<div class="callout">
  <strong>核心发现：</strong>流程从 <em>「{disc.get('start_activities', ['?'])[0]}」</em> 开始，
  到 <em>「{disc.get('end_activities', ['?'])[0]}」</em> 结束。
  流量最大的活动是 <em>「{disc.get('most_frequent_activity', '?')}」</em>
  （覆盖 {disc.get('most_frequent_pct', '-')}% 案例）。
</div>
"""
    if disc.get("top_paths"):
        html += "<h3>高频路径</h3><table><tr><th>路径</th><th class='num'>频次</th><th class='num'>占比</th></tr>"
        for p in disc["top_paths"]:
            html += f"<tr><td>{p['path']}</td><td class='num'>{p['count']:,}</td><td class='num'>{p['pct']}%</td></tr>"
        html += "</table>"

    if dfg_freq_b64:
        html += f"<h3>DFG 流程图（频次标注）</h3><img class='chart' src='data:image/png;base64,{dfg_freq_b64}' alt='DFG Frequency'>"
    if dfg_perf_b64:
        html += f"<h3>DFG 流程图（耗时标注）</h3><img class='chart' src='data:image/png;base64,{dfg_perf_b64}' alt='DFG Performance'>"
    if petri_b64:
        html += f"<h3>Petri Net 模型</h3><img class='chart' src='data:image/png;base64,{petri_b64}' alt='Petri Net'>"

    mq = disc.get("model_quality", {})
    if mq:
        html += "<h3>模型质量评估</h3><table><tr><th>指标</th><th class='num'>值</th><th>评级</th></tr>"
        html += f"<tr><td>Fitness (适应度)</td><td class='num'>{mq.get('fitness',0):.3f}</td><td>{_badge(mq.get('fitness',0),(0.95,0.85))}</td></tr>"
        html += f"<tr><td>Precision (精确度)</td><td class='num'>{mq.get('precision',0):.3f}</td><td>{_badge(mq.get('precision',0),(0.80,0.60))}</td></tr>"
        html += f"<tr><td>Generalization (泛化度)</td><td class='num'>{mq.get('generalization',0):.3f}</td><td>{_badge(mq.get('generalization',0),(0.80,0.60))}</td></tr>"
        html += f"<tr><td>Simplicity (简洁度)</td><td class='num'>{mq.get('simplicity',0):.3f}</td><td>{_badge(mq.get('simplicity',0),(0.70,0.50))}</td></tr>"
        html += "</table>"

    # ── 3. 变体分析 ──
    html += f"""
<h2 id="s3">3. 变体分析</h2>
<div class="kpi-grid">
  <div class="kpi-card"><div class="nb">{var.get('total_variants', '-'):,}</div><div class="label">独特变体数</div></div>
  <div class="kpi-card"><div class="nb">{var.get('top3_coverage_pct', '-')}%</div><div class="label">Top 3 变体覆盖率</div></div>
</div>
<div class="callout">
  <strong>核心发现：</strong>{var.get('total_variants', '?')} 种变体中，
  Top 3 覆盖了 {var.get('top3_coverage_pct', '?')}% 的案例。
  有 {var.get('outlier_count', '?')} 种离群变体（占比 {var.get('outlier_pct', '?')}%）。
</div>
"""
    if var.get("top_variants"):
        html += "<h3>Top 变体详情</h3><table><tr><th>排名</th><th>路径</th><th class='num'>案例数</th><th class='num'>占比</th></tr>"
        for v in var["top_variants"]:
            html += f"<tr><td>{v['rank']}</td><td>{v['path']}</td><td class='num'>{v['count']:,}</td><td class='num'>{v['pct']}%</td></tr>"
        html += "</table>"
    if pareto_b64:
        html += f"<h3>变体分布帕累托图</h3><img class='chart' src='data:image/png;base64,{pareto_b64}' alt='Variant Pareto'>"

    # ── 4. 一致性检查 ──
    if conf:
        html += f"""
<h2 id="s4">4. 一致性检查</h2>
<div class="kpi-grid">
  <div class="kpi-card"><div class="nb">{conf.get('fitness', '-'):.1%}</div><div class="label">Fitness</div></div>
  <div class="kpi-card"><div class="nb">{conf.get('precision', '-'):.1%}</div><div class="label">Precision</div></div>
  <div class="kpi-card"><div class="nb">{conf.get('fully_conformant_pct', '-')}%</div><div class="label">完全合规占比</div></div>
</div>
<div class="callout">
  <strong>核心发现：</strong>整体 Fitness = {conf.get('fitness', 0):.1%}，
  {conf.get('fully_conformant_pct', '?')}% 的案例完全符合参考模型。
</div>
"""
        if conf.get("nonconforming_patterns"):
            html += "<h3>主要不合规模式</h3><table><tr><th>模式</th><th class='num'>占比</th></tr>"
            for p in conf["nonconforming_patterns"]:
                html += f"<tr><td>{p['pattern']}</td><td class='num'>{p['pct']}%</td></tr>"
            html += "</table>"

    # ── 5. 耗时分析 ──
    if enh:
        html += f"""
<h2 id="s5">5. 耗时分析</h2>
<h3>时间维度 — 瓶颈分析</h3>
<div class="kpi-grid">
  <div class="kpi-card"><div class="nb">{enh.get('lead_time_median_h', '-'):.1f}h</div><div class="label">Lead Time 中位数</div></div>
  <div class="kpi-card"><div class="nb">{enh.get('lead_time_p95_h', '-'):.1f}h</div><div class="label">Lead Time P95</div></div>
</div>
"""
        if enh.get("top_bottlenecks"):
            html += "<h3>Top 瓶颈流转</h3><table><tr><th>从</th><th>到</th><th class='num'>平均耗时(h)</th><th class='num'>P95(h)</th></tr>"
            for b in enh["top_bottlenecks"]:
                html += f"<tr><td>{b['from']}</td><td>{b['to']}</td><td class='num'>{b['mean_h']:.1f}</td><td class='num'>{b['p95_h']:.1f}</td></tr>"
            html += "</table>"
        if lt_dist_b64:
            html += f"<img class='chart' src='data:image/png;base64,{lt_dist_b64}' alt='Lead Time Distribution'>"

        if enh.get("top_resources"):
            html += "<h3>资源维度</h3><table><tr><th>资源</th><th class='num'>事件数</th><th class='num'>活动种类</th></tr>"
            for r in enh["top_resources"]:
                html += f"<tr><td>{r['name']}</td><td class='num'>{r['event_count']:,}</td><td class='num'>{r['unique_activities']}</td></tr>"
            html += "</table>"
        if res_b64:
            html += f"<h3>资源工作负载</h3><img class='chart' src='data:image/png;base64,{res_b64}' alt='Resource Workload'>"
        if sn_b64:
            html += f"<h3>社交网络图</h3><img class='chart' src='data:image/png;base64,{sn_b64}' alt='Social Network'>"

    # ── 6. 改进建议 ──
    if recs:
        html += "<h2 id='s6'>6. 改进建议</h2><ul class='rec-list'>"
        for r in recs:
            html += f"<li><span class='rec-prio prio-{r['priority']}'>{r['priority']}</span><span>{r['text']}</span></li>"
        html += "</ul>"

    html += """
</body>
</html>"""

    with open(output_path, "w", encoding="utf-8") as f:
        f.write(html)
    print(f"[OK] 报告已生成: {output_path}  ({os.path.getsize(output_path):,} bytes)")
    return output_path


# ── 命令行入口 ──
if __name__ == "__main__":
    if len(sys.argv) < 2:
        print("用法: python generate_report.py <results.json> [output.html]")
        print("示例: python generate_report.py results.json report.html")
        sys.exit(1)

    with open(sys.argv[1], "r", encoding="utf-8") as f:
        data = json.load(f)

    out = sys.argv[2] if len(sys.argv) > 2 else "output/report.html"
    os.makedirs(os.path.dirname(out) or ".", exist_ok=True)
    build_report(data, out)
