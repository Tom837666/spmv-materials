# HPCG 上游测试补丁

**当前状态为本地候选，尚未在上游创建 PR。** 补丁只新增测试文件。课程里的 CSR 性能优化和跑分属于独立实验，提交这份补丁时应明确它的测试范围。

| 文件 | 用途 |
| --- | --- |
| [hpcg-spmv-test.patch](hpcg-spmv-test.patch) | 用 `git diff --cached` 导出的两个新增文件 |
| [PR.md](PR.md) | 供审阅的英文 PR 标题、说明和复测命令 |
| [validation.log](validation.log) | 在干净源码副本应用补丁、编译、执行和反例验证的记录 |

## 为什么能发现错误

基于 [HPCG 114602d](https://github.com/hpcg-benchmark/hpcg/tree/114602d458d1034faa52b71e4c15aba9b3a17698)。测试调用上游的 `GenerateProblem_ref`、`SetupHalo_ref` 与 `ComputeSPMV_ref`，用单进程的 3 × 4 × 5 网格覆盖全部 60 行。

| 网格点 | 行数 | 每行非零元 |
| --- | ---: | ---: |
| 角点 | 8 | 8 |
| 棱上非角点 | 24 | 12 |
| 面上非棱点 | 22 | 18 |
| 内部点 | 6 | 27 |

若输入向量全部为 1，同一行内的许多错误列索引会给出相同的和。这里把三个方向的带符号素数相乘，得到互不相同的输入值。已知模板的中心系数是 26，邻居系数是 −1，因而可以把每一行的期望值写成

$$
y_{ijk}=27a_i b_j c_k -
\left(\sum_{|p-i|\le1}a_p\right)
\left(\sum_{|q-j|\le1}b_q\right)
\left(\sum_{|r-k|\le1}c_r\right).
$$

三个和都只取有效下标。这个公式包含中心点的一次减法，最终中心系数为 26。计算期望值时不读取稀疏矩阵的列索引或数值。小整数可用双精度精确表示，逐行比较无需设置容差。输出预填 NaN，以便发现遗漏写入。这里未测试跨进程通信或非整数舍入误差。

## 本地复测

在位于同级目录的 `spmv-materials` 和干净的 HPCG 检出副本中，切换到 HPCG 根目录。核对基准提交为 `114602d458d1034faa52b71e4c15aba9b3a17698`。以下 PowerShell 命令需要可执行的 Git、G++ 和 GNU Make。

```powershell
git rev-parse HEAD
$patch = '../spmv-materials/upstream/hpcg-spmv-test.patch'
git apply --check --whitespace=error-all $patch
if ($LASTEXITCODE -ne 0) { throw 'Patch check failed' }
git apply --whitespace=error-all $patch
if ($LASTEXITCODE -ne 0) { throw 'Patch apply failed' }
$env:OMP_NUM_THREADS = '4'
$env:OMP_DYNAMIC = 'FALSE'
mingw32-make -C unittesting/ComputeSPMV_ref check check-omp 'CXXFLAGS=-O2 -std=c++17 -Wall -Wextra -Werror -DNDEBUG'
```

在安装了 GNU Make 的 Linux 主机可用 `make`，命令见英文草稿。每个目标应打印 `ComputeSPMV_ref passed all 60 rows` 并以 0 退出。

本机使用 GCC 16.2.0 和 GNU Make 4.4.1。串行和 OpenMP 线程配置 1、2、4、6、12 均通过。另在临时测试副本里执行乘法后给第 16 行（从 0 开始）加 1，测试报告期望 18793、实际 18794，并以 1 退出。该故障注入只用于检验测试本身，补丁不包含这一改动。

## 提交前核对

确认课程接受独立的正确性测试作为上游贡献，检查上游当前分支是否已有相同测试。仅在已获授权的个人 fork 中使用单独的分支，审阅两份新增文件和作者信息后再发布。课程材料需另存实际 PR 链接和 review 记录。草稿、补丁和本地通过日志均不等于已提交或已合并。
