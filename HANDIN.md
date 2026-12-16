# SpMV 单人课设提交清单

[项目报告 PDF](SpMV项目报告.pdf) · [答辩 PPT](SpMV答辩.pptx) · [放映 PDF](SpMV答辩放映版.pdf) · [两页手卡](答辩手卡.pdf) · [实验日志与工具说明](LOG.md)

## 可用于课程平台的项目说明

> **多核 CPU 上的稀疏矩阵向量乘法优化（SpMV / CSR，单人）**
>
> 本项目在同一台多核 CPU 上比较按行分配、按非零元分区、行内 AVX2 与跨行复用。实验含 12 种输入、5 档线程，记录预处理时间、热态内核耗时、误差与带宽，并用实测校准建立 Roofline 模型。主测六线程下，27 点模板相对等行标量加速 3.63 倍，相对 HPCG 参考算子加速 3.39 倍。计入建表后预计第 4 次开始获益。邮件图加速 1.72 倍，宏观经济矩阵未显示稳定收益。
>
> - [私有核心代码与离线复现分支](https://github.com/Tom837666/spmv-core/tree/course/hpcg)
> - [私有资料仓库](https://github.com/Tom837666/spmv-materials) · [项目报告](https://github.com/Tom837666/spmv-materials/blob/main/SpMV项目报告.pdf) · [答辩幻灯片](https://github.com/Tom837666/spmv-materials/blob/main/SpMV答辩.pptx)
> - [原始实验数据](https://github.com/Tom837666/spmv-materials/tree/main/results) · [输入来源、版本与许可](https://github.com/Tom837666/spmv-materials/blob/main/SOURCES.md)
> - [公开 HPCG fork](https://github.com/Tom837666/hpcg) · [上游 PR #87](https://github.com/hpcg-benchmark/hpcg/pull/87) · [试合并复测留言](https://github.com/hpcg-benchmark/hpcg/pull/87#issuecomment-7761917953)
>
> 公开 PR 增加单进程 SpMV 参考算子的回归测试。课程优化与测量数据保存在私有仓库。代码、测试和文稿使用 Codex 生成并核验，分工与复测记录见[实验日志](https://github.com/Tom837666/spmv-materials/blob/main/LOG.md)。

## 按第 8 讲第 67–70 页验收

| 评分项 | 核对重点 | 直接证据 |
|---|---|---|
| 优化效果 35% | 同轮、同输入、同精度、同线程对照。比较单项优化和最终组合，计入建表成本 | [报告](SpMV项目报告.pdf)第 4–7、9 页 · [主测逐次计时](results/main/raw.csv) · [复测](results/repeat/summary.csv) · [五轮补测](results/replication/README.md) |
| 代码质量与可复现 30% | 读取和校验 CSR，OpenMP 分区，AVX2 路径，525 组正确性核验，离线构建 | [运行说明](https://github.com/Tom837666/spmv-core/blob/course/hpcg/COURSE.md) · [核心实现](https://github.com/Tom837666/spmv-core/blob/course/hpcg/course-spmv/src/kernels.hpp) · [测试](https://github.com/Tom837666/spmv-core/tree/course/hpcg/course-spmv/tests) · [档案核验](tools/verify_submission.py) |
| 报告 25% | 背景、方法、对照、不同稀疏度的带宽与 Roofline、局限和失败样本 | [九页 PDF](SpMV项目报告.pdf)第 1–3 页原理，第 5 页回本，第 6 页带宽，第 7–9 页波动、复现和路径统计 |
| 提交规范 10% | Git 历史、输入出处和许可、公开 fork、真实上游 PR | [核心提交历史](https://github.com/Tom837666/spmv-core/commits/course/hpcg/) · [资料提交历史](https://github.com/Tom837666/spmv-materials/commits/main/) · [输入清单](SOURCES.md) · [PR 证据](upstream/SUBMISSION.md) |
| 上游合并另加 10% | 仅在官方实际合并后，附 PR 链接和真实 review 记录 | [实时状态与审查](https://github.com/hpcg-benchmark/hpcg/pull/87) · [公开差异](https://github.com/hpcg-benchmark/hpcg/pull/87/files) |

**仓库与审查记录**

GitHub 上的真实 fork 是公开的 Tom837666/hpcg。私有核心仓库的 course/hpcg 分支保留上游与独立工程的 Git 历史，GitHub 将该私有仓库列为独立仓库。请向教师说明分开存放的原因，并确认第 69 页的要求能否这样满足。公开 PR 只含两个测试文件。第 68 页的加分以实际合并和审查为准，本地 10 次演练、作者留言和 GitHub 临时试合并都不算上游审查或合并。

## 现场演示

- **先看结果**。在电脑中打开本仓库根目录的 [index.html](index.html)。GitHub 文件页显示网页源码，请在本地打开。先看 27 点网格第 3 次和第 4 次调用的总耗时，再换到邮件图展示重新分区，最后看经济矩阵反例。投影用 [放映版 PDF](SpMV答辩放映版.pdf)，按 [逐页讲稿](DEFENSE.md) 练习。
- **现场编译**。本机双击“现场演示.cmd”，或在资料仓库运行 python tools/demo.py。核对旧档案后，它在临时目录编译核心仓库的 1fa1c11 版本。预计得到 60 个一致的计划、525 组内核核验、102 个配置和 306 条快测计时。若时间紧，核心仓库 main 中的 demo.cmd 只跑自写方案，得到 100 个配置和 300 条计时。
- **可选的完整运行**。在资料仓库运行 python tools/demo.py --full。输出写入 demo-runs 下的新目录，不会覆盖原始数据。加 --lab 可以另外验证十次本地提案的补丁、哈希和合入关系。演示环境须具备下面列出的编译条件。

## 从空目录复现

先让评阅账号获得两个私有仓库的访问权限。需要 Git、Python 3.9 及以上、支持 OpenMP 的 GCC C++17 编译器和带 AVX2、FMA 的 x86-64 CPU。建议用 6 核 12 线程或更高配置。在 Windows 中确认 git、python 和 g++ 位于 PATH。Linux 可把 python 换成 python3。以下命令假设两个仓库放在同一父目录下，首次克隆需联网。

~~~sh
git clone --branch course/hpcg --single-branch https://github.com/Tom837666/spmv-core.git spmv-core
git clone --branch main --single-branch https://github.com/Tom837666/spmv-materials.git spmv-materials
cd spmv-materials
python tools/verify_submission.py
python tools/build_view.py --check
python tools/demo.py --lab
~~~

克隆完成后，上述 Python 命令可以离线运行。若只想读资料和核验 CSV，前两条 Python 命令仅需标准库。若要查看每一步的编译输出并重做正式实验，可在核心仓库单独运行以下命令。

~~~sh
cd ../spmv-core
python course-spmv/run.py --quick
python course-spmv/explain.py
python course-spmv/run.py --hpcg
~~~

| 阶段 | 预期输出 |
|---|---|
| 历史档案 | 7 轮、2,135 次配置汇总、42,700 条计时、245 组校准、60 个执行计划 |
| 快测 | 525 组核验，100 个配置，300 条计时。附加 --hpcg 则为 102 个配置和 306 条计时 |
| 计划检查 | 12 个输入 × 5 档线程。六线程网格中 245,756 行走跨行计算 |
| 正式测量 | 两份真实输入的 SHA-256 通过校验，305 个配置，6,100 条计时。运行环境和原始记录写入新目录 |
| 本地演练回放 | 10 个本地提案，8 个合入、2 个关闭，最终 Git 树以 da19aa5 开头 |

新机器上请检查输入、内核结果、配置数和计时方法。不同机器或不同轮次没有固定的目标毫秒数。只在同一轮内做加速比，避免混合快测和正式测量。

## 提交前个人核对

- 按课程平台实际字段填写姓名、学号和班级，确认允许的工具使用及披露方式。仓库保留真实署名和实验来源。
- 确认教师能访问两个私有链接，并认可公开测试 fork 与私有优化分支分开的安排。课件要求通过 Git 提交，未指定接收账号或平台入口。
- 阅读核心实现并亲自演示。能解释行指针、四路向量、1.15 与 16 两个经验阈值、回本条件和失败样本，再按实际完成的工作说明个人贡献。
- 交付时打开上游页面核对最新状态。未经上游实际合并，不申报合并加分。
