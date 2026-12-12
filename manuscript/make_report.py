#!/usr/bin/env python3
"""Build a self-contained progress-report HTML (汇报_初稿.html).

A one-page-ish brief: three-pillar summary cards, campaign status matrix,
key-figure wall (base64-embedded), review-response checklist, next steps.
Run: python3 make_report.py
"""

from __future__ import annotations

import base64
import datetime as dt
import os

HERE = os.path.dirname(os.path.abspath(__file__))
FIGS = os.path.join(HERE, "figs")

TITLE = "VPS 安全超售研究 · 进展汇报（v0.4）"
DATE = dt.date.today().isoformat()

CARDS = [
    ("识别 Identify", "需求被配额截断即不可观测",
     ["90/90 个 cycle：节流校正估计 = 真值；基于少报的松绑决策 90/90 违约",
      "可识别性三命题：运行段均值点估计 / 形状无关地板 q(1+t) / 聚合非可辨识构造",
      "混合占用消融：naive 1.2 核、配额缩放 4.0 核、节流校正 3.3 核 = 真值"]),
    ("预测 Predict", "容量由相位结构决定，而非平均利用率",
     ["密度律 N* ≈ C/(ρκ)：混合相位三点命中（13.3→13、10.0→10、20.0→20-24）",
      "随机 vs 同步安全容量比 3×（主口径 P5≥70%），随口径 2×–5×",
      "不可能性反例：35% 忙碌被压垮、98% 忙碌安全"]),
    ("行动 Actuate", "无回归精密控制把密度推上去",
     ["隔离护尾经 SMT/NUMA 核验；完整 14 局对决中 ours/ours_p **唯一对齐相位停在已验证档位（8 台）**，随机 16–20；util80 同策略同步崩（P5 16%）",
      "KSM 舰队去重 21.9 GB（33.4% 内存）、服务零影响；空闲 1GB VM 宿主实占仅 156–315 MB",
      "7 策略×2 相位在线对决 + 反相编排（容量 ×2）+ QoE 金丝雀（执行中）"]),
]

CAMPAIGNS = [
    ("BeroHost 嵌套床", "Phase 1 全部 304 轮完成（膝点 50 / 截断 90 cycle / 三风暴 24 / 控制手段全量）",
     "Phase 2 返工批次运行中（v3knee 50 → v3cen 30 → v3syn 26 → 原 53）", "运行中"),
    ("物理机 8259CL", "**对决 14 局完整**（ours 双相位安全）/ C5 反相 ×2·×4 / 混合相位三点 / Phase C 首批",
     "链尾：zram2 → ioctl → capmix 重复 → 断层扫描 → 边界细扫 → 生产回放 → show4/5 多轮复测", "运行中"),
    ("生产遥测", "两台宿主匿名只读（60s 170 样本 + 5min 轻量）",
     "HK 采集卡在主机密钥变化，待确认后恢复", "暂停"),
]

FIGWALL = [
    ("fig2_knee.png", "图 2 膝点：1–3 台邻居 P99 2.4–4.5 ms，第 4 台塌陷 21–28 ms"),
    ("fig16_phys_sell.png", "图 16 售卖容量：同负载、相位结构决定 3×–5× 容量差（阈值化口径）"),
    ("fig21_density_law.png", "图 21 密度律：N*≈C/(ρκ) 与混合相位三点实测（φ=0.25/0.50/0.75）"),
    ("fig17_knee_repeat.png", "图 17 膝点 50 轮复测：4 台档 48/48 轮全部 >20 ms"),
    ("fig18_censor_repeat.png", "图 18 截断 90 cycle：少报 2×，松绑 100% 违约"),
    ("fig19_syn_repeat.png", "图 19 三风暴 24 轮：HTTP 均值 2.93 ms、零超时"),
    ("fig14_phys_knee.png", "图 14 物理机多规模膝点：共享池在饱和点断崖、隔离压平"),
    ("fig15_phys_sync.png", "图 15 相位时间线 + 3 轮簇间隔复现（对齐组全部精确 60 s）"),
    ("fig10_synthesis.png", "图 10 保护包络：三风暴综合验证（4 预实验 + 24 复测）"),
]

CHECKLIST = [
    ("P0 理论/语义", "§3.3.1 反例修正（运行段均值/认证地板/非可辨识构造）；§5.3 配额≠瞬时峰值；伪代码+校准协议入 5.3.1", "完成"),
    ("P0 公平对照", "worstcase（配额保守）+ ours_p（暂停）入对决；混合占用三估计器消融；14 局重跑", "执行中"),
    ("P1 QoE", "唤醒停顿金丝雀（4 配置）；内存闸门 A/B 在 BeroHost 队列；IO 尾延迟在 ioctl 臂", "执行中"),
    ("P1 统计口径", "P5 措辞修正；轮聚类；二项上界（24/28 轮 = 11.7%/10.1%）；P99 主指标/P999 诊断", "完成"),
    ("P1 物理机归因", "3× 明确为相位结构容量比（非算法增益）；算法优势由对决 oracle 对照", "完成"),
    ("Minor 结构", "章节重排（物理机→8、资源效率→9、结论→11）；SMT/NUMA 隔离声明；参考文献清单；REPRODUCE.md", "完成"),
]


def embed(fn):
    path = os.path.join(FIGS, fn)
    if not os.path.exists(path):
        return None
    return "data:image/png;base64," + base64.b64encode(open(path, "rb").read()).decode()


def main():
    cards = []
    for name, sub, bullets in CARDS:
        lis = "".join("<li>%s</li>" % b for b in bullets)
        cards.append('<div class="card"><h3>%s</h3><p class="sub">%s</p><ul>%s</ul></div>' % (name, sub, lis))

    rows = "".join(
        "<tr><td>%s</td><td>%s</td><td>%s</td><td><span class='st st-%s'>%s</span></td></tr>" % (
            a, b, c, d if d != "暂停" else "hold", d) for a, b, c, d in CAMPAIGNS)

    figs = []
    for fn, cap in FIGWALL:
        uri = embed(fn)
        if uri:
            figs.append('<figure><img src="%s"><figcaption>%s</figcaption></figure>' % (uri, cap))

    checks = "".join(
        "<tr><td>%s</td><td>%s</td><td><span class='st st-%s'>%s</span></td></tr>" % (
            a, b, "ok" if c == "完成" else "run", c) for a, b, c in CHECKLIST)

    doc = """<!doctype html><html lang="zh"><head><meta charset="utf-8">
<title>{title}</title><style>
body{{max-width:1080px;margin:36px auto;padding:0 26px;font:15.5px/1.8 "Songti SC","Noto Serif SC",serif;color:#1c1c1e}}
h1{{font-size:26px;border-bottom:3px solid #123a63;padding-bottom:10px}}
h2{{font-size:20px;margin-top:2em;color:#123a63}}
.cards{{display:grid;grid-template-columns:1fr 1fr 1fr;gap:14px;margin:18px 0}}
.card{{border:1px solid #cfd8e3;border-radius:10px;padding:14px 16px;background:#f8fafc}}
.card h3{{margin:0 0 2px;font-size:17px;color:#1a4a7a}}.card .sub{{margin:0 0 8px;color:#667;font-size:13px}}
.card ul{{margin:0;padding-left:18px;font-size:13.5px}}
table{{border-collapse:collapse;width:100%;margin:12px 0;font-size:13.5px}}
th,td{{border:1px solid #c4cdd8;padding:7px 9px;text-align:left;vertical-align:top}}th{{background:#eef3f8}}
.st{{padding:1px 8px;border-radius:9px;font-size:12.5px;white-space:nowrap}}
.st-运行中{{background:#e8f3e8;color:#256029}}.st-暂停{{background:#fdf1e2;color:#8a5a12}}
.st-完成{{background:#e8f0fb;color:#1d4e89}}.st-hold{{background:#fdf1e2;color:#8a5a12}}
.st-ok{{background:#e8f0fb;color:#1d4e89}}.st-run{{background:#e8f3e8;color:#256029}}
figure{{margin:22px 0;text-align:center}}figure img{{max-width:100%;border:1px solid #d8dee6;border-radius:6px}}
figcaption{{color:#556;font-size:13.5px;margin-top:7px}}
.note{{background:#fff8e6;border:1px solid #e5c96b;padding:9px 13px;border-radius:7px;font-size:13.5px}}
@media print{{body{{max-width:100%}}}}
</style></head><body>
<h1>{title}</h1>
<p class="note">日期 {date}。数字口径见全文稿与 research_plan.md；异常与返工批次如实归档（不静默剔除）。</p>
<h2>三支柱速览</h2>
<div class="cards">{cards}</div>
<h2>战役状态</h2>
<table><tr><th>平台</th><th>已有证据</th><th>进行中</th><th>状态</th></tr>{rows}</table>
<h2>关键图</h2>
{figs}
<h2>评审处置清单（模拟评审 Major 5–8）</h2>
<table><tr><th>条目</th><th>处置</th><th>状态</th></tr>{checks}</table>
<h2>下一步</h2>
<ol>
<li>物理机 master 链落袋：为准入对决出"同约束安全接纳数 vs oracle"核心对照图（图 20）。</li>
<li>BeroHost 返工批次（v3knee/v3cen/v3syn）与 Phase 2 完成后刷新全部统计与轮级置信区间。</li>
<li>密度律补充轮次与 C5 反相编排数据回填第 8 章（图 21）。</li>
<li>Phase C（KSM/FPR/zram/微周期/自适应 IO）数据落地 → 第 9 章资源效率模块。</li>
<li>HK 轻量采集待确认主机密钥后恢复；英文稿镜像与参考文献核校同步推进。</li>
</ol>
</body></html>""".format(title=TITLE, date=DATE, cards="".join(cards), rows=rows,
                        figs="".join(figs), checks=checks)
    out = os.path.join(HERE, "汇报_初稿.html")
    with open(out, "w", encoding="utf-8") as fh:
        fh.write(doc)
    print("wrote", out, len(doc), "bytes")


if __name__ == "__main__":
    main()
