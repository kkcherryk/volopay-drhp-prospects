# Where Claude got it wrong (and the fix)

A running log. Claude reads this before each run (see SKILL.md), so the same mistake isn't repeated.

| # | What Claude did | How we caught it | Fix |
|---|---|---|---|
| 1 | The first scraper read only page 1 of SEBI's list and reported "15 filings in 120 days". It looked complete but missed every row after Oct 21. | The count was implausibly low: 75 more days added only 2 filings. Checked raw dates against matched rows per page: page 2 had 25 dates and 0 matches. | SEBI's later pages use `href='...'` (single quotes), page 1 uses double quotes. Regex now accepts both → 20 filings. |
| 2 | Claude guessed the ajax pages were `cp1252` encoded. That turned "–" into "â€“" and broke company names ("Paramotor Digital Technology Limited â€“ UDRHP-I ..."). | Read the output CSV, not just the row count. | The pages are UTF-8 without a declared charset. Forced `utf-8`. |
| 3 | 4 filings came back with no DRHP link (Rediff, Razorpay, AITMC, Torrent Gas). Claude's PDF regex only matched lowercase `.pdf`. | Checked for empty columns in filings.csv. | Case-insensitive match (`.PDF`). |
| 5 | **The one to demo.** While writing the 11 research rows, Claude typed the SEBI filing links by following the URL pattern. 4 of 11 (GAMP, Hunger Pangs, Anjali Labtech, NoPaperForms) had **invented IDs**, e.g. `gamp-services-limited-drhp_105505.html` instead of the real `_105424.html`. They looked completely plausible. | The first validator only checked that links start with `sebi.gov.in`, so it would have passed them. Added a check that every link must match the scraped `filings.csv` → 4 rejects. | Links are now copied from `filings.csv` by code, and SKILL.md forbids typing them. The CFO names and quotes, checked word-for-word against the DRHP text, were all correct. |
| 4 | Not Claude, but worth knowing: SEBI's own listing for *South Eastern Coalfields* links the abridged prospectus of *Sunil Gold India Limited*. | Spotted while reading the raw listing. | We use the full DRHP from the filing page, never the listing's side link. |
