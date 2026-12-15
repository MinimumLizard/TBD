# Terms of use: points for a lawyer

The terms page is `/terms` (`web/app/terms/page.tsx`); its text is `terms.*` in `web/messages/en.json`. It was
written on 2026-12-15 for going public on 30 December 2026.

None of these points blocks going public (decision 0028). They are what a Sri Lankan lawyer should read when one is
engaged (roadmap item 4), alongside `compliance/disclaimers.yaml` and the privacy page.

How the page stays consistent:

- The notices are not restated. The page shows `model_general` and `savings` from `compliance/disclaimers.yaml`
  through `<Disclaimer>`. The footer shows `general` and `data_sources` on every page, the terms page included. A
  change to a notice therefore changes it everywhere at once.
- The text passes the copy lint (`python -m data_platform.compliance`) with no new `allow` entries.

## Clause by clause

| # | Clause (heading on the page) | What to check |
|---|---|---|
| L1 | Whole page | **Who "we" is.** The page says "ZinvestIQ", which is a product name, not a legal person. Name the company that runs the site, with its registration number and address (decision 0020 plans a separate company). |
| L2 | Whole page | **Acceptance by use.** The terms bind visitors by their use of the site, with no click to agree. Is that enforceable in Sri Lanka for free visitors? Should the sign-up consent (`signup.consent`) also refer to the terms? It refers only to the privacy page today; changing its wording changes what stored consents record. |
| L3 | What the site is | **The information-only position.** The page says the site is not a stockbroker or investment adviser "and is not licensed as one". Confirm that the site, as built, needs no licence under the Securities and Exchange Commission of Sri Lanka Act, No. 19 of 2021. This applies to the portfolio lab in Pro (decision 0027) and the starting questions (decision 0025) in particular. |
| L4 | Your decisions are your own | Whether pointing visitors to "an adviser licensed by the Securities and Exchange Commission of Sri Lanka" is right, and accurately worded. |
| L5 | Figures can be wrong or late | Whether this, with the notices, is enough on accuracy and delay. Data delayed by tier ("money flows a week late", "bond z-scores 5 days late") is explained on those pages, not here. |
| L6 | Plans | Paid tiers are not on sale. Before they are (Supabase Auth and PayHere, decision 0016), this clause needs the subscription terms: prices, renewal, cancellation, refunds, and what happens to access when a payment fails. Also consumer-protection rules for online sales under the Consumer Affairs Authority Act, No. 9 of 2003. |
| L7 | Using the site fairly | **Data rights.** The clause asks visitors not to copy data in bulk or republish it. `config/sources.yaml` records that the CSE's own terms require permission (`permission_required`). Check that this clause, and the site's own use of CSE data, fit the CSE's terms. The owner has decided not to wait for the CSE's letter (decision 0028); this is about wording, not timing. |
| L8 | Using the site fairly | Whether to forbid automated access in stronger terms, and whether the Computer Crimes Act, No. 24 of 2007 should be cited for attempts to reach data outside a tier. |
| L9 | Our responsibility | **Limitation of liability.** "As far as the law allows" should be checked against what Sri Lankan law lets a free and a paid service exclude, for example liability for negligence. It may need a cap for paid tiers. |
| L10 | Changes | Changing the terms by updating the date suits free visitors. For signed-up and paying users, the lawyer may want notice by e-mail before a change applies. The page does not promise that today. |
| L11 | Law | Sri Lankan law and courts. Confirm the wording, and whether a district (Colombo) should be named. |
| L12 | Notices | Whether the notices in `compliance/disclaimers.yaml` should be shown as part of the terms, as they are now, or kept separate. The yaml's own header already asks for a lawyer's review of its wording. |
| L13 | Whole page | Sinhala and Tamil versions. Which language prevails if they differ, once those versions exist. |
