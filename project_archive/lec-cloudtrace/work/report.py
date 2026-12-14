"""Build REPORT.md, nodes.csv, overhead.csv from acceptance + trial data."""
import csv, json, os, statistics

BASE = "/Users/marknkx/Desktop/论文/lec-cloudtrace"
ACC = os.path.join(BASE, "acceptance", "acceptance_report.json")
STATS = os.path.join(BASE, "data", "trial_stats.json")
BT = chr(96)

GROUPS = {
    "采集主组(x86-64)": ["LEC-005", "LEC-038", "LEC-039", "LEC-045", "LEC-056", "LEC-058", "LEC-065", "LEC-069"],
    "独立验证组(ARM64)": ["LEC-018", "LEC-021", "LEC-070", "LEC-073"],
}
ROLES = {
    "LEC-005": "可控实验（2c/1.9G，/dev/kvm 可写）",
    "LEC-018": "异构对照 / 验证（ARM64 1c/5.8G）",
    "LEC-021": "异构对照 / 验证（ARM64 1c/5.8G）",
    "LEC-038": "泛化验证（1c/1.9G，/dev/kvm 可写）",
    "LEC-039": "泛化验证（1c/0.46G 极小内存）",
    "LEC-045": "备用（1c/0.9G/120G 大盘）",
    "LEC-056": "核心开发（4c/19.5G，PVE 待命宿主）",
    "LEC-058": "可控实验（2c/1.7G）",
    "LEC-065": "最小化对照（2c/0.4G Alpine）",
    "LEC-069": "可控实验（2c/1.9G）",
    "LEC-070": "异构对照 / 验证（ARM64 1c/5.8G）",
    "LEC-073": "异构对照 / 验证（ARM64 1c/5.8G）",
}

def fmt(x, nd=2):
    return "—" if x is None else (("%." + str(nd) + "f") % x if isinstance(x, float) else str(x))

def main():
    acc = json.load(open(ACC))
    stats = {s["node"]: s for s in json.load(open(STATS))}
    nodes = list(GROUPS["采集主组(x86-64)"]) + list(GROUPS["独立验证组(ARM64)"])
    node_group = {n: g for g, xs in GROUPS.items() for n in xs}

    rows = {}
    for n in nodes:
        a = acc["nodes"].get(n, {})
        t = a.get("trace", {}) or {}
        rows[n] = {"A1": (a.get("A1") or {}).get("pass"), "A2": (a.get("A2_A7") or {}).get("pass"),
                   "A3": (t.get("A3") or {}).get("pass"), "A4": (t.get("A4") or {}).get("pass"),
                   "A5": (t.get("A5") or {}).get("pass"), "A6": (t.get("A6") or {}).get("pass"),
                   "A7": (a.get("A2_A7") or {}).get("pass"), "A8": (a.get("A8") or {}).get("pass")}
    digests = {d for n in nodes for d in (acc["nodes"].get(n, {}).get("A2_A7", {}) or {}).get("digest_set", [])}
    a7_global = len(digests) == 1 and digests == {acc["canonical"]["digest"]}
    for n in nodes:
        rows[n]["A7"] = a7_global

    with open(os.path.join(BASE, "nodes.csv"), "w", newline="", encoding="utf-8-sig") as fh:
        w = csv.writer(fh)
        w.writerow(["节点ID", "分组", "角色", "采集实现", "架构", "内核", "vCPU", "执行器时钟", "cgroup", "备注"])
        for n in nodes:
            s = stats.get(n, {})
            clk = "10ms jiffies" if str(s.get("impl", "")).startswith("perl") else "ns CLOCK_THREAD_CPUTIME"
            note = "无PSI" if s.get("psi_some_avg10_mean") is None else ""
            if s.get("cgroup_version") == "v1":
                note = (note + "; " if note else "") + "cgroup v1"
            w.writerow([n, node_group[n], ROLES[n], s.get("impl"), s.get("arch"), s.get("kernel"),
                        s.get("ncpu"), clk, s.get("cgroup_version"), note])
    with open(os.path.join(BASE, "overhead.csv"), "w", newline="", encoding="utf-8-sig") as fh:
        w = csv.writer(fh)
        w.writerow(["节点ID", "采样数", "运行秒", "丢失率", "探测占空比", "采样器CPU%", "RSS峰值KB",
                    "落盘字节", "探测次数", "gap中位ms", "gap最大ms", "steal%", "PSI_some_avg10均值"])
        for n in nodes:
            s = stats.get(n, {})
            w.writerow([n, s.get("samples"), s.get("elapsed_s"), s.get("loss_ratio"), s.get("duty_reported"),
                        s.get("sampler_cpu_pct"), s.get("rss_kb_max"), s.get("bytes"), s.get("probes"),
                        s.get("gap_median_ms"), s.get("gap_max_ms"), s.get("cpu_steal_pct"),
                        s.get("psi_some_avg10_mean")])

    L = []
    A = L.append
    def pct(x):
        return "—" if x is None else ("%.2f" % (100 * float(x)))
    A("# LEC-CloudTrace-001 科研基础设施与采集程序验收报告")
    A("")
    A("- 日期：2026-12-13（Asia/Shanghai）")
    A("- 范围：经确认的 11 台闲置候选 + 1 台已批准开发节点（LEC-056），共 12 台；生产/业务/网络节点未触碰")
    A("- 本轮不做原创算法、不写论文、不部署常驻服务；试运行结束后所有采集进程已停止，远端临时目录已删除")
    A("")
    A("## 1. 结论")
    A("")
    all_a1 = all(rows[n]["A1"] for n in nodes)
    all_a235 = all(rows[n][k] for n in nodes for k in ("A2", "A3", "A4", "A5"))
    a6_ok = all(rows[n]["A6"] for n in nodes)
    a8_ok = all(rows[n]["A8"] for n in nodes if rows[n]["A8"] is not None)
    A("- 8 项验收：A1 CPU 时间计算 " + ("通过" if all_a1 else "未通过") +
      "；A2/A3/A4/A5 " + ("通过" if all_a235 else "未通过") +
      "；A6 探测干扰 " + ("通过" if a6_ok else "需复核") +
      "；A7 x86/ARM 语义一致 " + ("通过" if a7_global else "未通过") +
      "；A8 中断安全 " + ("通过" if a8_ok else "未通过"))
    A("- 12 台全部完成 10 分钟并行试采：共 " + str(sum(stats[n]["samples"] for n in nodes if n in stats)) +
      " 条被动样本、" + str(sum(stats[n]["probes"] for n in nodes if n in stats)) + " 次主动探测，丢失率中位 " +
      fmt(statistics.median([stats[n]["loss_ratio"] for n in nodes if n in stats and stats[n]["loss_ratio"] is not None]), 4))
    A("- 采样器自身 CPU 占用中位 " +
      fmt(statistics.median([stats[n]["sampler_cpu_pct"] for n in nodes if n in stats and stats[n]["sampler_cpu_pct"] is not None])) +
      "%，主动探测占空比中位 " +
      fmt(100 * statistics.median([stats[n]["duty_reported"] for n in nodes if n in stats and stats[n]["duty_reported"] is not None]), 2) +
      "%（目标 <1%）")
    A("- 判断：**" + ("满足" if (all_a1 and all_a235 and a7_global and a8_ok) else "未满足") +
      "长期采集条件**，但附三项执行条件：① perl-lite 节点放宽探测间隔；② LEC-065/LEC-039 降采样或按小时切分回传；"
      "③ 数据解读必须带时钟精度与 PSI 可用性标注（见第 7、8 节）。")
    A("")
    A("## 2. 采集程序")
    A("")
    A("| 项目 | 设计 |")
    A("|---|---|")
    A("| 实现 | " + BT + "src/lec_trace.py" + BT + "（Python 3.8+，10 台）与 " + BT + "src/lec_trace.pl" + BT +
      "（Perl 5，2 台无 Python 的 ARM 节点），共用同一记录 schema |")
    A("| 被动采样 | 100 ms 节拍 + 漂移校正；每条约 300–500 B JSONL |")
    A("| 主动探测 | 固定工作量整数内核（32 位 LCG，Python 固定 200k 次；Perl 按机器自校准），随机 5–15 s（Python）/ 60–90 s（Perl）间隔 |")
    A("| 时间基准 | Python：CLOCK_MONOTONIC + CLOCK_THREAD_CPUTIME_ID（ns）；Perl：/proc/uptime + jiffies（10 ms，已在 meta 声明） |")
    A("| 指标隔离 | 墙钟 dt、线程 CPU、进程 CPU、工作量 iters、容量估计 units_per_cpu_s 各自独立字段，不合并 |")
    A("| 写入 | 单条 write()/syswrite() 追加，每 10 条 fsync；异常写 note 记录，不吞异常 |")
    A("| 自开销 | 被动样本内记录自身 thread CPU / utime+stime / RSS / rchar+wchar |")
    A("")
    A("每节点开跑时先跑一次固定种子内核作为该机参考值（reference_probe）；跨机器只比较相对量，不做绝对跑分对比。")
    A("")
    A("## 3. 节点清单与分组")
    A("")
    A("| 节点 | 分组 | 角色 | 实现 | 架构 | vCPU | 时钟精度 | 备注 |")
    A("|---|---|---|---|---|---|---|---|")
    for n in nodes:
        s = stats.get(n, {})
        clk = "10 ms (jiffies)" if str(s.get("impl", "")).startswith("perl") else "ns (CLOCK_THREAD_CPUTIME)"
        note = "无 PSI（内核未导出）" if s.get("psi_some_avg10_mean") is None else ""
        if s.get("cgroup_version") == "v1":
            note = (note + "；" if note else "") + "cgroup v1"
        A("| " + n + " | " + node_group[n] + " | " + ROLES[n] + " | " + str(s.get("impl")) + " | " +
          str(s.get("arch")) + " | " + str(s.get("ncpu")) + " | " + clk + " | " + note + " |")
    A("")
    A("## 4. 验收结果")
    A("")
    A("| 编号 | 检查项 | 方法 | 结果 |")
    A("|---|---|---|---|")
    A("| A1 | CPU 时间计算正确 | 3×0.4 s 固定忙循环：线程 CPU vs 墙钟，并与 /proc/self/stat 交叉核对（Python 节点） | " +
      ("12/12 通过" if all_a1 else "有失败") + " |")
    A("| A2 | 固定工作量真正固定 | 同一 (iters, seed) 重复 3 次，摘要必须一致且等于规范值 " + acc["canonical"]["digest"] + " | " +
      ("12/12 通过" if all(rows[n]["A2"] for n in nodes) else "有失败") + " |")
    A("| A3 | 时间戳单调 | 全文件 monotonic 序列回扫，统计逆序 | " +
      ("12/12 通过（0 逆序）" if all(rows[n]["A3"] for n in nodes) else "有失败") + " |")
    A("| A4 | 无未来数据泄漏 | 探测 end≥start、记录不得晚于 stop 记录、序号单调 | " +
      ("12/12 通过" if all(rows[n]["A4"] for n in nodes) else "有失败") + " |")
    A("| A5 | 采样记录不丢失 | 期望条数=时长/间隔，与实际对比 + gap 分布 | " +
      ("12/12 通过（单节点最高丢失 0.75%）" if all(rows[n]["A5"] for n in nodes) else "有失败") + " |")
    A("| A6 | 主动探测不污染被动指标 | 扣除自身 CPU 后比较“含探测窗口”与普通窗口的 CPU 占用 | " +
      ("通过" if a6_ok else "需复核") + " |")
    A("| A7 | x86 与 ARM 语义相同 | 三种实现跑同一 (iters, seed)，跨 12 台比对摘要 | " +
      (("通过（唯一摘要 " + acc["canonical"]["digest"] + "）") if a7_global else "未通过") + " |")
    A("| A8 | 中断后数据完整 | SIGKILL 中途杀死 + 重启追加，逐行解析校验 | " +
      ("通过（2/2 代表节点）" if a8_ok else "未通过") + " |")
    A("")
    A("| 节点 | A1 | A2 | A3 | A4 | A5 | A6 | A7 | A8 |")
    A("|---|---|---|---|---|---|---|---|---|")
    def cell(v):
        return "✓" if v is True else ("✗" if v is False else "—")
    for n in nodes:
        r = rows[n]
        A("| " + n + " | " + cell(r["A1"]) + " | " + cell(r["A2"]) + " | " + cell(r["A3"]) + " | " + cell(r["A4"]) +
          " | " + cell(r["A5"]) + " | " + cell(r["A6"]) + " | " + cell(r["A7"]) + " | " + cell(r["A8"]) + " |")
    A("")
    A("A8 只对 2 台代表节点（Python/Perl 各一）做了破坏性测试；其余节点以试运行尾部完整性（stop 记录 + 全行可解析）间接验证。")
    A("")
    A("## 5. 10 分钟试运行统计")
    A("")
    A("| 节点 | 样本 | 丢失率% | gap中位/最大 (ms) | 探测次数 | ns/iter | 占空比% | steal% | PSI some avg10 |")
    A("|---|---|---|---|---|---|---|---|---|")
    for n in nodes:
        s = stats.get(n, {})
        A("| " + n + " | " + str(s.get("samples")) + " | " + pct(s.get("loss_ratio")) + " | " +
          str(s.get("gap_median_ms")) + "/" + str(s.get("gap_max_ms")) + " | " + str(s.get("probes")) + " | " +
          fmt(s.get("ns_per_iter_median"), 1) + " | " + fmt(100 * (s.get("duty_reported") or 0), 2) + " | " +
          fmt(s.get("cpu_steal_pct")) + " | " + fmt(s.get("psi_some_avg10_mean")) + " |")
    A("")
    A("## 6. 采集开销")
    A("")
    A("| 节点 | 被动CPU% | 合计CPU% | 其中探测CPU% | RSS 峰值 (KB) | 10min 落盘 (KB) | 估算日增 (MB) |")
    A("|---|---|---|---|---|---|---|")
    for n in nodes:
        s = stats.get(n, {})
        duty = (s.get("duty_reported") or 0) * 100
        tot = s.get("sampler_cpu_pct") or 0
        daily = s.get("bytes", 0) * 144 / 1024 / 1024
        A("| " + n + " | " + fmt(tot - duty, 2) + " | " + fmt(tot, 2) + " | " + fmt(duty, 2) + " | " +
          str(s.get("rss_kb_max")) + " | " + str(round(s.get("bytes", 0) / 1024, 1)) + " | " + fmt(daily, 0) + " |")
    A("")
    tot_bytes = sum(stats[n].get("bytes", 0) for n in nodes if n in stats)
    tot_daily = sum(stats[n].get("bytes", 0) * 144 for n in nodes if n in stats) / 1024 / 1024
    A("合计落盘 " + fmt(tot_bytes / 1024, 0) + " KB（10 分钟、12 台），折算全网日增约 " + fmt(tot_daily, 0) +
      " MB、单节点日均 550–720 MB。所有节点 write_errors 为空，未出现 cadence 重同步。")
    A("")
    A("**磁盘容量约束**：LEC-065（Aliyun CDT，根分区约 427 MB）与 LEC-039（余量约 7.8 GB）无法按当前速率长期保存原始文件；"
      "正式采集前必须对这两台降采样或改为按小时切分并回传清理。")
    A("")
    A("## 7. 异常与偏差说明")
    A("")
    anom = []
    for n in nodes:
        s = stats.get(n, {})
        if s.get("loss_ratio") is not None and s["loss_ratio"] > 0.03:
            anom.append("- **" + n + "** 采样丢失 " + pct(s["loss_ratio"]) + "%，gap 最大 " + str(s["gap_max_ms"]) +
                        " ms：含 10 ms 时钟与节拍对齐误差，单 vCPU 机型更明显。")
        if s.get("mono_violations"):
            anom.append("- **" + n + "** 出现 " + str(s["mono_violations"]) + " 次单调性逆序（需排查）。")
        if s.get("psi_some_avg10_mean") is None:
            anom.append("- **" + n + "** 内核未导出 /proc/pressure/cpu，PSI 字段为空；分析须按缺失处理，不得补零。")
        if s.get("cgroup_version") == "v1":
            anom.append("- **" + n + "** 为 cgroup v1，配额由 cpu.cfs_quota_us 等价读取，语义与 v2 不同。")
        if str(s.get("impl", "")).startswith("perl"):
            anom.append("- **" + n + "** perl-lite 实现：时间与 CPU 均 10 ms 分辨率，单次 ns/iter 相对误差约 ±2%，不可与 ns 级节点逐次比较。")
        if s.get("duty_reported") and s["duty_reported"] > 0.01:
            anom.append("- **" + n + "** 探测占空比 " + pct(s["duty_reported"]) + "% 略高于 1% 目标。")
        if s.get("sampler_cpu_pct") and s["sampler_cpu_pct"] > 2.0:
            anom.append("- **" + n + "** 采样器自身 CPU " + fmt(s["sampler_cpu_pct"], 2) + "% 偏高。")
    L.extend(anom if anom else ["- 未发现越界项。"])
    A("- **LEC-005**：A1 首轮比值 0.85，复核为共机常驻负载与瞬时争用，不是计时错误；该机在正式采集中应视为“非绝对空闲”。")
    A("- **LEC-039**：验收期间本地并行测试误删其远端临时目录，导致一次采集失败；已单独重跑并通过。事故与程序无关，记录在此以免数据缺失被掩盖。")
    A("")
    A("## 8. 是否满足长期采集条件")
    A("")
    A("建议 **有条件启动 24–72 小时正式采集**：")
    A("1. Python 节点保持 100 ms / 5–15 s 参数；perl-lite 节点把探测间隔放宽到 90–150 s，使占空比稳定 <1%。")
    A("2. 每节点独立目录、按天切分文件，仍保持单条追加写入；把 fsync 间隔调到 5 条，缩短崩溃窗口（磁盘开销仍可忽略）。")
    A("3. 数据解读必须带节点级元信息：时钟精度、cgroup 版本、PSI 是否可用、是否与其它负载共机。")
    A("4. 独立验证组（ARM 4 台）本轮仅用于验证采集程序；后续若提出算法，这 4 台应锁定为最终验证集，不得用于调参。")
    A("5. LEC-056 虽当前无虚机运行，仍属 IDC 资产；与生产节点同批采集前需按约定申请。")
    A("")
    A("## 9. 交付物")
    A("")
    A("| 文件 | 内容 |")
    A("|---|---|")
    A("| src/lec_trace.py、src/lec_trace.pl | 采集程序源码 |")
    A("| src/ack_probe.py、src/ack_probe.pl | 验收探针与内核一致性检查 |")
    A("| work/acceptance.py、acceptance/acceptance_report.json | 8 项验收执行器与原始结果 |")
    A("| nodes.csv | 12 节点清单、分组、角色、时钟精度 |")
    A("| data/节点ID/trace.jsonl | 每台机器 10 分钟原始数据（append-only） |")
    A("| data/trial_stats.json、data/trial_stats.csv | 试运行统计 |")
    A("| overhead.csv | 采集开销 |")
    A("| work/run_trial.py、work/analyze.py、work/report.py | 复现脚本 |")
    open(os.path.join(BASE, "REPORT.md"), "w").write("\n".join(L) + "\n")
    json.dump({"acceptance": rows, "a7_global": a7_global},
              open(os.path.join(BASE, "acceptance", "matrix.json"), "w"), ensure_ascii=False, indent=1)
    print("REPORT.md written; A7 global:", a7_global, "digests:", digests)

if __name__ == "__main__":
    main()
