"""
Step 1 of the pipeline: list every fresh IPO filing (DRHP / UDRHP) made with SEBI
in the last N days, with a link to the full offer document.

Source (official, public):
  SEBI > Filings > Public Issues > Draft Offer Documents filed with SEBI
  https://www.sebi.gov.in/sebiweb/home/HomeAction.do?doListing=yes&sid=3&ssid=15&smid=10

Usage:
  python build/fetch.py --days 45
Output:
  build/output/filings.csv
"""
import argparse
import csv
import html
import re
import time
from datetime import datetime, timedelta
from pathlib import Path

import requests

LIST_URL = "https://www.sebi.gov.in/sebiweb/home/HomeAction.do?doListing=yes&sid=3&ssid=15&smid=10"
AJAX_URL = "https://www.sebi.gov.in/sebiweb/ajax/home/getnewslistinfo.jsp"
OUT = Path(__file__).parent / "output" / "filings.csv"

# A fresh filing is the trigger. Addenda/corrigenda are updates to an old filing: skip them.
SKIP_WORDS = ("addendum", "corrigendum", "rhp ", "red herring", "withdraw")

ROW_RE = re.compile(
    r"<td>([A-Za-z]{3} \d{2}, \d{4})</td>\s*<td>\s*<a href=[\"']([^\"']+)[\"'][^>]*title=\"([^\"<]+)",
    re.S,
)


def session():
    s = requests.Session()
    s.headers["User-Agent"] = "Mozilla/5.0"
    s.get(LIST_URL, timeout=30)
    return s


def page(s, n):
    """n=0 is the first listing page; later pages come from SEBI's ajax endpoint."""
    if n == 0:
        return s.get(LIST_URL, timeout=30).text
    data = dict(
        nextValue=str(n), next="n", search="", fromDate="", toDate="", fromYear="", toYear="",
        deptId="-1", sid="3", ssid="15", smid="10", ssidhidden="15", intmid="-1",
        sText="Filings", ssText="Public Issues",
        smText="Draft Offer Documents filed with SEBI", doDirect=str(n),
    )
    r = s.post(AJAX_URL, data=data, timeout=30,
               headers={"Referer": LIST_URL, "X-Requested-With": "XMLHttpRequest"})
    r.raise_for_status()
    r.encoding = "utf-8"  # SEBI ajax pages send UTF-8 without declaring it; default decoding garbles en-dashes
    return r.text


def doc_type(title):
    t = title.upper()
    if "UDRHP" in t:
        return "UDRHP"
    if "DRHP" in t or "DRAFT RED HERRING" in t or "DRAFT LETTER" in t:
        return "DRHP"
    return "OTHER"


def company_name(title):
    # "IL JIN ELECTRONICS (INDIA) LIMITED - DRHP" -> "IL JIN ELECTRONICS (INDIA) LIMITED"
    name = re.split(r"\s*[-–_\ufffd]\s*(?:U?DRHP|Draft|Addendum|Corrigendum)", title, flags=re.I)[0]
    return re.sub(r"\s+", " ", name).strip(" -–_")


def full_doc_url(s, filing_url):
    """The filing page embeds the full DRHP PDF in a viewer: ../web/?file=<pdf>"""
    try:
        h = s.get(filing_url, timeout=30).text
    except requests.RequestException:
        return ""
    m = re.search(r"\?file=(https://www\.sebi\.gov\.in/sebi_data/attachdocs/[^'\"]+\.pdf)", h, re.I)
    return m.group(1) if m else ""


def main():
    ap = argparse.ArgumentParser()
    # Mainboard filings are ~5/month after removing addenda, so look back 4 months by default.
    ap.add_argument("--days", type=int, default=120, help="look back this many days")
    ap.add_argument("--max-pages", type=int, default=10)
    args = ap.parse_args()
    cutoff = datetime.now() - timedelta(days=args.days)

    s = session()
    rows, seen = [], set()
    for n in range(args.max_pages):
        found = ROW_RE.findall(page(s, n))
        if not found:
            break
        oldest = None
        for date_s, url, title in found:
            date = datetime.strptime(date_s, "%b %d, %Y")
            oldest = date
            title = html.unescape(title).strip()
            if date < cutoff or url in seen:
                continue
            seen.add(url)
            if any(w in title.lower() for w in SKIP_WORDS):
                continue
            dt = doc_type(title)
            if dt == "OTHER":
                continue
            rows.append(dict(filed_on=date.strftime("%Y-%m-%d"), company=company_name(title),
                             doc_type=dt, filing_url=url))
        if oldest and oldest < cutoff:
            break
        time.sleep(1)

    for r in rows:
        r["drhp_pdf"] = full_doc_url(s, r["filing_url"])
        time.sleep(0.5)

    OUT.parent.mkdir(parents=True, exist_ok=True)
    with OUT.open("w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=["filed_on", "company", "doc_type", "filing_url", "drhp_pdf"])
        w.writeheader()
        w.writerows(rows)
    print(f"{len(rows)} fresh filings since {cutoff:%Y-%m-%d} -> {OUT}")


if __name__ == "__main__":
    main()
