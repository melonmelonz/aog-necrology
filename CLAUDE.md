# CLAUDE.md — working brief for AI agents on this repo

This file is context for Claude Code (and any coding agent). Read it first.
The human-facing overview is in `README.md`; this file is how to *work* here.

> **Just here to transcribe more years?** `HANDOFF.md` is the standalone runbook
> for continuing the extraction and publishing it — start there.

## What this project is

A database and static search site for **every obituary and death notice**
published in the U.S. Military Academy (West Point) **Association of Graduates
annual reports, 1870–1941** — 72 reports, one per year, digitized in the
[USMA Digital Library](https://usmalibrary.contentdm.oclc.org/digital/collection/aogreunion/search)
(CONTENTdm collection `aogreunion`).

Deliverable: a searchable, source-linked register of the dead — not a
genealogy service, not editable CAD/BIM. Every record links back to the
scanned page it came from.

## Repo layout

```
pipeline/            the data pipeline (Python) + the extraction workflow (JS)
  harvest.py           download PDFs + per-page OCR text + page->pointer maps
  chunk.py             split each year into ~60-page chunks for extraction agents
  extraction-spec.md   THE contract for what a record is — agents must follow it
  extract.workflow.js  Claude Code workflow: one subagent per chunk (see below)
  todo.py              prints chunks still needing extraction (resume helper)
  normalize.py         apply AOG house style to parts (rules: house-style.md)
  house-style.md       the client's documented correction rules (J. Joyce)
  report_meta.py       derive reunion dates + printed-page anchor maps from OCR
  merge.py             fold data/extracted/parts/*.json into per-year files
  build_db.py          compile per-year files -> dist/necrology.{sqlite,csv,json}
  aog_export.py        build dist/aog-import.csv (AOG database import: their
                       cullum-classyear key + HTML `note` column per Desrae)
  site_data.py         split dist/necrology.json -> site/public/data/* for the site
  status.py            harvest/extraction progress report
db/schema.sql        Postgres/Supabase schema (FTS, RLS) for a future hosted DB
data/                working data — most of it is gitignored (see below)
  extracted/           the durable output: {year}.json (merged) + parts/ (raw)
dist/                generated exports (committed): necrology.{sqlite,csv,json}
site/                static Next.js 16 search site (App Router, output: 'export')
  src/app/register.tsx  the whole UI: client-side search over public/data/index.json
```

### What is and isn't in git

Committed: all code, `pipeline/`, `db/`, `data/extracted/` (the real output),
`dist/` exports, `site/` source + `site/public/data/`.

Gitignored (regenerable, large): `data/pdfs/` (~1 GB), `data/pages/`,
`data/chunks/`, `data/compound/`, `site/node_modules/`, `site/.next/`,
`site/out/`. To rebuild them from scratch: `python pipeline/harvest.py` then
`python pipeline/chunk.py` (harvest re-downloads from the USMA Digital Library).

## The pipeline, end to end

```
harvest.py   -> data/pdfs/{year}.pdf, data/pages/{year}.jsonl, data/compound/{year}.json
chunk.py     -> data/chunks/{year}_pSTART-END.txt + manifest.json
extract      -> data/extracted/parts/{year}_pSTART-END.json   (LLM, see below)
merge.py     -> data/extracted/{year}.json
build_db.py  -> dist/necrology.{sqlite,csv,json}
site_data.py -> site/public/data/index.json + years/{year}.json
```

Everything downstream of extraction is deterministic and cheap. After ANY
extraction batch, the refresh is just:

```bash
python pipeline/normalize.py --apply && python pipeline/merge.py && python pipeline/build_db.py && python pipeline/aog_export.py && python pipeline/site_data.py
```

(`normalize.py` is idempotent — re-running it on already-normalized parts is
a no-op, so it's safe to include every time.)

Record IDs are `uuid5` derived from source fields, so rebuilds don't churn IDs.

## Extraction — the one expensive, careful step

Extraction turns chunk text into person records. It is done by Claude subagents
following `pipeline/extraction-spec.md` exactly. **Read that spec** before
touching extraction — it defines the record schema, the light-corrections
policy (fix OCR, never paraphrase; keep `*_raw` fields), what to SKIP (the
cumulative Register of Graduates repeats every year and would mass-duplicate),
and the confidence/`needs_vision` flags that drive review.

### How to run / resume it

1. `python pipeline/todo.py --count` — see how many chunks remain.
2. Set your checkout path once: copy `.env.example` to `.env` and set `AOG_ROOT`
   (per-machine, gitignored — no hardcoded path in the workflow).
3. Launch a **wave** from a Claude Code session, passing your path + the slice:
   ```
   Workflow({ scriptPath: "<abs>/pipeline/extract.workflow.js",
              args: { root: "<AOG_ROOT from .env>",
                      chunks: <a slice of `python pipeline/todo.py` output> } })
   ```
4. When it returns, run the merge/build/site_data refresh above, commit, repeat.

`todo.py` decides "done" by whether the part file exists, so extraction is
always resumable — a crashed or rate-limited wave loses nothing already written.

### Hard-won rules (a previous session burned ~2M tokens ignoring these)

- **Waves, not one blast.** Do ~20–40 chunks per invocation, not all ~250.
  When a usage/session limit trips, every in-flight AND queued agent fails at
  once — a single limit-hit turns a 250-agent run into total loss. Small waves
  bound the damage and checkpoint to disk between them.
- **Run agents on `sonnet`.** This is mechanical spec-following; Opus drains the
  cap fast and Fable has a low ceiling. Sonnet is cheap and accurate here.
  (Set via `model: 'sonnet'` in the agent opts — already in the script.)
- **Checkpoint between waves.** After each wave, confirm parts landed
  (`ls data/extracted/parts | wc -l`) before spending on the next. If a wave
  comes back mostly-failed, STOP and wait for the limit to reset — do not
  re-fire into a live wall.
- **`args` may arrive as a JSON string.** The workflow parses it; keep that.

## The site

`site/` is a **static** Next.js 16 App-Router app (`output: 'export'`), no
backend. Routes:
- `/` (`src/app/page.tsx`) — marketing **landing page**: value-prop headline,
  CTA, specimen visual, the four-stage workflow, live-demo band. This is the
  client-facing pitch; the AOG necrology is its live demo/case study.
- `/archive` (`src/app/archive/page.tsx`) — the **search tool** (the register).

`src/app/register.tsx` is the search UI: it fetches `public/data/index.json`
(a compact search index of every record), searches it client-side (name, class,
Cullum number, place of death, year), and lazy-fetches
`public/data/years/{year}.json` for the full record when a row is expanded.
`src/app/exports.ts` powers the one-click **export toolbar** — CSV, JSON,
Markdown, and Print/PDF of the current filtered results, generated in-browser.

Deployment: see `DEPLOY.md` (Cloudflare Pages, root serving, `AOG_BASE_PATH`
unset; or GitHub Pages via `.github/workflows/pages.yml`, subpath serving).
Client collateral (proposal, service agreement — no pricing) lives in `business/`.

Design is deliberate and documented in the code/commit — archival register:
rag-paper palette, Old Standard TT small-caps names on dotted leader lines,
double rules, Cullum numbers in the margin, gold accent. Keep it restrained;
the register itself is the signature. Quality floor: responsive, keyboard
focus visible, reduced-motion respected.

- Dev: `cd site && npm install && npm run dev`
- Build static: `cd site && npm run build` → `site/out/`
- Note: `site/AGENTS.md` warns this Next.js has breaking changes vs training
  data — check `site/node_modules/next/dist/docs/` before writing Next code.
- Refresh data after extraction with `python pipeline/site_data.py` (do NOT
  hand-edit `site/public/data/*`).

## Conventions

- Python: stdlib only, `pathlib`, top-of-file docstring explaining the step.
- Never hand-edit generated files (`dist/*`, `site/public/data/*`,
  `data/extracted/{year}.json`) — regenerate them.
- Never paraphrase obituary text anywhere; the value is faithful transcription.
  The one sanctioned layer on top is `pipeline/normalize.py` — the AOG's
  documented house-style rules (Kit's decision, 2026-07-29, from the
  J. Joyce review). Any style change beyond `house-style.md` needs a new
  rule there, never an ad-hoc edit; the scans remain the fidelity anchor.
- Commit messages: what changed and why; co-author trailer if AI-assisted.
- **Git/GitHub is agent-run end to end** (per Kit, 2026-07-09): the agent
  creates the branch, commits, pushes, opens the PR (`gh pr create` —
  immediately after every push, never leave a pushed branch PR-less), merges
  it (`gh pr merge --merge --delete-branch`), syncs `main`, and prunes stale
  branches. Don't hand these steps back to the human. Destructive/history-
  rewriting operations (force-push, reset, deleting unmerged work) still
  require explicit confirmation.

## Current state

**Live site: https://melonmelonz.github.io/aog-necrology/** (GitHub Pages,
enabled 2026-07-04; auto-deploys on every push to `main` touching `site/` or
`dist/`). See `DEPLOY.md`. Cloudflare Pages is also wired (`site/wrangler.toml`)
but needs a one-time `npx wrangler login` before `wrangler pages deploy`.

Run `python pipeline/status.py` and `python pipeline/todo.py --count` for live
progress. All 72 reports harvested and chunked (258 chunks). Extraction runs
**wave-by-wave** — the tracked unit is a chunk, not a year, so a "year" can show
few records simply because only its register chunk has run; its front necrology
chunk (`_p001-060`) may still be in `todo.py`. 1870 is a hand-checked pilot.

**To resume extraction (any session):**
1. `python pipeline/todo.py --count` — see remaining chunks.
2. Take a slice (~25-40 chunks) of `python pipeline/todo.py` output. Read
   `AOG_ROOT` from `.env` (copy `.env.example` first if it's missing).
3. `Workflow({ scriptPath: "<abs>/pipeline/extract.workflow.js",
   args: { root: "<AOG_ROOT>", chunks: <slice> } })`
   (agents run on sonnet; small waves bound session-limit blast radius).
4. `python pipeline/merge.py && python pipeline/build_db.py && python pipeline/aog_export.py && python pipeline/site_data.py`
5. `git add -A && git commit && git push` → live site auto-refreshes.
When `todo.py --count` shows 0 remaining, run a QA pass for chunks that returned
0 records but whose text contains death content (missed obits vs. correctly-
skipped register), then the dataset is complete.
