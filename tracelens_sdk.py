"""TraceLens 本地采集器。复制此文件到自己的 Python 项目，只传入可信的同步函数。"""
import hashlib
import inspect
import json
import sys
from pathlib import Path


def fingerprint(value):
    raw = json.dumps(value, sort_keys=True, ensure_ascii=False, separators=(",", ":"))
    return hashlib.sha256(raw.encode()).hexdigest()


def capture(func, *args, **kwargs):
    """保留单函数接口；多层采集请用 capture_tree。"""
    return capture_tree([func], func, *args, **kwargs)


def capture_tree(watch, func, /, *args, **kwargs):
    """只采集显式列出的同步函数，每次直接调用独立保存，不记录局部变量。"""
    specs = {}
    for fn in [func, *watch]:
        if not inspect.isfunction(fn) or any(check(fn) for check in (
            inspect.iscoroutinefunction, inspect.isgeneratorfunction, inspect.isasyncgenfunction
        )):
            raise TypeError("需要普通同步 Python 函数")
        lines, start = inspect.getsourcelines(fn.__code__)
        specs[fn.__code__] = dict(file=Path(fn.__code__.co_filename).name,
                                  function=fn.__name__, start=start,
                                  lines=[s.rstrip("\r\n") for s in lines])
    if sys.gettrace() is not None:
        raise RuntimeError("请退出调试模式后再运行采集器")
    active, roots = {}, []
    count = 0
    overflow = False

    def trace(frame, event, arg):
        nonlocal count, overflow
        if event == "call":
            if frame.f_code not in specs:
                return None
            if not roots and frame.f_code is func.__code__:
                siblings, depth = roots, 0
            elif frame.f_back in active:
                parent, parent_depth = active[frame.f_back]
                siblings = parent.setdefault("children", [])
                depth = parent_depth + 1
            else:
                return None
            if count >= 100 or depth >= 12:
                overflow = True
                return None
            count += 1
            node = dict(specs[frame.f_code], executed=[])
            if depth:
                node['called_from']=frame.f_back.f_lineno
            siblings.append(node)
            active[frame] = (node, depth)
        elif event == "line":
            seen = active[frame][0]["executed"]
            if frame.f_lineno not in seen:
                seen.append(frame.f_lineno)
        elif event == "return":
            active.pop(frame,None)
        return trace

    sys.settrace(trace)
    try:
        out = func(*args, **kwargs)
    finally:
        sys.settrace(None)
        active.clear()
    if overflow:
        raise ValueError("采集超限，请减少监控范围（100 次调用、12 层）")
    run = dict(tool=out["tool"], args=out["args"], missing=out.get("missing", []),
               trace=out.get("trace", {"rule": None, "merge": None}),source=roots[0])
    return json.loads(json.dumps(run,ensure_ascii=False))


def pair(case_id, expected, baseline, candidate, *, context=None):
    item = dict(id=case_id, expected=expected, baseline=baseline, candidate=candidate)
    if context is not None:
        item['context']=context
    return dict(**item, binding=fingerprint(item))


def export(path, cases):
    Path(path).write_text(json.dumps({"cases": cases},ensure_ascii=False,indent=2),encoding="utf8")
