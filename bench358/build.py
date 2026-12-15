import os, json, sys, shutil, subprocess as sp, tempfile, time
from pathlib import Path

root = Path(__file__).resolve().parent
base = "5e83ba2e03f7d396e577f7f8ab0d64c072a81df5"
pr = "72a62600bd3c420a673fe3286263964053061599"
repo_path = os.getenv("REPO")
artifacts = root / "out"
artifacts.mkdir(exist_ok=True)
suites = sys.argv[1:] or ["docs", "typed"]
assert all(s in ("docs","typed") for s in suites)
def build():
    tmp = Path(tempfile.mkdtemp(prefix="build-",dir=artifacts))
    repo = tmp / "repo"
    if repo_path:
        sp.run(["git", "clone", "--quiet", "--no-checkout", repo_path, repo],check=True)
    else:
        sp.run(["git", "clone", "-q", "--no-checkout", "https://github.com/pydantic/jiter.git", repo],check=True)
        sp.run(["git", "fetch", "-q", "origin", "refs/pull/358/head"],cwd=repo,check=True)
    sp.run([sys.executable, root / "generate.py"],check=True)
    shutil.copytree(root / "typed", tmp / "typed")
    sp.run(["rustc","-Vv"],check=True)
    for side, commit in [("base",base),("pr",pr)]:
        sp.run(["git","checkout","--quiet","--detach",commit], cwd=repo,check=True)
        if side == "base":
            sp.run(["git","apply",root / "deserialize.patch"],cwd=repo,check=True)
        sp.run(["git","diff","--exit-code",commit,"--","crates/jiter/src"],cwd=repo,check=True)
        for suite in suites:
            docs = suite == "docs"
            cmd = (["bench","-p","jiter","-F","python,serde","--bench","deserialize","--no-run"]
                   if docs else ["build","--release"])
            wd = repo if docs else tmp/"typed"
            env = dict(os.environ,CARGO_TARGET_DIR=os.getenv("TARGET_"+suite.upper(),str(tmp/("target-"+suite))))
            print(side,commit,suite,flush=True)
            r = sp.run(["cargo",*cmd,"--locked","--message-format=json-render-diagnostics"],cwd=wd,env=env,stdout=sp.PIPE,text=True,check=True)
            exe, = [x["executable"] for x in map(json.loads,r.stdout.splitlines()) if x.get("executable") and x["target"]["name"]==("deserialize" if docs else "serde-tune")]
            shutil.copy2(exe,artifacts/(side+"-"+suite+(".exe" if os.name=="nt" else "")))
        time.sleep(0.1)
    if "docs" in suites:
        (artifacts / "documents-dir").write_text(str(repo / "crates/jiter"))
    print("Built", *suites, "in", artifacts)

if __name__ == "__main__":
    build()
