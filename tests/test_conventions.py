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


AGENT = ROOT / "agent"
INDEX_LITERAL = re.compile(r"""["'][^"'\n]*index\.html["']""")
WRITE_CALL = re.compile(r"""\bopen\([^)]*["'][rb+]*[wax]|\.write_(text|bytes)\(""")
READ_CALL = re.compile(r"""\bopen\(|\.read_(text|bytes)\(""")


class AgentStaysOffThePage(unittest.TestCase):
    """agent/ 和 index.html 只在 HTTP 相遇：main.py 可以把頁面原封不動傳給瀏覽器，其他都不行。"""

    def test_only_main_py_names_index_html(self):
        bad = [
            f"agent/{p.name}"
            for p in sorted(AGENT.glob("*.py"))
            if p.name != "main.py" and INDEX_LITERAL.search(p.read_text(encoding="utf-8"))
        ]
        self.assertEqual(
            bad,
            [],
            "只有 agent/main.py 可以在程式裡指向 index.html（給本機完整服務原樣回傳）。"
            "其他模組要跟網頁互動，請走 api.py 的 HTTP 介面，不要讀檔或解析 index.html。",
        )

    def test_main_py_serves_files_unchanged(self):
        text = (AGENT / "main.py").read_text(encoding="utf-8")
        self.assertIsNone(
            READ_CALL.search(text),
            "agent/main.py 只能用 FileResponse 原樣回傳前端檔案，不要 open()／read_text() 去讀或改內容。",
        )

    def test_agent_never_writes_outside_its_cache(self):
        bad = [
            f"agent/{p.name}"
            for p in sorted(AGENT.glob("*.py"))
            if WRITE_CALL.search(p.read_text(encoding="utf-8"))
        ]
        self.assertEqual(
            bad,
            [],
            "agent/ 對 agenda.csv 與前端檔案都是唯讀。唯一會寫的是 rag.py 的向量索引快取（agent/.index/），"
            "走 vector store 的 .dump()，不要另外 open(..., 'w')。",
        )


class TopicChipsUseSynonyms(unittest.TestCase):
    """回放頁的主題標籤只是預設的搜尋詞，要靠 SEARCH_SYN 才能同時找到中英文講題。"""

    def test_every_chip_term_is_a_synonym(self):
        text = INDEX.read_text(encoding="utf-8")
        syn = re.search(r"const SEARCH_SYN = \[(.*?)\n\];", text, re.S)
        chips = re.search(r"const TOPIC_CHIPS = \[(.*?)\n\];", text, re.S)
        self.assertTrue(syn and chips, "找不到 SEARCH_SYN 或 TOPIC_CHIPS，改名了就一起改這個測試。")
        words = set(re.findall(r'"([^"]+)"', syn.group(1)))
        # 每個標籤是 [中文名稱, 中文搜尋詞, English label, English term]，兩個搜尋詞都要檢查
        rows = re.findall(r'\["[^"]+",\s*"([^"]+)",\s*"[^"]+",\s*"([^"]+)"\]', chips.group(1))
        terms = [t for row in rows for t in row]
        self.assertTrue(terms)
        missing = [t for t in terms if t.lower() not in words]
        self.assertEqual(
            missing,
            [],
            "TOPIC_CHIPS 的搜尋詞要在 SEARCH_SYN 的某一組裡，不然只會比對到字面（中文詞找不到英文講題）。"
            "把它加進對應的同義詞組，或換成組裡已有的詞。",
        )


if __name__ == "__main__":
    unittest.main()
