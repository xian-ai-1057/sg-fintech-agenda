# SFF 2026 回放筆記

**Singapore FinTech Festival 2026**（11/18–11/20，Singapore Expo）四個主舞台 118 場演講的
繁中回放重點（另有英文版，右上角切換）：每場先給一句話結論，再列出講者談到的重點。外加一支把官網議程抓成 CSV 的 Selenium 爬蟲。

線上版：<https://xian-ai-1057.github.io/sg-fintech-agenda/>
完整議程（482 場，日曆／清單，已封存）：<https://xian-ai-1057.github.io/sg-fintech-agenda/archive/2026-agenda/#/agenda>
2025 年的議程存檔：<https://xian-ai-1057.github.io/sg-fintech-agenda/archive/2025/>

回放重點（`recap_zh`）涵蓋有官方回放的四個舞台——Festival 26 場、Policy 25 場、
FutureMatters 27 場、Frontier 40 場——依回放影片的英文自動字幕整理成繁中摘要。其他舞台官方沒有錄影。
英文版（`recap_en`）是同一份重點逐場翻成英文，結構與粗體位置都跟中文版一致。
議程資料最後更新：2026-11-18，依[官方議程](https://www.fintechfestival.sg/agenda)重新抓取 482 場。
所有時間皆為新加坡時間（SGT，UTC+8）。

> **2026-11-30 起網站只做回放筆記。** 原本的完整議程（日曆／清單、小幫手 Bot）封存在
> [`archive/2026-agenda/`](archive/2026-agenda/)，共編行事曆（自架伺服器與 Vercel 部署）封存在
> [`archive/team-calendar/`](archive/team-calendar/)，兩者的 README 寫了怎麼恢復。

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

## 本機預覽

網頁開啟時會 `fetch('agenda.csv')`，所以要用 HTTP 開，不能直接雙擊（雙擊仍可手動拖放 `agenda.csv`）：

```bash
python3 -m http.server 8000   # 然後開 http://localhost:8000/
```

手機版型：視窗寬度 ≤ 720px 時自動切換；桌機上可開 `Mobile Preview.html`（手機外框預覽）。

## 介面功能

- **首屏就能搜尋**：講題、講者、回放內文都搜得到，常用詞中英互通（穩定幣 ↔ stablecoin）；
  按 `/` 直接跳到搜尋框。
- **熱門主題標籤**：穩定幣、代幣化、AI Agent、CBDC、跨境、詐騙、資安…一點就搜，標籤上的數字跟著篩選變化。
- **看得出為什麼符合**：命中的字用螢光筆標出；命中只在重點內文時，清單直接附上那一段。
  有搜尋詞時預設依相關度排序（講題 > 講者 > 一句話結論 > 內文），可切回依時間。
- **篩選**：日期、舞台、官方議題；手機收進底部面板。
- **回放地圖**：三天 × 四舞台，每場一條刻度；搜尋或篩選時不符合的會變淡，點刻度直接開那一場。
- **閱讀視窗**：一句話結論＋重點；從搜尋打開時標出搜尋詞、捲到第一處，可上下跳到其他處；
  上一場／下一場跟著目前的搜尋結果；可複製單場連結；桌機可拖拉邊角調整大小。
- **條件寫在網址裡**：`#/?q=穩定幣&day=d2`、`#/r/AGND331?q=穩定幣`，重新整理、上一頁、分享連結都保留。
- **中／英文**：右上角 `EN`／`中` 切換整個介面與 118 場重點，記住選擇；沒選過就看瀏覽器語言。
  英文時網址帶 `lang=en`（`#/r/AGND331?lang=en`），分享出去對方也看到英文。搜尋只比對目前語言的內文，
  但中英同義詞照樣互通，在英文版搜「穩定幣」也找得到。
- **深色模式**：右上角切換，記住選擇；沒選過就跟系統設定。

### 線上部署（GitHub Pages）

repo 內含 `.github/workflows/pages.yml`，推送到 `main` 後會自動把整個 repo 根目錄
（含 `agenda.csv` 與 `archive/`）發佈到 GitHub Pages。首次使用需到 repo 的
**Settings → Pages → Build and deployment → Source** 選擇 **GitHub Actions**。

部署前會先跑 `.github/workflows/ci.yml`（Python 測試、ruff、JSX 預先編譯），
任何一項失敗就不部署。每個 PR 也會跑同一份 CI。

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

`uvicorn agent.main:app` 也會把 `index.html` 與 `agenda.csv` 原樣提供出去，所以同一個
process 就能在本機看網頁；不過現在的回放筆記頁沒有對話框，接 Agent API 的小幫手在
[封存的完整議程](archive/2026-agenda/)裡。

> **API key 只留在執行 Uvicorn 的機器上**，網頁裡不會有任何金鑰或模型設定。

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
| `recap_en` | `recap_zh` 的英文版，格式相同（結論段標題是 `## In one sentence`）；**人工維護**、一樣依 AGND 編號保留；留白時英文介面顯示中文重點 |
| `url` | 詳情頁網址。**介面的「官方場次頁面」連結直接用這一欄**，不會自行拼接；網址尾端的 slug 同時是場次的唯一識別 |

CSV 以 `utf-8-sig`（帶 BOM）編碼輸出，Excel 開啟不會亂碼。

介面怎麼用這些欄位：

- 網站只列出有 `recap_zh` 的場次；英文介面改顯示同一場的 `recap_en`。
- **舞台**＝`stage`；但若某個 `stage` 底下有多個不同的 `location`
  （例如 `Side Programmes` 涵蓋各個 Lounge），就改用 `location` 拆開。
- **代碼、短標籤、主題配色**在 `index.html` 的 `VENUE_CFG` / `TRACK_CFG` 裡設定。
  沒設定到的舞台或 track 會**自動推導代碼與配色**，不會漏掉場次，只是標籤比較陽春
  —— 想要好看的標籤就在那兩張表補一行。
