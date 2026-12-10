"""Print the evidence for one company in a readable form: python build/show.py <name substring> [keys...]"""
import glob, json, sys
name, keys = sys.argv[1].lower(), sys.argv[2:] or ["tally", "delayed_dues", "cash", "cards", "locations", "employees", "erp"]
for f in glob.glob("build/output/evidence/*.json"):
    d = json.load(open(f, encoding="utf-8"))
    if name not in d["company"].lower():
        continue
    print(f"##### {d['company']}  filed {d['filed_on']}  ({d['pages']} pages)")
    for k in keys:
        for h in d["evidence"].get(k, [])[:2]:
            print(f"  [{k} p{h['page']}] {h['quote'][:360]}")
