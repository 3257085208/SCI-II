# 09 — 独立正式验证（Task E）：未启动（前置筛选无合格候选；样本量/窗口也不足）

## 决定
- Task D 预注册筛选（报告08）两节点所有候选均未通过门槛，eligible_candidates=[]、selected=null；按PROTOCOL_D_SCREEN预先规定“if none passes, stop new formal validation and output complete negative results”，**没有启动Task E正式验证，没有正式E样本/通过声称**。这符合不得因结果放宽标准/无条件继续新控制器验证的要求。
- 即使假设顺延一个候选，Task A功效诊断显示Round18 20 blocks远低于检出<5%边界细微差异所需；A/A实测sigma .178/.149下，对true=1.00要80%/90% power每机约83/58与115/81 blocks，对true=1.04要约2143/1507与2969/2087 blocks（报告03/power_sensitivity_aa_sigma.csv）；两机联合更高。当前授权维护窗口无法完成正确验证，不得缩小样本量后宣称充分验证，因此Task E不作为“未完成的可声称验证”。

## 正式验证计划本应包含但未执行的内容（明确缺失）
- 计划中的双臂?最终六臂（H5、H100、Original、Sparse、busy_only_400、唯一Candidate）每节点≥20区组；主终点Candidate/Original G4 p99双侧95%CI上界<1；Closed16 Candidate/H5 p99单侧95%上界<1.05、完成率单侧95%下界>0.98两机同时；次级含busy_only400/Sparse/H100/H5、阶段p99/p999/max、SLO超过、切换/恢复、CPU；Holm校正、seed19100 bootstrap；所有均未实际运行/无结果。不得把B/D数据代替E或填入正式结论。
- 缺什么才能做：一个先通过预注册探索门槛的可信候选，按A/A实测方差确定并在可用维护窗口内能完成的样本量（首选≥几千blocks对1.04或重定义更窄/更合理的目标以不牺牲诚实性；或设计更高效/低方差终点由独立协议论证），双机同时预注册冻结。当前只给出负面/缺口结论。
