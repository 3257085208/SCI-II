# SCI-II 实验资料
> 更新：历史缺包清单 177 项均已收到。第二节点仅能复核 6/20 对。见[最新核验记录](../formal/)。

raw 包含 78 个早期原始分包及 Round 8 审计样本和 Round 7 异常样本。tables 收录 224 个文件，包含按来源整理的数据表、计划和独立分析。早期报告中的统计以相应勘误为准。未原样发布含连接信息的报告包。

inventory 仅列出原始交付清单中本工作区缺少的 Round 7 和 Round 8 分包及其预期哈希。审计样本只覆盖部分区组，不能替代整套原始记录。

在本目录核验已归档文件

    sha256sum -c RAW_SHA256SUMS.txt
    (cd tables && sha256sum -c ../TABLE_SHA256SUMS.txt)
