# Carry, rolldown and duration (bond_carry)

## What it shows

For each quoted bond on each day, two quantities known at the outset, in basis points per year:

- **carry**: the bond's yield minus a funding rate;
- **rolldown**: the price change from the bond ageing a quarter along an unchanged curve, annualised;

plus the bond's price and modified duration, and carry plus rolldown per year of duration. Carry plus rolldown on
its own rises almost one for one with duration; per unit of duration the bonds become comparable.

## Inputs

The day's curve and quote residuals (`bond_ns_curve`), coupons (`bond_identity`), the execution gap
(`bond_execution_gap`), and executed treasury bill trades from the PDMO trade summary.

## Method (version 1.0.0)

- Entry yield = quoted yield + the day's execution gap (0 when the gap is not reported). The shift is the same for
  every bond, so it moves levels, not the ordering.
- Funding rate = the volume-weighted yield of 12-month treasury bills (240 to 380 days left) printed within the 5
  days to the latest such print in the last 30 days, plus 5 bp.
- Price and modified duration from the entry yield, semi-annual coupons dated backwards from maturity, flat yield,
  no day count.
- Rolldown = duration × (curve yield at τ − curve yield at τ − 0.25) / 0.25, with τ − 0.25 floored at 0.02 years.

## Limits

- The entry yield adds the day's execution gap, which is recomputed when that day's trade file arrives (a day or
  more after the quotes), so carry, duration and rolldown for the latest day can move once. The earlier values are
  kept in `models.revisions`.
- The 5 bp spread over the bill is the old tool's personal assumption about one dealer's margin; a reader's own
  funding cost will differ.
- Tax is not modelled. Coupon income and price accretion may be taxed differently.
- The bill rate can be up to 30 days stale; staleness is stored with each day's funding rate.

## Versions

- **1.1.0 (current):** the same method, reading version 2 of the curve (every two-way quote, decision 0014).
  The **price shown is the clean price at the mid yield** (2026-12-19): the full price at the quoted yield less
  accrued interest (the half-year coupon times the share of the half year since the last coupon date), which is the
  price dealers' screens and the PDMO quote. Duration, carry and rolldown still use the entry yield, as before.
  Version 1.0.0's price is the old tool's: the full price, accrued interest included, at the entry yield.
  Two kinds of bond that now reach the curve are left out here: step-coupon bonds (a level-coupon formula cannot
  price them) and bonds quoted more than 50 bp wide (the 2023 restructuring block, posted at an administered
  13.00/12.00; its yield is not one anyone deals at). 50 bp is the old tool's own threshold for admitting a quote.
- **1.0.0 (reference):** reads version 1 of the curve and reproduces the old tool; kept running beside 1.1.0.

## Parity

Version 1 reproduces the old tool's `carry.funding_rate()` (209 days) and `carry.profile()` (10,975 bond-days) for
every curve day; the largest difference is about 1e-11. Report: `docs/migration/parity-bonds.json`.
