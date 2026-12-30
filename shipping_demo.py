"""金额与运费单位均为分。两个版本仅在最后一层的比较符号上不同。"""
from pathlib import Path
from tracelens_sdk import capture_tree, export, pair


class Legacy:
    @staticmethod
    def fee(amount):
        if amount >= 9900:
            return 0
        return 800


class Updated:
    @staticmethod
    def fee(amount):
        if amount > 9900:
            return 0
        return 800


def quote(amount, pricing):
    return {"fee": pricing(amount)}


def checkout(amount, pricing):
    return {"tool": "shipping", "args": quote(amount, pricing)}


def original(amount):
    return checkout(amount, Legacy.fee)


def snapshot(amount, pricing):
    return capture_tree([quote, pricing], checkout, amount, pricing)


if __name__ == "__main__":
    cases=[]
    for amount, expected_fee in [(9899,800),(9900,0),(9901,0)]:
        expected={"tool":"shipping","args":{"fee":expected_fee},"missing":[]}
        cases.append(pair(f"订单-{amount}分",expected,snapshot(amount,Legacy.fee),snapshot(amount,Updated.fee), context="shipping fee for order amount"))
    export(Path(__file__).with_name("shipping-tree.json"),cases)
