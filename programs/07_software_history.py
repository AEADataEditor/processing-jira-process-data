#!/usr/bin/env python3
"""
Software used, earlier report years (confidential output).

The JIRA field "Software used" (multi-checkbox, customfield_10553) was introduced in 2026 and
backfilled for earlier years; "Software used (other)" (customfield_10554) is free text. Because the
values were set after the fact, the CURRENT value is the relevant one, and no change history is needed:
this program queries current values for main Tasks, one report year at a time (December 1 of the
previous year to November 30), for the years BEFORE the current report period (which is handled by
the full extract, 01_download_issues.py / 02_jira_anonymize.R).

Output: data/confidential/software_history_conf.csv (ticket-level, confidential), read by
08_software_anon.R, which builds the anonymous, unlinked file.

Usage: python3 07_software_history.py [--first 2019] [--last 2025]
Credentials: JIRA_USERNAME, JIRA_API_KEY.
"""
import argparse
import csv
import os

import requests

DOMAIN = "https://aeadataeditors.atlassian.net"
FIELDS = {"created": "created", "customfield_10032": "Manuscript Central identifier",
          "customfield_10033": "Journal", "customfield_10061": "MCStatus",
          "customfield_10553": "Software used", "customfield_10554": "Software used (other)"}


def get_rootdir():
    d = os.path.abspath(os.getcwd())
    while not os.path.exists(os.path.join(d, ".git")) and os.path.dirname(d) != d:
        d = os.path.dirname(d)
    return d


def value(v):
    """Serialize a field value: option -> value, list of options -> ';'-joined values."""
    if v is None:
        return ""
    if isinstance(v, list):
        return ";".join(value(x) for x in v if x is not None)
    if isinstance(v, dict):
        return v.get("value") or v.get("name") or ""
    return str(v)


def search(s, jql):
    out, token = [], None
    while True:
        body = {"jql": jql, "fields": list(FIELDS), "maxResults": 100}
        if token:
            body["nextPageToken"] = token
        r = s.post(f"{DOMAIN}/rest/api/3/search/jql", json=body)
        r.raise_for_status()
        j = r.json()
        out += j.get("issues", [])
        token = j.get("nextPageToken")
        if not token:
            return out


def main():
    p = argparse.ArgumentParser(description=__doc__.split("\n")[1])
    p.add_argument("--first", type=int, default=2019, help="first report year")
    p.add_argument("--last", type=int, default=2025, help="last report year (before the current period)")
    a = p.parse_args()
    s = requests.Session()
    s.auth = (os.environ["JIRA_USERNAME"], os.environ["JIRA_API_KEY"])
    rows = []
    for y in range(a.first, a.last + 1):
        jql = (f'project = AEAREP AND issuetype = Task AND created >= "{y - 1}-12-01" AND created < "{y}-12-01" '
               f'AND ("Exclude from report" is EMPTY OR "Exclude from report" != "Yes")')
        issues = search(s, jql)
        n_sw = 0
        for i in issues:
            f = i["fields"]
            row = {"report_year": y, "ticket": i["key"]}
            row.update({name: value(f.get(fid)) for fid, name in FIELDS.items()})
            row["created"] = row["created"][:10]
            n_sw += row["Software used"] != ""
            rows.append(row)
        print(f"{y}: {len(issues)} tasks, {n_sw} with software")
    outfile = os.path.join(get_rootdir(), "data", "confidential", "software_history_conf.csv")
    with open(outfile, "w", newline="", encoding="utf-8") as fh:
        w = csv.DictWriter(fh, fieldnames=["report_year", "ticket"] + list(FIELDS.values()))
        w.writeheader()
        w.writerows(rows)
    print(f"Written: {outfile} ({len(rows)} rows)")


if __name__ == "__main__":
    main()
