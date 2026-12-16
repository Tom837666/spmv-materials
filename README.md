# 多核 CPU 上的稀疏矩阵向量乘法优化

[核心代码](https://github.com/Tom837666/spmv-core) · [上游 PR #87](https://github.com/hpcg-benchmark/hpcg/pull/87) · [提交与审查记录](upstream/SUBMISSION.md) · [项目报告](SpMV项目报告.pdf)

## 阅读与答辩

| 文件 | 内容 |
|---|---|
| [下午计划与评分核对](PLAN.md) | 按第 8 讲第 67–70 页核对证据，预留复讲和提交时间 |
| [项目报告](SpMV项目报告.pdf) | 方法、双轮测量、估算回本次数、经验 Roofline、失败样本与局限 |
| [答辩幻灯片](SpMV答辩.pptx) | 8 页，可编辑图表、数据表和讲稿，以主测为口径 |
| [复讲问题与演示顺序](DEFENSE.md) | 5 分钟展示、公式和答辩自测 |
| [两轮实验与设计记录](LOG.md) | 算法选择、基线差异、输入校验、复测波动与提交状态 |
| [来源与许可](SOURCES.md) | 矩阵版本、作者、原始下载、SHA-256 和引用 |
| [十次本地 PR 演练](pr-lab/README.md) | 8 次本地合入、2 次关闭，附逐份差异、原始测试及离线回放 |
| [上游测试](upstream/README.md) | 60 + 6 行单进程用例，含本地验证、故障注入和英文说明 |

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

代码和资料分别保存在两个私有仓库。独立的优化实现与公开 fork 分开管理，公开的 [hpcg-benchmark/hpcg #87](https://github.com/hpcg-benchmark/hpcg/pull/87) 只提交参考内核的回归测试及复测说明。课件第 69 页要求核心仓库为 fork，需由任课教师确认这种分开存放的方式和访问权限。第 68 页另加 10% 取决于上游合并及实际 review 记录。详见[提交核对](upstream/SUBMISSION.md)。

### 后续同步两份私有仓库

两个目录须并排放置，并保持各自的 main 分支工作区干净。只在准备好发布私有仓库时运行。Windows 本机可以双击上一级的“上传两个私有仓库.cmd”，也可以在本仓库根目录运行 python tools/publish_pair.py。需要 Git 和 GitHub CLI，首次登录在 GitHub 官方页面由本人完成。命令行会显示账户名，输入该用户名后发布。只在网页完成授权，不在脚本里输入密码或令牌。

脚本只推送这两个项目的 main 分支，不会向 HPCG 提 PR、创建公开仓库或授权教师访问。若远程出现同名仓库且本地尚未建立对应关系，先停止检查。可运行 python tools/publish_pair.py --check 仅检查账户和仓库状态。上传与预检都需要在线登录。发布后分别核对远程私有可见性和最新提交。网络中断时，先检查两个仓库的实际状态，避免重复创建。
