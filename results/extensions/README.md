# 六条内部 PR 与独立验证

[开发仓库记录](https://github.com/Tom837666/spmv-core/pulls?q=is%3Apr+is%3Amerged) · [合并时间与哈希](pull_requests.csv) · [公开状态及 Git 树快照](github.json) · [核验程序](../../tools/verify_extensions.py)

| 内部合并 | 主要内容 | 如何复核 |
|---|---|---|
| [#1](https://github.com/Tom837666/spmv-core/pull/1) | 查看分区和跨行向量化覆盖率 | [公开复测的 60 个计划](../release/plan.csv) |
| [#2](https://github.com/Tom837666/spmv-core/pull/2) | 校验并展开对称 Matrix Market 文件 | [输入说明](https://github.com/Tom837666/hpcg/blob/course/spmv/course-spmv/MATRICES.md) · [矩阵测试](../release/matrix_tests.txt) |
| [#3](https://github.com/Tom837666/spmv-core/pull/3) | 允许极长的行在多个线程上计算 | [初测](split-pilot) · [独立复测](split-original) · [整合复测](split-integration) |
| [#4](https://github.com/Tom837666/spmv-core/pull/4) | 逐条检查计时及标定 | [测试缺失、重复及异常记录](https://github.com/Tom837666/hpcg/blob/course/spmv/course-spmv/tests/test_summary.py) |
| [#5](https://github.com/Tom837666/spmv-core/pull/5) | 自选矩阵与输入向量，输出真实乘积 | [邮件图](email-EuAll) · [经济模型](mac_econ_fwd500) · [SciPy 复核](../../tools/check_scipy.py) |
| [#6](https://github.com/Tom837666/spmv-core/pull/6) | 同步置换列号和 x，隔离局部性影响 | [原始计时及五种置换的结果](locality) |

## 实验口径

[full](full) 是内部合并之前对完整代码树的测试。预合并提交 9be1d9e 使用 [树 1b2069a](full/preflight.json)，该树与开发仓库最后一次合并 e856eb6 的完整代码相同。预合并提交可能不在远端分支中，核对时请比较 Git 树。公开课程版 [070318d](../release) 重新整合了离线输入和上游源码，另做一次独立运行。

拆行测试将整行和分段方法放在同一计时循环。每批 5 档线程 × 5 种长行比例 × 7 轮 × 20 组，共 3,500 条成对计时。均匀组的 heavy_percent=0 是对照标签。比较分子是按非零元分配的整行标量方法。每组先核验输出再统计耗时，详见 [算法与运行命令](https://github.com/Tom837666/hpcg/blob/course/spmv/course-spmv/experiments/LONG_ROWS.md)。

局部性实验使用 4,096、32,768 和 240,000 行，1 与 6 线程，五个置换种子 11、23、47、61、89。每个种子按方法和布局分别计 16 组，再求同种子的置换与原布局时间比。静态覆盖量按每 256 行触及的 64 字节逻辑块统计。它不能代表硬件缺失次数。

自选输入实验每矩阵保留 5 档线程、6 个方法、12 个样本，共 360 条计时。product.csv 来自单线程自适应方法，oracle.json 记录已与 SciPy 比对的文件 SHA-256。两份向量合计 471,714 个结果，报告的主实验误差则来自每配置的 long double 参考值。

## 在核心仓库的 course-spmv 目录自行复测

~~~sh
python experiments/long_rows.py --threads 1 2 4 6 12 --rounds 7
python experiments/locality.py --threads 1 6 --seeds 11 23 47 61 89
python experiments/benchmark_matrix.py inputs/email-EuAll.mtx --threads 1 2 4 6 12
python experiments/benchmark_matrix.py inputs/mac_econ_fwd500.mtx --threads 1 2 4 6 12
~~~

三类扩展各有独立的基线和统计方法。相关计时和手算例子没有混入主实验的 54,900 条计时。
