# 复现与核验

[返回概要](README.md) · [12 页公开报告](report/SpMV-19.pdf) · [可编辑 Word](report/SpMV-19.docx) · [上游](https://github.com/hpcg-benchmark/hpcg) · [核心分支](https://github.com/Tom837666/hpcg/tree/course/spmv) · [HPCG #87](https://github.com/hpcg-benchmark/hpcg/pull/87) · [PyData/Sparse #1071](https://github.com/pydata/sparse/pull/1071)

## 1　获取两个项目仓库

请显式选取 course/spmv 分支。默认 master 保存原始 HPCG。使用完整 Git 克隆可以核对课程分支与六次内部合并的父子关系。

~~~sh
git clone --single-branch -b course/spmv https://github.com/Tom837666/hpcg.git hpcg-course
git clone --single-branch -b main https://github.com/Tom837666/spmv-materials.git spmv-materials
cd spmv-materials
python tools/verify_course.py --core ../hpcg-course
~~~

核验只用 Python 标准库和 Git。省略 --core 可以仅检查资料仓库。核验会重算 9 轮 54,900 个计时样本、315 组校准和扩展实验，另行复核第 4.8 节的两批 768 对计时，并比对文件哈希。加上 --core 还会确认原版 src、输入 SHA-256、6 条合并提交与课程代码。新实验请另写目录，不覆盖归档。

| 数据集 | Git 版本 | 作用与边界 |
|---|---|---|
| [主报告](report/SpMV-19.pdf)及[九轮数据](results/nine-runs.csv) | 第九轮 [070318d](https://github.com/Tom837666/hpcg/commit/070318d253d137bb5b9bb5247ebf8e3c31aa50e8) | 同线程、同输入、同轮次的算子比较。预处理单独报告 |
| [全量分布与一次干净克隆复测](results/coverage) | 070318d | 按 60 个组合复核收益。另测 6,100 条，未并进原九轮 |
| [已知复用次数的建表实验](results/reuse) | [2879ce7](https://github.com/Tom837666/hpcg/commit/2879ce72d3466de75c8d1d34843151e174e59175) | 三批各 6,450 段，计入建表。候选规则在独立程序内比较 |
| [失衡比与行长对照](results/coverage/sweep) | 2879ce7 原有自选矩阵程序 | 69 份生成输入，7,776 条计时。切换点附近单独验证 |

完整分支保留 070318d 的两个父提交，随后增加环境检查和独立建表实验。核验脚本只接受表中两个登记版本。使用 070318d 时可以核对主报告的完整代码与所有归档数据。使用 2879ce7 还会比对新实验源码的 SHA-256 和相对原版的变更文件集合。

## 2　运行课程代码

先把支持 OpenMP 的 g++、Python 3.9+ 和 Git 加到 PATH。需要支持 AVX2 与 FMA 的 x86-64 CPU。测试环境为 6 核 12 线程、16 GiB、Windows 10 19045、MSYS2 UCRT64 GCC 16.2.0、Python 3.13.9。Linux 可将 python 改为 python3。

~~~sh
cd ../hpcg-course
git rev-parse HEAD
python course-spmv/preflight.py
python course-spmv/run.py --quick --hpcg
python course-spmv/check.py
python course-spmv/run.py --hpcg
~~~

- 当前课程分支的预期版本为 2879ce7。preflight.py 检查指令集、线程数、上游源码和矩阵哈希。若单独检出原报告版本 070318d，跳过这条新增命令。快速计时覆盖 102 个配置和 306 个样本。
- check.py 已含快速计时，并检查 60 个执行计划、两份真实矩阵、128 组对称输入、3,690 组拆行计算、局部性与 18 项 Python 测试。若时间有限，可直接运行该命令，略过单独快测。
- 正式实验按 1、2、4、6、12 线程依次执行。每配置先预热 3 次并逐行核验，再计时 20 组，每组连算 3 次。305 个配置应生成 6,100 条计时及 35 组校准。结果在 course-spmv/runs 下的独立目录。请保持机器空闲，避免同一时间启动多个计时进程。
- 原始输入和源文件已随仓库提供，无需运行时联网。HPCG 只在 64³ 网格参与对照。改动根目录 src 后，脚本会拒绝对照。自适应计划仅在矩阵结构、数值、线程数不变时复用。
- 正式结果的绝对值受频率、调度和缓存状态影响。复跑应核对输入、结构、精度与趋势，逐点完全相同的耗时不作为判断依据。

## 3　独立核对两份真实矩阵

以下是可选检查，需要已安装 NumPy 和 SciPy。其余归档核验不依赖这些库。

~~~sh
cd ../spmv-materials
python tools/check_scipy.py ../hpcg-course
python tools/panel_count.py
python tools/report_metrics.py
python tools/aggregate_runs.py
~~~

SciPy 从原始 Matrix Market 文件重新构造 CSR，用同一个确定性向量计算，逐行对照自选输入实验保存的向量。图 4 的系数和列号访问次数来自对分区切点和边界的独立计数。两份派生 CSV 只有显式使用 --write 才会重建。

## 4　定位证据

| 报告位置 | 计算入口 | 数据 |
|---|---|---|
| 图 1 与方法 | [C++ 内核](https://github.com/Tom837666/hpcg/blob/course/spmv/course-spmv/src/kernels.hpp) | [分区信息](results/release/plan.csv) |
| 表 1 与图 2 | [逐轮求比](tools/aggregate_runs.py) | [公开原始时间](results/release/raw.csv) · [九轮分位数](results/nine-runs.csv) |
| 表 2 与图 3 | [核算消融与线程扩展](tools/report_metrics.py) | [540 行明细](results/report-metrics.csv) |
| 表 3 与图 4 | [跨行访存估计](tools/panel_count.py) | [吞吐与有效带宽](results/release/summary.csv) · [校准原始值](results/release/calibration.csv) |
| 表 4 与图 5 | [扩展实验核验](tools/verify_extensions.py) | [超长行](results/extensions/split-integration) · [局部性](results/extensions/locality) |
| [第 8 页，第 4.8 节与表 5](report/SpMV-19.pdf#page=8) | [HPCG 故障注入](upstream/validation.log) · [单向量补丁与复测步骤](upstream/pydata-sparse/README.md) | [PR 计时](upstream/pydata-sparse/initial) · [新环境复测](upstream/pydata-sparse/repeat) |
| [第 9 页，第 4.9 节，表 6 与图 6](report/SpMV-19.pdf#page=9) | [按输入与线程统计](tools/coverage.py) | [60 组明细](results/coverage/by-input.csv) · [线程汇总](results/coverage/by-threads.csv) · [同机复测](results/coverage/recheck/raw.csv) |
| [第 10 页，第 4.10 节，表 7 与图 7](report/SpMV-19.pdf#page=10) | [生成矩阵与核对计时](tools/boundary_inputs.py) | [69 个输入](results/coverage/sweep/inputs.csv) · [7,776 条计时](results/coverage/sweep/raw.csv) · [36 个测点](results/coverage/sweep/summary.csv) |
| [第 11 页，第 4.11 节，表 8 与图 8](report/SpMV-19.pdf#page=11) | [核算建表与 N 次乘法的总耗时比](tools/reuse_tables.py) | [三批原始数据](results/reuse) · [逐批统计](results/reuse/per-batch.csv) · [33 个条件](results/reuse/by-coverage.csv) |
| [第 12 页，结论、正确性和 AI 使用](report/SpMV-19.pdf#page=12) | [项目日志](LOG.md) · [上游记录](upstream/SUBMISSION.md) | [复测说明](results/release/README.md) · [开发分支 PR](results/extensions/pull_requests.csv) · [资料核验测试](tools/test_evidence.py) |

第 9 页的热态加速比不含建表。第 10 页在同一输入上分别测单项优化。第 11 页从建表开始直接计时，表 8 和图 8 的分子均为原策略耗时。图 8 右侧把原策略重复计时作对照，便于判断小幅差异能否归因于算法。第 4 页按建表和热态耗时估算的回本次数与此分开解释。

七轮归档仍可用 python tools/verify_submission.py 检查。它和旧演示工具固定使用历史版本，当前正式核验入口是 tools/verify_course.py。

## 5　复跑独立扩展

在当前核心仓库根目录执行前两条命令可测试统计与测量路径。第三条重算归档首批，后两批分别将路径换为 results/reuse/repeat2 和 results/reuse/repeat3。第四条生成一套全新测量。未指定 --cpus 时使用系统调度。选择绑核时先查本机拓扑，详见[完整实验协议](https://github.com/Tom837666/hpcg/tree/course/spmv/course-spmv/studies/reuse)。

~~~sh
python course-spmv/studies/reuse/test_study.py
python course-spmv/studies/reuse/study.py --quick
python course-spmv/studies/reuse/study.py --verify ../spmv-materials/results/reuse
python course-spmv/studies/reuse/study.py --full
~~~

在资料仓库中，python tools/coverage.py 单独重建覆盖表并与存档对照。python tools/reuse_tables.py 通过另一套程序核对三批共 387 个配对结果及 33 行汇总。python tools/boundary_inputs.py --regenerate-inputs 在内存中重新生成全部 69 个受控输入，逐个比对归档摘要。python tools/test_evidence.py 可检验异常计时和统计错误能否被识别。以上检查均不修改归档，不需要另装数值或绘图库。
