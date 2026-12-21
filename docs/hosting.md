# Hosting ZinvestIQ: step by step (option B)

The owner creates the accounts and pastes the keys. Claude, in a session, does everything it can from there:

- creates the alarm checks;
- starts and watches the history load;
- checks every report;
- tests the live site;
- fixes anything that fails.

Passwords and keys never go into the chat. They go straight into GitHub's, Vercel's or Supabase's own pages, or into
the session's secure credential form.

**Time:** about 60–90 minutes of the owner's time, and about 4 hours of waiting while history loads.

**Cost:** about US$45–60 a month (Supabase Pro US$25, Vercel Pro US$20, the rest free or a few dollars).

**Public:** the site is public as soon as it is up (owner, decision 0028). `SITE_PASSWORD` is there only if a private
period is wanted.

Keep a note (in a password manager) of every password and key you create. You will paste most of them twice.

---

## Part 1: accounts and keys (owner, about 45 minutes)

### 1. Supabase: the database

1. Sign up at supabase.com.
2. Create an **organisation** on the **Pro** plan (add a card).
3. Create a **project**:
   - name `zinvestiq-prod`;
   - region **South Asia (Mumbai)**;
   - set a **database password** and save it.
4. In **Project Settings → Database**:
   - switch on **Enforce SSL**;
   - click **Download certificate** and keep the file.
5. Click **Connect** at the top and copy two connection strings, replacing `[YOUR-PASSWORD]` with your database
   password:
   - **Session pooler** (port 5432). This is `DATABASE_URL` for GitHub.
   - **Transaction pooler** (port 6543). You will use it for the website in Part 3.

### 2. Cloudflare R2: the permanent archive

1. Sign up at cloudflare.com.
2. Open **R2 Object Storage** and add a card when asked. The free allowance covers this.
3. **Create bucket** `zinvestiq-raw`.
4. In the bucket's **Settings**:
   - **Bucket lock rules → Add rule:** prefix `raw/`, retention **indefinite**.
   - **Object lifecycle rules → Add rule:** prefix `exports/`, delete objects after **90 days**.
5. **R2 → Manage API tokens → Create API token:**
   - permission **Object Read & Write**;
   - **apply to specific bucket only:** `zinvestiq-raw`.
6. Copy:
   - the **Access Key ID**;
   - the **Secret Access Key**;
   - the S3 endpoint `https://<account id>.r2.cloudflarestorage.com`.

### 3. Backblaze B2: the second copy

1. Sign up at backblaze.com (B2 Cloud Storage).
2. **Buckets → Create a Bucket:** `zinvestiq-raw-copy`, **Private**.
3. Copy its **Endpoint**, for example `s3.us-west-004.backblazeb2.com`.
4. **Application Keys → Add a New Application Key:**
   - access to `zinvestiq-raw-copy` only;
   - **Read and Write**.
5. Copy the **keyID** and **applicationKey**. The second is shown only once.

### 4. Healthchecks.io: the alarms

1. Sign up at healthchecks.io. Create a **project**, `ZinvestIQ`.
2. In the project's **Settings**:
   - note the **Ping key**. The base address is `https://hc-ping.com/<ping key>`.
   - under **API Access**, create an **API key (read-write)**. Claude asks for it with the secure form and creates
     the nine checks itself.

### 5. GitHub: the secrets (about 10 minutes)

In github.com/MinimumLizard/TBD, open **Settings → Secrets and variables → Actions → New repository secret**, and add
each of these:

| Secret | Value |
|---|---|
| `DATABASE_URL` | Supabase **session pooler** string (step 1.5) |
| `S3_ENDPOINT_URL` | `https://<account id>.r2.cloudflarestorage.com` |
| `S3_BUCKET` | `zinvestiq-raw` |
| `S3_ACCESS_KEY_ID` / `S3_SECRET_ACCESS_KEY` | R2 token (step 2.6) |
| `SECONDARY_S3_ENDPOINT_URL` | `https://` + the B2 endpoint (step 3.3) |
| `SECONDARY_S3_BUCKET` | `zinvestiq-raw-copy` |
| `SECONDARY_S3_ACCESS_KEY_ID` / `SECONDARY_S3_SECRET_ACCESS_KEY` | B2 keyID / applicationKey |
| `HEALTHCHECKS_BASE_URL` | `https://hc-ping.com/<ping key>` |
| `OWNERSHIP_PRIVATE_YAML` (optional) | the text of your private ownership confirmations file |
| `LAB_PRIVATE_YAML` (optional) | two lines: `excluded: [...]` and `portfolio_size_lkr: ...` (from the old terminal's config) |

**Do not** add the variable `COLLECTION_ENABLED` yet.

---

## Part 2: load the history (Claude; about 4 hours, unattended)

6. Tell Claude: "secrets are in". Claude then does the following:
   - asks for the Healthchecks API key through the secure form, and creates the nine checks:
     - `pdmo-collect`;
     - `cse-api-collect`, `cse-api-announcements`, `cse-api-history`, `cse-api-corporate-actions` and
       `cse-api-reports`;
     - `cbsl-collect` and `dcs-cpi-collect`;
     - `models-all`;
   - starts **Actions → "Migrate history (manual)"** after the CSE's close (after about 14:30 Sri Lanka time) or at
     the weekend, and watches it. Its chart step refuses to run while the market is open, so that no partial bar
     for the day is saved as that session's prices; the workflow also refuses to run once `COLLECTION_ENABLED` is
     set, unless its `after_switch_on` box is ticked;
   - checks that every report in the run's `migration-reports` artifact (bonds, CSE, corporate actions, dealings,
     interim reports, legacy archive) says `"ok": true`, and that every model computed.

   Days the old CSE terminal missed are restored from the CSE's one-year chart history, as closing prices and index
   values. Once the old terminal's own refill job has filled a day (from December 2026), the load replays that
   refill's saved responses instead, with the same rules, and the CSE report matches the old tables exactly. The CSE
   report lists, under `missing_not_replayable`, the values the old refill took from a market summary it did not keep:
   for 14 December, the market totals, both TRIs and the official ASPI and S&P SL20 closes (the chart values stand in
   for those two). `config/datasets.yaml` explains the market-summary days that cannot be restored (1 and 14
   December).

   If a step fails, Claude reads the log and fixes it. Anything that needs a key goes back to you.

## Part 3: the website (owner about 15 minutes, while Part 2 runs or after it)

7. **Vercel:**
   - sign up at vercel.com with GitHub, and create a team on the **Pro** plan;
   - **Add New → Project → Import** `MinimumLizard/TBD`;
   - **Root Directory:** `web`;
   - then, under the project's **Settings → Functions**, set the region to **Mumbai (bom1)**.
8. **After Part 2 has finished**, the website's database login exists. In Supabase's **SQL Editor**, run once, with a
   new long password of your own:

   ```sql
   alter role web_reader with login password 'choose-a-long-password';
   ```

9. **Vercel → Settings → Environment Variables (Production):**

   | Name | Value |
   |---|---|
   | `DATABASE_URL` | the **transaction pooler** string (step 1.5), with the user changed to `web_reader.<project ref>` and the password from step 8 (the site refuses to start with any other user, such as the `postgres.<project ref>` Supabase shows) |
   | `DATABASE_CA_CERT` | the whole text of the certificate file from step 1.4 |
   | `APP_ENV` | `production` |
   | `FEEDBACK_KEY_SECRET` | any long random text |

   Never set `ALLOW_TEST_TIERS` or `SITE_PASSWORD`, unless you want a private period.

10. **Deployments → Redeploy.** Send Claude the address (`…vercel.app`). Claude checks the pages, the tiers, the
    speed on a phone and the security headers.

## Part 4: switch on (owner, 1 minute)

11. **GitHub → Settings → Secrets and variables → Actions → Variables → New:** `COLLECTION_ENABLED` = `true`. Do it
    on the day "Migrate history" finishes. If a day or more has passed, ask Claude to run "Migrate history" again
    first (it adds only what is new). Sessions between the history load and the switch-on are in the old terminal,
    which keeps collecting, but not in the new database until it runs again; the nightly gap check would report
    them. From the next scheduled time:
    - collection runs three times each weekday;
    - the models run after each collection and every night;
    - the gap check and backups run every night;
    - the lab's live record starts.
12. **The next morning:** Healthchecks shows nine green checks. Claude can confirm the night's runs.

## Optional, any time

- **A domain:** buy one (a `.com`, or a `.lk` through the LK Domain Registry), then add it in **Vercel → Settings →
  Domains** and set the two DNS records Vercel shows. HTTPS is automatic.
- **Make the repository private** in GitHub → Settings. GitHub then no longer pauses scheduled jobs after 60 quiet
  days.
- **Later:**
  - accounts and payments, so Pro and Plus can be sold (decision 0016);
  - prices.

## Running costs

About US$45–60 a month at launch. `docs/architecture.md` §13 has the breakdown and the costs at 5,000 users.
