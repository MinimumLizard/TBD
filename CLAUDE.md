# CLAUDE.md — read this first

Handover notes between sessions; keep them short and current. The history lives in `docs/decisions/` (read before
asking the owner anything), `CHANGELOG.md` and `docs/roadmap.md`.

## What this is

**ZinvestIQ** (repo still "TBD"): a tiered retail portal for Sri Lankan investors. It covers CSE shares, LKR
government bonds and bills, and savings education. It consolidates the owner's two personal tools (below). **Sri
Lankan markets only** (decision 0020): nothing about crypto.

- **Owner:** has a finance background, is fluent in R, is learning Python, and is not an engineer. Explain in plain
  language. Prefer boring, managed services.
- **Partner:** Janu.

## Where things stand (2026-12-19)

- **Pre-launch review (2026-12-19), on branch `claude/project-thread-2j2s0g`, awaiting the owner's review:** the
  history load writes in batches (the per-row version would not have fitted its time limit against Mumbai), data-job
  failure cases, sign-ups that never overwrite (migration 0023), a web_reader guard, security headers, a wider leak
  sweep, the free-float and bond clean-price fixes. What was found and left: `docs/roadmap.md` §5a.

- **Built and verified locally and in CI:**
  - the data platform, every model and the website;
  - three tiers (decision 0027);
  - a private preview at https://claude.ai/artifact/FzUqQZxGWu4cAApz2Fn1Co (exported by
    `web/scripts/export-static.mjs`; every tier's version of each page).
- **Going public on 30 Dec 2026** (owner). Terms of use at `/terms`; the lawyer's points are in
  `docs/terms-of-use-review.md` (not blockers).
- **Next: hosting, option B.** The owner creates the accounts and pastes keys. Sessions do the rest: create checks
  over APIs, trigger and watch "Migrate history", verify, check the live site and fix problems. Follow
  `docs/hosting.md` step by step.
- **The site may go public without waiting** for the CSE's letter or a lawyer (owner, decision 0028). Do not raise
  those as blockers. Hard rules 4 and 5 still apply. `SITE_PASSWORD` (`web/lib/lock.ts`) exists only if the owner
  wants a private period.
- **Prices for Pro and Plus:** later (the owner). Accounts and payments (Supabase Auth, PayHere; decision 0016) are
  not built. Until they are, every visitor of the real site is Free.

## Owner decisions that shape the code (details in docs/decisions)

- **Tiers (0027): a ladder, Free < Pro < Plus.** `config/entitlements.yaml` is the only place they are set; the
  website reads them through `web/lib/entitlements.ts`.
  - **Free:** prices, indices, directors' dealings with names, each company's top 3 shareholders, money flows a week
    late, the curve's last 30 days, bond z-scores 5 days late, savings, guides.
  - **Pro:** money flows on the day, full ownership, total returns, company figures, and the portfolio lab.
  - **Plus:** everything, and all bond analysis.
  - **The free taste** is enforced on the server (`top_rows` in `web/lib/db.ts`).
- **Cheat codes (0027): the name stays.**
  - Where: `web/lib/codes.ts`, the `/codes` page (drop-downs, each with a search and a live preview), and
    `components/CheatStrip.tsx`.
  - Glowing `.glow-chip` in the `--glow*` tokens.
  - Per company on share pages and in search. `searchDealings` searches directors, accounts and companies.
- **Design.**
  - Ceylon Sapphire palette (0025): no green or red as chart colours.
  - Light by default; dark only through the footer button (`ziq-theme`).
  - Phone first:
    - a tab bar (`components/TabBar.tsx`) and pinned section links;
    - one-line intros;
    - "Why it matters" and sources as closed one-liners.
  - Keep copy short.
- **The first visit (0025, 0026).**
  - `/` asks "Where are you starting from?", then shows a home page by answer: `/home/<type>/<answer>`, using the
    `ziq-start` cookie (set in `web/proxy.ts`).
  - Two optional questions follow, amount and horizon (`/start/t/a/more`). They show facts only.
  - A sign-up stores an address with consent. The website can write it but never read it.
- **Portfolio lab (0023 to 0027).**
  - `cse_lab_backtest` 1.2.0 is published in Pro: `/cse/lab`, migration 0022.
  - Method:
    - minimum variance, 15 names, caps of 10 % a share, 30 % a sector and 20 % a group;
    - covariance from daily returns with 2 lags, Ledoit-Wolf shrinkage;
    - reviews half-yearly, in January and July, trading the least that keeps volatility within 1 % of the minimum;
    - a drift band in between, 1.12 % cost a side, dividends net of 15 % WHT.
  - Never choose a method on backtested returns; the pre-registered tests are in
    `docs/research/portfolio-lab-optimisation-2026-11.md` §7.
  - `cse_risk_estimates`, `cse_portfolio_lab` and `cse_lab_record` stay **internal**: no route, revoked from
    `web_reader`. The owner's private lab settings are only in `LAB_PRIVATE_FILE`, never in git.
  - Run `jobs.lab_audit` after any lab change. The owner's full report: `jobs.lab_report`.
- **Names (0021, 0022).**
  - Directors', accounts' and shareholders' names are shown as filed.
  - The owner's private ownership confirmations live in `OWNERSHIP_PRIVATE_FILE` or `OWNERSHIP_PRIVATE_YAML`, never
    in git.
- **Sources (0009):** use a source only if its terms allow it or are silent. The status is in
  `config/sources.yaml`.

## Hard rules (relax only with the owner's written approval)

1. Do not modify the old repos or their data (below). Their sites keep running.
2. Never lose or rewrite historical data. Migrations are verified by counts and checksums
   (`docs/audit.md` Appendix A).
3. No secrets in the repo. The repo is **public** (decision 0012), so no data either. CI enforces both.
4. **Information, tools and education only.** No buy/sell/hold, no price targets, no picks, no personalised
   recommendations: not in code, not in copy, not in labels. The copy lint (`compliance/banned_phrases.yaml`) scans
   code and identifiers too. Even "hold", "rich" or "cheap" fail it; for example, use a regex instead of `.trim()`.
5. Paid data never reaches an unentitled browser. Tier checks happen on the server only.
6. Stop at the end of each phase for approval.
7. When unsure, or when a choice is costly to reverse, ask the owner.

## Architecture

```
Raw archive (R2, write-once; copied to B2)
  → Supabase Postgres (Mumbai)
  → Python collectors on GitHub Actions (fetch → archive → parse → validate → store; Healthchecks; gap check)
  → models (data_platform/models/<name>/: manifest, compute, METHOD.md, tests; outputs carry method_version)
  → Next.js 16 on Vercel (web/)
```

- **Web conventions:**
  - `lib/entitlements.ts` is the only tier check, and `lib/db.ts` the only database access.
  - All text lives in `messages/en.json`.
  - `proxy.ts` replaces middleware and runs on every request.
  - The `web/AGENTS.md` warning applies: this Next.js version differs from older ones; read its docs before using
    new APIs.
- **Scheduled jobs** skip themselves until the repo variable `COLLECTION_ENABLED=true` is set. The schedule runs from
  the repo's only branch, `claude/eloquent-thompson-npmejp`, so every push there goes live.
- **Migrations:** `db/migrations/NNNN_*.sql` (latest 0023). Never edit an applied one. Every new table needs
  row-level security.
- **Model rules:**
  - Version 1 of a ported model reproduces the old tool (parity reports in `docs/migration/`), and improvements are
    a new version.
  - No production run has happened yet, so fixes still go into the current version (decision 0015 rule 11).
  - Outputs are point-in-time.
  - After changing a manifest, METHOD.md, a disclaimer, a calendar or a tier, run `registry export-web`.

## Old repos (read-only; public; clone into the scratchpad, never into this repo)

- CSE terminal: github.com/MinimumLizard/CSE (`main`)
- Bonds (Nelson-Siegel): github.com/MinimumLizard/Nelson-Siegel (`main`)

Clone with `GIT_LFS_SKIP_SMUDGE=1 git clone https://github.com/MinimumLizard/<repo>`. This session cannot push to
them.

## Commands

```
uv sync                                                        # once (Python 3.12+)
TEST_DATABASE_URL=postgresql://postgres@localhost:5432/postgres uv run pytest -m "not legacy"   # what CI runs
uv run python -m data_platform.compliance                      # copy lint
uv run python -m data_platform.jobs.migrate                    # apply db/migrations (DATABASE_URL)
uv run python -m data_platform.jobs.collect pdmo               # or cse_api[:announcements|:history|:corporate_actions|:reports] | cbsl | dcs_cpi
uv run python -m data_platform.jobs.models [--market M] [--model NAME]    # compute models
uv run python -m data_platform.jobs.lab_audit                  # every stored lab row checked
uv run python -m data_platform.jobs.lab_report --out <file outside the repo>
uv run python -m data_platform.models.registry check|export-web
uv run python -m data_platform.jobs.reviews|gapcheck|backup|feedback|signups ...
uv run python -m data_platform.migration.<bonds|cse|legacy|...>   # history migration + reconciliation
cd web && npm ci && npm run typecheck && npm test && npm run build
TEST_DATABASE_URL=... uv run python web/tests/leak/seed.py   # then: DATABASE_URL=<printed> ALLOW_TEST_TIERS=1 npx next start -p 3100; npm run test:leak
BASE=http://127.0.0.1:3107 node web/scripts/export-static.mjs <out> --as-of "<date>" --lab <lab-report.html>   # the preview
```

- **Local Postgres in a cloud session:** start it as the `postgres` user (`pg_ctl`), on port 54321, with data under
  /var/tmp. The preview database is `tbd_preview2`; the leak database is `tbd_leak`. Restart them after the
  container restarts.
- **Kill old servers with `pkill -f next-server`.** A stale server serves broken CSS to the exporter.
- **Write data and archives to the scratchpad only.**
- **Conventions:**
  - small commits, with plain messages;
  - tests for every collector and model;
  - update `docs/roadmap.md` and `CHANGELOG.md` at the end of each session;
  - numbers in docs come from a command.
