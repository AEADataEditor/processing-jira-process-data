#!/usr/bin/env python3
"""
Create (or update) private JIRA filters listing the cases flagged by 05_sanity_checks.R,
so they can be reviewed and fixed in JIRA.

Where possible the JQL is dynamic: once a ticket is fixed in JIRA, it drops out of the
filter. The manuscript-level access check cannot be expressed in JQL; its filter lists the
tickets found by 05_sanity_checks.R (read from the confidential output, so no ticket keys
are hard-coded here) and must be refreshed by re-running the extract and both programs.

Filters are created private (no share permissions). Re-running updates them in place.

Usage: python3 06_jira_sanity_filters.py [-s 2025-12-01] [-e 2026-11-30] [--dry-run]
Credentials: JIRA_USERNAME, JIRA_API_KEY in the environment.
Requirements: requests
"""
import argparse
import csv
import datetime as dt
import os
import sys

import requests

DOMAIN = "https://aeadataeditors.atlassian.net"
# Tickets flagged "Exclude from report" = Yes (customfield_10589) are left out of every filter.
EXCLUDE = '("Exclude from report" is EMPTY OR "Exclude from report" != "Yes")'
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def checks(start, end_excl, access_keys, ext_keys=(), elig_keys=()):
    period = f'project = AEAREP AND {EXCLUDE} AND created >= "{start}" AND created < "{end_excl}"'
    task = f"{period} AND issuetype = Task"
    not_update = '("MCStatus[Checkboxes]" is EMPTY OR "MCStatus[Checkboxes]" not in ("Update", "Contact only"))'
    c = {
        "No MC number": f'{task} AND "Manuscript Central identifier" is EMPTY AND {not_update}',
        # Updates / Contact only without MC are dropped in anonymization and not counted: review
        "Update or Contact only without MC": f'{period} AND issuetype = Task AND "MCStatus[Checkboxes]" in ("Update", "Contact only") AND "Manuscript Central identifier" is EMPTY',
        "No journal": f'{task} AND Journal is EMPTY AND {not_update}',
        "Submitted, no MCStatus": f'{task} AND status WAS "Submitted to MC" AND "MCStatus[Checkboxes]" is EMPTY',
        # Regular (non-P&P) manuscripts without MCStatus: the report's access table selects all regular
        # manuscripts, and these have no stage (CA / RR) to attach to
        "Regular manuscript, no MCStatus": f'{task} AND "Manuscript Central identifier" is not EMPTY AND "MCStatus[Checkboxes]" is EMPTY AND Journal not in ("AEA P&P", "non-AEA journal", "World Bank")',
        "Update without type": f'{period} AND "MCStatus[Checkboxes]" = "Update" AND "Update type[Checkboxes]" is EMPTY',
        "External without party name": f'{period} AND issuetype != "Author-generated reproducibility check" AND "External validation[Dropdown]" in ("Yes", "Yes - Arms-length", "Yes - Independent") AND "External party name" is EMPTY',
        # External validation must be "Yes - Independent" or "Yes - Arms-length" (recoded 2026-12); plain "Yes"
        # on a main issue is to be recoded. Sub-tasks only track checks and are not listed.
        "External validation plain Yes": f'{task} AND "External validation[Dropdown]" = "Yes"',
        # Non-compliance = open post-publication Update (Task, MCStatus Update, not Done); see jira_rules.py
        "Non-compliant (open Update)": f'project = AEAREP AND {EXCLUDE} AND issuetype = Task AND "MCStatus[Checkboxes]" = "Update" AND status != Done',
        # "Non-compliant flag inconsistent" is added in main(): it needs the status of linked tickets
    }
    if ext_keys:
        c["External sub-task, main issue not flagged"] = f"{EXCLUDE} AND key in (" + ", ".join(ext_keys) + ")"
    # Eligibility "Maybe" is temporary: must end in Yes ... or No
    c["Eligibility = Maybe"] = f'{task} AND "Eligibility for author-generated reproducibility check" = "Maybe"'
    if elig_keys:
        c["Eligibility missing on CA, filled from RR"] = f"{EXCLUDE} AND key in (" + ", ".join(elig_keys) + ")"
    if access_keys:
        c["CA manuscript without access info"] = f"{EXCLUDE} AND key in (" + ", ".join(access_keys) + ")"
    return c


def main():
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("-s", "--start", default="2025-12-01")
    p.add_argument("-e", "--end", default="2026-11-30")
    p.add_argument("--dry-run", action="store_true")
    a = p.parse_args()
    end_excl = (dt.date.fromisoformat(a.end) + dt.timedelta(days=1)).isoformat()
    year = a.end[:4]

    # Access: the "Not reported" rows of the report's access table (definitive ticket of manuscripts with
    # definitive MCStatus CA, or RR without CA, and no access category); report repo, 06_prepare_access_categories.R
    acc = os.path.join(ROOT, "..", "report-aea-data-editor-" + year + "-internal",
                       "data", "jira", "anon", "jira_access_cleaned.csv")
    access_keys = []
    if os.path.exists(acc):
        with open(acc) as f:
            access_keys = sorted({r["ticket"] for r in csv.DictReader(f)
                                  if r["DCAF_Access_Restrictions_V2"] == "Not reported"})
    else:
        print(f"Note: {acc} not found; run the report's 06_prepare_access_categories.R first. Skipping access filter.")

    s = requests.Session()
    s.auth = (os.environ.get("JIRA_USERNAME") or sys.exit("JIRA_USERNAME not set"),
              os.environ.get("JIRA_API_KEY") or sys.exit("JIRA_API_KEY not set"))
    s.headers.update({"Accept": "application/json"})

    def count(jql):
        r = s.post(f"{DOMAIN}/rest/api/3/search/approximate-count", json={"jql": jql}, timeout=60)
        if not r.ok:
            sys.exit(f"JQL rejected ({r.status_code}): {r.text}\n  {jql}")
        return r.json().get("count")

    def upsert(name, jql, desc):
        r = s.get(f"{DOMAIN}/rest/api/3/filter/search",
                  params={"filterName": f'"{name}"', "expand": "jql"}, timeout=60)
        r.raise_for_status()
        mine = [f for f in r.json().get("values", []) if f["name"] == name]
        body = {"name": name, "jql": jql, "description": desc}
        if mine:
            r = s.put(f"{DOMAIN}/rest/api/3/filter/{mine[0]['id']}", json=body, timeout=60)
        else:
            r = s.post(f"{DOMAIN}/rest/api/3/filter", json=body, timeout=60)
        r.raise_for_status()
        return r.json()

    # Main issues whose external check is only recorded on a sub-task (see jira_rules.py)
    import jira_rules
    ext = jira_rules.external_subtasks_unflagged_parent(
        s, f'project = AEAREP AND created >= "{a.start}" AND created < "{end_excl}"')
    ext_keys = sorted(d["Key"] for d in ext)
    # CA tickets whose Eligibility is empty but an earlier ticket of the manuscript has one
    # (from 00_jira_custom_extracts.py in the report repository, confidential output)
    import glob
    elig_keys = []
    ff = sorted(glob.glob(os.path.join(ROOT, "..", "report-aea-data-editor-" + year + "-internal",
                                       "data", "confidential", "jira", "custom", "sivacor_filled_from_earlier_*.csv")))
    if ff:
        with open(ff[-1]) as f:
            elig_keys = sorted({r["ticket"] for r in csv.DictReader(f)})
    else:
        print("Note: sivacor_filled_from_earlier_*.csv not found; skipping that filter.")
    c = checks(a.start, end_excl, access_keys, ext_keys, elig_keys)
    # Checkbox set, not an open Update, no later revision (see jira_rules.py).
    # Always written (empty result if none), so that the filter never goes stale.
    ncall = jira_rules.noncompliance(s, a.start)
    # Cases vetted by hand as permanently non-compliant (report repo, confidential vetting file,
    # source = manual) are decided: they are not listed as inconsistent.
    vf = os.path.join(ROOT, "..", "report-aea-data-editor-" + year + "-internal",
                      "data", "confidential", "jira", "noncompliant_unpublished_vetted.csv")
    vet_manual = set()
    if os.path.exists(vf):
        with open(vf, newline="") as f:
            vet_manual = {r["Key"] for r in csv.DictReader(f) if r.get("source") == "manual"}
    nc_keys = sorted(r["Key"] for r in ncall if r["category"] == "sanity" and r["flag_set"]
                     and r["Key"] not in vet_manual)
    c["Non-compliant flag inconsistent"] = (f"{EXCLUDE} AND key in (" + ", ".join(nc_keys) + ")"
                                            if nc_keys else "project = AEAREP AND issuekey is EMPTY")
    # Candidates for "article published, package not" (counted only after vetting; see jira_rules.py)
    up_keys = sorted(r["Key"] for r in ncall if r["category"] == "unpublished_candidate")
    c["Non-compliant: CA Done, flag set (vet: article published?)"] = (f"{EXCLUDE} AND key in (" + ", ".join(up_keys) + ")"
                                                          if up_keys else "project = AEAREP AND issuekey is EMPTY")
    wb_keys = sorted(d["Key"] for d in jira_rules.wb_deposit_unflagged(
        s, f'project = AEAREP AND created >= "{a.start}" AND created < "{end_excl}"'))
    if wb_keys:
        c["World Bank deposit, external not recorded"] = f"{EXCLUDE} AND key in (" + ", ".join(wb_keys) + ")"
    # Manuscripts whose tickets are not connected by "Revision" links (report repo, 03_jira_clean.R,
    # public file jira_cleaning_flags.csv). The filter lists the later (definitive) ticket.
    unlinked = []
    fl = os.path.join(ROOT, "..", "report-aea-data-editor-" + year + "-internal",
                      "data", "jira", "clean", "jira_cleaning_flags.csv")
    if os.path.exists(fl):
        with open(fl) as f:
            unlinked = sorted({r["id"] for r in csv.DictReader(f)
                               if r["field"] == "Linked.Issues" and r["note"].startswith("tickets not connected")})
    else:
        print("Note: jira_cleaning_flags.csv not found; skipping the unlinked-tickets filter.")
    if unlinked:
        c["Manuscript tickets not linked by Revision (later ticket)"] = f"{EXCLUDE} AND key in (" + ", ".join(unlinked) + ")"
    # Software used: manuscripts (non-P&P) of the period without any software recorded, most recent ticket
    # (08_software_anon.R, confidential). Always written (empty if none), so that the filter never goes stale.
    sw_keys = []
    swf = os.path.join(ROOT, "data", "confidential", "software_not_recorded.csv")
    if os.path.exists(swf):
        with open(swf) as f:
            sw_keys = sorted({r["last_ticket"] for r in csv.DictReader(f) if r["last_ticket"]})
    else:
        print("Note: software_not_recorded.csv not found (run 08_software_anon.R); writing an empty filter.")
    c["Software not recorded (non-P&P, most recent ticket)"] = (f"{EXCLUDE} AND key in (" + ", ".join(sw_keys) + ")"
                                                              if sw_keys else "project = AEAREP AND issuekey is EMPTY")
    combined = " OR ".join(f"({j})" for j in c.values()) + " ORDER BY key ASC"
    c_all = dict(c)
    c_all["ALL"] = combined
    # Not a sanity check (hence not in ALL): manuscripts of the report's deposits table (04_repositories.R)
    # whose primary deposit is outside of openICPSR, as a condition (not a list of keys): main issue of the
    # period, AEA journal, not an Update/Contact only, no openICPSR Project Number, and not revised by a later
    # ticket ("Revision" link, inward "is revised by"). Differs from the table when a number was cleared
    # (the table uses the last non-empty value) or when the later revision was created after the period.
    task = f'project = AEAREP AND {EXCLUDE} AND created >= "{a.start}" AND created < "{end_excl}" AND issuetype = Task'
    not_update = '("MCStatus[Checkboxes]" is EMPTY OR "MCStatus[Checkboxes]" not in ("Update", "Contact only"))'
    c_all["Deposits outside openICPSR (most recent ticket)"] = (
        f'{task} AND "Manuscript Central identifier" is not EMPTY'
        ' AND (Journal is EMPTY OR Journal not in ("non-AEA journal", "World Bank"))'
        f' AND {not_update} AND "openICPSR Project Number" is EMPTY'
        ' AND (issueLinkType is EMPTY OR issueLinkType != "is revised by") ORDER BY key ASC')

    desc = (f"Sanity checks for the {year} AEA Data Editor report (period {a.start} to {a.end}). "
            "Generated by processing-jira-process-data/programs/06_jira_sanity_filters.py.")
    for label, jql in c_all.items():
        n = count(jql)
        name = f"AEA report {year} sanity: {label}"
        if a.dry_run:
            print(f"{n:4d}  {name}\n      {jql}")
            continue
        f = upsert(name, jql, desc)
        print(f"{n:4d}  {name}\n      {DOMAIN}/issues/?filter={f['id']}")


if __name__ == "__main__":
    main()
