# SFF 2026 完整議程（封存）

2026-11-30 起網站只做回放筆記，原本的完整議程（日曆／清單、小幫手 Bot、Tweaks 面板）封存在這裡，
仍可瀏覽：`/archive/2026-agenda/#/agenda`。

- `index.html`：封存當下的頁面，只改了一處——回放筆記的路由（`#/`、`#/r/<id>`）轉回網站首頁。
- `agenda.csv`：封存當下的資料副本；之後根目錄的 `agenda.csv` 再改，這裡不會跟著變。
- 這一版仍用瀏覽器端 Babel，不經 `scripts/build_pages.cjs` 預先編譯，載入會比首頁慢一些。

要恢復成網站的一部分：從封存前的 commit 取回根目錄 `index.html` 的議程元件（`git log -- index.html`）。
