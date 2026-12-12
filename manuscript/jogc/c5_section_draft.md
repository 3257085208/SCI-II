# C5 新小节草稿 — Phase Arrangement as a Control Knob

> **用途与约束**：本文件是 `manuscript/jogc/source/body.md` 新增小节的完整草稿（正文、图、图题、Contributions 建议句、数据核对记录）。**未修改** `body.md`、`JGOC_manuscript.md`、`main.tex` 或其它论文源文件。建议位置：§8.5 末尾，作为 `### 8.5.1`（build_jogc.py 的 `promote_deep_headings` 会自动把 `### 8.5.1` 保持为三级标题）。图已复制为 `manuscript/jogc/figures/Fig32.png`；把正文里的图片行插入 body.md 后，`build_jogc.py` 的 `renumber_figures` 会按正文首现顺序自动重排图号，因此正文中统一写作 "Fig. 32" 即可。

---

## Section title

### 8.5.1 Phase Arrangement as a Control Knob

## Body text (English, JoGC style; 666 words with inline math as single units, 697 if operators count)

![Fig. 32 Phase arrangement as a capacity knob (C5 intervention)](figures/Fig32.png)

*Setup.* Sect. 8.5 treated the phase-concentration parameter $\varphi$ as a measured property of a tenant mix; C5 (Fig. 32) tests whether it is also a control knob. Five configurations share one bare-metal host, an 8-core tenant pool, identical 1-vCPU burners and an HTTP probe. All tenants keep the same duty cycle, 20% of a 60 s period (a 12 s window), and aligned start; only the number of anti-phase groups and their offsets change. Two controlled pairs hold the tenant set fixed: 16 identical tenants in one group versus two groups of 8 offset by 30 s, and 32 identical tenants in two groups of 16 versus four groups of 8 offset by 15 s. Two controls double the fleet at fixed grouping (32 in two groups, 64 in four). Each run samples 25 timestamped rate points per tenant, the pool-busy series and HTTP P99; rates are per-tenant peaks normalised by the solo baseline (25.9 M it/s).

*Results.* The same-phase anchor sits at P5 = 50.3% (P50 51.9%): 16 vCPUs share 8 cores in one window, each tenant runs at half rate, and delivered capacity ($N \times$ P5/100) is 8.05 full-rate tenant-equivalents, exactly the eight cores. Splitting the identical 16 tenants into two groups 30 s apart restores P5 = 101.5% and capacity 16.24, a factor 2.02. Four groups of 8 at 0/15/30/45 s give 32 tenants P5 = 100.9% and capacity 32.28, a factor 4.01. Fleet-size controls stay at P5 = 49.8% (32 tenants, two groups of 16) and 50.0% (64 tenants, four groups of 16), with capacities 15.94 and 32.00, within 2% of their group-count values. Mean pool busy rises 17.2, 43.4, 41.6, 83.3 and 83.8%, close to the $k \times 20\%$ signature of disjoint windows; HTTP P99 stays at 0.738–0.752 ms. All 160 per-VM series keep every active sample inside their group's nominal 12 s window; group centres match the configured centres within 3.6 s, and inter-group separations are 30.5–31.0 s (target 30) and 13.7–16.6 s (target 15).

*Mechanism.* Capacity follows windows, not tenants. Only one group is active in each window, so its g tenants share C = 8 cores: if $g \le C$ each runs at solo rate; if $g > C$ each sees about $C/g$ (50% at g = 16). With k disjoint windows the pool delivers k full cohorts per period, $N^* = kC$. Two boundaries saturate it: windows must tile the period, $k \cdot w \le P$, so $k \le 1/\rho = 5$ at 20% duty and the pool caps at $C/\rho = 40$; per-tenant quality needs $g \le C$ for full rate and $g \le C/0.7 \approx 11$ for the 70% bar. In the density law, $\varphi$ is thus promoted from observation to actuation: each group keeps $\varphi = 1$, but the fleet's peak-time share is 1/k, and since the other groups are idle rather than randomised the $(1-\varphi)\rho$ residual drops, leaving $N^* = kC$. The k = 1 end is the synchronized capacity of Sect. 8.4 (8 seats pass, 10 fail).

*Implication.* For a small provider this is the cheapest capacity lever measured: no extra cores, quotas or isolation hardware, only the timing of bursts. Staggering boot storms, cron and backup windows across k cohorts turns one synchronized fleet into k full-rate ones, and a phase-aware controller can sell $kC$ seats at the bar instead of C. The same 8-core pool qualifies 8 seats synchronized, 28 at the random end (Sect. 8.4) and 32 as four staggered cohorts, moving a workload most of the way to the $C/\rho$ ceiling without new hardware.

*Boundaries.* One testbed, one 8-core pool, one round per configuration, 20% duty on a 60 s period, group sizes 8 and 16, and $k \in \{1,2,4\}$; k = 5 is the arithmetic ceiling, not a measurement. Tenants are synthetic aligned burners with controllable windows, whereas production bursts drift and some are externally triggered: the result is an upper bound for cooperating structural phases, not an average-case claim. Control deviations of 1-2% are sampling noise, not precision, and no production deployment was attempted. Larger pools, other duty cycles, more groups and hierarchies remain untested: the intervention shows that $\varphi$ is controllable, not that capacity is unbounded.

## Figure caption (JoGC/FIGURES_JGOC 用；50 words，符号展开 51)

**Fig. 32** Phase arrangement as a capacity knob (C5 intervention). (a) Customer P5/P50 work rate for the five configurations, with the 70% primary bar; the controlled pairs change only the grouping of an identical tenant set. (b) Delivered capacity ($N \times$ P5/100) against the number of anti-phase groups k on the 8-core pool.

## Contributions 建议句（插入 §1.5 Contributions，1–2 句）

Phase arrangement is an actuation lever, not only a diagnostic: with identical tenants, duty and an unchanged 8-core pool, splitting the fleet into k anti-phase groups raises measured safe capacity by k (2x and 4x on the physical host). Capacity tracks the group count rather than the fleet size, so staggering tenant bursts is a zero-hardware provisioning lever bounded by the window-tiling ceiling C/$\rho$.

---

## 集成备注（建议改动，均未由我执行）

1. **§8.5 Boundaries (ii)（body.md 第 925 行）** 现文只说 "two groups offset by 30 s and capacity x2"。建议替换为：
   > (ii) The C5 anti-phase arrangement experiment (Sect. 8.5.1) upgrades the claim that phase is arrangeable from observation to intervention: with identical tenants and duty, capacity doubles with two groups and quadruples with four.
2. **§1.4 Results 的 Phase 段**（可选）可加一句："Splitting the same fleet into k anti-phase groups multiplies measured safe capacity by k (2x and 4x; Sect. 8.5.1)."
3. **图号流程**：图文件已放 `manuscript/jogc/figures/Fig32.png`（4200x1560 px @400 dpi；与已提交的 Fig.21/23/25 同尺寸同口径，174 mm 版面下 613 dpi）。在 body.md 的 §8.5.1 插入上面的图片行后，重跑 `python3 manuscript/jogc/build_jogc.py`，`renumber_figures` 会把 32 重映射为正文首现序号并同步 renumber 正文引用。
4. 本小节不新增表格（5 配置数值在正文内联，避免手工维护 Table 编号；核对表只放在本文件的数据记录里）。

---

## 数据核对记录

### 1. 实验设置核实（来源：`tools/tb_c5.py`、`tools/burner.py`、5 个 JSONL）

- 测试床：物理机（PVE host，非嵌套）上的 8 核租户池（`--pool` 默认 `8-15`，共 8 核）；64 台客户机均为 1 vCPU，`taskset -apc` 绑入同一 8 核池。
- 负载：`burner.py --duty 0.20 --period 60 --aligned --phase-offset <off>`：每租户 20% 占空比、60 s 周期 → **12 s 工作窗**；`--phase-offset` 整体平移对齐窗，`phase = (now - offset) mod 60`，工作窗为 `[offset, offset+12) mod 60`。
- 5 配置（`CONFIGS`）：`c5_same_16` [(16,0)]；`c5_anti2_16` [(8,0),(8,30)]；`c5_anti4_32` [(8,0),(8,15),(8,30),(8,45)]；`c5_anti2_32` [(16,0),(16,30)]；`c5_anti4_64` [(16,0),(16,15),(16,30),(16,45)]。分组按 VMID 排序切片，因此受控对的租户集合完全相同（311–326 / 311–342），仅分组与相位偏移不同。
- 采样：每租户 25 个带时间戳速率点（间隔 3.6 s ≈ 1.5 个周期），`/tmp/burn_rate.txt` 在 12 s 工作窗内约每 2 s 写一次 work-phase 迭代率；另有 90 s 池忙率序列（2 s 步长）与 HTTP 探针（100 req/s × 20 s）。
- 归一化：`BASE_RATE = 25.9e6`（solo 单核基线，25.9 M it/s，与 §8.4 一致）。
- P5/P50 口径：`tb_c5.py` 用 `p5 = vals[int(0.05*(n-1))]`、`p50 = median(vals)`，即**下尾顺序统计量、无插值**；与论文 `tools/analyze_sell_pool.py` 的 `p5_at()` 完全同口径。注意：n=16 时 P5 即最小值，n=32 为第 2 小，n=64 为第 4 小（这正是论文 P5 口径的定义方式，不是插值百分位）。
- 数据文件名 `c5_c5_*.jsonl` 是双前缀（`tb_c5.py` 写 `/root/tb/c5_<name>.jsonl`，而 `name` 本身以 `c5_` 开头）；每个文件 1 条记录，无重复轮次。5 条记录的 `round/groups/total/p5_pct/p50_pct/busy/per_vm/group_window_ok/http_p99/timestamp_utc` 字段完整；时间戳 2026-10-13 07:42–08:00 UTC。

### 2. 精确 P5 / P50 / 容量（全部从 `per_vm[*].max_rate` 复算，脚本见 §5）

| 配置 | N | 组数 k | 组大小 g | 偏移 (s) | P5 序号 | **P5 (%)** | **P50 (%)** | 容量 NxP5/100 | 池忙均值 (%) | HTTP P99 (ms) |
|---|---|---|---|---|---|---|---|---|---|---|
| c5_same_16 | 16 | 1 | 16 | 0 | 0（最小） | **50.315** | **51.937** | 8.05 | 17.2 | 0.742 |
| c5_anti2_16 | 16 | 2 | 8 | 0/30 | 0（最小） | **101.495** | **102.254** | 16.24 | 43.4 | 0.738 |
| c5_anti2_32 | 32 | 2 | 16 | 0/30 | 1（第2小） | **49.805** | **51.560** | 15.94 | 41.6 | 0.740 |
| c5_anti4_32 | 32 | 4 | 8 | 0/15/30/45 | 1（第2小） | **100.882** | **102.166** | 32.28 | 83.3 | 0.743 |
| c5_anti4_64 | 64 | 4 | 16 | 0/15/30/45 | 3（第4小） | **50.007** | **51.308** | 32.00 | 83.8 | 0.752 |

两两比值：P5(anti2_16)/P5(same_16) = 2.017；容量(anti2_16)/容量(same_16) = 2.017；容量(anti4_32)/容量(same_16) = **4.010**。对照组：容量(anti2_32)/容量(anti2_16) = 0.981（−1.9%）；容量(anti4_64)/容量(anti4_32) = 0.991（−0.9%）——在 2% 内，说明容量只跟组数 k 走，不跟台数走。

> 口径提醒：**×2 / ×4 是容量（发满速的租户当量 = N x P5/100，或按 70% bar 折算的席位数），不是 P5 的倍率**。P5 从同相锚的 50.3% 升到两组/四组的 101.5%/100.9%，即 ×2.02 / ×2.00：两组配置组大小 8（单组内无核争抢），四组配置组大小同样 8，同时 N 从 16 翻到 32。四组 32 台的容量 ×4.01 来自"N 翻倍 × P5 翻倍"。

### 3. 组内相位 / 窗口校验事实（数据字段 + 复算）

每个配置的 `group_window_ok`（`tb_c5.py` 原口径：任一样本 `|phase-offset| <= 4 s`，单侧窗口起点检查）：

| 配置 | group_window_ok（原字段） |
|---|---|
| c5_same_16 | g0_off0 = **0/16** |
| c5_anti2_16 | 8/8, 8/8 |
| c5_anti2_32 | 16/16, 16/16 |
| c5_anti4_32 | 8/8 ×4 |
| c5_anti4_64 | 0/16, 16/16, 1/16, 0/16 |

更稳健的窗口成员校验（本次复算）：**160/160 条逐 VM 序列的全部活跃样本都落在本组名义 12 s 工作窗内**。组相位中心（活跃样本均值，单位 s，模 60）与名义窗中心（offset+6 s）的对比如下；最大偏差 2.39 s，小于 3.6 s 采样步长：

| 配置 | 组中心（s） | 组间间隔（s，目标） | 中心偏差（s，相对 offset+6） |
|---|---|---|---|
| c5_same_16 | 8.39 | —（1 组） | +2.39 |
| c5_anti2_16 | 6.62 / 37.60 | 30.98（30） | +0.62 / +1.60 |
| c5_anti2_32 | 6.50 / 36.98 | 30.48（30） | +0.50 / +0.98 |
| c5_anti4_32 | 6.83 / 21.87 / 37.27 / 52.31 | 15.04 / 15.40 / 15.04（15） | +0.83 / +0.87 / +1.27 / +1.31 |
| c5_anti4_64 | 7.20 / 21.80 / 38.35 / 52.05 | 14.60 / 16.55 / 13.70（15） | +1.20 / +0.80 / +2.35 / +1.05 |

结论：原 `group_window_ok` 的 ±4 s 单侧检查受 3.6 s 采样网格与"第一个样本落在窗内何处"影响，**不是相位是否命中目标的可靠判据**（97/160 VM 通过该检查，但 160/160 的活跃样本都在正确窗内）；组中心与间隔才是可信的相位命中证据。正文采用后一种表述。

### 4. 机制核对（与 8 核池、组大小 8 的关系）

- 同相 16 台：16 vCPU 在单个 12 s 窗内争 8 核 → 每台 ≈50%（实测 P5 50.3%、全部 16 台 50.3–52.9%，是干净的一半速率平台）。容量 16x0.503 = 8.05 = 池核数 C=8。
- 两组 × 8 台：每个 12 s 窗只有一组活跃，8 vCPU 摊到 8 核 → 每台 ≈100%（101.5%），两组错开 → 每周期两个满速窗，容量 = 2C = 16.24（×2.02）。
- 四组 × 8 台：4 个 12 s 窗不重叠（4x12=48 s ≤ 60 s），容量 = 4C = 32.28（×4.01，相对同相 16 台锚）。
- 组大小 16（32 台两组、64 台四组）：每组 16 vCPU 争 8 核 → 每台 ≈C/g = 50%，容量仍 = kC（15.94、32.00），说明**容量由组数 k 决定，组大小只决定单租户速率**。
- 池忙率旁证：17.2 / 43.4 / 41.6 / 83.3 / 83.8%，接近 k x 20%（同相锚略低 2.8 pt，属采样窗效应），独立证实 k 个不重叠窗。
- 饱和边界：①窗必须铺满周期：k·w ≤ P → k ≤ 1/ρ = 5（20% duty），容量上限 C/ρ = 40（未实测，k=5 是算术上界）；②单租户要满速需 g ≤ C=8；要过 70% bar 需 g ≤ C/0.7 ≈ 11（实测 g=8→≈101%、g=16→≈50%，边界落在 (8,16)，与 11 一致）。故**满速（≈100%）席位 = kC，8 核池理论最大 40 席**；若允许 70% bar 的降级，单组可放大到 g≈11，k=5 时最多约 55 席，但容量仍 ≤ C/ρ = 40 满速当量（55 x ≈0.73 ≈ 40）。

### 5. 复算命令（在仓库根目录运行）

```bash
# 图（自动复算 P5/P50/容量、窗口校验，并在 stdout 打印核对表）
/usr/bin/python3 manuscript/figs/make_c5_fig.py
# 复制到 JoGC 图目录
cp manuscript/figs/fig_c5_intervention.png manuscript/jogc/figures/Fig32.png

# 数据核对（P5/P50 精确值 + 容量 + 窗口/相位校验）
/usr/bin/python3 - <<'PY'
import glob, json, math, statistics
BASE, ORDER = 25.9e6, ["c5_same_16","c5_anti2_16","c5_anti2_32","c5_anti4_32","c5_anti4_64"]
recs = {}
for p in sorted(glob.glob("research_data/phys8269_pilot/c5_c5_*.jsonl")):
    r = json.loads(open(p).read().strip().splitlines()[0]); recs[r["round"]] = r
def cmean(ps):
    s = sum(math.sin(2*math.pi*p/60) for p in ps); c = sum(math.cos(2*math.pi*p/60) for p in ps)
    return (math.degrees(math.atan2(s, c)) % 360) / 6.0
for k in ORDER:
    r = recs[k]; pv = r["per_vm"]; n = len(pv)
    vals = sorted(v["max_rate"]/BASE*100 for v in pv.values())
    p5, p50 = vals[int(0.05*(n-1))], statistics.median(vals)
    busy = statistics.mean(x["busy"] for x in r["busy"] if x["busy"] is not None)
    print("%-14s n=%2d k=%d P5=%.3f P50=%.3f cap=%.2f busy=%.1f"
          % (k, n, len(r["groups"]), p5, p50, r["total"]*p5/100, busy))
    vmids = sorted(pv, key=int); idx = 0
    for gi, g in enumerate(r["groups"]):
        off, cnt = g["offset"], g["count"]; grp = vmids[idx:idx+cnt]; idx += cnt
        phases = [p for v in grp for p in pv[v]["active_phases"]]
        inside = sum(all(((p-off) % 60.0) <= 12.0 for p in pv[v]["active_phases"]) for v in grp)
        print("   g%d off=%4.1f centre=%5.2f dev=%+5.2f inside=%d/%d legacy_hit=%s"
              % (gi, off, cmean(phases), cmean(phases)-(off+6), inside, cnt,
                 r["group_window_ok"]["g%d_off%.0f" % (gi, off)]))
PY
```

### 6. 与旧稿描述不一致 / 需要修订处（如实列出）

1. **"窗口相位校验 8/8 组命中"不能作为全配置结论**（见 `manuscript/CHANGELOG.md` v0.7.3 第 253 行、`manuscript/08_物理机验证与容量模型_初稿.md` §8.5 诚实边界(ii)、`manuscript/论文全文_v1.md` 同处）。原始字段显示：same_16 为 0/16，anti4_64 为 0/16、16/16、1/16、0/16；只有 8 台组大小的配置（anti2_16、anti4_32）是 8/8。该 ±4 s 判据是单侧窗起点检查、受 3.6 s 采样网格影响，并非相位失败——所有 160/160 条序列的活跃样本都在本组 12 s 窗内，组中心偏差 ≤2.4 s。**建议改口径**为"all active samples inside the nominal 12 s window; group centres within one 3.6 s sampling step of the configured centres"，不要再用 "8/8 组命中"。
2. **"四组 32 台 P5≈101%，×4"的口径混淆**：P5 相对同相锚是 ×2.00（50.32→100.88），×4.01 是**容量**倍率（N 翻倍 × P5 翻倍；容量 8.05→32.28）。旧稿把 ×4 直接挂在 P5 后面，容易被读成"P5 也 ×4"。建议正文与图题都明确 "capacity x4"，并保留 P5 的 ×2 表述。
3. **"16 台同相 P5=50%（坍塌）"的措辞**：数值正确（P5 50.32%、P50 51.94%），但分布很紧（16 台 50.3–52.9%），是干净的"两 vCPU 争一核 → 一半速率"平台，不是带发散/长尾的坍塌。用 "half rate" 比 "collapse" 更准确；"坍塌"仅在形容相对 70% bar 的失败时可以保留。
4. **≈101% 略高于 100%**：anti2_16 P5=101.50%、anti4_32 P5=100.88%，是相对固定基线 25.9 M it/s 的 ~1–2% 校准噪声/上采样，不代表超线性加速；正文写 "restores P5 = 101.5%"（≈solo），不要写成 "speed-up"。
5. 旧稿 "两组的 32 台与四组的 64 台对照均为 50%" 与数据一致（49.80% / 50.01%）；"16 台分两组相差 30 s" 与配置一致（0/30 s）。
6. 英文 body.md §8.5 Boundaries (ii) 目前只说 "two groups offset by 30 s and capacity x2"，未提 ×4 与新小节；建议按上文"集成备注 1"更新（本次未改）。
