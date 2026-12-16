"""Verify the local simulation in a disposable clone. No push or GitHub sign-in."""
import argparse
import hashlib
import json
from pathlib import Path
import subprocess
import tempfile

LAB = Path(__file__).resolve().parent
BASE = "114602d458d1034faa52b71e4c15aba9b3a17698"
REMOTE = "https://github.com/hpcg-benchmark/hpcg.git"
ALLOWED = {"unittesting/ComputeSPMV_ref/main.cpp", "unittesting/ComputeSPMV_ref/Makefile"}


def require(value, message):
    if not value:
        raise ValueError(message)


def git(repo, *args):
    return subprocess.check_output(["git", "-c", "core.autocrlf=false", "-c",
        "core.eol=lf", *args], cwd=repo).decode("utf-8").strip()


def main():
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("--source", type=Path, help="An existing clean HPCG repository containing the baseline")
    args = cli.parse_args()
    source = args.source.resolve() if args.source else REMOTE
    with tempfile.TemporaryDirectory() as td:
        scratch = Path(td)
        repo = scratch/"verify"
        git(scratch,"clone","--quiet","--no-local","--no-checkout",source,repo)
        git(repo,"cat-file","-e",BASE+"^{commit}")
        pack = LAB/"rehearsal.bundle"
        git(repo,"bundle","verify",pack)
        git(repo,"fetch","--quiet","--no-tags",pack,
            "refs/heads/practice/*:refs/remotes/local-practice/*")
        cursor=BASE
        accepted=0
        for n in range(1,11):
            tag=f"P{n:02}"
            path=LAB/tag
            review=json.loads((path/"review.json").read_text(encoding="utf-8"))
            require(review["id"]==tag and review["base"]==cursor, tag+" bad base")
            require(set(review["sha256"])=={"changes.patch","request.txt","checks.log"} |
                    ({"recheck.log"} if n in (7,10) else set()),tag+" missing evidence")
            for name, expected in review["sha256"].items():
                require(hashlib.sha256((path/name).read_bytes()).hexdigest()==expected,tag+" "+name)
            branch=review["branch"]
            require(branch.startswith("practice/"+tag.lower()+"-"),tag+" bad branch")
            head=git(repo,"rev-parse","refs/remotes/local-practice/"+branch.split("/",1)[1])
            require(head==review["head"] and git(repo,"rev-parse",head+"^")==cursor,tag+" head")
            request=(path/"request.txt").read_text(encoding="utf-8")
            require(cursor in request and head in request and branch in request,tag+" request")
            git(repo,"checkout","-q","--detach",cursor)
            git(repo,"apply","--check","--whitespace=error-all",path/"changes.patch")
            git(repo,"apply","--index","--whitespace=error-all",path/"changes.patch")
            require(git(repo,"write-tree")==git(repo,"rev-parse",head+"^{tree}"),tag+" patch differs")
            names=set(git(repo,"diff","--cached","--name-only").splitlines())
            require(names and names<=ALLOWED,tag+" unexpected paths")
            # Only the temporary verification clone is changed here.
            git(repo,"restore","--source=HEAD","--staged","--worktree","--",".")
            after=review["after"]
            if review["merged"]:
                require(git(repo,"show","-s","--format=%P",after)==cursor+" "+head,tag+" merge parents")
                require(git(repo,"rev-parse",after+"^{tree}")==git(repo,"rev-parse",head+"^{tree}"),tag+" merge tree")
                accepted+=1
            else:
                require(after==cursor,tag+" discarded change reached the integration branch")
            cursor=after
            print(tag, "local merge" if review["merged"] else "closed", head[:12])
        require(accepted==8 and git(repo,"rev-parse","refs/remotes/local-practice/integration")==cursor,
                "unexpected final history")
        git(repo,"checkout","-q","--detach",BASE)
        git(repo,"apply","--index","--whitespace=error-all",LAB.parent/"upstream"/"hpcg-spmv-test.patch")
        require(set(git(repo,"diff","--cached","--name-only").splitlines())==ALLOWED,"unexpected public diff")
        tree=git(repo,"write-tree")
        require(tree==git(repo,"rev-parse",cursor+"^{tree}"),"final trees differ")
        print("PASS: 10 local proposals, 8 merged, 2 closed. Final tree:",tree)


if __name__=="__main__":
    main()
