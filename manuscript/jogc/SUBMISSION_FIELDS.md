# SNAPP 投稿表单：逐字段填写内容

Journal of Grid Computing · 稿号 10723 · https://submission.nature.com/new-submission/10723/3

---

## 1. Affiliated institutions（先加机构，再在作者里选）

| 字段 | 填写 |
|---|---|
| Institution name | `Fujian Chuanzheng Communications College` |
| Institution country or territory | `China` |
| Institution city | `Fuzhou` |
| Institution details (optional) | 留空（不确定院系时不要编，留空不影响送审） |

点 **Add institution information**，然后在作者卡的 **Primary affiliation** 里选中它。
**Other affiliation** 留空（系统不允许与 primary 相同）。

## 2. Authors' information

| 字段 | 填写 |
|---|---|
| Given names | `Kaixiang` |
| Family name | `Nie` |
| Email | `me@niekaixiang.com` |
| Primary affiliation | Fujian Chuanzheng Communications College |

## 3. Corresponding authors

选 `Nie <me@niekaixiang.com>`。

## 4. Author Contributions Statement（单选一位作者）

推荐这一版（简洁，符合 SNAPP 示例的缩写写法）：

```
K.N. conceived the study, designed the methodology, built the testbeds, implemented the
controllers and the measurement tooling, ran all experiments, analysed the data, and wrote
the manuscript. The author read and approved the final manuscript.
```

若要 CRediT 角色式（也接受）：

```
K.N.: Conceptualization, Methodology, Software, Validation, Formal analysis, Investigation,
Data curation, Writing - original draft, Writing - review and editing, Visualization.
```

---

## 5. 后续 Declarations 页（逐项粘贴）

**Competing interests**
```
The author declares no competing interests.
```

**Funding**
```
Not applicable. This work received no external funding.
```

**Data availability**
```
All code, raw traces and analysis scripts are released in the paper repository
(github.com/3257085208/Paper) under artifacts/: experiment drivers and analysis scripts,
raw JSONL and per-request probe files, figure-generation scripts, and REPRODUCTION.md.
Production telemetry was collected read-only on infrastructure we operate, anonymized
(HMAC'd identifiers), and is released only in aggregate form.
```

**Code availability**
```
The same repository holds every experiment driver and analysis script that produced the
reported results, including the executable counterexample checks for the formal statements
of Appendix A.
```

**Ethics approval**
```
Not applicable. The study involved no human participants and no animals. The production
telemetry was collected read-only on infrastructure operated by the author, with
pseudonymized identifiers, and is reported only in aggregate form.
```

**Consent to participate / Consent for publication**
```
Not applicable.
```

**Use of AI-assisted tools**（若界面有此栏）
```
AI assistants were used for language editing, code review and manuscript organization.
All experiment design and execution, data verification and scientific claims are the
author's own; every reported number was checked against the archived raw logs.
```

---

## 6. Title / Abstract / Keywords（Review 页会用到）

**Title**
```
Observation-Calibrated Safe Capacity for Oversubscribed Cloud Hosts
```

**Keywords**
```
Cloud resource management; Oversubscription; Admission control; Censored demand;
Tail latency; Virtualization
```

**Abstract**：见 `00_frontmatter.md` 的 Abstract 段（232 词），整段复制。

---

## 7. 检查点

- 机构名与稿件标题页必须一字不差：Fujian Chuanzheng Communications College / Fuzhou, Fujian, China
- 邮箱用的是个人邮箱；SNAPP 写的是 "institutional email if you have one"，有校邮可用校邮，没有就保持现状
- ORCID 若在本页或后续页面出现，填 16 位数字（没有可现场注册）
