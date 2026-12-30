"""入门练习：判断一次程序改动有没有把原本通过的查询弄错。"""
import json
from pathlib import Path


def classify(old_ok: bool, new_ok: bool) -> str:
    if old_ok and not new_ok:
        return "退步"
    if not old_ok and new_ok:
        return "改善"
    return "保持正确" if new_ok else "仍有错误"


def passes(observed, expected):
    return all(observed.get(key) == value for key, value in expected.items())


if __name__ == "__main__":
    path = Path(__file__).parent / "evidence" / "results.json"
    data = json.loads(path.read_text(encoding="utf-8"))
    for case in data["cases"]:
        good = [passes(case[name], case["expected"]) for name in ("before", "after", "trial", "refined")]
        print(case["id"], " → ".join(classify(x,y) for x,y in zip(good,good[1:])), case["question"])
