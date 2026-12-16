# 十次本地 PR 演练

这些是 2026 年 12 月 16 日在本地执行的 Git 练习。每次从当前集成提交建立候选分支，编译测试，在本机裸仓库生成 git request-pull 和差异，再决定是否合入。共 8 次本地合入，2 次关闭。审查与操作由 Codex 完成。没有模拟外部维护者身份、GitHub 编号、认可或合并记录。

[离线详情页](index.html) · [真实上游 PR #87](https://github.com/hpcg-benchmark/hpcg/pull/87) · [最终补丁](../upstream/hpcg-spmv-test.patch) · [补丁复测记录](../upstream/validation.log)

| 编号 | 内容 | 处理 | 原始记录 |
|---|---|---|---|
| [P01](P01/review.json) | 用全 1 输入核对右端向量 | 关闭 | [提案](P01/request.txt) · [差异](P01/changes.patch) · [运行](P01/checks.log) |
| [P02](P02/review.json) | 用可分离输入独立算出 60 个期望值 | 本地合入 | [提案](P02/request.txt) · [差异](P02/changes.patch) · [运行](P02/checks.log) |
| [P03](P03/review.json) | 让失败信息区分内核返回码和数值错误 | 本地合入 | [提案](P03/request.txt) · [差异](P03/changes.patch) · [运行](P03/checks.log) |
| [P04](P04/review.json) | 用 NaN 预填输出，验证漏写 | 关闭 | [提案](P04/request.txt) · [差异](P04/changes.patch) · [运行](P04/checks.log) |
| [P05](P05/review.json) | 改用有限整数防止漏写被忽略 | 本地合入 | [提案](P05/request.txt) · [差异](P05/changes.patch) · [运行](P05/checks.log) |
| [P06](P06/review.json) | 增加独立串行复测入口 | 本地合入 | [提案](P06/request.txt) · [差异](P06/changes.patch) · [运行](P06/checks.log) |
| [P07](P07/review.json) | 加入独立的 OpenMP 复测目标 | 本地合入 | [提案](P07/request.txt) · [差异](P07/changes.patch) · [运行](P07/checks.log) · [复测](P07/recheck.log) |
| [P08](P08/review.json) | 加入只有一层的网格边界测试 | 本地合入 | [提案](P08/request.txt) · [差异](P08/changes.patch) · [运行](P08/checks.log) |
| [P09](P09/review.json) | 给错误附上网格尺寸和三维坐标 | 本地合入 | [提案](P09/request.txt) · [差异](P09/changes.patch) · [运行](P09/checks.log) |
| [P10](P10/review.json) | 用一条命令复测两种构建并确认失败能传回调用方 | 本地合入 | [提案](P10/request.txt) · [差异](P10/changes.patch) · [运行](P10/checks.log) · [复测](P10/recheck.log) |

## 关键证据

1. P01 的错列反例通过了全 1 输入。P02 替换为每项不同的输入后，同一错误触发失败。P03 将错误定位到第 16 行。
2. P04 中 NaN 预填配合快速浮点编译漏报了第 16 行未写回。P05 改为有限的期望值加一。常规和快速浮点构建都能拒绝漏写。
3. P07 与 P10 初次逐档运行时，相对路径可能指向工具目录中的早期程序。P10 初次输出缺少单层网格结果。已舍弃这两个编号中以相对路径调用程序的五档读数。请查阅各自的 recheck.log，里面使用绝对路径核验了程序哈希和每档输出。P07 当时只含 60 行，P10 的每档均为 60 加 6 行。
4. 所有故意替换的列号、跳过的写回、主动返回的错误码只用于临时编译的对照程序。最终提交没有改动 HPCG 的生产源码。

## 验证与复查

在资料仓库运行 python pr-lab/verify.py。此命令下载官方上游，在一次性目录内验证演练分支、差异、合入父提交、证据哈希和最终补丁。若有包含 114602d 的本地 HPCG 仓库，可用 python pr-lab/verify.py --source ../hpcg 离线核验。该检查验算文件与提交关系，重新编译命令在 [上游复测说明](../upstream/README.md) 中。

归档 [rehearsal.bundle](rehearsal.bundle) 只保留 10 条候选分支与 1 条集成分支相对官方基准的增量。request.txt 中的 ../mirror.git 是本地演练时的路径，归档后由 bundle 代替。日志将绝对工作目录缩写为 project 或 probe。

基准提交为 114602d458d1034faa52b71e4c15aba9b3a17698。重放通过后的最终 Git 树应为 da19aa50423f421a2eeb011ba7761ad3dc54228d。提交上游时只导出该树相对官方基准的两个新增文件。
