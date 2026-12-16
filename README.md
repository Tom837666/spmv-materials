# 多核 CPU 上的稀疏矩阵向量乘法优化

[提交清单](HANDIN.md) · [核心仓库的离线复现分支](https://github.com/Tom837666/spmv-core/tree/course/hpcg) · [项目报告](SpMV项目报告.pdf) · [答辩 PPT](SpMV答辩.pptx) · [HPCG 上游 PR #87](https://github.com/hpcg-benchmark/hpcg/pull/87)

本项目研究双精度 CSR 的负载均衡、OpenMP 并行和 AVX2 向量化。主测使用同一台 i5-12400、同一输入和相同线程数。加速比取该轮等行标量耗时中位数除以自适应耗时中位数。热态内核时间与预处理成本分开报告。

| 六线程主测 | 等行标量 | 自适应 | 加速比 | 观察 |
|---|---:|---:|---:|---|
| 64³ 网格 | 9.258 ms | 2.553 ms | 3.627× | 跨行复用覆盖约 93.75% 的行。主测计入建表后预计第 4 次调用开始获益 |
| 邮件图 | 2.219 ms | 1.288 ms | 1.722× | 重分区使最重分区从 172,882 项降到 70,131 项 |
| 宏观经济模型 | 2.825 ms | 3.344 ms | 0.845× | 两组执行相同的等行标量路径。五轮补测中仅两轮更快 |

网格另以六线程 HPCG 的 ComputeSPMV_ref 为分子，主测得到 3.386 倍。该对照限于一个算子。完整应用的速度与比赛成绩不在测量范围内。

## 先打开这些文件

| 用途 | 入口 |
|---|---|
| 按课件逐项验收 | [提交清单、Git 地址与运行命令](HANDIN.md) · [原下午计划与权重](PLAN.md) |
| 看背景、原理、实验与结论 | [九页报告](SpMV项目报告.pdf)，第 6 页对照不同稀疏度下的有效带宽，第 9 页为五轮复现附录 |
| 讲五分钟 | [八页可编辑幻灯片](SpMV答辩.pptx) · [放映版 PDF](SpMV答辩放映版.pdf) · [两页讲稿与问答](答辩手卡.pdf) · [演示顺序和推导](DEFENSE.md) |
| 核对输入与过程 | [矩阵来源、许可和版本](SOURCES.md) · [设计记录、实验日志与工具使用](LOG.md) |
| 核对公开贡献 | [上游提交与复测](upstream/SUBMISSION.md) · [测试原理与故障注入](upstream/README.md) · [本地十次演练](pr-lab/README.md) |

**离线交互页**。克隆后用浏览器打开 [index.html](index.html)。GitHub 的文件页显示 HTML 源码。图表数据已内嵌，可直接切换 12 种矩阵、5 档线程和 7 轮实验。拖动调用次数，查看一次建表能否回本。点击不同轮次可核对带宽、分区、完整四分位区间和原始记录链接。

## 不用编译也能核对

在资料仓库根目录执行以下只读命令。Python 3.9 及以上即可，无需网络和第三方包。

~~~sh
python tools/verify_submission.py
python tools/build_view.py --check
~~~

第一条命令从 42,700 条原始计时、245 组校准和 60 组计划重新核算各项汇总。第二条确认网页与数据一致。要运行内核，按 [HANDIN.md](HANDIN.md) 克隆私有核心分支。两个仓库并排放置后，Windows 可双击“现场演示.cmd”，其他系统可运行 python tools/demo.py。新测量写入 demo-runs，保留归档。

## 实验档案

| 运行 | 原始计时 | 汇总 | 校准 | 环境 |
|---|---|---|---|---|
| 主测 | [raw.csv](results/main/raw.csv) | [summary.csv](results/main/summary.csv) | [peaks.csv](results/main/peaks.csv) | [environment.json](results/main/environment.json) |
| 复测 | [raw.csv](results/repeat/raw.csv) | [summary.csv](results/repeat/summary.csv) | [peaks.csv](results/repeat/peaks.csv) | [environment.json](results/repeat/environment.json) |
| 补测 01–05 | [各轮记录](results/replication/README.md) | [60 组对照](results/replication/summary.csv) | [各轮校准](results/replication/README.md) | [运行环境列表](results/replication/README.md) |

原主测和复测使用 [c3a1ea3](https://github.com/Tom837666/spmv-core/tree/c3a1ea3638d89952a5e263599b0b10e7a8275540)。五次补测使用 [1fa1c11](https://github.com/Tom837666/spmv-core/tree/1fa1c11369265df70adebc51f00e50954a267f33)，生成矩阵、内核、计时、校准和测试代码相同。[分区与行覆盖](results/replication/plan.csv) 单独记录。每轮 305 个配置、6,100 个计时样本，每个样本取连续三次调用的单次均值。原两轮输入日志将本地目录缩写为 data，哈希和计时未改动。

## 重新生成派生文件

请在副本中操作，以下命令会写入对应的汇总表、网页、报告和手卡。两份文字 PDF 使用 ReportLab 和 Windows 微软雅黑。其他系统可通过环境变量 FONT_CN 与 FONT_BD 指定中文常规、粗体 TrueType 字体路径。课程报告和手卡均内嵌字体，放映版由答辩 PPT 的八页渲染结果生成。

~~~sh
python tools/verify_submission.py --write-summary
python tools/build_view.py
python report.py
python tools/handout.py
~~~

每轮原始汇总由核心仓库的 scripts/summarize.py 生成。在离线分支中，脚本位于 course-spmv/scripts。若要重算某一轮，可把含 raw.csv、environment.json、calibration.csv 的目录复制到新位置，将新目录作为脚本参数。

## 仓库和审查边界

两个课设仓库均为私有。[公开 fork](https://github.com/Tom837666/hpcg) 上的 [PR #87](https://github.com/hpcg-benchmark/hpcg/pull/87) 只增加参考算子的测试和 Makefile。私有核心仓库的 course/hpcg 分支保留公开测试提交及独立优化工程的两条 Git 历史。GitHub 上的 fork 标识属于公开仓库。验收前需确认教师可访问两个私有链接，并认可这种安排。

合并加分取决于上游正式合并与审查记录。本地演练含 8 次合入和 2 次关闭，均可[离线回放](pr-lab/index.html)。个人贡献和 Codex 辅助范围见 [LOG.md](LOG.md)。

如需后续同步，tools/publish_pair.py 只用于两个私有仓库的 main 分支，执行前会核对 GitHub 账号、远程地址和可见性。此步骤不属于答辩或复现实验，无需重复上传。
