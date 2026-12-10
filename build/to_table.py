"""
Step 4: check Claude's research against the source documents, then write the table.

Claude writes build/output/research.json. This script does not trust it:
  - the person's name must appear in the DRHP text
  - the evidence quote must appear in the DRHP, on the page Claude cited
  - the filing link must be on sebi.gov.in
Rows that fail are printed and kept OUT of targets.csv until fixed.

Usage:
  python build/to_table.py
Output:
  build/output/targets.csv, build/output/targets.md
"""
import csv
import json
import re
import sys
from pathlib import Path

ROOT = Path(__file__).parent / "output"
REQUIRED = ["company", "filed_on", "what_happened", "sector", "hq", "person", "person_role",
            "person_source_page", "why_now", "evidence_quote", "evidence_page",
            "filing_url", "drhp_pdf", "priority", "channel"]


FILINGS = {
    re.sub(r"[^a-z0-9]+", "-", r["company"].lower()).strip("-")[:60]: r
    for r in csv.DictReader((ROOT / "filings.csv").open(encoding="utf-8"))
}


def norm(s):
    s = s.replace("’", "'").replace("‘", "'").replace("“", '"').replace("”", '"')
    return re.sub(r"[^a-z0-9]+", "", s.lower())


def page_text(full, n):
    m = re.search(rf"==== PAGE {n} ====(.*?)(==== PAGE {n + 1} ====|$)", full, re.S)
    return m.group(1) if m else ""


def check(row):
    errs = [f"missing {k}" for k in REQUIRED if not str(row.get(k, "")).strip()]
    if errs:
        return errs
    slug = re.sub(r"[^a-z0-9]+", "-", row["company"].lower()).strip("-")[:60]
    txt = ROOT / "text" / f"{slug}.txt"
    if not txt.exists():
        return [f"no DRHP text at {txt.name} (company name must match filings.csv)"]
    full = txt.read_text(encoding="utf-8")

    if norm(row["person"]) not in norm(page_text(full, int(row["person_source_page"]))):
        if norm(row["person"]) in norm(full):
            errs.append(f"person '{row['person']}' is in the DRHP but not on p.{row['person_source_page']}")
        else:
            errs.append(f"person '{row['person']}' NOT in DRHP at all (invented?)")

    q = norm(row["evidence_quote"])
    if q not in norm(page_text(full, int(row["evidence_page"]))):
        where = "elsewhere in the DRHP" if q in norm(full) else "NOT in DRHP at all (paraphrased?)"
        errs.append(f"evidence quote not on p.{row['evidence_page']}: {where}")

    # Links and dates must come from fetch.py's output, never typed by Claude.
    src = FILINGS.get(slug)
    if not src:
        errs.append("company not found in filings.csv")
    else:
        for k in ("filing_url", "drhp_pdf", "filed_on"):
            if row[k] != src[k]:
                errs.append(f"{k} differs from filings.csv: got {row[k]!r}, source says {src[k]!r}")
    return errs


def main():
    rows = json.loads((ROOT / "research.json").read_text(encoding="utf-8"))
    good, bad = [], 0
    for r in rows:
        errs = check(r)
        if errs:
            bad += 1
            print(f"REJECT {r.get('company')}:\n  - " + "\n  - ".join(errs))
        else:
            good.append(r)
            print(f"ok     {r['company']}  ({r['person']}, {r['priority']})")

    order = {"A": 0, "B": 1, "C": 2}
    good.sort(key=lambda r: (order.get(r["priority"], 9), r["filed_on"]), reverse=False)

    with (ROOT / "targets.csv").open("w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=REQUIRED)
        w.writeheader()
        w.writerows({k: r[k] for k in REQUIRED} for r in good)

    lines = ["| # | Company | What happened | Finance person | Why now | Source |",
             "|---|---|---|---|---|---|"]
    for i, r in enumerate(good, 1):
        lines.append(
            f"| {i} | **{r['company']}** ({r['priority']})<br>{r['sector']}, {r['hq']} | {r['what_happened']} "
            f"| {r['person']}, {r['person_role']} (DRHP p.{r['person_source_page']}) | {r['why_now']} "
            f"| [SEBI filing]({r['filing_url']}) · [DRHP]({r['drhp_pdf']}) |")
    (ROOT / "targets.md").write_text("\n".join(lines) + "\n", encoding="utf-8")
    print(f"\n{len(good)} rows written, {bad} rejected")
    sys.exit(1 if bad else 0)


if __name__ == "__main__":
    main()
