# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

## What this is

Post-event **replay notes** for the **Singapore FinTech Festival 2026**
(18–20 Nov 2026, Singapore Expo): 118 talks from the four main stages, each summarised
in Traditional Chinese, with an English version (`中`/`EN` toggle). Four parts:

1. **`scrape_sff_agenda.py`** — a Selenium scraper that pulls the live agenda into
   `agenda.csv`.
2. **`agenda.csv`** — the single source of truth for session data, including the
   hand-maintained `recap_zh` notes and their English version `recap_en`.
3. **`index.html`** — the zero-build replay-notes site that **loads `agenda.csv` at
   runtime** and shows the rows that have a `recap_zh`. This is the deployed site
   (GitHub Pages).
4. **`agent/`** — a LangChain + OpenAI natural-language Q&A tool over the same CSV
   (CLI, a small Gradio web UI, and an HTTP API). Its own deps and API key; see below.

**Archived on 2026-11-30** (the site now only does replay notes):

- `archive/2026-agenda/` — the full 482-session agenda viewer (calendar/list, keyword +
  AI chat box, Tweaks panel) as a frozen copy of `index.html` with its own `agenda.csv`
  snapshot. Old `#/agenda` links redirect there; its replay routes redirect back to the
  site root. See its README.
- `archive/team-calendar/` — the team calendar (`team/`, the Vercel deployment `api/` +
  `vercel.json`, the launchers and their tests), moved as-is. It cannot run from there.
  See its README for how to restore it.

Leave everything under `archive/` alone; CI skips it (ruff `--exclude archive`, and
`unittest` only discovers `tests/`).

`archive/2025/` holds the frozen 2025 site. It is a *different architecture* —
its data is inlined into its own `index.html` — and should be left alone.

Note: project docs (`README.md`, inline comments) are written primarily in
**Traditional Chinese**, and so is the site's interface. Keep that convention when editing.

## Data flow — read this before changing anything

```
                                       ┌──►  index.html (fetch at page load)
scrape_sff_agenda.py  ──►  agenda.csv  ┤
                                       └──►  agent/  (read-only, LangChain RAG)
```

**To change what the site shows, edit `agenda.csv`.** Do not hand-edit session
data into `index.html` — it has none. Dates, day count, stage columns, track
codes and track colours are all *derived from the CSV at runtime*, so a new
year's data needs no viewer changes.

## Commands

The scraper:

```bash
python3 -m pip install -r requirements.txt   # selenium>=4.20; needs Google Chrome installed
python3 scrape_sff_agenda.py                 # full crawl -> agenda.csv
python3 scrape_sff_agenda.py --no-headless   # show the browser window (debug)
python3 scrape_sff_agenda.py --limit-days 1  # only the first festival day
python3 scrape_sff_agenda.py --skip-details  # listing only, no detail pages
python3 scrape_sff_agenda.py -o out.csv --max-sessions 5   # quick smoke test
```

If it finds zero sessions it exits non-zero and **leaves `agenda.csv` untouched**
(rather than clobbering good data with an empty file), printing the CSS selectors
to re-check. Changing year: `FESTIVAL_YEAR` / `FESTIVAL_DAYS` at the top of the
scraper, nothing else.

The viewer has **no build, lint, test, or server step** locally (the Pages deploy
precompiles it, see Deploy) — but it does need to be served over HTTP, because `fetch('agenda.csv')` from a `file://` page is blocked
by CORS:

```bash
python3 -m http.server 8000   # then open http://localhost:8000/
```

Opening `index.html` by double-click still works: it detects the failed fetch and
offers a drag-and-drop / file-picker to load `agenda.csv` manually. To preview the
mobile layout on desktop, open `Mobile Preview.html` (a phone-sized iframe).

## Architecture

### Scraper (`scrape_sff_agenda.py`)

The live agenda is JS-rendered, so it drives real Chrome via Selenium 4
(Selenium Manager auto-downloads chromedriver — only Chrome itself is needed).
Two stages, because the listing cards lack descriptions and venue:

1. **Listing** — `scrape_listing` iterates the festival days. Each day is
   selected via the `?startDate=<epoch-ms>` query param (SGT-midnight timestamps,
   hard-coded in `FESTIVAL_DAYS` alongside the ISO date). Sessions load via
   infinite scroll, so `scroll_to_load_all` scrolls to the bottom until the card
   count stabilises, then `parse_card` reads title/datetime/track/speakers/URL.
   Rows are deduped by detail-page URL.
2. **Detail** — `scrape_detail` opens each session's detail page for
   description, stage, room/location, and event type.

Output is `agenda.csv` (UTF-8 **with BOM**, `utf-8-sig`, so Excel renders
non-ASCII correctly). Columns are defined by `FIELDS`. `description_zh` is
**hand-maintained** — the site has no Chinese text to scrape — so before writing,
`carry_over_zh()` reads the existing CSV and copies each translation onto the
matching new row (by `url`, falling back to `slug_of()`). Re-running the scraper
therefore never wipes the translations. `recap_zh` (post-event replay recap,
Traditional Chinese, a small Markdown subset) and `recap_en` (the same recap in English,
same structure, lead headed `## In one sentence`) are likewise hand-maintained and are
carried over by session key unconditionally. The CSS selectors
(`CARD`, `.custom-agenda-*`) are coupled to the live site's markup — if scraping
breaks, these are the first thing to re-check.

### Site (`index.html`, ~2000 lines)

Self-contained: inline CSS, inline scripts, React + Babel from a CDN, JSX
transpiled in-browser. Organised in this order:

1. **Inline CSS** (`<style>`, line 31). Includes `@media (max-width: 720px)`
   blocks for mobile, and `.boot*` rules for the pre-data state screens.
   Track colours are **not** here — they are injected at runtime (see below).
2. **CSV loader** (plain `<script>`, ~line 588). An IIFE that fetches
   `agenda.csv`, parses it, and publishes `window.SFF` / `window.SFF_DESC`.
   Key pieces:
   - `VENUE_CFG` (~613) — `"CSV stage/location name": [code, shortLabel, fullVenue]`.
     Insertion order = stage order (rows of the replay map).
   - `TRACK_CFG` (~653) — `"CSV track name": [code, 中文, colour]`, plus `PALETTE`
     for tracks not listed.
   - `parseCSV` (~688) — minimal RFC 4180 parser: quoted fields, embedded
     newlines (descriptions use them heavily), `""` escapes, BOM.
   - `build` (~819) — turns records into the site's data shape.
   - State screens: `showLoading` / `showEmpty` / `showFileFallback` render into
     `#root` before React mounts.
3. **React app** (one `<script type="text/babel">`, line 1072). Entry point `App`
   (~1960): theme + routing only; the page itself is `ReplayPage`.

**Derivation rules in `build`** (these are why a new year needs no viewer edits):

- **Column key** is `stage`, *unless* that stage maps to more than one distinct
  `location` across the CSV — then `location` is used (this split `Side Programmes`
  into its lounges in the archived agenda; the four replay stages have one location each).
- **Unknown stages/tracks never break the page.** A venue or track missing from
  `VENUE_CFG`/`TRACK_CFG` gets an auto-derived code (initials) and, for tracks,
  the next unused `PALETTE` colour. Add an entry to those tables only to make the
  label prettier.
- **Days** come from the distinct `date` (or `day`) values in CSV order, keyed
  `d1..dN`. `DAYMETA[k]` carries `wd` / `wdz` (CJK weekday) / `date` / `md` /
  `label`; `label` is the day's single stage name, or `"Main Stages"` if it has
  several.
- **Track colours** are injected as a `<style id="sff-track-colors">` of
  `.tk-XX { --c: … }` rules, so the number of tracks is not limited by the
  static CSS.

**`window.SFF` shape**: `{ VENUES, VENUE_FULL, TOPICS, U, S, DAYS, DAYMETA }`.
`S` rows are **positional tuples**:
`[day, venueCode, start, end, access, topic, title, slug, speakers[], stageName, url]`
— `day` is `"d1".."dN"`; `access` is `O`/`I`/`P` (Open / Invite-Only 🔒 /
Premium ◆); times are `"H:MM"` 24-hour. `window.SFF_DESC` maps
`slug -> [English, 繁體中文]`; `_word_` markers render as `<em>`.

**Link with `officialUrl(s)`, never rebuild the URL.** The official site has used
two URL shapes — `…/agenda/<slug>` (2025) and `…/agenda?session=<slug>` (2026) —
so `U + slug` silently produces a broken link on the query-string form. `slugOf()`
normalises both into a clean, percent-decoded key for `SFF_DESC`. `officialUrl(s)`
returns `s[10]` and falls back to `D.U + slug` only for rows with no `url`.

**Async mount handshake**: the loader is async but the React block is
`text/babel` (transpiled on DOMContentLoaded), so neither can assume it runs
first. The loader sets `window.__sffDataReady` and calls `window.__sffMount()`
if present; the React block defines `window.__sffMount` and calls it if
`__sffDataReady` is already set. Whoever is last mounts, exactly once.
Because of this, `D` / `DESC` / `DAYMETA` / `COLS_ALL` are `let`s assigned in
`initData()` — **never read them at babel-block top level.**

**The site is one page** (the festival is over). `App` reads a hash route
(`useRoute` / `parseRoute`): `""` → `ReplayPage` (only rows with `recap_zh`, plus the
replay map and the `Reader` panel), `#/r/AGND631` → the same page with that session open
in the reader, `#/agenda` → `location.replace` to `AGENDA_ARCHIVE`. Recap text is split by `splitRecap()` into the `## 一句話結論` / `## In one sentence` lead and the rest;
`**bold**` renders inside `.pen` as the red-pen underline, the only place `--pen` is used.
Interface colour is ink on paper (`--accent` is the ink, `--on-accent` the text on it) —
don't reintroduce a hue accent for chrome.

The page is bilingual. `ReplayPage` owns `lang` (`zh`/`en`): first `?lang=` in the hash,
then `localStorage` `sff-lang`, then the browser's languages (any `zh*` → Chinese). Each
render sets the module-level `LANG` before its children run, and every UI string goes
through `tr(中文, English)` — add both when adding a string. `replayData(lang)` is cached per
language and builds each item from `recap_en` in English (falling back to `recap_zh`), so the
haystack, lead, snippets and relevance all follow the visible language. `lang=en` is written
into the hash with the other params, and the reader's copy-link carries it. `TOPIC_CHIPS` rows are
`[中文名稱, 中文搜尋詞, English label, English term]`; `sameTerm()` keeps a chip lit across a
language switch. Its search goes through `searchMatcher()`: `SEARCH_SYN` groups
EN/中文 synonyms (stablecoin ↔ 穩定幣, …) and short ASCII terms (≤4 chars, e.g. `AI`,
`MAS`) match on word boundaries so they don't hit inside other words — add a group there
rather than special-casing a query. `markRe()` builds the highlight regex from the same
terms and synonyms, so whatever matches is also what gets the `<mark>` (`--hl`, the
highlighter, used only for search hits); `markHtml()` only touches text between tags. With
a query the list sorts by relevance (title > speakers > lead > body hit count, ties keep
time order; `依時間` switches back) and an item whose hit is only in the body shows that
passage (`.snip`). `TOPIC_CHIPS` are just preset queries — each term (both languages) must be in
`SEARCH_SYN`. The search box appears twice (hero and sticky sidebar) bound to one `q`;
`/` focuses whichever is visible. Search, filters and sort live in the hash after `?`
(`#/?q=穩定幣&day=d2`, `#/r/AGND331?q=…`): typing only `replaceState`s, a real navigation
(back, the header link) resets the state from the URL, and `Reader` gets the regex only
when the open session is in the current results. On mobile the filters live in a bottom sheet
(`.rp-filters.open`, opened by `.rp-fbtn`). `Reader` traps Tab focus, restores focus on
close and sets `document.title` per session. On desktop it is a centred dialog the user
can resize from any edge or corner; the font size stays fixed and `.reader-doc` has no
max-width, so a wider window fits more text per line. On phones it is full-screen with no
handles. Resizing is `useResizable(boxRef, storageKey, minW, minH)`: symmetric, so the
dialog stays centred; size kept in `localStorage` (`sff-reader-size`); double-click a
handle to reset. On phones `ReplayMap` starts collapsed (a toggle row) and, when expanded, is
display-only — its ticks are too thin to tap. `og-image.png` is the 1200×630 social
card referenced by the `og:`/`twitter:` meta tags; re-render it if the hero changes.

Other runtime behaviour:

- Desktop vs mobile is CSS (`@media (max-width: 720px)`) plus `useMediaQuery` where the
  markup differs (`ReplayMap`).
- **Persisted UI state** lives in `localStorage`: theme (`sff-theme`, also read by the
  inline script in `<head>` so dark mode doesn't flash), language (`sff-lang`) and the reader size.
- Use the `dayMeta(key)` helper rather than indexing `DAYMETA` directly — CSV data can
  contain values the table doesn't cover.

### Q&A agent (`agent/`)

Answers agenda questions in natural language (English or Chinese, replying in
whichever the user wrote). **It never imports from or writes to `index.html`, and it
reads `agenda.csv` read-only** — a page talks to it over HTTP or not at all. Its
deps live in `agent/requirements.txt`, not the root one (that stays the scraper's
contract).

Eight small modules, in dependency order:

- `agenda.py` — CSV → `Session` dataclass, plus `by_id` / `resolve_day` / `matches` /
  `overview`. **No LLM imports**, so parsing is testable without an API key.
  `session_id` is the `AGND441` code from the URL (unique across all rows) and
  `start`/`end` are naive datetimes (single venue, single timezone).
- `rag.py` — one `Document` per session, EN + ZH description in the same one, **no
  text splitter**. Cached to `agent/.index/index-<fingerprint>.json`; the fingerprint
  covers CSV bytes + embed model + `api_base_url()` + `SCHEMA_VERSION` and lives in
  the filename, so invalidation is just "does that file exist". Document metadata must
  stay JSON-scalar — `.dump()` is `json.dump`. `api_base_url()` (`OPENAI_BASE_URL`,
  `None` = OpenAI itself) lives here but is **shared with the chat model** in
  `core.py`, so any OpenAI-compatible endpoint works with one env var.
- `tools.py` — three read-only `@tool`s built as closures by `build_tools()`:
  `search_sessions` (semantic), `list_sessions` (exhaustive/counting — RAG undercounts
  here because of top-k truncation), `get_session` (full detail). All params are
  `str` with `""` defaults, never `str | None`.
- `core.py` — `SYSTEM_PROMPT`, `build_agent()`, `ask()`. `create_agent` from
  LangChain 1.x with an `InMemorySaver` checkpointer, and an explicitly built
  `ChatOpenAI` (rather than an `"openai:<model>"` string) so `base_url` can be passed
  through. Agent construction is confined to `build_agent()` on purpose.
- `cli.py` / `web.py` / `api.py` — thin shells over `core.py`. `api.py` is FastAPI:
  `GET /health` + `POST /ask {question, thread_id} -> {answer, thread_id}`, one agent
  built at startup and shared (the tools are read-only; `thread_id` separates
  conversations). CORS allows local origins by default, plus anything in
  `SFF_AGENT_ORIGINS`. Its only browser client was the chat box on the agenda page,
  now archived in `archive/2026-agenda/` (keyword mode + AI mode via `POST /ask`); the
  replay-notes page has no chat box.
- `main.py` — the ASGI entrypoint: `app = create_app(...)` at module level, so
  `uvicorn agent.main:app` (or `uvicorn main:app` flattened) works. It is also the
  full local app: besides `/health` and `/ask` it returns `index.html`, `agenda.csv`
  and `Mobile Preview.html` unchanged via `FileResponse` (the README's "前端 + Agent
  API 完整本機服務"). It never reads or rewrites their contents. `api.py`
  keeps the factory and its own `uvicorn.run()` for local use; don't add a module-level
  `app` there too, or importing it would build an agent as a side effect. **Run one
  worker** — `InMemorySaver` is per-process, so a second worker splits a `thread_id`'s
  memory in half.

The modules must keep running **both** as the `agent` package (`python3 -m agent.cli`
in the repo) and flattened into a bare directory with no `__init__.py`
(`python -m cli`), because the folder gets copied out to be used standalone. That is
why every sibling import is guarded by `if __package__:` and why `CSV_PATH` searches
next to the module before the parent, with a `SFF_AGENDA_CSV` override. Keep both
paths working when adding a module.

The festival stats in the system prompt come from `overview(sessions)` at startup, so
**a new year's CSV needs no prompt edit** — same derive-everything-from-CSV rule as
the viewer. Model IDs are env-configurable (`OPENAI_MODEL`, `OPENAI_EMBED_MODEL`).

Requirements 3 (save my schedule + clash warnings) and 4 (multi-user, see each
other's picks) are **not built** — only the seams: stable `session_id`, parsed
`start`/`end`, and `thread_id` threaded through `ask()`. Adding them means a new
`agent/store.py` plus more tools, not a restructure. Don't add stub files for them.

## Deploy

`.github/workflows/pages.yml` publishes the repo root to GitHub Pages on every
push to `main`, after calling `.github/workflows/ci.yml` (unittest + `ruff --select F,E9`
on Python 3.10/3.13, and a dry-run of the JSX precompile — the frontend job keeps its old
name because the `main` ruleset requires it by name;
the same file runs on every PR) (live at https://xian-ai-1057.github.io/sg-fintech-agenda/). The
only build step is `scripts/build_pages.cjs`: it copies the repo into `_site/`
(minus `.git`/`.github`), compiles each `<script type="text/babel">` in `index.html`
to plain JS with esbuild (installed into `$RUNNER_TEMP`, no package.json) and drops
the `@babel/standalone` tag — mobile mount went from ~4.4 s to ~1 s. It fails the
deploy if no babel block or Babel tag is found, so keep the tag as one line. The
source `index.html` must stay a working standalone file (in-browser Babel) — that is
what local dev serves. `agenda.csv`, `archive/` and `agent/` are
served too. `agent/`'s `.py` files being served as static text is harmless, but
it is why `.env` and `agent/.index/` must stay gitignored and no key may be
hardcoded.

## Conventions

- Keep `index.html` **self-contained and build-free** (inline CSS, inline
  scripts, in-browser Babel). Don't introduce a bundler or a package.json.
- **Session data belongs in `agenda.csv`, presentation config in `index.html`.**
  If you find yourself pasting session rows into the HTML, that's the wrong file.
- Don't modify anything under `archive/` — `2025/` is a frozen snapshot with a different
  (data-inlined) architecture; `2026-agenda/` and `team-calendar/` are the 2026-11-30
  archives.
- `tests/test_conventions.py` enforces the rules that a check can catch: the
  `archive/2025/` hash, `officialUrl` / `dayMeta` instead of raw `D.U +` /
  `DAYMETA[…]`, `TOPIC_CHIPS` terms living in `SEARCH_SYN`, no API key in `index.html`, and `agent/`
  touching `index.html` only through `main.py`'s unchanged `FileResponse`. When a
  review correction repeats, add a check there (with a message that says how to
  fix it) rather than another line here.
- `agent/` and `index.html` are independent consumers of `agenda.csv`. Don't make
  one depend on the other at the file level, and keep `agent/`'s access to the CSV
  read-only. They meet over HTTP and nowhere else: `agent/` must not read, parse or
  write `index.html` — only `main.py` may hand the file to a browser as-is, and
  `api.py` stays API-only. No key or model config may be baked into the page.
