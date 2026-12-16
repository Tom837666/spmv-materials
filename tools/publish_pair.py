"""Publish ONLY this pair of clean Git repositories to the authenticated owner's private space."""
import subprocess as sp
import os,sys,json,shutil

from pathlib import Path
folder=Path(__file__).resolve().parents[2]
root=folder.parent
ghdir=root/"work"/"gh"/"bin"
os.environ["PATH"]=str(ghdir)+os.pathsep+os.environ["PATH"]
os.environ["GH_NO_UPDATE_NOTIFIER"]="1"
os.environ["GH_HOST"]="github.com"
os.environ["GIT_TERMINAL_PROMPT"]="0"

def out(*args,cwd=None):
    return sp.check_output(args,cwd=cwd,encoding="utf-8").strip()

def publish():
    if not shutil.which("gh"):
        raise RuntimeError("Install GitHub CLI from https://cli.github.com and try again.")
    if not shutil.which("git"):
        raise RuntimeError("Git for Windows is required.")
    if sp.run(["gh","api","user","--silent"],stdout=sp.DEVNULL,stderr=sp.DEVNULL).returncode:
        sp.run(["gh","auth","login","--hostname","github.com","--git-protocol","https",
                "--web","--skip-ssh-key"],check=True)
    os.environ["GH_PROMPT_DISABLED"]="1"
    owner=out("gh","api","user","--jq",".login")
    print("Authenticated owner:", owner, flush=True)
    targets={"spmv-core":"OpenMP and AVX2 CSR SpMV kernels, correctness tests and reproducible benchmarks",
             "spmv-materials":"SpMV project report, presentation and measured results"}
    print("Target: two PRIVATE repositories under "+owner+": spmv-core, spmv-materials.")
    if "--check" not in sys.argv and input("Type the GitHub username shown above to publish: ").strip()!=owner:
        print("Cancelled without publishing.")
        return
    known={}
    for repo in targets:
        p=folder/repo
        if out("git","status","--porcelain",cwd=p) or out("git","branch","--show-current",cwd=p)!="main":
            raise RuntimeError("Review uncommitted changes or branch in "+repo)
        slug=owner+"/"+repo
        remote=out("git","remote",cwd=p)
        if not remote:
            test=sp.run(["gh","api","repos/"+slug,"--silent"],capture_output=True,text=True)
            if test.returncode==0:
                raise RuntimeError("Repository already exists. No overwrite: "+slug)
            if "404" not in test.stderr:
                raise RuntimeError("Cannot verify name availability. "+test.stderr)
        elif remote!="origin" or out("git","remote","get-url","origin",cwd=p)!="https://github.com/"+slug+".git":
            raise RuntimeError("Review existing remote of "+repo)
        if remote and out("git","remote","get-url","--push","origin",cwd=p)!="https://github.com/"+slug+".git":
            raise RuntimeError("Unexpected push URL")
        known[repo]=remote
    if "--check" in sys.argv:
        print("Preflight complete. Nothing was uploaded.")
        return
    for repo,desc in targets.items():
        p=folder/repo
        slug=owner+"/"+repo
        if not known[repo]:
            created=json.loads(out("gh","api","user/repos","-f","name="+repo,"-F","private=true","-f","description="+desc))
            if not created["private"] or created["full_name"]!=slug or created["clone_url"]!="https://github.com/"+slug+".git":
                raise RuntimeError("Review visibility and owner")
            sp.run(["git","remote","add","origin",created["clone_url"]],cwd=p,check=True)
        state=json.loads(out("gh","api","repos/"+slug))
        if state["visibility"]!="private" or state["full_name"]!=slug:
            raise RuntimeError("Private repository check failed")
        if out("git","remote","get-url","--push","origin",cwd=p)!="https://github.com/"+slug+".git":
            raise RuntimeError("The push address does not match the private repository.")
        git=["git","-c","credential.helper=","-c","credential.helper=!gh auth git-credential"]
        sp.run(git+["push","--set-upstream","origin","main"],check=True,cwd=p)
        sha=out("git","rev-parse","HEAD",cwd=p)
        if out("gh","api","repos/"+slug+"/commits/main","--jq",".sha")!=sha:
            raise RuntimeError("Remote revision check failed")
        print("Verified private",state["html_url"],sha)
if __name__=="__main__":
    try:
        publish()
    except (RuntimeError, OSError, sp.CalledProcessError) as exc:
        print("Stopped:", exc, file=sys.stderr)
        sys.exit(1)
