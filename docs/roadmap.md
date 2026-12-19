# Roadmap

| Phase | What | Status |
|---|---|---|
| 0 | Audit of the three existing repos (`docs/audit.md`) | Done 2026-10-11; owner answers in decision 0001 |
| — | Safety copies of existing data (bundles, bond row history, PDMO originals, CSE chart history) | Done 2026-10-11; handed to the owner to store (decision 0003) |
| 1 | Architecture proposal: `docs/architecture.md`, `docs/decisions/0002–0011` | Done; approved 2026-10-11 (decision 0012) |
| 2 | Data foundation (raw archive, database, collectors, gap check, backups) and migration of all history | **Built and verified 2026-10-11 (`docs/phase2-verification.md`). Awaiting approval and switch-on (owner's accounts).** |
| 2b | Switch-on: accounts + secrets, run "Migrate history", then 20 trading days in parallel with the old sites | Owner actions in phase2-verification §5 |
| 3 | Model plug-ins, bonds first, each passing parity tests | **Built and verified 2026-10-11 (`docs/phase3-4-verification.md`): all six bond models and the CSE market summary and share metrics, exact parity; bond curve version 2 (decision 0014). Awaiting approval.** |
| 3b | The other CSE models. Proposed order (`docs/plan-retail-features.md` §8): corporate actions and total returns; risk estimates and the portfolio lab, internal only, with 10- and 15-name versions; fundamentals; ownership, dealings and flows | **Part 1 built 2026-10-18: corporate actions and total returns** (collector, facts from the old caches, both models with exact parity, shown on the share pages; decision 0018). **Part 3 built 2026-10-19: directors' dealings and money flows** (`cse_dealings` free, `cse_flows` Plus with a 7-day preview, both proposals; exact parity with the old code at 16 dealing dates; names stored but unpublished until the lawyer, plan §7 item 9; quarter-to-quarter top-20 changes, C20, wait for the ownership facts). **Part 3a built 2026-10-19: interim reports, ownership and company figures** (decision 0022: weekly `cse_api:reports` collector, the old 1,387 report texts as facts; `cse_ownership` and `cse_fundamentals` free, exact parity with the old code at all 9 old sessions and the stored CSVs; shown on the share pages, P/E, P/B and dividend yield on the shares list; shareholders' names, individuals included, shown by the owner's decision 0021, the lawyer's answer to plan §7 item 10 needed before anything is public; individuals' confirmations in a private file). **Part 4 built 2026-10-20: the portfolio lab, internal research only** (decision 0023: `cse_risk_estimates`, `cse_portfolio_lab`, `cse_lab_record`, every output unpublished and revoked from the website's role; version 1.0.0 the exact port, parity within 1e-9 at all 9 old sessions and the 9 stored lab files, the old record files row for row, the plan §6 table reproduced; version 1.1.0 current: CBSL 12-month bill yield, no personal exclusions, a neutral Rs 1 mn notional, 10- and 15-name versions with a buffer on the quarterly calendar, its record from the first production run; the owner's report `python -m data_platform.jobs.lab_report` with mock-ups of paths P1-P3 for the lawyer; money flows completed with the owner's aliases and the same-ownership-group flag). Awaiting approval. **Walk-forward test built 2026-11-01** (`cse_lab_backtest`, decision 0024: quarterly and dynamic rebalancing, from 8 April 2026; example portfolio proposed: minimum variance, 15 names, quarterly). Next: C20 (top-20 changes, now possible); the lawyer's view on the lab (plan §5) before anything of it is published; the CSE's historical data for a longer test |
| 4 | Portal: API, auth, entitlements, web app (free tier first) | **Free-tier portal, API, single tier check and tier-leak suite built 2026-10-11. Accounts stubbed (everyone is free) until Supabase exists. Awaiting approval.** |
| 4b | Accounts, payments, weekly email updates, a feedback feature, Sinhala and Tamil, deployment on Vercel | **Feedback built; the weekly e-mail is built and previewable (2026-10-18). Site redesigned 2026-11-01 after the owner's review** (look, collapsible sections, explanations, guides; Evergreen palette). **Janu's review built 2026-11-09** (starting paths, a "how to start" guide, sourced statistics, guide votes; `docs/plan-janu-review.md`); the Pro trial and a chatbot are planned for after accounts. The rest needs the owner's accounts and translators |
| 5 | Retail education (new, 2026-10-16): FD vs bills and bonds, FD vs the market, a calculator; model portfolios published only in the form the lawyer allows | **FD vs treasury bills vs inflation, with a calculator, built 2026-10-18 (approved that day): collectors `cbsl` and `dcs_cpi`, model `lk_savings_compare` 1.0.0, page `/learn/savings`. Awaiting review; one question on bill yields below.** FD vs bonds and FD vs the market not started (the market needs the CSE's permission) |

## Owner actions, in order of priority (updated after the 2026-10-11 audit)

### Done
- **The bond collector's 2027 rollover (audit F1):** fixed in Nelson-Siegel by PR #17 (`12e1d1c`, 2026-10-11), and
  confirmed working: that repo's daily data updates ran every day from 2026-10-11 to 2026-10-16
  (`git log origin/main` of a fresh clone).
- **The name:** ZinvestIQ (decision 0017).

### 0. Ask the CSE for permission to use its data (good practice; not a blocker since decision 0028)
The CSE's terms, at https://www.cse.lk/disclaimer, forbid commercial use of cse.lk data without the CEO's written
permission (`docs/research/data-sources-2026-10-18.md`). Development and our private preview can continue, but the
site cannot launch with CSE data until permission or a market-data licence is on file. A draft letter is in
`docs/letters/data-permission-requests.md`, with drafts for the CBSL (FD rates) and the statistics department
(inflation).

Ask in the same letter for the CSE's market-data policy and fees for **end-of-day** data (all this product uses;
usually the cheapest category). If the CSE says no or the fee is too high, the fallback is a vendor already licensed
to redistribute CSE data (ICE, LSEG). Re-routing the same data through TradingView or another site does not avoid the
terms (`docs/plan-retail-features.md` §7, question 7). If permission takes time, the bond pages and the FD comparison
can launch first: their sources (PDMO, CBSL) carry no such restriction.

### 1. Look at the site, then approve (or send back) Phases 2, 3 and 4
You asked to see the site before approving. A visual preview (every page, on a computer and a phone, free and paid
views) was published on 2026-10-16 from a local copy with real data; the real site needs the switch-on (item 5).
Reports: `docs/phase2-verification.md`, `docs/phase3-4-verification.md` (§9 is the audit, §10 the 2026-10-16
refresh). Nothing goes live without your approval (hard rule 6).

### 2. Store the safety copies in two places (decision 0003)
The three archives handed over on 2026-10-11 exist only where you saved them. Put them in two separate places
(e.g. an external drive and a cloud drive you control) before anything else changes.

### 3. Decisions that shape the product (each is a short answer)
- **Tiers** (`config/entitlements.yaml`). Note the audit finding: the Plus models (z-scores, trades against quotes)
  can be recomputed exactly from the free data. Make them free, take residual history and trade points out of the
  free tier, or accept it.
- **Carry's funding assumption** ("12-month bill + 5 bp", your old desk figure). Keep it (stated on the page) or
  change it?
- **Reversion statistics** stay hidden from everyone until a legal view. Agree?
- **Directors' dealings (2026-10-19):** dealings free and money flows Plus with a one-week free preview (proposal in
  `config/entitlements.yaml`)? **Agreed by the owner 2026-10-19.** Names of directors and related accounts are shown
  (owner, 2026-10-19, decision 0021); the lawyer's answer to `docs/plan-retail-features.md` §7 item 9 is needed
  before anything is public.
- **Bond volume dating (finding V3):** date the 3 disputed volume files by the PDMO index label instead of the data?
- **The first visit, sign-up, palette and lab 1.1.0 (2026-11-16, decision 0025):** built. Three short decisions in
  `docs/plan-janu-review.md` §5 (the palette, the sign-up wording, the weekly-summary box). The lab's other three
  models were moved to the daily estimate on 2026-11-17 (the owner's go-ahead).
- **The lab's second review, questions 3 and 4, a calmer design (2026-11-20, decision 0026):** built. Confirmed by
  the owner on 2026-11-20: half-yearly reviews for the example portfolio, and the lab's caps stay. To confirm: the
  wording of the two new questions. Re-run the review's scripts with the same rules at twelve
  months (April 2027).
- **Three tiers, the lab in Pro, cheat codes, phone-first (2026-11-26, decision 0027):** built. The name "Cheat
  codes" stays (owner); prices later. Hosting order: `docs/hosting.md` (a private launch behind `SITE_PASSWORD` is
  possible as soon as the accounts exist). The lab goes live with the site (the owner's written
  decision); the launch itself still waits for roadmap items 0 and 4.
- **The walk-forward test re-walks from 8 April 2026 on every run (noted 2026-11-26).** That keeps it simple and
  point-in-time, but its run time grows with history. On seven months of data, one version took about a minute and a
  half: 84 s for `cse_lab_backtest` 1.2.0, from the timestamps in the `jobs.models --market cse` log of 2026-11-20.
  The models job's limit is 30 minutes, so this is fine for now. Within about two years, either continue the walk
  from the last stored date or retire the reference versions.
- **Bond volume dating, a new case (2026-11-16):** the PDMO trade summary of 15 September 2026 is dated differently
  by the old tool and the new parser. Decide it with finding V3.
- **Janu's review (2026-11-09):** built: the starting paths, the "how to start" guide, the statistics and guide votes.
  Three short decisions on the one-week Pro trial (`docs/plan-janu-review.md` §2: the 7-day-use bar, quoting
  reviews, Plus users too?) and, for a chatbot (§3), a provider account and budget, the lawyer's view, and who Hatim
  is.
- **The retail features (2026-10-16):** six short decisions in `docs/plan-retail-features.md` §9, including the
  Phase 3b order (proposed: corporate actions and total returns first).

### 3a. The fixed deposit page: one question that changes its answer
The CBSL's monthly table prints 12-month bill yields for May 2002 to March 2018 after the 10% withholding tax of
those years (measured: 0.900 of the auction file's "before tax" yields in 2013 to March 2018, and no break when the
tax ended). The model adds the tax back so deposits and bills are compared before tax. It matters: over ten-year
periods the deposit ended higher in about one period in eight with the adjustment and about half without it.
Please confirm the reading with the CBSL (the draft letter to the CBSL can carry the question), and say whether the
page should also show the "as printed" view. Also: the advance income tax is modelled from 2023 only; if you know
an official source for the earlier withholding rates on deposit interest (2002 to 2019), they can be added.

### 4. Legal review (good practice; not a blocker since decision 0028)
A Sri Lankan lawyer to read `compliance/disclaimers.yaml`, the method pages and the site's wording against the SEC's
rules on investment advice; and the CSE's data terms (the licence enquiry is still outstanding: `config/sources.yaml`).
Add the questions in `docs/plan-retail-features.md` §7: model portfolios and rebalancing, the FD comparison,
user discussion, the name, and personal data. The answer decides how much of the portfolio work can be published.
- **New (2026-11-16):** the sign-up form and the privacy page (decision 0025): the data-protection law for
  collecting e-mail addresses, who is named as responsible for the data, and whether the starting-answers cookie needs
  a notice.
- **New (2026-12-15):** the terms of use, clause by clause: `docs/terms-of-use-review.md`.
- **New (2026-11-20):** the starting screen's questions 3 and 4 (amount, time horizon; decision 0026): whether facts
  chosen by a visitor's amount and horizon count as personalised information, and the wording that keeps them facts.

### 5. Switch-on: hosting option B, step by step in `docs/hosting.md` (owner, 2026-11-28)
Accounts (Supabase Pro, Cloudflare R2, Backblaze B2, Healthchecks.io), secrets, "Migrate history", then the
`COLLECTION_ENABLED` variable, then the website on Vercel Pro. About two hours of your time plus the migration run.

### 5a. Pre-launch review, 2026-12-19: found and left for later
A full review (security, data jobs, models) before the public launch. What was fixed is in `CHANGELOG.md`. These
were found and left, none blocking the launch:
- **Model figures that need a new version** (each is the old tool's behaviour, kept for parity):
  - two dividends with the same ex-date (a final and a special) collapse into one, so total returns, the dividend
    yield and the lab's dividends are understated for that company (`cse_corporate_actions`, `effective()`);
  - for up to a year after a split or scrip issue, the dividend yield adds pre-split dividends to a post-split price
    (overstated by the split ratio; `_lib/cse_figures.py`, `dividends_ttm`);
  - an announcement posted after day D can re-key D's bond quotes (`_lib/bond_workspace.py`, small in practice);
  - rolldown for a bond with under a quarter left divides by 0.25 rather than the time actually aged.
- **Form abuse:** the hourly limits now count an IPv6 /64 as one sender, but someone rotating many addresses can
  still fill the sign-up list. Before promoting the site: Cloudflare Turnstile (free) on the sign-up and message
  forms, and Vercel Firewall rate limits on `/api/signup` and `/api/feedback`.
- **A strict Content-Security-Policy** (per-request nonce instead of allowing inline scripts; Next.js's guide).
- **CSE end of day:** a session can be stored only between the market summary (about 21:00) and the next open, by
  the 21:07 and 23:37 runs. If GitHub skips both, that day's turnover is lost (prices come back on Sunday). A
  07:00 run would help once someone checks, on a weekday morning, that the API still serves the previous session.
- **Monitoring:** the gap check and the backups send no Healthchecks pings, and GitHub switches off scheduled jobs in
  a public repository after 60 days without a commit.
- **Calendars:** check the 2027 CSE holidays (all marked unconfirmed, Vesak and Deepavali especially) against the
  CSE's own circular before 1 January.
- **The PDMO** sometimes serves a different file at the same address; a file parsed once is not fetched again.

### 5b. Corporate actions awaiting your confirmation (new, 2026-10-18)
Rights issues, and dividends or scrip issues whose figures came from text, are listed on each share's page as
"awaiting confirmation" and are left out of its total return. To use one, add its id to
`config/corporate_actions_review.yaml` under `confirm` (with any correction from the PDF, e.g. a rights issue's
`subscription_price`), or under `reject`. 30 rows were waiting in the old terminal's file at e05c6f3 (25 of them
rights issues), and the file there is still empty. Should the old repo's file stay the one you edit until cut-over?

### 6. Trading calendars (mostly done 2026-10-18)
Both calendars now list every bank holiday to the end of 2027, from the Central Bank's published lists; every past
closure was also seen in the data. Two CSE closures are not bank holidays (1 and 7 January 2026, when the bond market
was open), and 1 January 2027 is listed on the assumption that the CSE closes on New Year's Day again. When the CSE
publishes its own holiday circular, check those three and the future dates against it
(`config/calendars/cse.yaml`).

### Small fix for the old CSE tool (any time)
The CSE says "Regular Trading" while the market is open, and the old tool's guard (`cse/fetch.py` line 123 and
`cse/backfill.py` line 66: "OPEN in status and CLOSE not in status") lets that through. Its scheduled runs start after
the close, so it has not mattered, but a manual run during trading could store intraday prices as the day's close.
The fix is to snapshot only when the status says "Market Closed"; this platform's version is
`data_platform/collectors/cse/parse.py: is_closed`.

### Later
- Buy GitHub Pro and make all four repos private (decision 0012); then add an `OLD_REPOS_TOKEN` secret (read-only)
  so "Migrate history" can still read the old repos.
- Translators for Sinhala and Tamil, who also add Sinhala and Tamil banned-phrase lists to
  `compliance/banned_phrases.yaml`.
- Choose the payment provider (PayHere expected) for Phase 4b.
