# 复现与核验

[返回概要](README.md) · [九页公开报告](report/SpMV-19.pdf) · [上游](https://github.com/hpcg-benchmark/hpcg) · [核心分支](https://github.com/Tom837666/hpcg/tree/course/spmv) · [HPCG #87](https://github.com/hpcg-benchmark/hpcg/pull/87) · [PyData/Sparse #1071](https://github.com/pydata/sparse/pull/1071)

## 1　获取两个项目仓库

请显式选取 course/spmv 分支。默认 master 保存原始 HPCG。使用完整 Git 克隆可以核对课程分支与六次内部合并的父子关系。

~~~sh
git clone --single-branch -b course/spmv https://github.com/Tom837666/hpcg.git hpcg-course
git clone --single-branch -b main https://github.com/Tom837666/spmv-materials.git spmv-materials
cd spmv-materials
python tools/verify_course.py --core ../hpcg-course
~~~

核验只用 Python 标准库和 Git。省略 --core 可以仅检查资料仓库。核验会重算 9 轮 54,900 个计时样本、315 组校准和扩展实验，另行复核第 4.8 节的两批 768 对计时，并比对文件哈希。加上 --core 还会确认原版 src、输入 SHA-256、6 条合并提交与课程代码。新实验请另写目录，不覆盖归档。

## 2　运行课程代码

先把支持 OpenMP 的 g++、Python 3.9+ 和 Git 加到 PATH。需要支持 AVX2 与 FMA 的 x86-64 CPU。测试环境为 6 核 12 线程、16 GiB、Windows 10 19045、MSYS2 UCRT64 GCC 16.2.0、Python 3.13.9。Linux 可将 python 改为 python3。

~~~sh
cd ../hpcg-course
git rev-parse HEAD
python course-spmv/run.py --quick --hpcg
python course-spmv/check.py
python course-spmv/run.py --hpcg
~~~

- 预期版本为 [070318d](https://github.com/Tom837666/hpcg/commit/070318d253d137bb5b9bb5247ebf8e3c31aa50e8)。快速计时覆盖 102 个配置和 306 个样本，适合检查安装与正确性。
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
| 正确性和 AI 使用 | [项目日志](LOG.md) · [上游记录](upstream/SUBMISSION.md) | [复测说明](results/release/README.md) · [开发分支 PR](results/extensions/pull_requests.csv) |

七轮归档仍可用 python tools/verify_submission.py 检查。它和旧演示工具固定使用历史版本，当前正式核验入口是 tools/verify_course.py。
