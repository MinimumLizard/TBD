# Changelog

## 2026-12-19 — Pre-launch review: the history load's speed, data-job failure cases, security, two model figures

A review of the whole codebase before the public launch: website security and tiers, the data jobs, and every
model. No way for a free visitor to reach Pro or Plus data was found. What was found and left: `docs/roadmap.md` §5a.

- **The history load fits its time limit.** Facts were written one row at a time, and each archived file took two
  or three round trips to the database. From a GitHub runner to Supabase in Mumbai (about 0.2 s a round trip) the
  load would have run for many hours and been stopped at 350 minutes. Now each batch of rows is one round trip, each
  file one, and the old repos' files are sent as a pipeline. Measured over a link slowed to 0.1 s a round trip (a
  local proxy adding the delay to a local database), the CSE part of the load (8,021 files) took 377 s; the code
  before the change had stored only 747 of them after 12 minutes. Both stored exactly the same rows, files and
  catalogue entries, in the same order (reconciliation reports and checksums compared).
- **Data jobs.**
  - The nightly copy to B2 lists the second store once (a request per thousand objects) instead of asking about each
    object, which would have outgrown its one-hour limit within months.
  - A company summary is no longer retried once the next session has traded; it would have been stored under the
    previous session's date for good.
  - One bad share chart no longer stops the weekly history repair of every other share and the indices.
  - An unreachable PDMO index page now fails the run (after storing the rest) instead of passing silently.
  - The Healthchecks fail signal is sent even when the database is what failed; a ping the service refuses is logged.
  - A damaged report PDF is retried instead of being recorded as a scanned image. `pg_dump` failures say why.
  - "Migrate history" refuses to run once collection is switched on (unless asked), and its chart download refuses
    to run while the market is open, so no partial bar is saved as a session's prices.
  - Models also run after a failed collection, so what it stored shows the same evening.
- **Website security.**
  - A sign-up with an address already on the list changes nothing (migration 0023). Before, anyone who typed a
    reader's address could switch off their weekly summary, replace their consent record or revive an unsubscribed
    address.
  - The site refuses to read a remote database as any role but `web_reader` (Supabase shows a `postgres` login by
    default, which passes row-level security by).
  - Content-Security-Policy, HSTS, Permissions-Policy and Cross-Origin-Opener-Policy on every answer.
  - The forms' hourly limit counts an IPv6 /64 as one sender. The site password check leaks nothing by timing and
    takes letters beyond ASCII.
  - The free ownership taste counts table rows, not ranks: a tie at third no longer shows a fourth holder.
  - The tier-leak suite checks every paid model's figures on every page and route (plus the method pages and
    `/api/v1/models`), not only the model's own pages; 60 tests pass.
- **Model figures** (fixes in the current versions: there has been no production run, decision 0015 rule 11).
  - `cse_ownership`: free float no longer takes nominee accounts off as blocks, as METHOD §7 always said; a 15 %
    nominee account understated it by 15 points.
  - `bond_carry` 1.1.0: the bond page's price is the clean price at the mid yield (what the PDMO quotes), not the
    full price at the entry yield, which included accrued interest. The label says "Clean price".
  - The market tape and company figures no longer stop on a blank figure or a first session with no prices.
  - Method pages say that a day's execution gap and carry move once when its trade file arrives.

## 2026-12-19 — The history load reads the old terminal's refills

- **A rehearsal found a crash.** The old CSE terminal now refills the sessions it missed (MinimumLizard/CSE PRs #10,
  #11 and #14) and keeps the responses under `data/raw/<session>/refill/`. "Migrate history" took every dated folder
  for a daily session, so it stopped on the first refill folder (`KeyError: '2026-12-14'`). It now replays refill
  folders with the old refill's rules: prices only for sessions with none, never past the folder's session, the
  official ASPI and S&P SL20 closes where a market summary gives them, each index's change against the previous
  session, and market totals and TRIs from the summary a refill kept.
- **Checked again on the old terminal's `main` after PR #14 merged and its first run (19 Dec):** that run refilled
  5 October and 15 December into `data/raw/2026-12-18/refill/` (with the market summary it used). Prices 83,506 and
  announcements 1,217 match exactly; indices and market match except the same five 14 December values, plus 15
  December's ASPI change, which the old table took against 14 December's official close (both reported by key);
  0 conflicts; the other three reports ok.
- **Checked locally** on the old terminal's data with PR #14 merged in (no chart archive, as cse.lk can't be reached
  from the session): prices 82,665 rows and announcements 1,199 match exactly; indices and market match except five
  values for 14 December that the old refill took from a market summary it did not keep, which the report lists by
  key (`missing_not_replayable`); 0 conflicts. Corporate actions, dealings and interim reports reconcile too. On the
  old terminal's `main` as it is today, all four reports were already ok.

## 2026-12-15 — Terms of use, the December gaps, hosting checks

- **Terms of use** at `/terms`, linked beside Privacy in the footer. Plain words, information-only, passes the copy
  lint with no new exceptions. The notices are shown from `compliance/disclaimers.yaml`, not restated. Points for a
  lawyer: `docs/terms-of-use-review.md` (none blocks going public, decision 0028).
- **The old CSE terminal's December misses.** Its runs on 2, 11 and 15 December started during or just after trading
  and stopped, so it has no sessions for 1, 2, 10 and 14 December. The history load replays the old data unchanged
  (checked today: prices, indices, market and announcements all match, 0 conflicts) and restores those sessions'
  prices and indices from the CSE's chart history. Only 1 December's market summary is gone; the gap check now lists
  it as acknowledged (`config/datasets.yaml`). The new collector runs after the close and does not repeat the miss.
- **Hosting fixes.** The Backblaze copy signs with the region in its endpoint (Backblaze's own instructions), not
  Cloudflare's "auto". "Migrate history" may run up to 350 minutes, not 240. `docs/hosting.md`: every report is
  checked, not three; switch collection on the day the history load finishes, or load again first.
- About page: the paid tiers are Pro and Plus (it still named the old three).

## 2026-11-28 — Ready to host (option B); going public without waiting (decision 0028)

- The owner decided the site may be public as soon as it is hosted. The CSE's letter and the lawyer's review are good
  practice, no longer blockers. Hard rules 4 and 5 still apply.
- `docs/hosting.md` is now the step-by-step for option B: the owner creates the accounts and pastes the keys; Claude
  creates the alarms, runs and checks the history load, and tests the site.
- `CLAUDE.md` compressed to the current state; the history stays in the decisions and this changelog.

## 2026-11-26 (later) — Cheat codes you can search, a lighter site, the lab's numbers, ready to host

- **Cheat codes page.** Each code is a drop-down with a search and a short live preview: the latest directors'
  trades, the largest money flows, the largest companies' owners, FD against inflation, the bonds furthest from the
  curve, the lab's record. Directors' dealings can be searched by director, related account or company.
- **More white.** Light by default (dark mode is now a choice in the footer), a nearly white page and a light
  footer.
- **Phones.** Section links stay pinned under the header and show where you are.
- **The lab, with its numbers.**
  - Estimated swings 11.9 % against 37.4 % for the median CSE share at the last review.
  - Each share's weight, swings, correlation and share of risk.
  - The risk model tested week by week: 10.1 % realised, against 12.8 % for the simplest estimate, 12.6 % for the
    ASPI and 19.0 % with equal weights.
  - The last review: what came in, what went out, how much was traded and what it cost.
- **The yield curve** no longer draws wide, administered quotes.
- **Hosting.** An optional site password for a private launch, and `docs/hosting.md`.

## 2026-11-26 — Three tiers, the portfolio lab in Pro, cheat codes, a phone-first site (decision 0027)

- **Three tiers, a ladder: Free < Pro < Plus** (the owner's choices).
  - Pro adds share analysis: money flows on the day, full ownership (top 20, controller, chain, group), total
    returns, company figures, and the **portfolio lab**.
  - Plus adds every bond tool: full curve history, z-scores, trades against quotes, liquidity, carry and duration.
  - Free keeps the market and a taste of each cheat code: directors' dealings, the top three shareholders, money
    flows a week late, and the curve's last 30 days.
- **The portfolio lab is a Pro page** (`/cse/lab`), on the owner's written decision to put it live with the site.
  - It shows the example portfolio with two ring charts, its record since April against the ASPI and bills, the
    three review schedules, the 15 shares and the rules.
  - Only the walk-forward test is published (migration 0022). The lab's estimates and the owner's own record stay
    internal.
- **"Top rows": a new server-side tier rule.** A free visitor gets a company's top three shareholders, and never the
  rest, the controller or the group. The leak suite proves both directions; 56 tests pass.
- **Cheat codes.** One glowing amber accent appears in these places:
  - a slim strip on the overview pages;
  - a header link and a phone tab;
  - a `/codes` page with eight codes;
  - Owners · Directors' trades · Money flow on every share page and under every company in search.
- **Built for phones.**
  - A bottom tab bar: Home, Shares, Bonds, Codes, Search.
  - A slimmer header and a shorter footer.
  - One-line intros on every main page.
  - "Why it matters" and "Sources" are closed one-liners.
  - The stale-data warning is a small pill.
  - Plans show three cards, with each paid tier's own topics highlighted.

## 2026-11-20 — The lab's second review, two more starting questions, and a calmer design (decision 0026)

- **The lab, checked line by line.** A new audit (`python -m data_platform.jobs.lab_audit`) rebuilds every
  walk-forward book from its trades and prices and checks caps, floors, sector and group limits, costs, whole
  shares, review dates and summaries on every stored row. Two faults found and fixed:
  - **F1:** dividends were credited in full; since 2023 they bear a final 15 % withholding tax;
  - **F2:** one stored portfolio's weights summed to 0.9999975, because tiny weights were not stored.

  The 1.12 % cost per side was confirmed against brokers' schedules.
- **Better methods, tested with the rules written first** (research note §7). The candidates were:
  - for the risk estimate: nonlinear shrinkage and exponential weighting;
  - for building the portfolio: hierarchical risk parity, inverse volatility, equal risk, maximum diversification
    and equal weight;
  - for rebalancing: partial adjustment, monthly or half-yearly reviews, and a wider band.

  Each was judged by a block-bootstrap test of realised risk with a correction for testing several at once.
  - The current risk estimate and minimum variance stay: nothing beat them within the lab's caps.
  - **Reviews move to twice a year**: 22 % less cost, no more volatile. The new backtest version is
    `cse_lab_backtest` 1.2.0, and the portfolio lab and record 1.2.0 follow it.
  - The lab page compares the three schedules and explains why.
- **Questions 3 and 4 on the starting screen**: roughly how much, and when the money might be needed. Both are
  optional. The result and home pages show facts for those answers:
  - what trading costs at that amount, and how many shares it buys;
  - the deposit-insurance limit;
  - how deposits and bills did over every past period that long;
  - the market's largest fall in the past year.

  Nothing is suggested, and the answers stay in the visitor's browser.
- **A calmer design**:
  - a layout bug fixed: content sat flush under the header on every page;
  - boxes inside boxes flattened, the coloured side bars removed, softer pills and shadows, more space between
    sections;
  - a numbered starting path;
  - one prompt instead of two empty cards;
  - the lab page's intro shown as three cards.
- Copy fixes: "fell −18.1 %" and "lost −6.0 %" (double negatives); thousands separators.

## 2026-11-17 — The lab on the new estimate everywhere, and the lab page rewritten for a first-time reader

- **All four lab models now use the daily-return risk estimate** (the owner's go-ahead). `cse_risk_estimates`,
  `cse_portfolio_lab` and `cse_lab_record` have a version 1.2.0 (1.1.0 stays as the reference):
  - the covariance comes from the same shared function as the backtest (`_lib/cse_covariance.daily_window`), so the
    two agree exactly on the same date (on 12 November, the 26 shares in the backtest's portfolios; also tested);
  - the portfolio lab rebuilds it and checks the shrinkage to the last bit;
  - its 10- and 15-name versions follow the backtest's two rules (fill a short portfolio, trade the least within 1 %
    of the minimum);
  - the record starts its own 1.2.0 series from its first run.
- **The lab page, rewritten as a lesson** (`jobs/lab_report.py`, `jobs/lab_backtest_report.py`):
  - opens with what the page is (a worked example, not a list of shares) and three plain points;
  - **today's example portfolio first**, with two pie charts (by share, by sector) and four headline numbers;
  - then how it would have done since April (one chart, three numbers);
  - then **how the portfolio is kept in shape**: whether it rebalances automatically (on paper, yes; in real life
    nothing trades by itself) and what the reviews cost (a pie chart);
  - the rules, the evidence, the comparisons, the specialist workings and the lawyer's mock-ups are closed
    drop-downs.
- **Readability**: the risk/return frontier chart's labels were black on the dark theme (contrast 1.1 to 1). It is
  rebuilt in the theme's colours. An automated check measured 26,266 pieces of text on 31 site pages and 1,357 on the
  lab page, in light and dark; the only other failure (the weekly e-mail preview's table headers in dark mode) is
  fixed.
- **Drop-downs** on the two long pages that had none: the savings comparison (the calculator opens when used) and
  the markets overview.

## 2026-11-16 — First visit, tailored homes, sign-up, a new palette, the lab's version 1.1.0 (decision 0025)

- **The front door asks one question and shows nothing else.** After the two questions each visitor has a home page
  built for their answer (`/home/<type>/<answer>`, 13 of them, `web/lib/homes.ts`); the front door opens there on
  later visits (one first-party cookie, set by `web/proxy.ts`). The old overview is `/markets`.
- **Sign-up with an e-mail address** on each path's page and each home: consent required, the weekly summary
  optional, stored through one checked database function the website can call but never read (migration 0019).
  Nothing is sent until an address is confirmed; accounts do not exist yet and the page says so. Owner's tool:
  `python -m data_platform.jobs.signups`. A plain `/privacy` page.
- **Palette "Ceylon Sapphire"**: sapphire and navy with a little gold. Green and red mean only "rose" and "fell".
  Chart colours are a fixed order of five, checked for colour-blind separation and contrast in light and dark.
- **Portfolio lab, version 1.1.0** (internal; `docs/research/portfolio-lab-optimisation-2026-11.md`):
  - The first rules' "minimum-variance" portfolio was no steadier than the market (13.6 % volatility against the
    ASPI's 12.6 %, 8 April to 12 November 2026).
  - Five covariance estimates were compared on realised risk, weekly, with only what was known each week. The
    estimate from daily returns with two lagged days gave 10.2 % against the first rules' 13.0 % (realised variance
    0.62 of theirs, 90 % interval 0.52 to 0.72). The test is stored with the model (migration 0020).
  - A review now trades the least that keeps estimated volatility within 1 % of the minimum, and a K-name portfolio
    is filled with the shares minimum variance would take next.
  - Result for the example portfolio, with costs: volatility 10.7 %, largest fall −10.0 %, costs Rs 18,608, against
    13.6 %, −15.7 % and Rs 24,066 under the first rules. Returns over seven months are not evidence either way.
  - Version 1.0.0 keeps running as the reference; its rows are unchanged.
- **Charts.** Site: turnover and foreign-flow bars and an ASPI/S&P SL20 comparison (market page), yields over time
  (bonds page), carry against duration (carry page). Lab report: value over time, falls from the peak, the risk
  test, cost per review, value against risk by share, sectors.
- **Found, not fixed:** on the newest data the bond migration's reconciliation reports one PDMO trade-summary file
  (15 September 2026) dated differently by the old tool and the new parser (35 trades missing, 8 extra, 7 differing
  on that day). It is the kind of case finding V3 describes; it needs the owner's decision like the others.

## 2026-11-09 — Janu's review: starting paths, a "how to start" guide, statistics and guide votes

Janu reviewed the preview; every point and where it landed is in `docs/plan-janu-review.md`.

- **"Where are you starting from?"** opens the home page (and `/start`): four choices, then one follow-up question that
  fits the answer (only people who have not started are asked about accounts and brokers), then a path of three steps,
  each a guide and the page of the site it explains (`web/lib/paths.ts`, `app/start/...`). Paths choose what to read,
  never what to do with money; the result page says so. The browser remembers the last path and the home page offers
  to continue it. The old four-card "Where to start" section is gone.
- **New guide, "How to start investing in Sri Lanka"** (`/learn/getting-started`): fixed deposits, bills and bonds
  (primary dealers, LankaSecure), the CDS account through a stockbroker, fees of about 1.1 % a trade, unit trusts.
- **"You're not alone" statistics**, each with its source: about 1 in 500 Sri Lankans invests on the CSE (CSE
  chairman, via Echelon), about 4 in 10 adults are not financially literate (CBSL survey, via The Morning), and our
  own: how many one-year fixed deposits since 2003 lost value after tax and inflation (from `lk_savings_compare`).
- **"Was this guide useful?"** at the end of every guide. The number of readers who found it useful appears only from
  25 votes; nothing is invented. Migration 0018: one vote per visitor and page (a repeat replaces the earlier vote
  while the visitor's key is kept, seven days), and `community.page_votes`, which gives the website a page's two
  totals and nothing else. Guide pages hide the footer's identical question.
- **Planned, not built:** one week of Pro for a review, and a chatbot. Both wait for accounts; the chatbot also needs
  an AI service, a budget and the lawyer (`docs/plan-janu-review.md` §2 and §3). Email capture is parked, as Janu
  marked it.
- Tests: `web/tests/unit/paths.test.ts` (every step leads to a real guide and page with a label, the account question
  reaches only newcomers, every address is in the tier-leak suite); `tests/test_feedback.py` (one vote per page,
  totals only).

## 2026-11-01 (later) — Evergreen, finding things, and the lab's walk-forward test (decision 0024)

- **Evergreen** is the site's palette (the owner's choice): light and dark tokens, charts and the weekly e-mail. The
  preview no longer offers palettes.
- **Finding things** (the owner: "no search bar, nothing separated by section"):
  - a search box in the header on every page, and a search page over every share, government bond, guide, glossary
    term and page;
  - the shares page now groups every company by its industry group (the 20 S&P/CSE groups, the lab's rules, exported
    to the site with the owner's per-share assignments), each group collapsible with a one-line summary of the day,
    with a search box and a sector filter that filter as one types;
  - the sortable table moved to `/cse/shares/compare` (with the same filters), and the bonds table gained a search box
    and a maturity filter.
  - All of it works without JavaScript (plain GET forms, filtered on the server) and in the static preview
    (`lib/filter.ts`, `components/FilterBar.tsx`, `components/PageScripts.tsx`).
- **The lab's walk-forward test** (`cse_lab_backtest` 1.0.0, internal; migration 0017):
  - On each past date, the lab's own rules are applied with only what was known then, from the first date they can
    run (8 April 2026: half a year of weekly returns; the CSE's public history reaches back one year).
  - It simulates holding the result with the record's rules and costs, against the ASPI and treasury bills.
  - Two rebalancing policies: quarterly, and dynamic (a monthly check, rebalancing past 3 % estimated tracking error).
  - Tested: the rows up to a date do not change when later data arrives; the engine's rules are tested on made-up
    numbers.
  - Over 8 April to 16 October 2026 the market fell (ASPI −7.9 %, prices only) and every rules-based share portfolio
    lost money with it (−5.0 % to −9.8 %), while bills returned +4.8 %. Costs took about 2 to 3 %. The monthly check
    traded about twice as often without earning its costs back.
- **The lab report** opens with the rules step by step, the test (chart, both policies, costs, every review), and
  today's example portfolio (minimum variance, 15 names, quarterly: the proposal of decision 0024) with the reason
  for each holding. It is written as education; the preview shows it as one page.
- **Checks:** Python tests (the lab's end-to-end tests extended); copy lint 0; registry 19 models, 0 problems; website
  types, unit tests (new: filters and sectors), build; tier-leak suite (the test's tables seeded as never-shown).

## 2026-11-01 — Site redesign: professional look, collapsible sections, explanations, guides (owner's review)

- **Why:** the owner's review of the preview (2026-11-01): the colours looked artificial, long pages needed drop-downs,
  and the site did not explain how its parts link, why they help, or what sets it apart. Research behind the redesign:
  `docs/research/retail-investor-needs-2026-11.md` (retail investors' needs, the Sri Lankan competitors, which all
  cover CSE shares only, several with buy/sell "signals"; design evidence on progressive disclosure and credibility).
- **Look:** warm paper and ink, one deep ink-blue accent, green and red only for up and down, no gradients or glows;
  Source Serif 4 for headings and Inter for text and figures (both SIL OFL, self-hosted; Manrope removed). Charts and
  the weekly e-mail use the same palette.
- **Structure:** menus grouped by market (Shares, Bonds & bills, Savings, Learn; `lib/menu.ts`), folded into one
  "Menu" on a phone. Long pages (home, stock market, share, bonds, bond, dealings) open with a heading, jump links and
  an always-visible "At a glance"; their parts are collapsible sections (`components/Section.tsx`) whose closed
  heading still carries a one-line summary, and each opens with "Why it matters", "How to read it" and links to the
  guide that explains it. The share page went from about 5,000 to 2,700 pixels tall.
- **Home page:** the promise ("Sri Lanka's markets, explained"), today's brief, starting paths by goal, how shares,
  government securities and savings connect, what makes ZinvestIQ different, and the tiers.
- **Learn:** fourteen guides at three levels matching the tiers (the basics, going deeper, advanced), every guide free
  to read (`lib/guides.ts`, `/learn/<guide>`); the glossary moved to `/learn/glossary`. Plans page: who each tier is
  for, the free previews of paid data, and questions. About page: how we work.
- **Copy corrections found while writing:** the trades-against-quotes figure is one market-wide figure, not per bond;
  a money-flows cluster is two or more accounts making purchases with purchases above disposals; carry and roll-down
  are per year.
- **Private preview:** `web/scripts/export-static.mjs` now puts every tier's version of a page in the same file, with
  a bar to switch between Free, Plus and Pro and between three palettes (the default and two alternatives for the
  owners to choose from), one shared stylesheet and script, and, with `--lab`, the owner's internal portfolio-lab
  report as one page marked internal. The preview stays private; the real site still has no lab page or route.
- **Checks:** copy lint 0; registry 18 models, 0 problems; website types, 122 unit tests (new: guides and menus), build;
  tier-leak suite 66/66 (the new pages included).

## 2026-10-20 — The portfolio lab, internal research only (Phase 3b, part 4; decision 0023)

- **Money flows completed** (`cse_flows` 1.0.0, in place: no production run yet): account names are matched with the
  owner's confirmed aliases (the stored list `cse_ownership` uses), and each dealing carries the old page's "own
  group" flag (the account is in the company's own ownership group, `cse_ownership`'s groups as at the dealing date);
  each account carries its group's name. The money-flows page marks large dealings in the company's own group and
  shows an account's group. Parity with the old code, now run with its own aliases and groups: exact at 16 dealing
  dates (5,816 old rows); 325 of 2,262 old dealings carry the flag (`docs/migration/parity-cse-dealings-flows.json`).
- **Inputs** (migration 0016, append-only, row-level security): `cse.sector_overrides` (`config/sector_overrides.yaml`,
  company sector assignments copied from the old terminal) and `cse.lab_private_settings` (the owner's
  conflict-of-interest list and portfolio size from the private file `LAB_PRIVATE_FILE`, secret `LAB_PRIVATE_YAML`;
  never in git). Both stored by `python -m data_platform.jobs.reviews` before every model run.
- **Models, internal only** (`internal_models` in `config/entitlements.yaml`: no tier, every output unpublished and
  revoked from the website's role, left out of the website's registry copy; the registry check enforces it):
  - `cse_risk_estimates` (C4, C8, C9): per session, the universe with every exclusion's reason, weekly total returns
    (Wednesdays), Ledoit-Wolf covariance (stored in factor form), Dimson beta, CAPM expected return, volatility,
    Amihud illiquidity, median turnover and its source.
  - `cse_portfolio_lab` (C10): minimum variance, risk parity, maximum Sharpe, equal weight (and the market as a
    reference) with the 10 % / 30 % sector / 20 % ownership-group / liquidity caps, what binds, the frontier; version
    1.1.0 adds the 10- and 15-name versions (plan §6: buffer of 1.5 K, cap max(10 %, 1.5/K), floor 0.5/K, quarterly
    calendar, tracking error). Unchanged dates are reused by their input fingerprint (same result as recomputing).
  - `cse_lab_record` (C11): forward-only and append-only, whole shares, 1.12 % per side, rebalance dates, drift band,
    dividends, splits, scrip and rights taken up. Version 1.1.0's record starts at the first production run.
  - Version 1.0.0 of each is the exact port (the owner's typed 9.9 %, 6 % premium, the private settings, the old
    record continued from 2026-10-07); version 1.1.0 is current: the CBSL 12-month bill yield as published by the
    date, no personal exclusions, a neutral Rs 1 mn notional.
- **Parity** (counts only, `docs/migration/parity-cse-portfolio-lab.json`; `LEGACY_LAB_REPORT=<file> pytest -m legacy
  -k portfolio_lab` or `python -m data_platform.migration.parity cse_portfolio_lab`): the old lab code on its own files
  cut at each of its 9 sessions and the 9 stored `data/lab/*.json` files, about 5,000 values each, all within 1e-9
  (largest weight difference 3e-13); the stored risk-parity solutions of 2026-10-09 and 2026-10-12 within 5.3e-6, the
  spread of the old tool's own runs on identical inputs; the old `record/nav.csv` (40 rows), `holdings.csv` (2,888) and
  `trades.csv` (732) row for row, both old series; the plan §6 table reproduced for 2026-10-15.
- **The owner's report:** `python -m data_platform.jobs.lab_report --out <file outside the repo>`: one self-contained
  HTML page with the current portfolios (full and 10/15 names), risk, what binds, the frontier, the §6-style comparison
  on the day's estimates, the record, the caveats, and three wording mock-ups for the lawyer (paths P1, P2, P3), each
  marked MOCK-UP. The copy lint scans the report job.
- Dependencies: cvxpy 1.9.3, Clarabel 0.11.1, scikit-learn 1.9.1, SciPy 1.17.1 (the old terminal's versions).

## 2026-10-19 — Interim reports, ownership and company figures (Phase 3b, part 3a; decision 0022)

- Facts (migration 0013): `cse.financial_reports` (report index: company, kind, title, period, upload time, PDF link,
  pages, words, status, SHA-256 of the PDF when we have it and of the text), `cse.report_texts` (each text, also
  archived), `cse.company_fiscal_years` (each profile's financial year end, with the session that fetched it) and
  `cse.ownership_confirmations` (every version of the owner's ownership confirmations). All append-only, all with
  row-level security.
- Collector `cse_api:reports` (weekly workflow "Collect: CSE interim reports", a Models trigger): each company's report
  list, the newest quarterly report (else annual) not collected yet, the PDF archived (the old terminal kept only
  text) and converted with `pdftotext -layout`; failures retried next run. The end-of-day job also stores each new
  profile's financial year end. CI and the job install poppler-utils.
- History step `python -m data_platform.migration.cse_reports` (added to "Migrate history"): the old terminal's 1,387
  report texts (1,342 distinct) and index rows load from the archive and reconcile with its folder at e05c6f3: every
  row equal, every text byte-identical, the report lists and annual passages archived, 302 profiles' year ends
  equal; repeatable. Report: `docs/migration/parity-cse-ownership-fundamentals.json`.
- Owner's confirmations: `config/ownership_aliases.yaml` and `config/ownership_parents.yaml` are stored before each
  run (as the corporate-action reviews). The old aliases file named two private individuals: they are NOT in the
  public repository; they go in a private file (`OWNERSHIP_PRIVATE_FILE`, in Actions the secret
  `OWNERSHIP_PRIVATE_YAML`), and a run without it keeps the last stored version. The reviews job refuses an entry
  about an individual, joint holder, estate or trust in the public files.
- Models, both free, computed as at every session with only the facts known then (point in time, tested):
  - `cse_ownership` 1.0.0 (C13–C16): `models.cse_company_ownership` (top-20 share by owner type; the largest voting
    block's name, type, level and %; ownership group; free-float estimate, new), `models.cse_holding` (every top-20
    row, holder as resolved) and `models.cse_ownership_detail` (the old companies list with controllers and chains).
    Shareholders' names, individuals included, are shown on the owner's decision of 2026-10-19 (decision 0021, as for
    directors' names; first built unpublished, changed the same day). The parents evidence sheet (C17) is not ported
    (suggestions quoting annual reports); confirmed parents are.
  - `cse_fundamentals` 1.0.0 (C21, C22): `models.cse_report_figures` (EPS and NAV per share reconciled inside each
    report) and `models.cse_fundamentals` (TTM EPS, NAV per share, P/E, P/B, ROE, trailing dividends from the
    corporate actions in use, dividend yield, the latest report).
- Parity (exact; old code from a read-only clone at e05c6f3 run on its own files cut off at each of its 9 sessions):
  holdings 27,779 rows, companies 281, owners 2,929, groups 281, report figures 1,328, company ratios 277, all equal
  at every session; the output tables at 2026-10-15 equal; the stored CSVs equal cell for cell as the old writer
  formatted them (holdings 500,022 cells, companies 5,620, owners 32,219, reports 21,248, latest 4,709).
  `uv run python -m data_platform.migration.parity cse_ownership --old-code <clone> --report <file>`.
- On the development copy (`select ... from models.cse_company_ownership / cse_fundamentals` at 2026-10-16): 247 of 281
  companies with a checked shareholder table (230 with a block of 20 % or more); 1,004 of 1,328 reports with a
  reconciled EPS and 904 with NAV per share; 214 of 277 companies with P/B, 131 with P/E, 138 with a dividend yield.
- Website: on each share page "Company figures" (P/E, P/B, ROE, EPS last 12 months, NAV per share, dividend yield,
  the report and its PDF) and "Who owns it" (top-20 share, free float, by owner type, largest block, ownership
  group and its other companies, then the latest top-20 table: rank, holder as resolved, shares, % of issued
  shares, type, with the report date and PDF); sortable P/E, P/B and dividend-yield columns on the shares
  list; API routes `/api/v1/cse/shares/<symbol>/fundamentals` and `/ownership`; glossary terms (EPS, net assets per
  share, ROE, free float, ownership group). Checked at 390 px. The tier-leak seed has a made-up individual
  shareholder whose name must appear on the share page and in the ownership API.
- Lawyer's list: item 10 (shareholders' names, shown in the private preview by the owner's decision; the private
  confirmations).

## 2026-10-19 — Directors' names shown (decision 0021)

- On the owner's decision, the directors' dealings show each director's and related account's name as filed, with a
  link to the CSE's notice; the money-flows page lists the accounts that dealt (Plus, a week late for free).
  Migration 0015 lets the website read the two tables; the tier-leak tests now require each name exactly where its
  model's tier allows. Tiers agreed: dealings free, money flows Plus with a one-week free preview.

## 2026-10-19 — Directors' dealings and money flows (Phase 3b, part 3)

- Facts: no new fact table. The dealing notices are announcement details (`cse.announcement_details`), kept as the
  CSE served them, names included. The daily corporate-action sweep now also fetches the detail of every
  "DEALINGS BY DIRECTORS" / "RELEVANT INTEREST" announcement it lists; the 2-hourly job already kept every detail.
- Migration step `python -m data_platform.migration.cse_dealings` (added to "Migrate history"): the old terminal's
  830 backfilled notices loaded from the archive and reconciled with the old files at e05c6f3 (830 backfill files and
  35 session files, all facts with the same SHA-256; all 782 notices of the old `dealings.csv` present); repeatable.
  Report: `docs/migration/cse-dealings-reconciliation.json`.
- Migration 0014: six model output tables, all with row-level security. The two that hold names
  (`models.cse_dealing_as_filed`, `models.cse_flow_actor`) are unpublished and revoked from the website's role.
- Models (ported from the old `cse/dealings.py` and `cse/flows.py`, neutral side labels purchase / disposal / other):
  - `cse_dealings` 1.0.0 (C18), proposed free: one row per transaction with the company, a role category read from
    the free text (new: the free text sometimes names people), own or related account, side, shares, price, value,
    announcement date and lag in weekdays. Re-filed notices stay on record, marked `superseded_by`.
  - `cse_flows` 1.0.0 (C19), proposed Plus with a 7-day free preview: per company and per account over 30, 90 and
    365 days, purchases, disposals, net, distinct accounts on each side, the cluster mark, and per dealing the large
    (Rs 10 mn or more) and related-party flags. Point in time: one set of rows per dealing date.
  - Left out, and why: the quarter-to-quarter top-20 list changes (C20), the "own group" flag and group labels need
    the ownership facts (another stream); the watchlist flag was the old owner's personal list; the owner's aliases
    file is not ported (it changes no number on the old data, which the parity test checks).
- Parity (exact): `dealings.csv` 2,262 rows × 16 columns (35 value cells the old writer printed as "x.0" are the same
  numbers), the old re-filing rule (1 notice, 5 transactions); the old flows code at 16 dealing dates, 5,816 old rows
  (companies, accounts, recent dealings and flags, counts, median lag), all equal. Report:
  `docs/migration/parity-cse-dealings-flows.json` (counts only). On the development copy: 2,267 transactions,
  115,501 flow rows, 7 s.
- Website: a "Directors' dealings" panel on each share page (its own component) and `/cse/dealings` (recent dealings;
  money flows by company, ordered by total value in either direction; large dealings), API routes
  `/api/v1/cse/dealings` and `/api/v1/cse/flows`, glossary terms (directors' dealings, related party, cluster). No
  names anywhere; the tier-leak seed includes a made-up name that must never appear.
- Compliance: two explicit `allow` entries let the method page quote the words the side rule looks for in a notice's
  transaction type. The lawyer's list gains item 9 (names, roles, the cluster mark).

## 2026-10-19 — Sri Lankan markets only: crypto moved to a separate product (decision 0020)

- The owners split the business in two: ZinvestIQ (this repository) covers Sri Lankan markets only; crypto and
  global markets become a separate product of a separate company. ZinvestIQ keeps the name (reasons in decision
  0020).
- Removed: the Bitstamp collector, the three crypto models, migration 0010 (applied only to development and test
  databases), the crypto pages and API routes, the crypto disclaimer, sources, calendar, workflow, research notes and
  decision 0019. "Migrate history" and the backup script no longer archive the old Crypto terminal; the other product
  archives its own history.
- The crypto code, research and cross-checks remain in this repository's history at commit `ca7e44c`, from which the
  other product starts.
- Checked after the change: fast suite 279 passed, website unit tests 97, build, tier-leak suite 50/50, copy lint 0;
  no page mentions crypto and /crypto returns 404.

## 2026-10-18 — Feedback, the weekly e-mail, calendars to 2027, data rights

- Feedback (Phase 4b, no accounts needed): "Was this page useful?" on every page and a short form at `/feedback`.
  The website can only call `community.submit_feedback()` (migration 0012), which checks every field and limits
  senders (30 a sender an hour, 5 messages; 2,000 an hour in all); it cannot read the table. Addresses are never
  stored, only a keyed hash (`FEEDBACK_KEY_SECRET`) kept seven days. The owner reads it with
  `python -m data_platform.jobs.feedback`.
- The weekly e-mail per market, built once per tier through the tier check (`web/lib/email/`), with HTML and plain
  text; preview at `/email/cse` and `/email/bonds`; the leak suite checks the bond e-mail. Sending waits for accounts.
- Both trading calendars list every bank holiday to the end of 2027 from the CBSL's published lists; every past
  closure was checked against the data by query. 1 and 7 January 2026 (CSE only) stay unexplained.
- The CSE's terms re-read in a browser: both clauses quoted in `config/sources.yaml`; the lawyer's list and the
  roadmap cover why a third-party copy (e.g. TradingView) does not help, the licence fallback and a bonds-first launch.
- The static preview exporter can limit the Pro copies of bond pages (`--pro-details N`), so the preview fits the
  511-file limit of a published page; republished 2026-10-19 with every section (439 pages).

## 2026-10-18 — Crypto section (prototype, decision 0019)

- Bitstamp collector: daily candles for ten US-dollar pairs and ETH/BTC, full backfill from 2011-09-14 (29,329
  candles, 66 requests), finished UTC days only, append-only, a daily schedule gated on `COLLECTION_ENABLED`.
  The source stays `permission_required` (a launch blocker) until its Data License Agreement is signed.
- Migration 0010: the `crypto` schema and the crypto model outputs, all with row-level security.
- Models: `crypto_market` (returns, drawdown from the high, volatility), `crypto_cycle` (long averages, Mayer
  multiple, Pi cycle lines and crossings, halvings, the cycle table, monthly returns), `crypto_trend_bands` (log
  regression and power law, re-fitted point in time, with bands). Every row is point-in-time (tested).
- Cross-checks against public reference points: 30 checks, all met (`docs/research/crypto-crosscheck.md`).
- Website: /crypto and /crypto/<asset>, three API routes, Crypto in the navigation, five glossary terms, a
  `crypto_risk` notice citing the CBSL at the top of every crypto page; the leak suite covers it (51 tests).
- The gap check understands a market that trades every day (`config/calendars/crypto.yaml`).

## 2026-10-18 — Phase 3b, part 1: CSE corporate actions and total returns

- New facts: each company's announcement list and every corporate-action detail record, kept as the CSE served
  them (migration 0009). New daily collector job `cse_api:corporate_actions` (the last 92 days of every company's
  announcements; each new detail fetched once), scheduled weekdays at 21:37 Sri Lanka time behind
  `COLLECTION_ENABLED`; the 2-hourly announcements job now keeps its detail responses as facts too.
- The old terminal's caches load from the raw archive and reconcile with its folders exactly: 281 company lists
  (6,211 rows), 529 cached and 192 session-folder detail files, same SHA-256 each side
  (`python -m data_platform.migration.cse_corporate_actions --old-repo <clone at f263830>`; report
  `docs/migration/cse-corporate-actions-reconciliation.json`). Added to "Migrate history".
- The owner's confirmations stay in `config/corporate_actions_review.yaml` (copied from the old repo, same format);
  the models job stores each new version in the database before it runs (`python -m data_platform.jobs.reviews`).
- Model `cse_corporate_actions` 1.0.0 reproduces the old `corporate_actions.csv` (392 rows at f263830, 395 at
  e05c6f3), every column; 21 notes the old append-only file kept from an earlier version of its code match the old
  code instead. Model `cse_total_returns` 1.0.0 reproduces the old `build_tris` for 294 shares and every traded close
  (69,300 at f263830, 70,416 at e05c6f3) with no difference at all, also under an illustrative set of confirmations
  that puts the rights issues in use (`python -m data_platform.migration.parity cse_corporate_actions --old-code
  <clone>`; reports `docs/migration/parity-cse-corporate-actions*.json`). Both free. Decision 0018.
- Share pages: a table of dividends and other corporate actions (confirmed or awaiting confirmation, with the PDF),
  a total-return line beside the price, and total returns in the returns table; JSON routes for both models;
  glossary entries for "ex-date" and "total return". Leak suite: 45 tests pass.

## 2026-10-18 — Fixed deposits, treasury bills and inflation (Phase 5, first part)

- Two new collectors, both rights "silent" and switched on, weekly, waiting for `COLLECTION_ENABLED`:
  - `cbsl`: the Central Bank's interest-rate tables 4.04 (monthly, January 2003 to August 2026) and 4.03 (annual,
    1990 to 2025), and the weekly treasury bill auction file (1996 to November 2025). Links are read from the
    statistical-tables pages (file names carry the update date); columns are found by their headers.
  - `dcs_cpi`: the Colombo Consumer Price Index from the DCS's PDF tables, base years 2021, 2013, 2006/07 and 2002
    (January 2003 to September 2026). Every index number is checked against the changes printed beside it.
- New schema `rates` (migration 0011): facts as published, append-only, `*_current` views, row-level security.
- New model `lk_savings_compare` 1.0.0 (free): Rs 100,000 in a 12-month fixed deposit renewed yearly and in 12-month
  bills rolled yearly, before and after the advance income tax, and after inflation, for every start month and 1 to
  10 years, with a summary for 1, 3, 5 and 10 years. Point in time (tested). The CBSL prints bill yields for May
  2002 to March 2018 after a 10% withholding tax; the model adds it back (a question for the owner, roadmap 3a).
- New page `/learn/savings` with a calculator that works without JavaScript; five glossary terms; linked from Learn
  and the home page. A new `savings` disclaimer; the site-wide data-sources line names the CBSL and the DCS.
- `openpyxl` added to read .xlsx files.

## 2026-10-16 — ZinvestIQ, retail-features plan, site preview fixes

- The product is named ZinvestIQ (decision 0017): site, package, collectors' user agent, switch-on account names.
- `docs/plan-retail-features.md`: weekly emails, feedback, an FD comparison, rebalancing signals and fewer-name model
  portfolios. What each needs, what waits for a lawyer, the proposed order, and six decisions for the owner.
  `scripts/research/fewer_names.py` measures 10–25-name versions of the old lab's portfolios.
- Collectors run against the live sources for the first time since the audit. Fixed: the CSE jobs now snapshot only
  a closed market; "Regular Trading" used to pass the old guard (finding R1, `docs/phase3-4-verification.md` §10).
  The CSE end-of-day job treats a market summary that is not out yet as a quiet retry, and runs later in the day (R3).
- Site fixes from the first visual review:
  - no repeated disclaimers;
  - legends clear of the charts;
  - sector names instead of codes;
  - movers laid out to fit;
  - no "highest turnover" without turnover;
  - small amounts shown as "< Rs 0.01 mn";
  - phone-width method pages;
  - a shorter legend label for wide bond quotes.
- The owner's visual preview of every page (computer and phone, free and Pro) was published, on data to the 2026-10-16 close.

## 2026-10-11 — Audit of Phases 2–4, and fixes

- Four independent review passes; every finding verified, then fixed or recorded
  (`docs/phase3-4-verification.md` §9).
- Data safety: scheduled jobs wait for `COLLECTION_ENABLED` (set after "Migrate history"); the PDMO collector
  survives a dead link and retries failed parses; the CSE collector finishes missing companies; migrations lock
  correctly; auction views cannot double a file; backups re-run cleanly, read every copy back and verify
  meaningfully, with a current `pg_dump`.
- Models: pair z-score rows are point-in-time and never change once computed (no more daily rewrite of history);
  `--as-of` never writes; one failure no longer stops other models; bond identity v2 checks maturity on letter-free
  labels; carry uses the absolute spread; method pages corrected.
- Website: verified TLS and timeouts for the database, grants that can only come from the tier check, 400/404 for
  bad input, preview-aware freshness, an error page, the z-score page listed by maturity, neutral colours; the
  leak suite now covers detail pages, `?date=` and the preview's last day (35 tests).
- Copy lint catches word forms, hyphenated forms, phrases across lines and look-alike characters.
- Migration 0007. Switch-on checklist rewritten as one ordered list.

## 2026-10-11 — Phases 3 and 4: models, and the free-tier portal

- Model framework: manifests with several versions (current, reference, retired), inputs restricted to what a
  model declares and fingerprinted, outputs written idempotently with every changed value kept in
  `models.revisions`, a registry that validates every plug-in, and a scheduled models job.
- Bond models ported from the old tool, version 1 reproducing it exactly on every table and against its own code:
  identity, Nelson-Siegel curve, residual and pair z-scores, liquidity tiers, execution gap, carry. The old tool's
  bond list migrated as a fact (finding P1).
- Decision 0014 delivered: bond curve version 2 fits every two-way quote; measured effect in its method page.
- CSE market summary and per-share metrics for every share and session, matching the old terminal's Panels A and B.
- The portal (Next.js): overview, stock market, shares, government bonds, paid bond analyses (locked for free
  visitors), method pages and a JSON API. One server-side tier check, a read-only database role with row-level
  security, and a tier-leak suite run in CI. Accounts stubbed until Supabase exists.
- Fixed: the "Migrate history" workflow now checks the audit fingerprints at the audited commits (finding P3).
- Copy lint extended to model and web code. Decisions 0015 and 0016. Report: `docs/phase3-4-verification.md`.

## 2026-10-11 — Phase 2: data foundation and history migration

- Platform core: content-addressed write-once raw archive (local and S3/R2), Postgres schema with database-enforced
  append-only fact tables, source register with rights gate, polite HTTP client, collector runner with run log and
  Healthchecks.io pings.
- Collectors: PDMO bonds (old parsers ported unchanged; every row stored as published; index years derived from the
  date), CSE end of day, announcements, and a weekly history job that repairs missed sessions.
- Migration by replay: all bond facts rebuilt from the 678 PDMO originals and all CSE facts from the old raw
  responses, reconciled exactly against the old tables; the missed 2026-10-05 CSE session restored; every old file
  and full-history bundle archived; all 20 audit baselines match from archived bytes; every migration is repeatable.
- Gap check with inferred trading calendars, backups (replicate, export, verify), copy lint and disclaimer registry,
  repo rules (no data, no secrets), CI on GitHub Actions (green), scheduled jobs that skip until configured, and a
  one-click "Migrate history" workflow.
- Findings: 13.00%2029A lost every day by the old matcher; three mis-dated and two never-published bond-volume days;
  a PDMO link already removed since it was first fetched (docs/phase2-verification.md §4).
- Decisions 0012 (Phase 1 approved, build before accounts, repo public for now) and 0013 (Phase 2 choices).

## 2026-10-11 — Phase 1: architecture proposal, and safety copies of existing data

- Recorded the owner's answers to the audit (`docs/decisions/0001`): the old sites stay personal tools; a source is
  used only if its terms allow commercial use or are silent; data must also live outside GitHub.
- Added `docs/architecture.md` and decision records 0002–0011. They cover: the raw archive on R2 + B2, Supabase,
  collectors on GitHub Actions with dead-man's switches, model plug-ins, the API in server routes, Next.js on Vercel,
  the data-rights policy, compliance by construction, and monitoring. Also costs at 0/500/5,000 users, the migration
  and parity plans, the two extensibility walkthroughs and what not to build yet.
- Added `scripts/` tools, all read-only towards the existing repos and sources' servers:
  - `backup_repos.sh`: complete, verified git bundles of the three repos (every branch);
  - `bond_db_history.py`: rebuilds every row version of the bond database from its 62 committed versions and
    verifies the result against all of them (1,112 overwritten quote values recovered);
  - `archive_pdmo_files.py`: re-downloads every PDMO file the bond database parsed and checks it against the SHA-256
    recorded at the time;
  - `archive_cse_history.py`: saves the CSE's one-year chart history for every share and index, including the missed
    2026-10-05 session.
- Results: all 678 PDMO originals re-downloaded and matched their recorded SHA-256 (one needed a retry after a
  transient 404). The CSE chart archive holds 302 shares and 22 indices, 277 of the shares with a 2026-10-05 bar. The
  bond row history covers 62 versions with 0 mismatches. These were handed to the owner as three archives:
  - `pdmo-originals-part1-excel-…` (SHA-256 `49036bce…`)
  - `pdmo-originals-part2-pdf-…` (`3ed06b48…`)
  - `cse-history-and-bond-db-history-…` (`7a01a7c2…`)
  They are not in git.
- Roadmap: instructions for the owner to fix the bond collector's 2027 rollover (this session may not change the old
  repos).

## 2026-10-11 — Phase 0: audit

- Added `docs/audit.md`: a read-only audit of the CSE, Nelson-Siegel and Crypto repositories. It covers data
  collection, stored history and its gaps, every model, duplication, fragility, data-source terms, advice language and
  open questions. No changes were made to the source repositories.
- Added `CLAUDE.md` (handover notes and hard rules), `docs/roadmap.md` and this changelog.
