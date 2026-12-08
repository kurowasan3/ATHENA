"""講義の「実装」ブロックにある Python コードが、そのまま実行できることを確かめる。"""

import re

import pytest

from conftest import ROOT

LECTURES = sorted((ROOT / "content" / "fields").glob("*/ch*/*.md"))
CODE = re.compile(r"```python\n(.*?)```", re.S)


def blocks():
    for path in LECTURES:
        for i, code in enumerate(CODE.findall(path.read_text(encoding="utf-8"))):
            yield pytest.param(code, id=f"{path.relative_to(ROOT)}#{i + 1}")


@pytest.mark.parametrize("code", list(blocks()))
def test_lecture_code_blocks_run(code, capsys):
    exec(compile(code, "<lecture>", "exec"), {"__name__": "__lecture__"})
    out = capsys.readouterr().out
    assert out.strip(), "実装例は結果を表示すること"
