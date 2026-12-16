"""Offline demo of the pinned private course branch, without switching the user's checkout."""
import argparse
import csv
from datetime import datetime
import json
import os
from pathlib import Path
import shutil
import subprocess as sp
import sys
import tempfile

from verify_submission import OFFLINE, REFERENCE, SOURCE_TREE, ROOT, EXTRA, check_archive


def git(folder, *args):
    return sp.check_output(["git", "-c", "core.autocrlf=false", *args],
                           cwd=folder, encoding="utf8", errors="replace").strip()


def script(directory, name, *args):
    sp.run([sys.executable, "-B", "-u", name, *args], cwd=directory, check=True)


def require(ok, message):
    if not ok:
        raise ValueError(message)


def local_branch(path):
    """A normal clone of main may have only the remote-tracking ref for course/hpcg."""
    require(path.is_dir() and (path/".git").exists(),
            "找不到核心仓库。请将 spmv-core 放在资料仓库旁边，或用 --core 指定其 Git 目录。")
    require(shutil.which("git"), "找不到 Git。请将 git 加入 PATH。")
    result = sp.run(["git", "cat-file", "-e", OFFLINE+"^{commit}"], cwd=path,
                    capture_output=True)
    require(result.returncode == 0,
            "核心仓库中缺少离线版本 1fa1c11。请先完整克隆 course/hpcg 分支，详见 HANDIN.md。")
    # A local clone copies the object database, including remote-tracking objects.
    # Never checkout or edit the source repo, even if it has uncommitted changes.
    require(git(path, "rev-parse", OFFLINE+":src") == SOURCE_TREE, "参考代码的 Git 树不匹配。")


def check_result(out, full):
    meta = json.loads((out/"environment.json").read_text(encoding="utf8"))
    require(meta["core_revision"] == OFFLINE and meta["course_source_modified"] is False,
            "演示版本或工作区状态不符。")
    require(meta["upstream"] == REFERENCE and meta["upstream_src_tree"] == SOURCE_TREE,
            "参考版本不符。")
    require(meta["command_args"] == {"quick": not full, "hpcg": True}, "运行模式不符。")
    target = (305, 6100) if full else (102, 306)
    for file, n in zip(("summary.csv", "raw.csv"), target):
        with (out/file).open(encoding="utf8", newline="") as f:
            require(sum(1 for _ in csv.DictReader(f)) == n, f"{file} 的记录数不符。")
    require("525 comparisons" in (out/"kernel_tests.txt").read_text(encoding="utf8"),
            "内核核验未通过。")
    return target


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--core", type=Path, default=ROOT.parent/"spmv-core",
                        help="local Git clone containing the original course/hpcg commit")
    parser.add_argument("--full", action="store_true",
                        help="measure all 305 configurations instead of the small demonstration")
    parser.add_argument("--out", type=Path, help="new folder for this run, must not exist")
    parser.add_argument("--lab", action="store_true", help="also replay ten local proposals")
    args = parser.parse_args()
    core = args.core.resolve()
    mode = "full" if args.full else "quick"
    stamp = datetime.now().strftime("%Y%m%d-%H%M%S-%f")
    out = (args.out or ROOT/"demo-runs"/(mode+"-"+stamp)).resolve()
    require(not out.exists(), "输出目录已存在，已停止以保留旧数据。")
    os.environ.update(GIT_ALLOW_PROTOCOL="file", GIT_TERMINAL_PROMPT="0",
                      GIT_NO_LAZY_FETCH="1", PYTHONUTF8="1")
    local_branch(core)
    compiler = os.environ.get("CXX", "g++")
    # This workspace includes a local GCC toolchain. External clones use the user's PATH or CXX.
    local_bin = ROOT.parent.parent/"work"/"toolcheck"/"ucrt64"/"bin"
    if os.name == "nt" and "CXX" not in os.environ and not shutil.which(compiler) and (local_bin/"g++.exe").is_file():
        os.environ["PATH"] = str(local_bin)+os.pathsep+os.environ.get("PATH", "")
    require(shutil.which(compiler), "找不到 g++。需要支持 C++17、AVX2、FMA 与 OpenMP 的 GCC。")
    print("1/3  核对七轮原始档案，保留所有现有结果。", flush=True)
    check_archive()
    out.mkdir(parents=True, exist_ok=False)
    with tempfile.TemporaryDirectory(dir=out, prefix="build-") as temp:
        tmp = Path(temp)
        sandbox = tmp/"core"
        git(tmp, "clone", "--quiet", "--no-checkout", "--local", "--no-hardlinks", core, sandbox)
        git(sandbox, "checkout", "--quiet", "--detach", OFFLINE)
        require(git(sandbox, "rev-parse", "HEAD") == OFFLINE and not git(sandbox, "status", "--porcelain"),
                "未能准备干净的离线副本。")
        if args.lab:
            os.environ["TMPDIR"] = str(tmp)
            script(ROOT, "pr-lab/verify.py", "--source", sandbox)
        print("2/3  编译独立检查程序，核对 60 个执行计划。", flush=True)
        script(sandbox, "course-spmv/explain.py", "--out", out/"plan.csv")
        require((out/"plan.csv").read_bytes() == (EXTRA/"plan.csv").read_bytes(),
                "与历史分区存在差异，请检查 plan.csv。")
        print("3/3  编译与对照 HPCG 参考算子。", flush=True)
        flags = [] if args.full else ["--quick"]
        script(sandbox, "course-spmv/run.py", "--hpcg", *flags, "--out", out/"measure")
        target = check_result(out/"measure", args.full)
        require(not git(sandbox, "status", "--porcelain"), "临时副本存在意外改动。")
    print("\n通过 525 组内核核验，60 个计划与留档一致。")
    print(f"本次完成 {target[0]} 个配置、{target[1]:,} 条计时，含 HPCG 参考算子。")
    if not args.full:
        print("快测使用小输入，仅验证程序能否运行。正式图表请查看 index.html。")
    print("本次新数据保存在", out)


if __name__ == "__main__":
    try:
        main()
    except (OSError, ValueError, sp.CalledProcessError) as exc:
        print("\n演示中止，现有报告和原始计时未改动。", exc, file=sys.stderr)
        raise SystemExit(1)
