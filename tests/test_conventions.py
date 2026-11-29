"""CLAUDE.md 裡「不要這樣寫」的規則，能用程式判斷的都放在這裡。

失敗訊息寫的是該怎麼改，不只是哪裡錯，讓撞到的人（或 agent）直接照著修。
新增一條規則時，先把 repo 裡既有的違規清掉，否則下一個改動會照著舊寫法抄。
"""

import hashlib
import re
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
INDEX = ROOT / "index.html"

# archive/2025/ 是凍結的 2025 版網站。真的要改（幾乎不會），改完把這裡換成新值，
# 讓這個決定在 PR diff 裡看得到。
ARCHIVE_2025_SHA256 = "bb1bac2b276b1742ef216c61f2e670331691fa2b02cb68332adbbbc3712c8eb6"


def tree_sha256(root: Path) -> str:
    h = hashlib.sha256()
    for path in sorted(p for p in root.rglob("*") if p.is_file()):
        h.update(path.relative_to(root).as_posix().encode() + b"\0")
        h.update(path.read_bytes())
        h.update(b"\0")
    return h.hexdigest()


def lines_matching(pattern: str) -> list[tuple[int, str]]:
    rx = re.compile(pattern)
    text = INDEX.read_text(encoding="utf-8")
    return [(n, line.strip()) for n, line in enumerate(text.splitlines(), 1) if rx.search(line)]


def outside(hits: list[tuple[int, str]], allowed: str) -> list[str]:
    ok = re.compile(allowed)
    return [f"index.html:{n}: {line}" for n, line in hits if not ok.search(line)]


class ArchiveIsFrozen(unittest.TestCase):
    def test_archive_2025_unchanged(self):
        self.assertEqual(
            tree_sha256(ROOT / "archive" / "2025"),
            ARCHIVE_2025_SHA256,
            "archive/2025/ 是凍結的 2025 版網站（資料內嵌在它自己的 index.html，架構和現在不同），"
            "不要改它。要改的是今年的網站：場次資料改 agenda.csv，畫面改根目錄的 index.html。",
        )


class IndexHtmlConventions(unittest.TestCase):
    def test_official_links_go_through_officialUrl(self):
        bad = outside(lines_matching(r"\bD\.U\s*\+|\bU\s*\+\s*s\[7\]"), r"^const officialUrl = ")
        self.assertEqual(
            bad,
            [],
            "不要用 D.U + slug 組官方網址：2026 的網址是 ?session=<slug>，重組會產生壞連結。"
            "改用 officialUrl(s)（先用 CSV 的 s[10]，沒有才退回 D.U）。",
        )

    def test_access_goes_through_accOf(self):
        bad = outside(lines_matching(r"\bACCESS\["), r"^const accOf = ")
        self.assertEqual(
            bad,
            [],
            "不要直接用 ACCESS[code]：CSV 可能出現表裡沒有的 event_type，會拿到 undefined。改用 accOf(code)。",
        )

    def test_daymeta_goes_through_dayMeta(self):
        # 允許 build() 裡的指派（DAYMETA[k] = {...}）和 dayMeta 本身。
        bad = outside(lines_matching(r"\bDAYMETA\["), r"^DAYMETA\[\w+\]\s*=[^=]|^const dayMeta = ")
        self.assertEqual(
            bad,
            [],
            "不要直接讀 DAYMETA[key]：CSV 可能有表裡沒有的日期 key。改用 dayMeta(key)，它會給預設值。",
        )

    def test_no_api_key_in_page(self):
        bad = lines_matching(r"\bsk-[A-Za-z0-9_-]{16,}|OPENAI_API_KEY")
        self.assertEqual(
            bad,
            [],
            "index.html 會公開部署，不能出現 API key 或模型設定。AI 模式一律走 agent/api.py 的 /ask，"
            "key 留在跑 agent 的那台機器。",
        )


if __name__ == "__main__":
    unittest.main()
