# LEC 资产调查数据包

2026-12-13 对 Termius 导出（79 条连接记录）的全量只读资产调查结果。

## 目录

| 文件/目录 | 说明 |
|---|---|
| `inventory.md` | 调查报告：总览数字、方法、平台统计、用途分类、科研推荐、风险 |
| `inventory.json` | 78 条端点的完整结构化数据（系统/CPU/虚拟化/内存/存储/网络/业务/分类/科研标签） |
| `inventory.csv` | 57 列汇总表，便于筛选排序（UTF-8 BOM，可直接用 Excel 打开） |
| `research_candidates.csv` | 17 条科研节点推荐（7 类角色）+ 理由 + 冲突提示 |
| `unreachable.csv` | 37 个失败端点 + 具体原因 + stderr 证据 |
| `collector.sh` | 可复用只读采集脚本：`ssh 'sh -s' < collector.sh` |
| `collection.log` | 脱敏采集日志（时间/端点/认证方式/中继/结果） |
| `MANIFEST.sha256` | 全部文件的 SHA-256 校验清单 |
| `raw/` | 41 台服务器的原始采集输出（`KEY|VALUE` 文本，可直接 grep） |
| `work/` | 解析、分类、报表脚本与中间产物（可复现整条流水线） |

## 复现

```bash
python3 work/build.py      # raw + Termius 导出 + geo → work/records.json
python3 work/finalize.py   # 派生字段与初版 inventory.json/csv
python3 work/classify.py   # 用途/虚拟化/科研维度分类
python3 work/report.py     # inventory.md + 推荐 + 不可达 + 日志
python3 work/export_csv.py # 最终 inventory.csv
```

## 注意

- 数据包含主机名、IP、端口与服务名，属内部资料，勿上传云盘或第三方服务。
- 不含任何口令、私钥或数据库内容；采集全程只读，未改配置、未启停服务、未做压测、未创建虚机。
- 科研推荐全部标注“需人工确认”，生产节点只能在其富余资源内、经同意后使用。
