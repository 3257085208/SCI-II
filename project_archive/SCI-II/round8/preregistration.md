# Round 8 预注册（冻结版）

> 目标：用真正异步的开环客户端复测 F1，给出客户端实现 × 配额周期的交互，统一延迟口径。

## 主张与判据

- 主要终点：`L_total = completion - scheduled` 的 p99（异步开环）。
- 主比较：T6 vs T0，配对区组；比值与差值均报 95% CI（2.5/97.5）。
- 吞吐非劣效：单侧 95% 下界 = bootstrap 第 5 百分位，界 0.98。
- 交互：θ = mean(log(p99_T6/p99_T0))，交互 = θ_A − θ_B，exp() 与 95% CI。

## 客户端（F0，已验证）

- `bench_async.py`：asyncio，16 条持久连接，预生成到达表，dispatcher 到点即发，不等响应；
- 每条连接 FIFO 关联，在途上限 64/连接（超限记录 blocked 事件，不降低目标速率）；
- 记录 rid/conn/dispatch_start/send/done/status；
- 验证：A 计数一致（36000/36000）、B 慢服务下 max in-flight 3245、
  C 同计划下 async 发送 75000/75000 vs serial 60000/75000、D 客户端 CPU 22.2%、E 不变量 0 违例。

## 计划

| 实验 | 配置 | 区组 | 次数 | 节点 |
|------|------|------|------|------|
| F1 | async burst 200/40, 3000 rps, 16 conns | 40 | 80 | LEC-069 |
| F1-rep | 同上 | 20 | 40 | LEC-058 |
| F2 | serial 同计划 | 20 | 40 | LEC-069 |
| F3 | closed 1/4/16/32 | 10/10/40/10 | 70 | LEC-058 |
| F4 | async poisson 3000 rps | 20 | 40 | LEC-069 |
| F5 | burst 100/137/300ms + duty 0.1/1.0 | 10×5 | 100 | LEC-058 |
| F6 | async GET burst | 10 | 20 | LEC-069 |

每次：5 s 预热 + 30 s 测量 + 排空；同区组共享到达计划与种子；T0/T6 顺序随机。

## 延迟分解

`L_total = L_dispatch + L_response`（逐请求验证），分位数分别计算，不做分位数相减。

## 统计

- bootstrap 50000 次，种子 424242；
- 配对中位数、符号检验、Wilcoxon、留一敏感性；
- Holm 校正（同一家族内）。

## 排除

- status != ok；未排空（drain > 5 s）；
- 不按结果剔除（d1_01 类异常保留并单列分析）。
