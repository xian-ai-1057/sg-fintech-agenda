# SFF 2026 議程表

**Singapore FinTech Festival 2026**（11/18–11/20，Singapore Expo）的互動式議程視覺化，
外加一支把官網議程抓成 CSV 的 Selenium 爬蟲。

線上版：<https://xian-ai-1057.github.io/sg-fintech-agenda/>
2025 年的議程存檔：<https://xian-ai-1057.github.io/sg-fintech-agenda/archive/2025/>

資料更新：2026-11-18，依[官方議程](https://www.fintechfestival.sg/agenda)重新抓取
482 場（11/18：186、11/19：185、11/20：111）；官網另列 4 場 11/17 的大會前活動（Day 0），不在三天議程內故略過。
477 場有英文說明，其中 86 場的英文與上一版相同、沿用既有繁體中文翻譯；其餘新場次或改寫說明的場次暫顯示英文。
會後補上 **118 場回放重點**（`recap_zh`）：有官方回放的四個舞台——Festival 26 場、
Policy 25 場、FutureMatters 27 場、Frontier 40 場——依回放影片的英文自動字幕整理成繁中摘要，
場次卡片標 `▶ 回放`，點開即可看「一句話結論＋重點」。其他舞台官方沒有錄影。
所有時間皆為新加坡時間（SGT，UTC+8）。

## 資料流

```
                                        ┌──►  index.html（開啟網頁時載入）
scrape_sff_agenda.py  ──►  agenda.csv  ─┤          （純前端介面）
     （Selenium 爬蟲）        （唯一資料來源）  └──►  agent/（自然語言問答）
                                                   （LangChain + OpenAI）
```

**議程內容一律改 `agenda.csv`，不要改 `index.html`。**
`index.html` 只負責顯示：開啟時 `fetch('agenda.csv')`，在瀏覽器裡解析、推導出日期、
場地欄位、主題配色，再交給 React 渲染。想換年份、補場次、修錯字，都只動 CSV。

> 2025 年版是把資料寫死在 HTML 裡的，那一版原封不動收在 `archive/2025/`。

## 本機完整部署（前端 + Agent）

先安裝 Agent 相依並設定 API key：

```bash
python3 -m pip install -r agent/requirements.txt
cp agent/.env.example agent/.env
# 編輯 agent/.env，填入 OPENAI_API_KEY

uvicorn agent.main:app --host 127.0.0.1 --port 8765
# 然後開 http://127.0.0.1:8765/
```

這一個 Uvicorn process 會同時提供議程前端、`agenda.csv`、`GET /health` 與
`POST /ask`。打開右下角 ChatBot 時，前端會探測同源的 Agent API，成功後自動切成 AI 模式。

要讓同一個網路上的手機開啟，改用 `--host 0.0.0.0`，再從手機瀏覽
`http://<這台電腦的區網 IP>:8765/`。前端與 API 同源，因此不需要另外設定 CORS；
畫面寬度 ≤ 720px 時會自動切換手機版。

直接雙擊 `index.html` 仍可手動拖放／選擇 `agenda.csv`，但這種模式不包含 Uvicorn
提供的 Agent API。

手機版預覽：`http://127.0.0.1:8765/?m=1` 強制手機版型，或開
`http://127.0.0.1:8765/mobile-preview`（手機外框預覽）。

## 介面功能

- **簡約通透的設計**：白底、髮絲級格線、系統字體、大量留白；各主題 track
  以柔和淡彩 + 細色條呈現，降低視覺雜訊；
- **兩種視圖可切換**：`Calendar`（時間軸 × 會議室／主舞台，色塊長度對應場次時長）
  與 `List`（時間軸清單），右上角一鍵切換；
- **深色模式**：右上角 ☾／☀ 一鍵切換；
- **Tweaks 微調面板**：強調色、色彩濃度（淡雅／中等／鮮明）、時段高度、欄寬、
  15 分鐘格線等皆可即時調整；
- 以顏色區分各主題 track，🔒 標示邀請制、◆ 標示付費（Premium）場次；
- 同一舞台若有並行場次，會自動拆成多個子欄並排；短場次給最小高度、滑鼠移上展開；
- 點擊任一場次可看**完整活動說明（description）**、講者名單與官方場次連結；
- **講者名單只先顯示前 5 位**，其餘以「… +N」收合，點一下即可展開全部，再點即收合；
- **中／英雙語說明切換**：右上角 `中／EN` 一鍵切換活動說明語言，偏好記在
  `localStorage`，**預設英文**；某場次若沒有中文翻譯，會自動顯示英文；
- **小幫手 Bot**：Agent API 可用時自動切成 **AI 模式**；連線失敗時退回純前端
  關鍵字推薦，不會把 API key 放進瀏覽器。

場次以**分鐘級絕對定位**排版，任何時長（含 5／10 分鐘快講）都精準對位。

### 手機版（響應式，參考 g0v 手機版）

**同一個 `index.html` 會依螢幕寬度（≤ 720px）自動切換版型**，手機上改用更適合直拿瀏覽的
單一直列時間軸：

- **極簡頂部**：一行小標題 + 深色切換鈕；
- **單一直列時間軸**：依起始時段分組（每組標出時段與場次數），每張卡片清楚顯示
  「時間 · 時長 · 主題色點＋名稱 · 舞台」；
- **搜尋 + 篩選**：頂部常駐搜尋框（講題／講者／場地），「篩選」底部彈出面板可多選
  主題與舞台，主題色點同時兼作圖例；
- **詳情**：點卡片以底部彈出式（bottom sheet）開啟，桌機則維持置中視窗。

### 線上部署（Vercel：議程 + 共編行事曆）

repo 根目錄的 `vercel.json` 讓同一份程式部署到 Vercel：靜態頁面照舊，`/team/` 是共編行事曆，
`/api/*` 由 `api/index.py`（Python 標準函式庫，不裝任何套件）處理，邏輯與自架版 `team/server.py` 完全相同。
Vercel Function 沒有持久磁碟，所以共編的 SQLite 資料庫檔存在**私有 Vercel Blob**（`team/blobstore.py`），
寫入時帶 ETag 條件，兩個執行個體同時寫也不會互相覆蓋。

需要的設定（Vercel 專案 → Settings）：

| 項目 | 說明 |
| --- | --- |
| Storage → Blob（private） | 連上專案後自動提供 `BLOB_READ_WRITE_TOKEN` |
| 環境變數 `SFF_ADMIN_PASSWORD` | 第一次使用時建立管理員的密碼（≥ 6 字元）；之後可在網頁「Password · 密碼」更改，環境變數就不再使用 |
| 環境變數 `SFF_AGENT_URL`（選用） | 議程 Agent 的公開網址；沒設時小幫手只用關鍵字模式 |

注意：唯讀請求最多使用 15 秒前的資料副本以節省 Blob 讀取次數，所以其他人的變更最慢約 15 秒後出現；
登入嘗試的速率限制只在同一個 Function 執行個體內計算。

### 線上部署（GitHub Pages）

repo 內含 `.github/workflows/pages.yml`，推送到 `main` 後會自動把整個 repo 根目錄
（含 `agenda.csv` 與 `archive/`）發佈到 GitHub Pages。首次使用需到 repo 的
**Settings → Pages → Build and deployment → Source** 選擇 **GitHub Actions**。

部署前會先跑 `.github/workflows/ci.yml`（Python 測試、ruff、共編頁 DOM 測試、JSX 預先編譯），
任何一項失敗就不部署。每個 PR 也會跑同一份 CI。Vercel 是自己監看 `main` 部署，不受這個檢查擋。

---

## 爬蟲

官網議程頁 <https://www.fintechfestival.sg/agenda> 在 2026 年 10 月改版。
新版列表已包含全部日期、時間、舞台、場地、通行資格、講者與完整說明。
爬蟲讀取每張卡片的 `data-day`，以官方總場數核對完整性，並把省略 am/pm 的
時間（例如 `12:30–4:30pm`）轉為 CSV 兩端完整的格式，避免下午時間解析錯誤。

以下舊版流程仍保留作為相容備援：

- 每次只顯示一天，透過 `?startDate=<epoch-ms>` 切換；
- 場次以**無限捲動**載入（非按鈕分頁）；
- 列表卡片只有標題/時間/track/講者，**完整描述與地點在各場次詳情頁**。

腳本因此分兩階段：先逐日捲動收集列表，再逐一進入詳情頁補抓描述與場地。

### 安裝

```bash
python3 -m pip install -r requirements.txt
```

需已安裝 Google Chrome。Selenium 4 內建 Selenium Manager 會自動下載對應的
chromedriver，無需手動安裝 driver。

### 執行

```bash
python3 scrape_sff_agenda.py                 # 完整抓取 -> agenda.csv
python3 scrape_sff_agenda.py --no-headless   # 顯示瀏覽器視窗（除錯）
python3 scrape_sff_agenda.py -o out.csv --limit-days 1  # 只抓第一天
python3 scrape_sff_agenda.py -o out.csv --skip-details  # 只抓列表，不進詳情頁
python3 scrape_sff_agenda.py -o out.csv --max-sessions 5   # 快速測試
```

抓完重新整理網頁即可看到新資料。

**重跑只保留仍有效的中文翻譯**：`description_zh` 是另外維護的欄位，官網沒有這個資料。
腳本寫檔前會讀現有 CSV，依穩定的 AGND 場次編號比對，即使標題改名、網址 slug
改變仍能識別。只有英文說明未改動時才沿用翻譯；新增、改寫或撤下的說明留白，
介面會顯示最新英文，待重新翻譯後補入。

官方總場數不符、日期缺漏或重要欄位不完整時，爬蟲不會寫入資料。
`--limit-days`、`--max-sessions`、`--skip-details` 等除錯選項須另指定 `-o out.csv`，
不可覆蓋正式的 `agenda.csv`。回歸測試：`python3 -m unittest discover -s tests -v`。

一筆場次都沒抓到時，腳本會**以非零狀態碼結束、且不覆蓋現有的 `agenda.csv`**，
並列出該檢查的 CSS 選擇器 —— 官網一改版通常就是這些選擇器失效。

### 換年份

改 `scrape_sff_agenda.py` 最上方的 `FESTIVAL_YEAR` 與 `FESTIVAL_DAYS` 即可，
每天需要 SGT（UTC+8）午夜的 epoch 毫秒：

```bash
python3 -c "from datetime import datetime,timezone,timedelta; \
  print(int(datetime(2026,11,18,tzinfo=timezone(timedelta(hours=8))).timestamp()*1000))"
```

`index.html` 不需要跟著改 —— 日期、天數、舞台欄位、主題配色都是從 CSV 推導出來的。

## 議程問答 Agent（`agent/`）

除了網頁介面，另外有一支用自然語言問議程的小工具：「我對穩定幣有興趣，有哪些場次？」
「AGND329 在講什麼？」中英文皆可，它會用你提問的語言回答。

```bash
python3 -m pip install -r agent/requirements.txt
cp agent/.env.example agent/.env      # 填入 OPENAI_API_KEY

python3 -m agent.cli                  # 終端機互動
python3 -m agent.web                  # Gradio Web UI，開 http://127.0.0.1:7860
python3 -m agent.api                  # API-only 開發入口，不提供議程前端

uvicorn agent.main:app --host 127.0.0.1 --port 8765 # 前端 + Agent API 完整本機服務
```

底層是 LangChain + OpenAI 的最簡 RAG：一場議程一份 Document，中英文說明放在一起 embed，
索引存在本機、CSV 一改就自動重建。資料一樣只來自 `agenda.csv`，而且是**唯讀**。

用自架的 OpenAI 相容端點（vLLM、公司內部閘道）就設 `OPENAI_BASE_URL`，chat 與 embedding
共用，程式不必改。詳細說明見 [`agent/README.md`](agent/README.md)。

### 接到議程網頁的對話框

`index.html` 右下角的小幫手會直接使用同一個 Uvicorn app 的 Agent API：

```bash
uvicorn agent.main:app --host 127.0.0.1 --port 8765
# 開 http://127.0.0.1:8765/
```

網頁開啟對話框時會自己探測 `/health`，探到就切成 **AI 模式**（標題列的膠囊鈕顯示
`AI`），回答裡的場次編號可以直接點開詳情；探不到、或中途連線失敗，就自動退回原本的
關鍵字比對，一樣答得出東西。膠囊鈕可以隨時手動切換兩種模式。

若刻意把前端與 Agent 分開部署，仍可用 `?agent=<url>` 指定 API 位址，並在
`agent/.env` 的 `SFF_AGENT_ORIGINS` 加入前端來源；一般本機完整部署不需要這些設定。

> **API key 只留在執行 Uvicorn 的機器上**，前端拿到的永遠只有問答文字。
> 線上版（GitHub Pages）沒有後端，所以維持純關鍵字模式 —— 這也是為什麼保留關鍵字引擎。

## CSV 欄位

| 欄位 | 說明 |
|------|------|
| `date` | ISO 日期（`2026-11-18`）；介面用它排序日期與計算星期 |
| `day` | 議程日標籤（如 `Wed, 18 Nov`） |
| `datetime` | 完整日期與起訖時間（如 `Wed, 18 Nov \| 9:00 AM - 10:30 AM`） |
| `title` | 場次標題 |
| `stage` | 舞台／論壇（如 `Festival Stage`、`Side Programmes`） |
| `location` | 場地／房間（如 `Hall 1, Singapore Expo`、`GFTN Lounge (Hall 4)`） |
| `event_type` | 場次類型（`Open` / `Invite-Only` / `Premium`） |
| `track` | 主題分類（如 `Next-Gen Transactions`） |
| `speakers` | 講者姓名，以 `; ` 分隔 |
| `description` | 詳情頁完整活動內容 |
| `description_zh` | 繁體中文說明；**人工維護**，爬蟲不會產生也不會覆蓋（見下），留白時介面自動顯示英文 |
| `recap_zh` | 會後回放重點（繁中，Markdown 子集：`##` 標題、清單、表格、`**粗體**`）；**人工維護**，重跑爬蟲時依 AGND 編號原樣保留；只有有回放的場次才有 |
| `url` | 詳情頁網址。**介面的「官方場次頁面」連結直接用這一欄**，不會自行拼接；網址尾端的 slug 同時是場次的唯一識別 |

CSV 以 `utf-8-sig`（帶 BOM）編碼輸出，Excel 開啟不會亂碼。

介面怎麼用這些欄位：

- **日曆欄位**＝`stage`；但若某個 `stage` 底下有多個不同的 `location`
  （例如 `Side Programmes` 涵蓋各個 Lounge），就改用 `location` 拆成獨立欄位。
- **代碼、短標籤、主題配色**在 `index.html` 的 `VENUE_CFG` / `TRACK_CFG` 裡設定。
  沒設定到的舞台或 track 會**自動推導代碼與配色**，不會漏掉場次，只是標籤比較陽春
  —— 想要好看的標籤就在那兩張表補一行。

## 自架團隊共編行事曆（feature branch）

需要多人標記想參加的場次、管理員控管與持久紀錄時，可在自己的電腦執行輕量 Python + SQLite 服務。公開 GitHub Pages 不受影響；不需要 API key 或雲端帳號。

完整解壓後可直接雙擊 Mac 的 `start.command` 或 Windows 的 `start.bat`；首次設定管理員密碼，之後直接啟動並開啟原行事曆首頁（需 Python 3.10+）。手動方式：首次設定 `python3 -m team.server --setup`，之後執行 `python3 -m team.server`，開啟 http://127.0.0.1:8766/ ，以原本行事曆為首頁；按「共編行事曆」進入同站共編頁。完整啟動、內網邀請、安全限制、匯出與備份還原方式見 [team/README.md](team/README.md)。
