# 题目 19　SpMV / CSR

[课程报告 PDF · 12 页](report/SpMV-19.pdf) · [可编辑 Word](report/SpMV-19.docx) · [核心仓库 course/spmv](https://github.com/Tom837666/hpcg/tree/course/spmv) · [复现方法](HANDIN.md) · [实验日志](LOG.md) · [矩阵和许可](SOURCES.md)

同一个稀疏矩阵反复乘以向量时，选择什么样的 CPU 内核更合适？本项目在 i5-12400 上比较 OpenMP 线程分区、行内 AVX2 与跨行复用，以相同输入和线程数下的等行标量方法为基线。报告按课程模板编写，公开版省略个人身份信息。

## 从三个问题读结果

| 想核对什么 | 简要结论 | 证据 |
|---|---|---|
| 优化能覆盖多少输入 | 六线程下 12 个输入中 8 个中位数超过 1，5 个九轮都更快。等权几何平均为 1.260×，去掉网格后为 1.102× | [第 9 页，表 6 与图 6](report/SpMV-19.pdf#page=9) · [60 组对照及复测](results/coverage) |
| 门槛 1.15 和 16 怎么看 | 另用 69 个受控矩阵补测。失衡比 1.15 附近没有明显跳变。六线程、行长 15 时，单独启用 AVX2 的中位加速比为 1.216× | [第 10 页，表 7 与图 7](report/SpMV-19.pdf#page=10) · [阈值两侧的测量](results/coverage/sweep) |
| 已知调用次数时，何时值得扫描 | 网格只算一次时，免扫描相对原策略为 1.726×，相对等行标量为 0.984×。调用 50 次时，候选相对原策略在 40% 可复用组为 1.554×，在邮件图为 0.924× | [第 11 页，表 8 与图 8](report/SpMV-19.pdf#page=11) · [三批建表实验](results/reuse) |

第 4.9 节按原九轮统计，另列一次同机复测。第九轮和独立复测均使用 [070318d](https://github.com/Tom837666/hpcg/commit/070318d253d137bb5b9bb5247ebf8e3c31aa50e8)。第 4.10 和 4.11 节使用 [2879ce7](https://github.com/Tom837666/hpcg/tree/2879ce72d3466de75c8d1d34843151e174e59175/course-spmv)，保留主内核，独立计时。[第 12 页](report/SpMV-19.pdf#page=12) 汇总结论、局限、AI 使用和验证方法。可[按页查代码与原始记录](HANDIN.md)。

## 六线程的主要结果

每轮先求 20 个单次平均耗时的中位数，再计算同轮基线与自适应内核的时间之比。表中的区间是九轮比值的第 25 至第 75 百分位数。公开复测列只取课程分支 [070318d](https://github.com/Tom837666/hpcg/commit/070318d253d137bb5b9bb5247ebf8e3c31aa50e8) 的干净副本。

| 输入与基线 | 公开复测，基线 → 自适应 | 九轮中位加速比 | 四分位区间 | 快于基线 |
|---|---:|---:|---:|---:|
| 27 点网格，等行标量 | 5.9283 → 1.0837 ms | 5.470× | 4.920–5.549 | 9 / 9 |
| 27 点网格，HPCG 参考算子 | 6.5151 → 1.0837 ms | 5.649× | 4.793–5.865 | 9 / 9 |
| 邮件图，等行标量 | 0.3283 → 0.2257 ms | 1.414× | 1.368–1.455 | 9 / 9 |
| 经济矩阵，等行标量 | 0.5758 → 0.5869 ms | 0.981× | 0.962–1.006 | 3 / 9 |

- **网格**中有 245,756 行采用跨行向量化。公开复测中，建立计划约需 7.52 ms，使用同一计划两次才有累计收益。九轮回本点在第二至第四次调用之间。
- **邮件图**中，六线程的最重分区从 172,882 项降至 70,131 项。**经济矩阵**的两个方法都选择等行标量循环，没有观察到稳定收益。
- **长行与稀疏度**。行长集中时，平均每行 4、12、24 项的九轮中位加速比分别为 1.413×、1.285×、1.188×。还单独检验了极端长行的拆分与列访问顺序。
- 本实验只对比单个 SpMV 算子。HPCG 源码保持原样。有效带宽是按逻辑字节折算的算法指标，物理内存流量未直接测量。

![九轮测量中各矩阵相对等行标量的加速比与实际执行路径](results/coverage/coverage.svg)

## 从数据复核结论

在本仓库根目录用 Python 3.9 或更高版本执行以下命令。只读检查可离线运行，核验 9 轮、2,745 个配置、54,900 条计时、315 组校准、60 份执行计划，以及拆行、列置换和通用矩阵的结果。

~~~sh
python tools/verify_course.py
~~~

另行检查 6,100 条同机复测、7,776 条阈值补测和 19,350 段建表实验计时。每个实验使用自己的基线与统计口径。若本地还保留完整的核心分支，在上面命令后加 --core ../hpcg-course 可把数据与源码、输入和 Git 历史一起核验。

| 核查问题 | 证据 |
|---|---|
| 哪一轮更快，波动多大 | [九轮逐项比值](results/nine-runs.csv) · [原始计时目录](results) · [公开复测](results/release) |
| 哪项优化有效，建表何时回本 | [540 组测量和估算](results/report-metrics.csv) · [每线程负载及 SIMD 覆盖](results/release/plan.csv) |
| 如何解释网格的有效带宽 | [校准值](results/release/peaks.csv) · [按 16 行和 4 行分块复算系数访问次数](tools/panel_count.py) |
| 扩展实验能否独立验证 | [拆行、局部性和真实矩阵](results/extensions) · [SciPy 对照程序](tools/check_scipy.py) |
| 代码与数据的版本相符吗 | [公开副本测试记录](results/release/README.md) · [原始贡献与 PR](results/extensions/pull_requests.csv) · [文件校验清单](SHA256SUMS) |

## 仓库和提交记录

1. 上游是 [hpcg-benchmark/hpcg](https://github.com/hpcg-benchmark/hpcg)。对照版本固定为 114602d，保留 [上游许可](https://github.com/hpcg-benchmark/hpcg/blob/114602d458d1034faa52b71e4c15aba9b3a17698/LICENSE)。
2. 核心仓库是 [Tom837666/hpcg 的 course/spmv 分支](https://github.com/Tom837666/hpcg/tree/course/spmv)。代码在 [course-spmv](https://github.com/Tom837666/hpcg/tree/course/spmv/course-spmv) 中。分支包含开发仓库的全部合并节点与离线复现历史。仓库默认的 master 保留上游原版。
3. 本资料仓库保存匿名报告、原始数据、来源、版本和实验日志。开发期 [spmv-core](https://github.com/Tom837666/spmv-core) 另行保留 [6 条内部合并记录](https://github.com/Tom837666/spmv-core/pulls?q=is%3Apr+is%3Amerged)，可沿合并提交 070318d 的第二个父提交追溯。

## 上游贡献

[报告第 8 页，第 4.8 节](report/SpMV-19.pdf#page=8) 解释两项改动的原因和验证方法。表 5 列出首测耗时与两批配对加速比。

截至 2026-12-17，两份公开 PR 的内容与状态如下。链接指向各项目的上游审阅页面。

| 上游 | 内容与证据 | 状态 |
| --- | --- | --- |
| [HPCG #87](https://github.com/hpcg-benchmark/hpcg/pull/87) | 课程 fork 来源。单进程 SpMV 参考内核的串行与 OpenMP 回归测试、构建规则和[复测记录](upstream/SUBMISSION.md) | 已提交，尚未合并 |
| [PyData/Sparse #1071](https://github.com/pydata/sparse/pull/1071) | 扩展贡献。CSR 单向量优化、回归测试和基准。沿用课程的两张真实矩阵，[核对两批共 768 对计时](upstream/pydata-sparse/README.md) | 已提交，尚未合并 |

[本地演练](pr-lab/README.md)、六次内部合并和上游 PR 分开记录。AI 使用及实际分工见报告第六节和 [LOG.md](LOG.md)。

## 早期材料

[早期报告](SpMV项目报告.pdf)、[幻灯片](SpMV答辩.pptx)、[演示 PDF](SpMV答辩放映版.pdf)、[七轮离线页面](index.html)、[计划](PLAN.md) 和 [演练资料](pr-lab) 记录开发过程。旧文档中的私有设置、现场演示和七轮结果反映当时状态。课程提交采用上方的 [12 页报告](report/SpMV-19.pdf)，包含九轮主实验及独立补测，不安排答辩。
