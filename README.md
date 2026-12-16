# 多核 CPU 上的稀疏矩阵向量乘法优化

## 阅读与答辩

| 文件 | 内容 |
|---|---|
| [下午计划与评分核对](PLAN.md) | 按第 8 讲第 67–70 页核对证据，预留复讲和提交时间 |
| [项目报告](SpMV项目报告.pdf) | 方法、双轮测量、估算回本次数、经验 Roofline、失败样本与局限 |
| [答辩幻灯片](SpMV答辩.pptx) | 8 页，可编辑图表、数据表和讲稿，以主测为口径 |
| [复讲问题与演示顺序](DEFENSE.md) | 5 分钟展示、公式和答辩自测 |
| [两轮实验与设计记录](LOG.md) | 算法选择、基线差异、输入校验、复测波动与提交状态 |
| [来源与许可](SOURCES.md) | 矩阵版本、作者、原始下载、SHA-256 和引用 |
| [上游候选补丁](upstream/README.md) | 60 行单元测试，含本地验证、故障注入和英文说明 |

核心仓库名为 spmv-core。两个仓库可放在相邻目录。优先阅读核心仓库 README，使用 python run.py --quick 做离线演示。正式复现用 python run.py --hpcg，需支持 AVX2、FMA 的 CPU 与支持 OpenMP 的 g++。以同线程等行 CSR 为主基线，HPCG 只用于 27 点模板。项目从零开发，保留独立的 Git 历史。

## 实验档案

| 运行 | 原始计时 | 汇总 | 校准 | 版本 |
|---|---|---|---|---|
| 主测 | [raw.csv](results/main/raw.csv) | [summary.csv](results/main/summary.csv) | [peaks.csv](results/main/peaks.csv) | [environment.json](results/main/environment.json) |
| 复测 | [raw.csv](results/repeat/raw.csv) | [summary.csv](results/repeat/summary.csv) | [peaks.csv](results/repeat/peaks.csv) | [environment.json](results/repeat/environment.json) |

每轮 305 个配置、6100 条计时。每条计时是连续三次内核运行的均值。两个目录都保留原始校准和正确性日志。下载验证日志只将本地工作目录缩写为 data，输入哈希和性能数据不变。复测使用同一版本的代码，重新编译和校准。

在资料仓库运行以下命令即可重新生成汇总和 PDF。建议在副本中运行，以免覆盖归档输出。报告脚本使用 ReportLab 和 Windows 微软雅黑字体，其他系统通过环境变量 FONT_CN 和 FONT_BD 指定支持中文的常规、粗体 TrueType 字体文件。

~~~sh
python ../spmv-core/scripts/summarize.py results/main
python ../spmv-core/scripts/summarize.py results/repeat
python report.py
~~~

## 提交范围

两个私有仓库用来保存课程材料，需按课程入口确定教师访问方式。第 69 页另要求上游 fork 和实际 PR；本项目的独立代码、性能对照、候选测试补丁都不能替代真实 PR。第 68 页的额外 10% 以合并及实际 review 记录为准。不要在未发生时填写链接或加分。单人系数为 1.0，参与记录须与真实工作一致。
