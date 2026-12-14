# 11 延迟分解

## 11.1 定义（逐请求）

- `L_total = completion_ns − scheduled_ns`
- `L_dispatch = send_ns − scheduled_ns`（客户端侧积压）
- `L_response = completion_ns − send_ns`（本地网络栈 + Redis 等待 + 执行 + 客户端读取）
- 恒等式：`L_total = L_dispatch + L_response`（逐请求成立，已在 F0 测试 E 验证）

**分位数分别计算**，不用 `p99_total − p99_dispatch` 近似 `p99_response`。

## 11.2 Round 7 D1 的分解（19 配对区组）

| 分量 | Δ(T6−T0) 均值 | 95% CI |
|------|----------------|--------|
| total | −37.99 ms | [−140.64, +15.22] |
| dispatch | **−38.07 ms** | [−140.64, +15.22] |
| response | **+0.08 ms** | [−0.02, +0.22] |

结论：Round 7 的“T6 恶化”100% 来自 dispatch 分量；服务端响应无差异。

## 11.3 Round 8 的口径

- F1/F2/F4/F5/F6：报 `L_total`（主）、`L_dispatch`、`L_response`；
- F3（闭环）：无 scheduled，报 `L_response`（send→completion），不与开环做因果比较；
- 所有表同时给出三者，避免口径混用。
