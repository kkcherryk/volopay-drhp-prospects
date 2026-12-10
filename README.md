# IPO-bound CFOs: Volopay prospect engine

**Market:** Indian founder-led companies that have just filed IPO papers (DRHP / UDRHP) with SEBI.
**Moment:** the filing. From that day, SEBI, merchant bankers and the statutory auditor examine their
internal financial controls, and the DRHP itself often admits the gaps (Tally books, delayed statutory
dues, outlet petty cash, missing audit trails).
**Why this source:** one official, public, dated document gives the trigger, the CFO's name **and**
the pain, each with a page number. Nothing is guessed.

Plan (Task 1) and outreach messages (Task 3): [Volopay growth plan: IPO-bound CFOs](https://claude.ai/artifact/BCKPVmCxhe5qesYoHscx8Z)

Output: [`build/output/targets.md`](build/output/targets.md) / `targets.csv`, with 11 verified prospects from 20 filings.

---

## Run it again next month (about 15 min)

Requirements: Python 3.10+ and [Claude Code](https://docs.claude.com/en/docs/claude-code).

```bash
pip install -r requirements.txt
python build/fetch.py --days 35      # 1. new SEBI filings since last run → build/output/filings.csv
python build/extract.py              # 2. download DRHPs, pull CFO + evidence → build/output/evidence/*.json
```

3. Install the skill once, so Claude Code can find it:

   ```bash
   mkdir -p .claude/skills && cp -r skills/drhp-prospects .claude/skills/
   ```

   Then open Claude Code in this folder and say:

   > Run the drhp-prospects skill on the new filings.

   Claude loads [`skills/drhp-prospects/SKILL.md`](skills/drhp-prospects/SKILL.md), qualifies
   each company, reads the evidence, and appends rows to `build/output/research.json`.

4. Check Claude's work:

   ```bash
   python build/to_table.py             # rejects any row whose CFO name or quote isn't on the cited DRHP page
   ```
   Fix the rejects (ask Claude: "fix the rows to_table rejected"), rerun until `0 rejected`.

Helper: `python build/show.py "<company>"` prints the evidence for one company.

5. Make the gift brief for a target (the "DRHP Controls Scan"):

   ```bash
   python build/brief.py "Hunger Pangs"   # → build/output/briefs/hunger-pangs-limited.md
   ```
   It goes in the Listing Day Kit with [`assets/ipo-spend-controls-checklist.md`](assets/ipo-spend-controls-checklist.md),
   the checklist that the outreach messages offer.

## How each step works

| Step | File | What it does | Who |
|---|---|---|---|
| 1 Fetch | `build/fetch.py` | Scrapes SEBI › Filings › Public Issues › *Draft Offer Documents*. Keeps fresh DRHP/UDRHP, drops addenda/corrigenda, and finds the full DRHP PDF on each filing page. | Code |
| 2 Extract | `build/extract.py` | Converts each 400–700 page DRHP to text with page markers. Pulls the CFO line from the Definitions section and keyword hits (Tally, ERP, statutory-due delays, cash, cards, locations, headcount), each with its page. | Code |
| 3 Research | `SKILL.md` | Qualifies (drops PSUs, MNC subsidiaries, payments companies, very large groups), names the CFO **only from a quote**, and writes a one-line why-now from the company's own admissions. | Claude |
| 4 Verify | `build/to_table.py` | Checks the CFO name is on the cited page, the evidence quote is on the cited page, and links/dates match the scrape. Writes the final table. | Code |
| 5 Brief | `build/brief.py` | Turns one company's evidence into a one-page "what your DRHP says about your controls" brief, filtering out boilerplate hits. | Code |

## Where Claude got it wrong

See [`build/CLAUDE_MISTAKES.md`](build/CLAUDE_MISTAKES.md). The main one: Claude typed 4 of 11 SEBI links from
the URL pattern and invented plausible-looking IDs. The validator caught them, and links are now copied by code.

## Key prompts

- *"Run the drhp-prospects skill on the new filings."* is the full monthly run.
- *"For <company>, show me the evidence and draft the row. Quote only from the evidence JSON."*
- *"to_table rejected these rows: <paste>. Fix them from the DRHP text, don't remove the check."*
