# 共編行事曆（封存）

2026-11-30 封存。原本放在 repo 根目錄，整組搬到這裡、內容未改：

| 原位置 | 內容 |
|---|---|
| `team/` | 自架伺服器（`python3 -m team.server`）、SQLite `Store`、匯入、啟動器、共編頁 `team/web/` |
| `api/` + `vercel.json` | Vercel 部署（`api/index.py` 重用 `team.server.Handler`，資料存在私有 Vercel Blob） |
| `start.command` / `start.bat` | 本機一鍵啟動 |
| `tests/` | 原本的 `tests/test_team*.py`、`test_launcher.py`、`test_team_frontend.cjs` |

這些程式假設自己在 repo 根目錄（`team.server` 會讀根目錄的 `index.html`、`agenda.csv`），
在這個資料夾裡不能直接執行，CI 也不再跑這些測試。

要恢復：把上面的檔案搬回原位置（`git mv archive/team-calendar/<x> <x>`），並把
`.github/workflows/ci.yml` 的 `node tests/test_team_frontend.cjs` 加回去。根目錄 `index.html` 的
「共編行事曆」入口與 `data-selfhost` 探測也已移除，要一起加回。

Vercel 上已存的共編資料（Blob 裡的 SQLite 檔）不受這次搬移影響。
