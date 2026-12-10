"""
Step 2 of the pipeline: download each DRHP and pull out the evidence a human (or Claude)
needs to write one sharp, sourced row per company. Nothing here is guessed: every
snippet is quoted from the DRHP with its PDF page number.

Usage:
  python build/extract.py                 # all rows in build/output/filings.csv
  python build/extract.py --only "Sitaram" # one company (substring match)
Output:
  build/output/pdf/<slug>.pdf       cached DRHP
  build/output/text/<slug>.txt      full text, with ==== PAGE n ==== markers
  build/output/evidence/<slug>.json CFO lines + keyword hits with page numbers
"""
import argparse
import csv
import json
import logging
import re
import time
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

import requests
from pypdf import PdfReader

logging.getLogger("pypdf").setLevel(logging.ERROR)  # malformed-PDF warnings are noise

ROOT = Path(__file__).parent / "output"
FILINGS = ROOT / "filings.csv"

# Where a DRHP names its finance people. The "Definitions" section near the front is the
# most reliable: "Chief Financial Officer or CFO  The chief financial officer of our
# Company, namely <Name>".
ROLE_PATTERNS = {
    "cfo": r"(Chief Financial Officer|\bCFO\b)",
    "company_secretary": r"Company Secretary (and|&) Compliance Officer",
}

# Evidence for "why now": signs of manual finance ops and control pressure.
KEYWORDS = {
    "tally": r"\bTally\b",
    "erp": r"\b(ERP|SAP|Oracle|Microsoft Dynamics|Zoho Books)\b",
    "internal_controls": r"internal (financial )?controls?",
    "material_weakness": r"material weakness|qualification|emphasis of matter|adverse remark|CARO",
    "cash": r"cash (payments?|transactions?|handling|expenses?)|petty cash|imprest",
    "reimbursement": r"reimburse(ment|d)",
    "cards": r"(credit|debit|corporate|prepaid) cards?",
    "vendors": r"(number of|over|more than) [\d,]+ (vendors|suppliers)",
    "employees": r"(had|have|employ(ed|s)?) [\d,]+ (permanent |full[- ]time |on-roll )?(employees|personnel)",
    "locations": r"[\d,]+ (branches|offices|plants|manufacturing (units|facilities)|stores|outlets|warehouses|restaurants|kitchens)",
    "delayed_dues": r"delay(s|ed)? in (the )?(payment|deposit|filing) of (statutory|GST|TDS|provident)",
    "objects": r"Objects of the (Offer|Issue)",
}


def slug(name):
    return re.sub(r"[^a-z0-9]+", "-", name.lower()).strip("-")[:60]


def download(url, path, tries=4):
    if path.exists() and path.stat().st_size > 100_000:
        return
    for attempt in range(tries):  # SEBI often drops large downloads mid-way
        try:
            r = requests.get(url, headers={"User-Agent": "Mozilla/5.0"}, timeout=300)
            r.raise_for_status()
            path.write_bytes(r.content)
            return
        except requests.RequestException:
            if attempt == tries - 1:
                raise
            time.sleep(5 * (attempt + 1))


def to_text(pdf, txt):
    if txt.exists():
        return txt.read_text(encoding="utf-8")
    pages = []
    for i, p in enumerate(PdfReader(str(pdf)).pages, 1):
        try:
            t = p.extract_text() or ""
        except Exception:  # a broken page should not kill the run
            t = ""
        pages.append(f"\n==== PAGE {i} ====\n{t}")
    out = "".join(pages)
    txt.write_text(out, encoding="utf-8")
    return out


def page_of(text, pos):
    return text.count("==== PAGE ", 0, pos)


def clean(s):
    return re.sub(r"\s+", " ", s).strip()


def hits(text, pattern, before=220, after=280, limit=6):
    out, last_page = [], None
    for m in re.finditer(pattern, text, flags=re.I):
        pg = page_of(text, m.start())
        if pg == last_page:  # one hit per page is enough
            continue
        last_page = pg
        out.append({"page": pg, "quote": clean(text[max(0, m.start() - before): m.end() + after])})
        if len(out) >= limit:
            break
    return out


def process(row):
    s = slug(row["company"])
    pdf = ROOT / "pdf" / f"{s}.pdf"
    txt = ROOT / "text" / f"{s}.txt"
    ev = ROOT / "evidence" / f"{s}.json"
    if not row["drhp_pdf"]:
        return f"SKIP {row['company']}: no DRHP pdf link on filing page"
    try:
        download(row["drhp_pdf"], pdf)
        text = to_text(pdf, txt)
    except Exception as e:
        return f"FAIL {row['company']}: {e}"

    # Only search the front of the document for people: definitions + general information.
    front_end = text.find("==== PAGE 60 ====")
    front = text[: front_end if front_end > 0 else len(text)]
    data = {
        **row,
        "slug": s,
        "pages": text.count("==== PAGE "),
        "people": {k: hits(front, p, 60, 260, 4) for k, p in ROLE_PATTERNS.items()},
        "evidence": {k: hits(text, p) for k, p in KEYWORDS.items()},
    }
    ev.write_text(json.dumps(data, indent=2, ensure_ascii=False), encoding="utf-8")
    cfo = data["people"]["cfo"]
    return f"OK   {row['company']}: {data['pages']} pages, CFO lines: {len(cfo)}"


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--only", default="", help="substring of company name")
    ap.add_argument("--workers", type=int, default=4)
    args = ap.parse_args()
    for d in ("pdf", "text", "evidence"):
        (ROOT / d).mkdir(parents=True, exist_ok=True)
    rows = list(csv.DictReader(FILINGS.open(encoding="utf-8")))
    rows = [r for r in rows if args.only.lower() in r["company"].lower()]
    with ProcessPoolExecutor(args.workers) as ex:
        for msg in ex.map(process, rows):
            print(msg, flush=True)


if __name__ == "__main__":
    main()
