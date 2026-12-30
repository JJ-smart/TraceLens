"""TraceLens 本地比较接口。只处理数据，不执行上传的代码。"""
import json
from pathlib import Path
from fastapi import FastAPI
from fastapi.responses import FileResponse, RedirectResponse
from pydantic import BaseModel, Field, model_validator, StrictInt, StrictStr
from compare import classify, passes

ROOT = Path(__file__).resolve().parent
app = FastAPI(title="TraceLens", version="0.6")
Args = dict[str, StrictStr | StrictInt]


class Target(BaseModel):
    tool: str = Field(min_length=1)
    args: Args
    missing: list[str]


class Steps(BaseModel):
    rule: Args | None
    merge: Args | None


from tracelens_sdk import fingerprint


class Source(BaseModel):
    file: str = Field(min_length=1, max_length=255, pattern=r"^[^/\\]+$")
    function: str = Field(min_length=1, max_length=255)
    start: StrictInt = Field(ge=1,le=10000000)
    lines: list[str] = Field(min_length=1,max_length=500)
    executed: list[StrictInt] = Field(max_length=500)
    called_from: StrictInt | None = Field(default=None,ge=1,exclude_if=lambda x:x is None)
    children: list["Source"] = Field(default_factory=list, max_length=100, exclude_if=lambda value: not value)

    @model_validator(mode="after")
    def check_lines(self):
        if any(c.called_from is not None and c.called_from not in self.executed for c in self.children):
            raise ValueError("子函数调用点必须在父函数的执行行内")
        if not all(self.start <= n < self.start+len(self.lines) for n in self.executed):
            raise ValueError("执行行超出源码范围")
        return self


class Run(Target):
    source: Source | None = None
    trace: Steps


class Pair(BaseModel):
    id: str = Field(min_length=1, pattern=r"^\S+$")
    expected: Target
    baseline: Run
    candidate: Run
    binding: str | None = None
    context: str | None = Field(default=None,max_length=800,exclude_if=lambda x:x is None)

    @model_validator(mode="after")
    def check_binding(self):
        if self.context is not None and not self.binding:
            raise ValueError("上下文必须与样本一起绑定")
        for run in (self.baseline,self.candidate):
            if run.source and run.source.called_from is not None:
                raise ValueError("根节点没有上游调用点")
            stack = [(run.source, 1)] if run.source else []
            size = 0
            while stack:
                node, depth = stack.pop()
                size += 1
                if depth > 12 or size > 100:
                    raise ValueError("调用树超过 12 层或 100 个节点")
                stack.extend((child,depth+1) for child in node.children)
        if self.baseline.source or self.candidate.source or self.binding is not None:
            if not (self.baseline.source and self.candidate.source):
                raise ValueError("需提供两版源码")
            if self.binding != fingerprint(self.model_dump(exclude={"binding"})):
                raise ValueError("源码与结果校验不一致，请重新采集")
        return self


class Batch(BaseModel):
    cases: list[Pair] = Field(min_length=1, max_length=500)

    @model_validator(mode="after")
    def unique_ids(self):
        if len({row.id for row in self.cases}) != len(self.cases):
            raise ValueError("同一批次中的用例编号不能重复")
        return self


def first_difference(left, right):
    """按记录顺序比较可观察值。新增步骤也算差异，不等于原因。"""
    for name, x, y in [
        ("规则解析", left.trace.rule, right.trace.rule),
        ("参数合并", left.trace.merge, right.trace.merge),
        ("最终工具", left.tool, right.tool),
        ("最终参数", left.args, right.args),
        ("缺失字段", left.missing, right.missing),
    ]:
        if x != y:
            return {"stage": name, "before": x, "after": y}
    return None


@app.post("/api/compare")
def compare(batch: Batch):
    counts = dict.fromkeys(["改善", "退步", "保持正确", "仍有错误"], 0)
    rows = []
    for row in batch.cases:
        expected = row.expected.model_dump()
        left, right = row.baseline, row.candidate
        old = passes(left.model_dump(), expected)
        new = passes(right.model_dump(), expected)
        label = classify(old, new)
        counts[label] += 1
        rows.append(dict(id=row.id, status=label, old_ok=old, new_ok=new,
                         first_difference=first_difference(left, right)))
    return {"counts": counts, "cases": rows}


@app.get("/api/sample")
def sample():
    data = json.loads((ROOT/"evidence/results.json").read_text(encoding="utf8"))
    return {"cases": [Pair(id=c["id"], expected=c["expected"], baseline=c["before"],
                           candidate=c["after"]) for c in data["cases"]]}


@app.get("/", include_in_schema=False)
def index():
    return RedirectResponse("/runs#overview",status_code=307)


@app.get("/experiment",include_in_schema=False)
def experiment():
    return FileResponse(ROOT/"index.html", headers={"Cache-Control":"no-store"})


@app.get("/evidence/results.json", include_in_schema=False)
def results():
    return FileResponse(ROOT/"evidence/results.json")


@app.get("/README.md", include_in_schema=False)
def guide():
    return FileResponse(ROOT/"README.md", media_type="text/plain; charset=utf-8")


import sqlite3
from contextlib import contextmanager
from datetime import datetime, timezone
from fastapi import HTTPException

DB = ROOT / "local" / "comparisons.sqlite"


class NamedBatch(Batch):
    name: str = Field(min_length=1, max_length=80, pattern=r"\S")


@contextmanager
def database():
    DB.parent.mkdir(exist_ok=True)
    conn=sqlite3.connect(DB,timeout=5)
    conn.row_factory=sqlite3.Row
    try:
        with conn:
            conn.execute("""CREATE TABLE IF NOT EXISTS comparisons (
              id INTEGER PRIMARY KEY, name TEXT NOT NULL, created TEXT NOT NULL,
              total INTEGER NOT NULL, regressions INTEGER NOT NULL, snapshot TEXT NOT NULL)""")
            conn.execute("""CREATE TABLE IF NOT EXISTS graphs (
              id INTEGER PRIMARY KEY, repo TEXT NOT NULL, sha TEXT NOT NULL,
              created TEXT NOT NULL, payload TEXT NOT NULL, UNIQUE(repo,sha))""")
            yield conn
    finally:
        conn.close()


@app.post("/api/runs",status_code=201)
def save_run(batch:NamedBatch):
    result=compare(batch)
    snapshot=json.dumps(dict(input=batch.model_dump(),result=result),ensure_ascii=False)
    if len(snapshot.encode())>4_000_000:
        raise HTTPException(413,"结果过大，请拆分批次")
    with database() as conn:
        cur=conn.execute("INSERT INTO comparisons(name,created,total,regressions,snapshot) VALUES(?,?,?,?,?)",
           (batch.name.strip(),datetime.now(timezone.utc).isoformat(),len(batch.cases),result["counts"]["退步"],snapshot))
        return {"id":cur.lastrowid}


@app.post("/api/semantic")
def semantic(batch:Batch):
    from semantic_adapter import adapt
    if len(batch.model_dump_json().encode())>4_000_000:
        raise HTTPException(413,"结果过大，请拆分批次")
    try:
        return adapt(batch)
    except ValueError as e:
        raise HTTPException(422,str(e)) from e


@app.get("/healthz")
def health():
    with database() as conn:
        conn.execute("SELECT 1 FROM comparisons LIMIT 1")
    return {"status":"ok"}


@app.get("/api/runs")
def history():
    with database() as conn:
        return [dict(r) for r in conn.execute("SELECT id,name,created,total,regressions FROM comparisons ORDER BY id DESC")]


@app.get("/api/runs/{run_id}")
def get_run(run_id:int):
    with database() as conn:
        row=conn.execute("SELECT snapshot FROM comparisons WHERE id=?",(run_id,)).fetchone()
    if row is None:
        raise HTTPException(404,"记录不存在")
    return json.loads(row[0])


@app.get("/api/shipping")
def shipping():
    return Batch.model_validate_json((ROOT/"shipping-tree.json").read_text(encoding="utf8"))


@app.get("/runs",include_in_schema=False)
def desk():
    return FileResponse(ROOT/"runs.html")


class RepoRequest(BaseModel):
    repo: str = Field(max_length=220)
    ref: str = Field(default="HEAD",max_length=100)


@app.post("/api/repos/graph")
def github_graph(body: RepoRequest):
    from repo_graph import import_repo
    from urllib.error import HTTPError, URLError
    from zipfile import BadZipFile
    try:
        result = import_repo(body.repo,body.ref)
    except HTTPError as exc:
        raise HTTPException(502,f"GitHub 返回 HTTP {exc.code}，请检查仓库、版本或访问配额") from exc
    except (URLError, TimeoutError, BadZipFile) as exc:
        raise HTTPException(502,"下载 GitHub 快照失败") from exc
    except ValueError as exc:
        raise HTTPException(422,str(exc)) from exc


    with database() as conn:
        conn.execute("""INSERT INTO graphs(repo,sha,created,payload) VALUES(?,?,?,?)
            ON CONFLICT(repo,sha) DO UPDATE SET created=excluded.created,payload=excluded.payload""",
            (result["repo"],result["sha"],datetime.now(timezone.utc).isoformat(),
             json.dumps(result,ensure_ascii=False)))
    return result


@app.get("/api/repos/history")
def repo_history():
    with database() as conn:
        return [dict(row) for row in conn.execute("SELECT id,repo,sha,created FROM graphs ORDER BY created DESC")]


@app.get("/api/repos/history/{snapshot_id}")
def repo_snapshot(snapshot_id:int):
    with database() as conn:
        row=conn.execute("SELECT payload FROM graphs WHERE id=?",(snapshot_id,)).fetchone()
    if not row:
        raise HTTPException(404,"快照不存在")
    return json.loads(row[0])


if (ROOT/"runner.py").is_file():
    from runner import router
    app.include_router(router)


if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="127.0.0.1", port=18084)

