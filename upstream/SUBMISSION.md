# SpMV 课程设计 · GitHub 提交记录

[上游 PR #87](https://github.com/hpcg-benchmark/hpcg/pull/87) · [文件差异](https://github.com/hpcg-benchmark/hpcg/pull/87/files) · [公开提交](https://github.com/Tom837666/hpcg/commit/e4b3ef92763501602d7964079475caa2b66ab9f0) · [复测步骤](PR.md) · [补丁验证](validation.log) · [从上游拉取 PR 后的复测](github-pr-87.log)

GitHub 创建时间为 2026-12-16 14:27:02，本记录核对时间为 2026-12-16 18:00:10，均为北京时间。后续状态以 PR 页面为准。

| 核对项 | 结果 |
|---|---|
| 提交账号 | [Tom837666](https://github.com/Tom837666) |
| 上游 | [hpcg-benchmark/hpcg / master](https://github.com/hpcg-benchmark/hpcg/tree/114602d458d1034faa52b71e4c15aba9b3a17698)，基准为 114602d458d1 |
| 来源 | [Tom837666/hpcg](https://github.com/Tom837666/hpcg) 的 [test/spmv-ref-single-rank](https://github.com/Tom837666/hpcg/tree/test/spmv-ref-single-rank) 分支 |
| 内容 | [main.cpp](https://github.com/Tom837666/hpcg/blob/e4b3ef92763501602d7964079475caa2b66ab9f0/unittesting/ComputeSPMV_ref/main.cpp) 75 行、[Makefile](https://github.com/Tom837666/hpcg/blob/e4b3ef92763501602d7964079475caa2b66ab9f0/unittesting/ComputeSPMV_ref/Makefile) 21 行，1 次提交 |
| PR 状态 | 开放，尚未合并 |
| [正式审查](https://github.com/hpcg-benchmark/hpcg/pull/87) | 暂无正式审查记录 |
| [GitHub Checks](https://github.com/hpcg-benchmark/hpcg/pull/87/checks) | 未见运行记录 |

## 试合并复测与审阅请求

2026-12-16 14:47:51（北京时间），提交者通过 [PR #87 下的公开留言](https://github.com/hpcg-benchmark/hpcg/pull/87#issuecomment-7761917953) 补充复测结果，并请维护者审阅测试及独立 Makefile 的目录安排。该留言由 Codex 按账户持有者的明确授权发布。正式审查记录见上表。

- GitHub 为对比生成了临时试合并版本 `fee9854`。核对其两个父提交，分别是上游 `master` 的 `114602d` 和 PR 的 `e4b3ef9`。试合并与 PR 源分支对应的 Git 树一致。上游主分支仍停在 `114602d`。
- 在干净目录拉取 `refs/pull/87/merge`，执行 `check-all` 并单独复跑。串行及 OpenMP 1、2、4、6、12 线程均通过 3×4×5 和 1×2×3 两组测试。详见[本地试合并复测日志](merge-preview-87.log)。
- 试合并仅用于检验代码能否一起构建和运行。第 68 页的上游合并加分以官方 PR 记录为准。

## 两个私有仓库与公开贡献

[课程核心分支](https://github.com/Tom837666/spmv-core/tree/course/hpcg) 从公开测试提交 e4b3ef9 出发，通过 Git subtree 保留独立工程 d8cddae 的提交历史，将课程实现放在 course-spmv。整合分支 1fa1c11 同时包含原版参考内核、两份输入、构建与复现实验脚本。实测时与主测相同的内核、矩阵、计时、校准及测试文件均已按 Git 对象核对。新增统计程序不进入性能计时。详见[分支复现说明](https://github.com/Tom837666/spmv-core/blob/course/hpcg/COURSE.md)。

- [spmv-core](https://github.com/Tom837666/spmv-core) 包含独立实现、输入校验、运行脚本、单元测试和基准对照。[实验版本](https://github.com/Tom837666/spmv-core/tree/c3a1ea3638d89952a5e263599b0b10e7a8275540) 与 [独立工程版本](https://github.com/Tom837666/spmv-core/tree/d8cddaeb32c1ddc386da7f308427129d90ce5245) 之间只更新了说明、演示入口和 Git 文件属性。
- [spmv-materials](https://github.com/Tom837666/spmv-materials) 保存报告、幻灯片、原始数据、来源与许可、实验日志及[十次本地练习](../pr-lab/README.md)。可从[报告](../SpMV项目报告.pdf)、[答辩幻灯片](../SpMV答辩.pptx)及[设计记录](../LOG.md)查阅实验结果与分工。
- [公开 fork](https://github.com/Tom837666/hpcg) 上的改动针对 HPCG 参考实现的正确性。两个网格共 66 行。通过独立计算期望值检查错列和边界，将输出预填为期望值加一，用来检查漏写。串行及 OpenMP 的 1、2、4、6、12 线程配置已在本地复测。公开改动只新增测试及其构建文件。
- 课件第 69 页将核心仓库指定为上游 fork。私有分支与上游共享真实祖先，GitHub 上的 fork 标识只属于公开测试仓库。验收前需请教师确认这一安排，以及两份私有仓库的访问方式。私有链接仅对获授权的账号可见。
- 第 68 页规定上游合并另加 10%，需附上游链接与 review 记录。P01–P10 仅是本地自测，合并状态和审查意见以 GitHub 记录为准。代码与文稿的工具使用说明见[实验记录](../LOG.md)。

## 独立复测公开提交

以下命令把单个 PR 拉取到一个新目录，不会改动原有课程仓库。需要 Git、GNU Make 和支持 OpenMP 的 g++。在 Linux 的 shell 中运行，核对输出提交哈希后再编译。

~~~sh
git clone --no-checkout https://github.com/hpcg-benchmark/hpcg.git hpcg-spmv-review
cd hpcg-spmv-review
git fetch origin refs/pull/87/head
git checkout --detach FETCH_HEAD
git rev-parse HEAD
git diff --stat 114602d458d1034faa52b71e4c15aba9b3a17698 HEAD
OMP_DYNAMIC=FALSE OMP_NUM_THREADS=4 make -C unittesting/ComputeSPMV_ref check-all
~~~

本次核对的提交为 e4b3ef92763501602d7964079475caa2b66ab9f0，Git 树为 da19aa50423f421a2eeb011ba7761ad3dc54228d。若 PR 后续更新，先核实变更。Windows 在 PowerShell 中分别设置 OMP_DYNAMIC 和 OMP_NUM_THREADS，构建命令改用 mingw32-make。详见[本地构建说明](README.md)。串行与 OpenMP 各输出两条通过信息，分别对应 60 行和 6 行的网格。
