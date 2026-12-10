---
name: drhp-prospects
description: Find Indian companies that recently filed IPO papers (DRHP/UDRHP) with SEBI, name their CFO from the filing itself, write a sourced "why now" for Volopay, and add them to the prospect table. Use when asked to "run the DRHP pipeline", "find this month's IPO filers", or refresh build/output/targets.csv.
---

# DRHP prospects for Volopay

**The bet:** a company that has just filed a DRHP is about to be checked closely by SEBI,
merchant bankers and auditors. Spend controls, approval trails, vendor payments and reconciliation
with the books suddenly matter. The DRHP itself names the CFO and often admits the weaknesses.
So every row we produce is sourced from one official document.

## Run it

1. `python build/fetch.py` lists fresh DRHP/UDRHP filings from the last 120 days → `build/output/filings.csv`
   (use `--days 35` for a monthly refresh).
2. `python build/extract.py` downloads each DRHP and writes `build/output/evidence/<slug>.json`
   (CFO lines + keyword hits, each with a PDF page number). Takes ~5–10 min.
3. Claude does steps A–D below, one company at a time.
4. `python build/to_table.py` checks every row and writes `build/output/targets.csv` + `targets.md`.

## A. Qualify (drop before researching)

Drop the company and log the reason in `build/output/rejected.md` if it is:
- **Government / PSU**: state utility, Coal India subsidiary, NLC, any "Government of India" promoter. Procurement rules block a SaaS sale.
- **Multinational subsidiary**: Coca-Cola, Carlsberg, Korean/Japanese parents etc. Spend tools are chosen at global HQ.
- **Competitor or payments company**: Razorpay, PhonePe, Paytm, Cashfree etc.
- **Very large**: revenue above about ₹5,000 crore, or a group that already runs SAP across entities.
Keep founder/promoter-led companies with about ₹100–3,000 crore revenue. That is Volopay's sweet spot.

## B. Name the finance person (strict)

- Take the CFO name **only** from a quote in `evidence.people.cfo`. Usually the Definitions section reads
  "The chief financial officer of our Company, namely X". Record the page number.
- If the DRHP has no CFO, use the Company Secretary and Compliance Officer from `people.company_secretary`
  and mark `person_role = "Company Secretary (no CFO named)"`.
- **Never** fill a name from memory or from LinkedIn. If the quote doesn't contain a name, write `NOT FOUND`.
- Do not confuse the CEO, Whole-time Director or Compliance Officer with the CFO. Read the whole quote.

## C. Why now (one sentence, specific to them)

Build it from the evidence hits, best first:
1. Their own admission: a risk factor about internal controls, delayed statutory dues, cash transactions,
   CARO/audit remarks, or mention of Tally/manual systems. Quote it with the page number.
2. Scale that creates spend sprawl: number of plants, branches, stores, employees, vendors.
3. Use of proceeds: new plant, new stores or capex means new vendors and site spend.
Write it as finance pain, not as a product pitch. Good: "DRHP (p. 41) flags delays in depositing TDS/PF;
public-market auditors will test this every quarter." Bad: "They need better spend management."

## D. Write the row

Append to `build/output/research.json` (a list). Every field is required.
**Copy `filed_on`, `filing_url` and `drhp_pdf` from `filings.csv` with code, never type them.**
SEBI URLs end in an ID that cannot be guessed from the company name.
```json
{
  "company": "Sitaram Denims India Ltd",
  "filed_on": "2026-11-13",
  "what_happened": "Filed DRHP with SEBI for IPO, 13 Nov 2026",
  "sector": "Denim fabric manufacturing",
  "hq": "City, State",
  "person": "Full Name",
  "person_role": "Chief Financial Officer",
  "person_source_page": 7,
  "why_now": "One sentence, specific to them, with page refs.",
  "evidence_quote": "Exact text copied from the evidence JSON.",
  "evidence_page": 41,
  "filing_url": "https://www.sebi.gov.in/filings/...",
  "drhp_pdf": "https://www.sebi.gov.in/sebi_data/attachdocs/...pdf",
  "priority": "A | B | C",
  "channel": "email | LinkedIn | WhatsApp via CA | gift + note"
}
```
Priority A means clear manual-finance evidence and the right size. B means the right size but generic evidence. C means a stretch.

## Checks Claude must pass before finishing

`to_table.py` enforces these automatically. Fix any row it rejects, don't delete the check.
- `person` must appear word-for-word in `build/output/text/<slug>.txt`.
- `evidence_quote` must appear in the same text file (whitespace-insensitive), on `evidence_page`.
- `filing_url`, `drhp_pdf` and `filed_on` must match `filings.csv` exactly.
- Numbers in `why_now` (₹ crore, headcount) are not auto-checked. Convert carefully (₹10 million = ₹1 crore) and cite the page.
Known Claude mistakes are logged in `build/CLAUDE_MISTAKES.md`. Read it before you start.
