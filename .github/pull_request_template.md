## 改了什麼

<!-- 一兩句話說明這個 PR 做了什麼、為什麼 -->

## 怎麼驗證

- [ ] `python3 -m unittest discover -s tests -v` 通過（CI 會再跑一次，並加跑 ruff 與 JSX 預先編譯）
- [ ] 改到 `index.html` 時，已用 `python3 -m http.server 8000` 看過桌機版與手機寬度（或 `Mobile Preview.html`）
- [ ] 場次資料只改在 `agenda.csv`，沒有寫進 `index.html`；沒有動 `archive/`（`tests/test_conventions.py` 會擋）
