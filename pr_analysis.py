"""Compare two locally available Git commits. Run only for trusted test suites."""
import argparse
import json
import os
from pathlib import Path
import re
import subprocess
import sys
import tempfile


def resolve(repo, ref):
    return subprocess.check_output(
        ["git", "-C", str(repo), "rev-parse", "--verify", "--end-of-options", ref+"^{commit}"],
        stderr=subprocess.PIPE, text=True, timeout=15).strip()


def summarize(report):
    cases = report["cases"]
    failures = [c for c in cases if c["audit"] == "failed"]
    regressions = [c for c in failures if c["baseline"] == "passed"]
    fixed = [c for c in cases if c["audit"] == "passed" and c["baseline"] == "failed"]
    removed = [c for c in cases if c["baseline"] and c["audit"] is None]
    missed = [c for c in failures if not c["selected"]]
    total = sum(c["audit"] is not None for c in cases)
    selected = sum(c["selected"] for c in cases)
    code = 1 if failures or removed else 0
    title = "需要检查" if code else "通过"
    lines = [f"# TraceLens · PR 回归分析 · {title}", "",
             f"基准 {report['base']} → 目标 {report['head']}", "",
             "|目标用例|首轮选中|全量失败|新增失败|恢复|漏检|消失的用例|",
             "|---:|---:|---:|---:|---:|---:|---:|",
             f"|{total}|{selected}|{len(failures)}|{len(regressions)}|{len(fixed)}|{len(missed)}|{len(removed)}|",
             "", "首轮选测后以完整结果验收。新增失败只统计基准通过、目标失败的同名用例。"]
    if report["fallback"]:
        lines.extend(["", "本次回退全量运行。"+ "、".join(report["fallback"])])
    for title, items in (("目标版失败", failures), ("恢复通过", fixed), ("基准用例消失", removed)):
        if items:
            lines.extend(["", "## "+title, ""])
            lines.extend("    "+safe(c["id"]) for c in items[:30])
    if report["ranking"]:
        lines.extend(["","## 优先排查位置","","按融合分降序，最多列五行。",""])
        for point in report["ranking"][:5]:
            lines.append(f"    {safe(point['file'])} · L{point['line']}    {point['scores']['Fusion']:.4f}")
    return code, "\n".join(lines)+"\n"


def safe(value):
    return re.sub(r'[\x00-\x1f\x7f]', ' ', value)[:300]


def analyze(repo, base, head, tests, folder):
    left, right = resolve(repo, base), resolve(repo, head)
    if left == right:
        raise ValueError("两个提交相同")
    env = {k:v for k,v in os.environ.items() if k.upper() in
           ("PATH","SYSTEMROOT","WINDIR","COMSPEC","TEMP","TMP","SYSTEMDRIVE","LANG")}
    env.update(PYTHONUTF8="1", PYTHONUNBUFFERED="1", PYTEST_DISABLE_PLUGIN_AUTOLOAD="1")
    path = folder/"report.json"
    command = [sys.executable,"-B",str(Path(__file__).with_name("local_run.py")),
               str(repo),"--base",left,"--head",right,"--verify-all","--out",str(path),"--tests",*tests]
    with (folder/"pytest.log").open('wb') as log:
        subprocess.run(command,cwd=folder,env=env,stdout=log,stderr=subprocess.STDOUT,
                       check=True,timeout=1300)
    report = json.loads(path.read_text(encoding="utf8"))
    if not report["verified"] or report["base"]!=left or report["head"]!=right:
        raise ValueError("未取得匹配的全量结果")
    return summarize(report)


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("repo",type=Path)
    parser.add_argument("--base",required=True)
    parser.add_argument("--head",required=True)
    parser.add_argument("--tests",nargs="+",default=["tests"])
    parser.add_argument("--out",required=True,type=Path)
    args=parser.parse_args()
    repo=args.repo.resolve()
    out=args.out.resolve()
    if out.exists() or out.is_relative_to(repo):
        parser.error("输出目录须位于目标仓库之外，并使用新目录名")
    if any(Path(p).is_absolute() or '..' in Path(p).parts or p.startswith('-') for p in args.tests):
        parser.error("测试路径应相对于仓库根目录")
    out.parent.mkdir(parents=True,exist_ok=True)
    with tempfile.TemporaryDirectory(dir=out.parent) as tmp:
        stage=Path(tmp)/'result'
        stage.mkdir()
        try:
            code,markdown=analyze(repo,args.base,args.head,args.tests,stage)
        except (OSError,ValueError,KeyError,subprocess.SubprocessError) as exc:
            code=2
            markdown=f"# TraceLens · 分析未完成\n\n{type(exc).__name__}。请检查提交、依赖与测试范围。若已启动测试，请查看本地 pytest.log。\n"
        (stage/'summary.md').write_text(markdown,encoding='utf8')
        stage.rename(out)
    print(out/'summary.md')
    return code


if __name__=='__main__':
    sys.exit(main())
