"""分野ごとの問題の正解の再計算。

各モジュールは次の辞書を（必要なものだけ）定義する。checks/test_problem_answers.py が全部をまとめて使う。

- NUMERIC：問題 ID → 正解値を独立に計算する関数
- TRUTH：(問題 ID, 解答欄の番号) → 正解の式が正しいことを確かめる関数 f(expr, symbols)
- CHOICE：問題 ID → 正しい選択肢の番号を計算で決める関数（計算で決まる選択問題のみ）
"""

import importlib
import pkgutil


def collect():
    numeric, truth, choice = {}, {}, {}
    for m in sorted(pkgutil.iter_modules(__path__), key=lambda m: m.name):
        mod = importlib.import_module(f"{__name__}.{m.name}")
        for src, dst in ((getattr(mod, "NUMERIC", {}), numeric), (getattr(mod, "TRUTH", {}), truth), (getattr(mod, "CHOICE", {}), choice)):
            dup = set(src) & set(dst)
            assert not dup, f"{m.name}: 重複した問題 ID {dup}"
            dst.update(src)
    return numeric, truth, choice
