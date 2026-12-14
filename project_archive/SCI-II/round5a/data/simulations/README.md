# data/simulations/

本目录不保存模拟输出文件：M0/M1/M2 都是**确定性**模型（给定 quota/phase 唯一确定），
完整结果可由 `models/ideal_budget.py`、`models/linux_budget.py` 直接重放。

- 相位扫描：`python3 models/ideal_budget.py`（粗扫）、`analysis/scan_m0.py`（0.1 ms）
- 初始条件/收敛：`python3 models/model_tests.py`
- 模型对比：`analysis/compare_m0_round4.py`、`analysis/compare_m1_m2.py`、`analysis/compare_models.py`

这样保证“模拟数据”不可能被误当作“原始实验数据”。