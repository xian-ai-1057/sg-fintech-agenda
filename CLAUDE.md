# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

## What this is

A static agenda viewer for the **Singapore FinTech Festival 2026**
(18–20 Nov 2026, Singapore Expo). Four parts:

1. **`scrape_sff_agenda.py`** — a Selenium scraper that pulls the live agenda into
   `agenda.csv`.
2. **`agenda.csv`** — the single source of truth for session data.
3. **`index.html`** — a zero-build agenda visualiser (Apple Calendar–style desktop
   view + g0v-style mobile view) that **loads `agenda.csv` at runtime**. This is
   the deployed site (GitHub Pages).
4. **`agent/`** — a LangChain + OpenAI natural-language Q&A tool over the same CSV
   (CLI, a small Gradio web UI, and an HTTP API the site's chat box can talk to
   when it is running locally). Its own deps and API key; see below.

Two more pieces sit beside those four:

5. **`team/`** — the team calendar (`/team/`): members join with an invite, pick sessions,
   see each other's picks. `team/server.py` is a stdlib-only HTTP server + SQLite `Store`
   (self-host: `python3 -m team.server`). Members re-login with nickname + their own
   password, or a single-use sign-in link the owner generates. `team/importer.py` reads a
   picks `.xlsx`/`.csv` (`nickname` + `session_id`/`url`); the admin panel parses the same
   files in the browser and posts `{action:'import', rows}`.
6. **`api/index.py` + `vercel.json`** — the Vercel deployment of the same thing. It reuses
   `team.server.Handler` (via its `app` property) and swaps the store for
   `team/blobstore.py`'s `BlobStore`: the same SQLite file kept in a private Vercel Blob,
   pulled to `/tmp`, written back with `x-if-match` (412 → re-pull and redo). The owner is
   created from `SFF_ADMIN_PASSWORD` on first use. Keep `Store` logic backend-agnostic so
   both paths stay identical; never return `members.secret` (use `MEMBER_COLUMNS`).

`archive/2025/` holds the frozen 2025 site. It is a *different architecture* —
its data is inlined into its own `index.html` — and should be left alone.

Note: project docs (`README.md`, inline comments) are written primarily in
**Traditional Chinese**; UI labels are bilingual (English-first, with a 中/EN
description toggle). Keep that convention when editing.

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
mobile layout on desktop: `index.html?m=1`, or open `Mobile Preview.html`.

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
Traditional Chinese, a small Markdown subset) is likewise hand-maintained and is
carried over by session key unconditionally. The CSS selectors
(`CARD`, `.custom-agenda-*`) are coupled to the live site's markup — if scraping
breaks, these are the first thing to re-check.

### Viewer (`index.html`, ~2670 lines)

Self-contained: inline CSS, inline scripts, React + Babel from a CDN, JSX
transpiled in-browser. Organised as four scripts in order:

1. **Inline CSS** (`<style>`, line 10). Includes `@media (max-width: 720px)`
   blocks for mobile, and `.boot*` rules for the pre-data state screens.
   Track colours are **not** here — they are injected at runtime (see below).
2. **CSV loader** (plain `<script>`, ~line 715). An IIFE that fetches
   `agenda.csv`, parses it, and publishes `window.SFF` / `window.SFF_DESC`.
   Key pieces:
   - `VENUE_CFG` (~739) — `"CSV stage/location name": [code, shortLabel, fullVenue]`.
     Insertion order = left-to-right column order in the calendar.
   - `TRACK_CFG` (~767) — `"CSV track name": [code, 中文, colour]`, plus `PALETTE`
     for tracks not listed.
   - `parseCSV` (~793) — minimal RFC 4180 parser: quoted fields, embedded
     newlines (descriptions use them heavily), `""` escapes, BOM.
   - `build` (~910) — turns records into the viewer's data shape.
   - State screens: `showLoading` / `showEmpty` / `showFileFallback` render into
     `#root` before React mounts.
3. **Tweaks UI components** (`<script type="text/babel">`, line 1157). Generic,
   reusable, contains no SFF data. Exports `useTweaks`, `TweaksPanel`, etc.
4. **React app** (`<script type="text/babel">`, line 1701). Entry point `App`
   (~2535).

**Derivation rules in `build`** (these are why a new year needs no viewer edits):

- **Column key** is `stage`, *unless* that stage maps to more than one distinct
  `location` across the CSV — then `location` is used. This is what splits
  `Side Programmes` into its individual lounges, and 2025's `Insights Forum` into
  its individual rooms.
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

**Replay notes is the landing page** (the festival is over). `App` reads a hash route
(`useRoute` / `parseRoute`): `""` → `ReplayPage` (only rows with `recap_zh`, plus the
replay map and the `Reader` panel), `#/r/AGND631` → the same page with that session open
in the reader, `#/agenda` → the original calendar/list below. `SiteHeader` is shared by
both. Recap text is split by `splitRecap()` into the `## 一句話結論` lead and the rest;
`**bold**` renders inside `.pen` as the red-pen underline, the only place `--pen` is used.
Interface colour is ink on paper (`--accent` is the ink, `--on-accent` the text on it) —
don't reintroduce a hue accent for chrome.

The replay page is Chinese-only (`ReplayPage` pins `lang = "zh"`; the 中/EN button only
shows on `#/agenda`). Its search goes through `searchMatcher()`: `SEARCH_SYN` groups
EN/中文 synonyms (stablecoin ↔ 穩定幣, …) and short ASCII terms (≤4 chars, e.g. `AI`,
`MAS`) match on word boundaries so they don't hit inside other words — add a group there
rather than special-casing a query. `markRe()` builds the highlight regex from the same
terms and synonyms, so whatever matches is also what gets the `<mark>` (`--hl`, the
highlighter, used only for search hits); `markHtml()` only touches text between tags. With
a query the list sorts by relevance (title > speakers > lead > body hit count, ties keep
time order; `依時間` switches back) and an item whose hit is only in the body shows that
passage (`.snip`). `TOPIC_CHIPS` are just preset queries — each term must be in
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
handle to reset. The agenda page's `Modal` uses the same hook (`sff-modal-size`) and is
likewise centred on desktop (bottom sheet on phones, scrolling inside `.modal-body`).
On phones `ReplayMap` starts collapsed (a toggle row) and, when expanded, is
display-only — its ticks are too thin to tap. `og-image.png` is the 1200×630 social
card referenced by the `og:`/`twitter:` meta tags; re-render it if the hero changes.

Other runtime behaviour in `App`:

- **Desktop vs mobile is one component tree.** `App` checks
  `useMediaQuery("(max-width: 720px)")` (or `?m=1`) and either renders
  `MobileShell` (search + bottom-sheet filters + single-column timeline) or the
  desktop shell with a `Calendar` (`CalendarView`) / `List` (`ListView`) toggle.
- `CalendarView` positions chips by **absolute minute-level offset**
  (`mins()` / `pxPerMin`), not CSS grid rows — this is deliberate so 5/10-minute
  sessions align precisely. `computeLanes` splits overlapping sessions in the
  same column into side-by-side lanes. Lane chips (`.nar`) widen to 220px on hover;
  right-half lanes and every lane in the last column are anchored right so they grow
  leftward and never widen the scroll area. `useMoreRight` shows a fade + "More stages"
  button while the calendar can still scroll right.
- **Persisted UI state** lives in `localStorage`: description language
  (`sff-lang`, `useLang`, defaults to English) and Tweaks settings (`useTweaks`).
- Use the `accOf(code)` / `dayMeta(key)` helpers rather than indexing `ACCESS` /
  `DAYMETA` directly — CSV data can contain values the tables don't cover.
- Anything rendering a track name or a date should honour `lang`
  (`TOPICS[code][lang === "zh" ? 0 : 1]`, `dm.md + " " + dm.wdz`). The 中/EN
  toggle switches descriptions **and** these labels.

### Q&A agent (`agent/`)

Answers agenda questions in natural language (English or Chinese, replying in
whichever the user wrote). **It never imports from or writes to `index.html`, and it
reads `agenda.csv` read-only** — the site talks to it over HTTP or not at all. Its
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
  `SFF_AGENT_ORIGINS`. This is what `index.html`'s chat box calls — see below.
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
`start`/`end`, and `thread_id` threaded through `ask()` (the browser sends one from
`localStorage`, so the web path is already user-separated). Adding them means a new
`agent/store.py` plus more tools, not a restructure. Don't add stub files for them.

### The chat box in `index.html` has two modes

One component, two answer sources — `ChatBot`, near the bottom of the React block:

- **Keyword mode** (default, always available): the pure-frontend `recommend()`
  scorer. No network, no key. This is what the GitHub Pages build uses.
- **AI mode**: `POST /ask` to `agent/api.py`. Reached only when a health check
  succeeds, so the page works unchanged with no backend.

`agentEndpoint()` resolves the URL once: `?agent=<url>` (persisted to `localStorage`
`sff-agent-url`, `?agent=` alone clears it) → stored value → `http://127.0.0.1:8765`
when the page itself is on localhost/`file://` → otherwise empty (= no AI mode).
`GET /health` runs when the panel first opens; if it succeeds and the user hasn't
pinned keyword mode, the panel switches itself to AI. **Any failure — no endpoint,
health check down, `/ask` erroring — falls back to a keyword answer**, so the box
never comes up empty. Both modes render into the same message list.

Agent replies are plain text: `AgentAnswer` handles exactly three things — `**bold**`,
`- ` bullets, and `AGND\d+` IDs, which become buttons that open the normal session
modal (`sessionById()` maps them via the first segment of `s[7]`, the same code the
agent derives its `session_id` from). Don't add a markdown library for this.

No API key ever reaches the browser; it stays with whoever runs `agent/api.py`.

## Deploy

`.github/workflows/pages.yml` publishes the repo root to GitHub Pages on every
push to `main`, after calling `.github/workflows/ci.yml` (unittest + `ruff --select F,E9`
on Python 3.10/3.13, the team DOM smoke test, and a dry-run of the JSX precompile;
the same file runs on every PR) (live at https://xian-ai-1057.github.io/sg-fintech-agenda/). The
only build step is `scripts/build_pages.cjs`: it copies the repo into `_site/`
(minus `.git`/`.github`), compiles each `<script type="text/babel">` in `index.html`
to plain JS with esbuild (installed into `$RUNNER_TEMP`, no package.json) and drops
the `@babel/standalone` tag — mobile mount went from ~4.4 s to ~1 s. It fails the
deploy if no babel block or Babel tag is found, so keep the tag as one line. The
source `index.html` must stay a working standalone file (in-browser Babel) — that is
what local dev and the Vercel deploy serve. `agenda.csv`, `archive/` and `agent/` are
served too. `agent/`'s `.py` files being served as static text is harmless, but
it is why `.env` and `agent/.index/` must stay gitignored and no key may be
hardcoded.

## Conventions

- Keep `index.html` **self-contained and build-free** (inline CSS, inline
  scripts, in-browser Babel). Don't introduce a bundler or a package.json.
- **Session data belongs in `agenda.csv`, presentation config in `index.html`.**
  If you find yourself pasting session rows into the HTML, that's the wrong file.
- Don't modify `archive/2025/` — it's a frozen snapshot with a different
  (data-inlined) architecture.
- `tests/test_conventions.py` enforces the rules that a check can catch: the
  `archive/2025/` hash, `officialUrl` / `accOf` / `dayMeta` instead of raw
  `D.U +` / `ACCESS[…]` / `DAYMETA[…]`, no API key in `index.html`, and `agent/`
  touching `index.html` only through `main.py`'s unchanged `FileResponse`. When a
  review correction repeats, add a check there (with a message that says how to
  fix it) rather than another line here.
- `agent/` and `index.html` are independent consumers of `agenda.csv`. Don't make
  one depend on the other at the file level, and keep `agent/`'s access to the CSV
  read-only. They meet over HTTP and nowhere else: `agent/` must not read, parse or
  write `index.html` — only `main.py` may hand the file to a browser as-is, and
  `api.py` stays API-only. `index.html` must keep working with the agent switched
  off — its keyword bot stays pure-frontend and API-key-free, and no key or model
  config may be baked into the page.
