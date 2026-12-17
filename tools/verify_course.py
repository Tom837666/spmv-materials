"""Verify archived SpMV timings, plans, comparisons, extension experiments and code provenance."""
from pathlib import Path
from datetime import datetime
import argparse
import hashlib
import json
import subprocess
import sys

import aggregate_runs as pool
import verify_extensions as ext
import verify_submission as base
import report_metrics
import panel_count

ROOT = Path(__file__).resolve().parents[1]
R = ROOT/"results"
PUBLIC = "070318d253d137bb5b9bb5247ebf8e3c31aa50e8"
DEV = "e856eb673eda89997600487bc6ab9f0e1787f5ea"
require = base.require


def obj(path):
    return json.loads(path.read_text(encoding="utf-8"))


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def check_core(path, gitinfo):
    def git(*args):
        return subprocess.check_output(["git", *args], cwd=path, encoding="utf-8").strip()

    require(git("rev-parse", "HEAD") == PUBLIC, "expected course/spmv at "+PUBLIC)
    require(git("rev-parse", "HEAD:src") == base.SOURCE_TREE, "reference tree")
    require(not git("status", "--porcelain", "--", "course-spmv", "src"), "uncommitted changes")
    require(git("show", "-s", "--format=%P", PUBLIC).split() == [base.OFFLINE, DEV], "course parents")
    for pr in gitinfo["pulls"]:
        rev = pr["merge_commit_sha"]
        require(git("show", "-s", "--format=%P", rev).split() == pr["parents"], "parents at "+rev)
        require(git("rev-parse", rev+"^{tree}") == pr["tested_tree"], "tested tree at "+rev)
    for sub in ("src", "tests", "experiments", "scripts", "examples"):
        require(not git("diff", "--name-only", DEV+":"+sub, "HEAD:course-spmv/"+sub,
                        "--", ".", ":(exclude)*.md"), "changed code in "+sub)
    for rel in ("src/kernels.hpp", "src/bench.cpp", "src/calibrate.cpp"):
        require(git("rev-parse", "HEAD:course-spmv/"+rel) == git("rev-parse", base.ORIGINAL+":"+rel),
                "kernel, timer or calibration changed")
    for name, digest in base.INPUT_SHA.items():
        require(sha(path/"course-spmv"/"inputs"/(name+".mtx")) == digest, "matrix digest")
    print("PASS  course branch, merge history, reference tree, benchmark code and input hashes")


def check_sparse_pr():
    package = ROOT / "upstream" / "pydata-sparse"
    for batch in ("initial", "repeat"):
        folder = package / batch
        actual = subprocess.check_output(
            [sys.executable, "-B", str(package / "summarize.py"), str(folder)], encoding="utf-8"
        )
        require(actual == (folder / "summary.csv").read_text(encoding="utf-8"), "PyData/Sparse " + batch)
    print("PASS  PyData/Sparse #1071, 2 batches, 8 cases, 768 timing pairs and 16 summaries")


def check_release(core=None):
    plans, meta, summaries, peaks, table = base.check_archive()
    ext.verify_prs()
    ext.verify_long()
    ext.verify_locality()
    ext.verify_matrices()
    ledger = obj(ext.DATA/"github.json")
    require(ledger["course_spmv"] == PUBLIC and ledger["main"] == DEV, "source snapshot")
    before = ext.DATA/"full"
    public = R/"release"
    pre = obj(before/"preflight.json")
    require(pre["tree"] == ledger["pulls"][-1]["tree"] and pre["upstream"] == base.REFERENCE, "preflight")
    for d, version in ((before, pre["version"]), (public, PUBLIC)):
        env = obj(d/"environment.json")
        require(env["core_revision"] == version and env["upstream"] == base.REFERENCE, "revision")
        require(env["command_args"] == {"quick": False, "hpcg": True}, "mode")
        for field in ("compiler", "flags", "system", "cpu", "logical_cores", "omp", "python"):
            require(env[field] == meta[0][field], "environment "+field)
        require(datetime.fromisoformat(env["started"]) > datetime.fromisoformat(meta[-1]["started"]),
                "chronological order")
        meta.append(env)
        base.calibrations(d)
        summaries.append(base.verify_run(d, plans))
        require("525 comparisons" in (d/"kernel_tests.txt").read_text(encoding="utf-8"), "kernel tests")
        require("both SuiteSparse inputs" in (d/"matrix_tests.txt").read_text(encoding="utf-8"), "matrix tests")
    require(env["course_source_modified"] is False and env["upstream_src_tree"] == base.SOURCE_TREE,
            "reference or dirty code")
    lines = (public/"inputs.txt").read_text(encoding="utf-8").replace("\\", "/").splitlines()
    require({tuple(s.split()) for s in lines} ==
            {("Verified", "inputs/"+name+".mtx", digest) for name, digest in base.INPUT_SHA.items()},
            "release input verification")
    require(sha(public/"plan.csv") == sha(R/"replication"/"plan.csv"), "static plans changed")
    rows = list(pool.distributions(summaries))
    require(len(rows) == 65 and pool.render(rows) == (R/"nine-runs.csv").read_bytes().replace(b"\r\n", b"\n"),
            "published ratios and quartiles")
    print("PASS  9 runs, 2745 configurations, 54900 timings, 315 calibration pairs and 65 contrasts")
    report_metrics.check_metrics()
    panel_count.report()
    if core:
        check_core(core, ledger)
    if (ROOT/"SHA256SUMS").exists():
        lines = (ROOT/"SHA256SUMS").read_text(encoding="utf-8").splitlines()
        for line in lines:
            digest, rel = line.split("  ", 1)
            path = (ROOT/rel).resolve()
            require(ROOT in path.parents and path.is_file() and sha(path) == digest, "hash of "+rel)
        print("PASS ", len(lines), "published file digests")
    check_sparse_pr()


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("--core", type=Path, help="full clone of the course/spmv branch")
    args = cli.parse_args()
    check_release(args.core)
