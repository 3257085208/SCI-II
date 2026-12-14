# S01 / S03 补充实验（2026-12-13）

## S01：内存回收解除后的 TCP

在独立 cgroup v2 与本机 network namespace veth 中跑一条 32 秒 TCP 流。压力 cgroup：`memory.high=128 MiB`、`memory.max=768 MiB`、`memory.swap.max=0`、`io.max` 写入上限 32 MiB/s；通过 buffered `dd` 写 384 MiB，耗时 12.304 秒。宿主侧总内存未施压。

| 区间 | 接收端样本数 | 平均接收速率 |
|---|---:|---:|
| 基线 | 3 | 5,830.500 MiB/s |
| 压力期间 | 12 | 6,510.323 MiB/s |
| 压力解除后 | 9 | 6,226.049 MiB/s（比基线高 6.8%）|

压力 cgroup 原始计数：`memory.events high: 0→574`，`max=0`、`oom=0`；`memory.stat pgscan: 0→19,999,232`、`pgsteal: 0→66,816`；memory PSI `some/full total=1,267,035 μs`。已确认发生回收压力。单轮本机 TCP 对照未见解除后持续下降；样本少且波动明显，不能据此证明小幅差异。

## S03：IO 限速、归属与迁移

实验 cgroup A/B 的 `io.max` 分别为 `8:0 wbps=4,194,304`（4 MiB/s）和 `8:0 wbps=8,388,608`（8 MiB/s）。每个任务写 16 MiB，使用 `dd ... bs=1M count=16 conv=fdatasync`；Direct I/O 增加 `oflag=direct`。共享文件写入使用 `conv=notrunc,fdatasync`，两写者使用不同 offset。根文件系统为 ext4 `/dev/sda1`，统计/限速设备显示为底层 `8:0`。

独立文件、顺序单组写入耗时：

| 模式 | A（4 MiB/s） | B（8 MiB/s） |
|---|---:|---:|
| Buffered | 3.988 s | 2.035 s |
| Direct | 4.028 s | 2.029 s |

独立文件并发写入时，两组各写 16 MiB、整体约 3.98–3.99 秒；共享设备竞争使 B 组没有达到单独运行时的 8 MiB/s。顺序对照符合各自限速。

- 创建者 A、Buffered 写者 B：16 MiB 计入 A；创建者 B、写者 A：16 MiB 计入 B。Direct 对照均计入实际写者。
- 同一共享 inode 并发写入：Buffered 两组各写 16 MiB，计数为 A +32 MiB、B +0；Direct 为 A +16 MiB、B +16 MiB。
- 单进程连续写同一 inode、从 A 迁移到 B：Buffered 的 A 阶段 16 MiB 计入 A；迁移后 B 阶段约 8 MiB 仍计入 A、约 8 MiB 计入 B。Direct 的迁移后 16 MiB 全计入 B。
- 最终父级 `io.stat wbytes=256 MiB`，子级 A=152 MiB、B=104 MiB，父子计数相等。

**结论：** S03 的归属偏差与迁移现象随 Buffered/Direct 模式及文件归属改变，符合 inode writeback attribution / foreign pages 的已有机制；未观察到无法解释的异常，按要求淘汰为原创候选。结论限于本机 ext4、单轮短写测试。

## 实际命令与原始文件

主实验入口：`bash /root/exp/ri_20261213/addendum_s01_s03_20261213/run_s01_s03_addendum.sh`。S01 复用上一轮 `/root/exp/ri_20261213/worker.py`；S03 的 Python runner 负责 cgroup 归属、迁移和父/子统计。

核心写入命令：

```sh
dd if=/dev/zero of="$D/s01-reclaim-pressure.bin" bs=1M count=384 conv=fdatasync status=none
dd if=/dev/zero of="$file" bs=1M count=16 conv=notrunc,fdatasync status=none
dd oflag=direct if=/dev/zero of="$file" bs=1M count=16 conv=notrunc,fdatasync status=none
```

原始结果见 `s01-server.log`、`s01-memory-sampler.log`、`s01-client-send.jsonl`、`s03-executions.jsonl`、`s03-stat-trace.jsonl`、`s03-timing*.jsonl` 与 `run.log`。本次结束时无实验 network namespace、`ri_*` cgroup 或实验进程残留；宿主 `MemAvailable` 约 18.5 GiB。

记录说明：`run.log` 中用于打印宿主 root `io.stat` 的 awk 显示命令有引号转义错误并报错；实验父级和 A/B 子级统计由 runner 单独采样，数据完整，实验流程未受影响。
