"""Index a pinned public GitHub snapshot without importing repository code."""
import ast
import io
import subprocess
import re
from pathlib import PurePosixPath

from urllib.request import Request, urlopen
from zipfile import ZipFile

REPO = re.compile(r"(?:https://github\.com/)?([\w-]+)/([\w.-]+)/?", re.ASCII)
REF = re.compile(r"[a-zA-Z0-9_./-]{1,100}")


def fetch(url, limit):
    with urlopen(Request(url, headers={"User-Agent": "TraceLens"}), timeout=12) as response:
        data = response.read(limit + 1)
    if len(data) > limit:
        raise ValueError("仓库超过导入大小上限")
    return data


FUNCTIONS = (ast.FunctionDef, ast.AsyncFunctionDef)


def module_info(path):
    parts = list(PurePosixPath(path).with_suffix("").parts)
    if parts[0] == "src" and len(parts)>1:
        parts.pop(0)
    package = parts[:-1]
    return (".".join(package if parts[-1]=="__init__" else parts), package)


def imports(tree, package):
    bindings = {}
    for stmt in tree.body:
        if isinstance(stmt, ast.Import):
            for entry in stmt.names:
                first = entry.name.split(".")[0]
                bindings[entry.asname or first] = entry.name if entry.asname else first
        if isinstance(stmt, ast.ImportFrom):
            if stmt.level > len(package):
                continue
            prefix = package[:len(package)+1-stmt.level] if stmt.level else []
            for entry in stmt.names:
                if entry.name != "*":
                    bindings[entry.asname or entry.name] = ".".join(
                        filter(None,[*prefix,stmt.module,entry.name]))
    return bindings


def walk_body(fn):
    pending = list(fn.body)
    while pending:
        part = pending.pop()
        yield part
        if not isinstance(part, (*FUNCTIONS, ast.ClassDef, ast.Lambda)):
            pending.extend(ast.iter_child_nodes(part))


def index(files, tests=None):
    nodes, edges, symbols, functions = [], set(), {}, []
    tests = tests or {}
    exports = {}
    for path, source in {**files, **tests}.items():
        try:
            tree = ast.parse(source)
        except (SyntaxError, ValueError, RecursionError):
            continue
        module, package = module_info(path)
        aliases = imports(tree, package)
        if path.endswith("/__init__.py"):
            for alias,target in aliases.items():
                exports[f"{module}.{alias}"] = target
        for item in tree.body:
            cls = item.name if isinstance(item,ast.ClassDef) else ""
            for fn in item.body if cls else [item]:
                if not isinstance(fn,FUNCTIONS):
                    continue
                name = f"{cls}.{fn.name}" if cls else fn.name
                qualified = f"{module}.{name}"
                if qualified in symbols:
                    symbols[qualified] = None
                    continue
                if len(nodes)>=(750 if path in tests else 250):
                    continue
                key = f"{path}:{fn.lineno}"
                nodes.append(dict(id=key,name=name,file=path,line=fn.lineno))
                symbols[qualified] = key
                functions.append((key,module,cls,aliases,fn))

    for caller,module,cls,aliases,fn in functions:
        body = list(walk_body(fn))
        shadow = {n.id for n in body if isinstance(n,ast.Name) and isinstance(n.ctx,ast.Store)}
        shadow.update(a.arg for a in ast.walk(fn.args) if isinstance(a,ast.arg))
        args = fn.args.posonlyargs + fn.args.args
        for node in body:
            if not isinstance(node,ast.Call):
                continue
            expr = node.func
            suffix = []
            while isinstance(expr,ast.Attribute):
                suffix.append(expr.attr)
                expr = expr.value
            if not isinstance(expr,ast.Name):
                continue
            first = expr.id
            if cls and args and first in ('self','cls') and args[0].arg==first:
                prefix = f"{module}.{cls}"
            elif first in shadow:
                continue
            else:
                prefix = aliases.get(first,f"{module}.{first}")
            ref = ".".join([prefix,*reversed(suffix)])
            visited = set()
            while ref in exports and ref not in visited and ref not in symbols:
                visited.add(ref)
                ref = exports[ref]
            target = symbols.get(ref)
            if target:
                edges.add((caller,target))
    degree = dict.fromkeys((n["id"] for n in nodes),0)
    for left,right in edges:
        degree[left]+=1
        degree[right]+=1
    nodes.sort(key=lambda node:-degree[node["id"]])
    return nodes, sorted(edges)



def import_repo(repo, ref):
    match = REPO.fullmatch(repo.strip())
    if not match or not REF.fullmatch(ref):
        raise ValueError("请输入公开 GitHub 仓库与有效的分支、标签或提交")
    owner, name = match.groups()
    name = name.removesuffix(".git")
    if name in ("", ".", ".."):
        raise ValueError("仓库名称无效")
    repo = f"{owner}/{name}"
    sha = ref.lower()
    if not re.fullmatch("[a-f0-9]{40}", sha):
        try:
            refs = ["HEAD"] if ref == "HEAD" else [f"refs/heads/{ref}", f"refs/tags/{ref}", f"refs/tags/{ref}^{{}}"]
            if ref.startswith(("refs/heads/", "refs/tags/")):
                refs = [ref, ref+"^{}"]
            result = subprocess.run(
                ["git","-c","credential.helper=","-c","credential.interactive=never",
                 "ls-remote","--exit-code",f"https://github.com/{repo}.git",*refs],
                capture_output=True,text=True,timeout=15,check=True)
        except (FileNotFoundError, subprocess.TimeoutExpired, subprocess.CalledProcessError) as exc:
            raise ValueError("无法解析公开仓库版本。请检查 Git、版本名称或输入完整提交 SHA") from exc
        matches = dict((name, value) for value,name in (line.split() for line in result.stdout.splitlines()))
        exact = [name for name in refs if name in matches and not name.endswith("^{}")]
        if len(exact) != 1:
            raise ValueError("分支和标签同名，请输入带 refs 前缀的版本名或完整提交 SHA")
        sha = matches.get(exact[0]+"^{}",matches[exact[0]])
    if not re.fullmatch("[a-f0-9]{40}", sha):
        raise ValueError("GitHub 返回了无效提交")
    archive = fetch(f"https://codeload.github.com/{repo}/zip/{sha}", 12_000_000)
    files, tests = {}, {}
    with ZipFile(io.BytesIO(archive)) as bundle:
        for item in bundle.infolist():
            path = PurePosixPath(item.filename)
            if len(path.parts)<2 or path.suffix != ".py" or item.file_size > 160_000:
                continue
            relative = PurePosixPath(*path.parts[1:])
            if any(p in ("vendor",".venv","..") for p in relative.parts):
                continue
            is_test = relative.name.startswith("test_") or relative.name.endswith("_test.py")
            if not is_test and any(p in ("tests","test") for p in relative.parts):
                continue
            bucket = tests if is_test else files
            if len(bucket) < (60 if is_test else 120):
                bucket[relative.as_posix()] = bundle.read(item).decode("utf-8",errors="replace")
    nodes,edges=index(files,tests)
    functions=[n for n in nodes if n["file"] in files]
    production={n["id"] for n in functions}
    links={}
    for caller,callee in edges:
        if callee in production:
            links.setdefault(caller,[]).append(callee)
    cases=[]
    for n in nodes:
        if n["file"] in tests and n["name"].split(".")[-1].startswith("test_"):
            cases.append(dict(name=n["file"]+"::"+n["name"].replace(".","::"),
                              hits=links.get(n["id"],[])))
    return dict(repo=repo,sha=sha,nodes=functions,files=len(files),testFiles=len(tests),
                cases=cases,edges=[(a,b) for a,b in edges if a in production and b in production])
