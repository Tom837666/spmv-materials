# HPCG 单进程 SpMV 回归测试

[hpcg-benchmark/hpcg #87](https://github.com/hpcg-benchmark/hpcg/pull/87) · [真实提交记录](SUBMISSION.md) · [英文说明](PR.md) · [最终补丁](hpcg-spmv-test.patch) · [干净副本复测日志](validation.log) · [10 次本地演练](../pr-lab/README.md)

## 贡献边界

基准为 [hpcg-benchmark/hpcg 的 114602d](https://github.com/hpcg-benchmark/hpcg/tree/114602d458d1034faa52b71e4c15aba9b3a17698)。增量只包含 unittesting/ComputeSPMV_ref 目录下的 main.cpp 和 Makefile，共 96 行。保留官方 ComputeSPMV_ref、顶层构建和计时逻辑。公开改动验证参考内核的正确性。课程 CPU 优化和私有实验数据不在该补丁中。

上游 PR 的审查、合并与计分需分别核实。本地 P01–P10 都是练习编号。

## 输入与原理

单进程测试调用 GenerateProblem_ref、SetupHalo_ref 和 ComputeSPMV_ref。先用 3×4×5 网格覆盖 8 个角点、24 个棱上非角点、22 个面上非棱点和 6 个内部点，再用 1×2×3 网格覆盖一个维度仅有一层的边界。两种形状共 66 行。

全 1 输入会掩盖一部分错误列号。这里把三个方向上的数相乘，得到各不相同、带符号的输入值。公式为

$$
y_{ijk} = 27a_i b_j c_k -
\left(\sum_{|p-i|\le1}a_p\right)
\left(\sum_{|q-j|\le1}b_q\right)
\left(\sum_{|r-k|\le1}c_r\right).
$$

三个和只取网格中的有效点，连同中心点恰好被减去一次，中心系数因而为 26。公式独立于待测矩阵的列号与数值，所有中间整数都能以双精度精确表示。预填期望值加一，使漏写的输出一定不等于期望值。这替换了早期候选中的 NaN 标记，实测后者在 GCC 的快速浮点模式下可能漏报。

## 复跑方法

把仓库 spmv-materials 与干净的 HPCG 检出副本放在同级目录，进入 HPCG 根目录。核对基准版本，确认无工作区修改。Git、GNU Make 和 g++ 要在 PATH 中。Windows 使用带 OpenMP 支持的 MinGW，运行以下 PowerShell 命令。

~~~powershell
git rev-parse HEAD
$patch = '../spmv-materials/upstream/hpcg-spmv-test.patch'
git apply --check --whitespace=error-all $patch
if ($LASTEXITCODE -ne 0) { throw 'Patch check failed' }
git apply --whitespace=error-all $patch
if ($LASTEXITCODE -ne 0) { throw 'Patch apply failed' }
$env:OMP_DYNAMIC = 'FALSE'
$env:OMP_NUM_THREADS = '4'
mingw32-make -C unittesting/ComputeSPMV_ref check-all 'CXXFLAGS=-O2 -std=c++17 -Wall -Wextra -Werror -DNDEBUG'
~~~

两个程序都应分别打印 3x4x5 (60 rows) 与 1x2x3 (6 rows)。若只需串行验证，将 check-all 改成 check。Linux 下可用 make。clean 需 GNU rm 或其他 Make 兼容的 RM。相对路径调用同名程序可能命中工具目录的旧二进制，逐档验证时直接运行绝对路径下的程序。

本地干净副本已核对补丁增量、Git 树哈希和复测输出。逐档结果仅采用重新编译并核验完整路径的日志。三类反例只在独立临时文件中构造，补丁不含任何故意错误。测试不覆盖 MPI 通信或一般非整数的舍入误差。
