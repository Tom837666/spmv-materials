# PyData/Sparse 的 CSR 单向量乘法

[上游 PR #1071](https://github.com/pydata/sparse/pull/1071) · [三个文件的改动](https://github.com/pydata/sparse/pull/1071/files) · [提交时的计时汇总](initial/summary.csv) · [独立复测汇总](repeat/summary.csv) · [课程报告第 8 页，第 4.8 节与表 5](../../report/SpMV-19.pdf#page=8)

这项贡献把课程中的 CSR 行点积用于 PyData/Sparse 的 Numba 后端。输入取自课程核心仓库的[原始矩阵](https://github.com/Tom837666/hpcg/blob/course/spmv/course-spmv/MATRICES.md)，向量沿用[同一生成公式](https://github.com/Tom837666/hpcg/blob/course/spmv/course-spmv/src/bench.cpp)。本页只比较该 Python 库的两个版本。课程 C++ 内核的九轮主实验见[独立汇总](../../results/nine-runs.csv)。

## 改动与边界

原版把向量作为单列矩阵传给 CSR 内核。每处理一个非零元，内核都进入只执行一次的列循环，并更新输出数组。新路径在列数为 1 时使用内核已有的结果类型累加器，保留行内存储顺序，每行写回一次，空行写零。零列和多列沿用原循环。补丁没有改变数据格式、线程数、浮点重排选项或公开接口。

[基线 e85be1e](https://github.com/pydata/sparse/commit/e85be1eec50d8e3dd0653c71a3b9a09ebfcc23da) 与 [PR 提交 a998ae6](https://github.com/Tom837666/sparse/commit/a998ae64d8d64e5778433a2f480d01de5832fce5) 相差 3 个文件。内核新增 10 行，测试和基准新增 39 行。提交时间为北京时间 2026-12-17 13:23:40。截至 2026-12-17，这项 PR 已提交，尚未合并。可通过 [GitHub 审阅记录](https://github.com/pydata/sparse/pull/1071) 核对后续状态。

## 测量结果

每个单元格为 48 个配对时间比的中位数，括号中为第 25 和第 75 百分位数。比值等于同一对中原版耗时除以改版耗时，大于 1 表示改版更快。最后一列分别给出两批中改版更快的对数，每批最多 48 对。

| 矩阵 | 存储项 | 右操作数 | 提交时 | 独立复测 | 更快对数 |
| --- | ---: | --- | ---: | ---: | ---: |
| 随机方阵 | 1,000 | 向量 | 1.01×（0.96–1.04） | 1.02×（0.92–1.14） | 29 / 27 |
| 随机方阵 | 1,000 | 单列 | 1.01×（0.99–1.05） | 1.03×（0.92–1.10） | 34 / 28 |
| 随机方阵 | 1,000 | 八列 | 1.00×（0.94–1.02） | 1.01×（0.93–1.15） | 23 / 26 |
| 随机方阵 | 10,000 | 向量 | 1.21×（1.13–1.25） | 1.20×（1.06–1.36） | 43 / 39 |
| 随机方阵 | 10,000 | 单列 | 1.22×（1.17–1.26） | 1.19×（1.03–1.29） | 42 / 36 |
| 随机方阵 | 10,000 | 八列 | 0.98×（0.94–1.05） | 0.95×（0.87–1.11） | 19 / 20 |
| email-EuAll | 420,045 | 向量 | 1.25×（0.96–1.50） | 1.21×（1.05–1.52） | 34 / 40 |
| mac_econ_fwd500 | 1,273,389 | 向量 | 1.27×（1.09–1.36） | 1.31×（1.11–1.41） | 39 / 41 |

两批真实矩阵都出现了收益，邮件图首批的区间跨过 1。只有 1,000 个存储项时，公开接口调用和其他固定开销占比更高，未观察到稳定收益。八列对照没有稳定提速，第二批 10,000 项时的中位数低于 1。计算环境和后台负载会影响耗时，不能把中位数理解成每次调用的保证。

### 测量口径

- Intel Core i5-12400，Windows 10 x64 19045，CPython 3.13.9，NumPy 2.3.5，Numba 0.62.1，llvmlite 0.45.1，SciPy 1.16.3。两批使用同一台主机。第二批重新获取上游提交，用新建的隔离环境安装依赖。
- 两个内核在同一进程内轮流使用相同的输入和上层代码。脚本在计时区间外切换内核工厂，核对两个源文件及两份矩阵的 SHA-256，并检查实际的 JIT 编译签名。计时范围为公开接口 `A @ b`，包括结果创建。读取、输入生成、JIT 预热和正确性核对在计时区间外。
- 每批启动 3 个独立进程。每个用例两版各预热 5 次，使用改版 10 次调用估算一组约 8 ms 的循环数，两个版本共用该循环数。各进程测 16 对，按对交换先后，8 对原版先跑、8 对改版先跑。每批 8 个用例、384 对计时。
- 首批为 PR 正文数据。每批的三个 `run-*.csv` 保存原始纳秒总耗时、调用次数、执行顺序和最大绝对差。汇总文件的 `base_us`、`pr_us` 为各版本每次调用耗时的中位数，`ratio_medians` 为两者之比。表格和报告使用先配对再求中位数的 `paired_median`。分位数采用线性插值。
- 随机方阵来自 `sparse.random`，固定种子 42，形状 1,000 × 1,000，存储密度 0.001 和 0.01。真实矩阵用 SciPy 读为 CSR，向量为 `x[j] = ((37*j + 17) % 1031 - 515) / 517.0`。两批的全部双精度计时输入上，原版与改版的输出逐字节一致，对照 SciPy CSR 的最大绝对差为 0。

## 正确性与限制

在本地以默认 Numba 后端执行 `python -m pytest -o addopts= -q --pyargs sparse --doctest-modules`。测试环境使用 pytest 9.2.0，另装 Dask 2025.11.0、scikit-learn 1.7.2 等依赖，关闭第三方插件自动加载。

| 版本 | 通过 | 跳过 | 预期失败 | 标为预期失败但通过 | 非预期失败 |
| --- | ---: | ---: | ---: | ---: | ---: |
| 原版 | 7,781 | 15 | 95 | 59 | 0 |
| 改版 | 7,787 | 15 | 100 | 54 | 0 |

六个新增测试均通过。两版各有两条 `test_check_zero_fill_value` 运行时警告，涉及无效除法和 NaN 传播。开启 `NUMBA_BOUNDSCHECK=1`，运行点积测试及六个新增基准，两次均有 548 项通过、1 项既有预期失败。项目的提交前检查已通过。基准作为测试在本地执行，表中的加速比由配对计时脚本测得。

两次完整运行中，7 个既有测试在预期失败与通过之间变化，均为 `test_reductions_float16` 的求和或均值。以 `-m xfail` 单独收集 156 个带标记用例，在导入测试后端后分别把 Python random、NumPy 旧式随机函数和 `sparse.numba_backend._utils.default_rng` 的状态固定到相同种子。种子 42 下两版均为 96 个预期失败、58 个标记后通过，种子 20261217 下均为 95 和 59。另有两个标记条件未生效的用例均通过。两种固定输入下，新旧版本按用例名逐项相同。[逐项记录](marked-tests.csv) 使用 pytest 符号，`x` 表示预期失败，`X` 表示标记后通过，`.` 表示正常通过。

[额外的逐字节对照](equivalence.py)覆盖 19 组类型组合、4 组浮点抵消和 4 组空输入，每组检查向量、单列矩阵和转置乘法。81 次新旧结果的形状、类型和字节全部一致。另与 NumPy 稠密运算比较时，极大 uint64 系数与 int64 向量混算的一组输入在三种形式下都存在差异，原版也存在这一现象。此补丁保留既有算术行为。上述双精度计时用例不涉及这组整数。

### 兼容性复核

用同一提交 a998ae6 在两个额外的 Windows x64 环境运行点积测试、六个新增基准和逐字节对照。两组都使用 Numba 0.65.1、llvmlite 0.47.0、SciPy 1.17.1、pytest 9.1.0 和 pytest-codspeed 5.0.3，设置 `NUMBA_BOUNDSCHECK=1`。这两组是本地兼容性检查，未纳入表 5 的计时统计。

| Python | NumPy | 点积测试与基准 | 新旧版本对照 |
| --- | --- | --- | --- |
| 3.13.14 | 2.4.6 | 548 通过，1 项既有预期失败 | 81 / 81 |
| 3.11.15 | 1.26.4 | 548 通过，1 项既有预期失败 | 81 / 81 |

## 如何复核

在资料仓库根目录运行下列命令。重算归档只用 Python 标准库。完整课程核验还会核对两批汇总和文件哈希。

~~~sh
python -B upstream/pydata-sparse/summarize.py upstream/pydata-sparse/initial
python -B upstream/pydata-sparse/summarize.py upstream/pydata-sparse/repeat
python -B tools/verify_course.py
~~~

重新计时需要 Python 3.13、Git 和联网安装依赖。先按[复现说明](../../HANDIN.md)获取同级目录 `hpcg-course` 和 `spmv-materials`。以下 PowerShell 命令从两者的父目录运行，在新的目录中安装并写入结果。

~~~powershell
$evidence = (Resolve-Path './spmv-materials/upstream/pydata-sparse').Path
$inputs = (Resolve-Path './hpcg-course/course-spmv/inputs').Path
New-Item -ItemType Directory -Path './sparse-check' -ErrorAction Stop | Out-Null
Set-Location -LiteralPath './sparse-check'
git init -q sparse-base
git -C sparse-base fetch --depth=1 https://github.com/pydata/sparse.git e85be1eec50d8e3dd0653c71a3b9a09ebfcc23da
git -C sparse-base switch --detach FETCH_HEAD
git init -q sparse-pr
git -C sparse-pr fetch --depth=1 https://github.com/pydata/sparse.git a998ae64d8d64e5778433a2f480d01de5832fce5
git -C sparse-pr switch --detach FETCH_HEAD
python -m venv .venv
$py = (Resolve-Path './.venv/Scripts/python.exe').Path
& $py -m pip install numpy==2.3.5 scipy==1.16.3 numba==0.62.1 llvmlite==0.45.1 pytest==9.2.0 pytest-codspeed==5.1.0 -e ./sparse-pr
$env:MKL_NUM_THREADS = '1'
$env:OPENBLAS_NUM_THREADS = '1'
$env:NUMBA_NUM_THREADS = '2'
$env:PYTHONHASHSEED = '0'
New-Item -ItemType Directory -Path './measurements' | Out-Null
foreach ($i in 1..3) {
    & $py -B "$evidence/compare.py" --base sparse-base --inputs $inputs --run $i --output "./measurements/run-$i.csv"
    if ($LASTEXITCODE) { throw 'Measurement failed' }
}
& $py -B "$evidence/summarize.py" ./measurements
& $py -B "$evidence/equivalence.py" --base sparse-base
Set-Location -LiteralPath './sparse-pr'
$env:NUMBA_BOUNDSCHECK = '1'
& $py -B -m pytest -o addopts= -q sparse/numba_backend/tests/test_dot.py benchmarks/test_csr_dense_matmul.py
~~~

本地完整 Numba 测试另有 Dask、scikit-learn 等可选依赖。上游提供了 [Pixi 测试命令](https://github.com/pydata/sparse/blob/e85be1eec50d8e3dd0653c71a3b9a09ebfcc23da/pixi.toml) 和[贡献说明](https://github.com/pydata/sparse/blob/e85be1eec50d8e3dd0653c71a3b9a09ebfcc23da/docs/contributing.md)。本次未测冷启动和其他后端。OpenAI Codex 按项目要求生成补丁、提交 PR、运行本地验证并整理记录。
