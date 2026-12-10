"""
Shared rules for the annual report, applied to live JIRA data via the REST API (v3).
Used by programs/00_jira_custom_extracts.py (report) and by
processing-jira-process-data/programs/06_jira_sanity_filters.py (a copy).

Rules (as specified by the Data Editor, 2026-12-06):

Non-compliance (point in time, as of the run date; any creation date)
  Counted (unit: manuscript / package):
  - "open_update": a post-publication Update ticket (issuetype Task, MCStatus contains "Update") whose
    Status is not Done, for an ever-published package. Status decides: Done = resolved. Not every
    Update is non-compliant (some improve compliant packages), but an open Update counts until Done.
  - "unpublished_candidate": "Non-compliant" checkbox set on a CA ticket that is Done, with no later
    revision. Counted ONLY if vetted: the ARTICLE was published but the replication package was not
    (non-compliant). JIRA has no information on article publication: candidates are written to a
    confidential vetting file (data/confidential/jira/noncompliant_unpublished_vetted.csv, column
    article_published = Yes / No), vetted by hand, and only "Yes" rows are counted.
  Each is split by the creation date of the ticket: "current" (created in the reference period) or
  "persistent" (created in previous years, still non-compliant).
  Not counted (sanity review only, filter "Non-compliant flag inconsistent"): checkbox set on a ticket
  that is neither of the above and has no later revision, e.g. a case still in progress (never
  published; its non-compliance is not public), or a Done Update with a stale checkbox.
  A ticket that "is revised by" another ticket (Revision link), open or Done, is represented by the
  later ticket (same manuscript), and is never counted or listed itself.
  Completed Updates should have "openICPSRProblem" filled in when a problem was the cause.

Manuscript-level values (no double counting)
  A manuscript (MC number without revision suffix) may have several main Tasks (e.g. an RR followed
  by a CA). Only one value per manuscript is counted: the value on the CA ticket (most recent CA if
  several) is definitive. If the manuscript has no CA ticket, the most recent Task is used. If the
  definitive ticket's value is empty, the most recent non-empty value of an earlier ticket of the same
  manuscript is used and the case is flagged (to be filled in on the CA in JIRA).

External checks
  Recorded on the MAIN issue (issuetype Task): "External validation" = Yes, Yes - Arms-length or
  Yes - Independent (any "Yes ..." value counts), and "External party
  name". Sub-tasks ("Request or obtain third-party reproducibility check", or any sub-task with
  External validation = Yes) only indicate and track that a check was done. Author-generated
  reproducibility checks are not external checks (they are captured by "Eligibility for
  author-generated reproducibility check" on the main Task).
  "Requested but not done": a third-party check was requested (sub-task exists) but did not go
  forward; not an external check, but tabulated separately.
  SIVACOR is not an external party: SIVACOR use is driven ONLY by "Eligibility for author-generated
  reproducibility check" on the main Task (SIVACOR ID is irrelevant). "Author" is a legitimate party.
"""
import requests

DOMAIN = "https://aeadataeditors.atlassian.net"
EXCLUDE = '("Exclude from report" is EMPTY OR "Exclude from report" != "Yes")'
F_MCSTATUS, F_PROBLEM, F_EXT, F_PARTY = "customfield_10061", "customfield_10104", "customfield_10067", "customfield_10068"
AUTHOR_GEN = "Author-generated reproducibility check"
THIRD_PARTY = "Request or obtain third-party reproducibility check"
REQUESTED = "Requested but not done"
F_ELIGIBILITY = "customfield_10286"


def _val(v):
    if v is None:
        return ""
    if isinstance(v, list):
        return ";".join(_val(x) for x in v)
    if isinstance(v, dict):
        return str(v.get("value") or v.get("name") or v.get("key") or "")
    return str(v)


def search(session, jql, fields):
    out, tok = [], None
    while True:
        p = {"jql": jql, "fields": fields, "maxResults": 100}
        if tok:
            p["nextPageToken"] = tok
        r = session.post(f"{DOMAIN}/rest/api/3/search/jql", json=p, timeout=60)
        r.raise_for_status()
        js = r.json()
        out += js.get("issues", [])
        tok = js.get("nextPageToken")
        if js.get("isLast", True) or not tok:
            return out


def _by_keys(session, keys, fields):
    got = {}
    keys = sorted(set(keys))
    for i in range(0, len(keys), 50):
        for iss in search(session, "key in (" + ",".join(keys[i:i + 50]) + ")", fields):
            got[iss["key"]] = iss
    return got


NONCOMPLIANT_JQL = 'issuetype = Task AND "MCStatus[Checkboxes]" = "Update" AND status != Done'


def superseded_by_revision(issue):
    """True if the ticket "is revised by" (Revision link, inward) another ticket, whatever its status.
    The later ticket carries the status of the manuscript."""
    return any(l["type"]["name"] == "Revision" and "inwardIssue" in l
               for l in issue["fields"].get("issuelinks") or [])


def _ms(f):
    return [o.get("value") for o in (f.get(F_MCSTATUS) or [])]


def noncompliance(session, firstday):
    """Classify non-compliance (see module docstring). Returns one dict per ticket with
    category in: open_update, unpublished_candidate (counted only after vetting), sanity (review only);
    and period in: current (created >= firstday), persistent (created earlier)."""
    fields = ["status", "created", "issuelinks", F_MCSTATUS, F_PROBLEM, "customfield_10032", "customfield_10090"]
    jql = (f'project = AEAREP AND {EXCLUDE} AND (({NONCOMPLIANT_JQL}) OR '
           f'(issuetype = Task AND "Non-compliant[Checkboxes]" = Yes))')
    out = []
    for i in search(session, jql, fields):
        f = i["fields"]
        if superseded_by_revision(i):
            continue
        ms, done = _ms(f), f["status"]["name"] == "Done"
        if "Update" in ms and not done:
            cat = "open_update"
        elif "CA" in ms and done and "Update" not in ms:
            cat = "unpublished_candidate"
        else:
            cat = "sanity"
        out.append({"Key": i["key"], "category": cat,
                    "period": "current" if f["created"][:10] >= firstday else "persistent",
                    "status": f["status"]["name"], "MCStatus": ";".join(ms), "created": f["created"][:10],
                    "Manuscript Central identifier": _val(f.get("customfield_10032")),
                    "openICPSRProblem": _val(f.get(F_PROBLEM)),
                    "flag_set": _val(f.get("customfield_10090")) == "Yes"})
    return out


def noncompliance_flag_inconsistent(session, firstday="1900-01-01"):
    """Checkbox set, but neither counted category (see noncompliance): review only."""
    return [r["Key"] for r in noncompliance(session, firstday) if r["category"] == "sanity" and r["flag_set"]]


def external_subtasks_unflagged_parent(session, period):
    """Sub-tasks indicating an external check whose MAIN issue is not flagged External = Yes
    (or has no party name). Returns list of dicts (one per parent)."""
    jql = (f'{period} AND {EXCLUDE} AND issuetype != Task AND issuetype != "{AUTHOR_GEN}" '
           f'AND (issuetype = "{THIRD_PARTY}" OR "External validation[Dropdown]" in ("Yes", "Yes - Arms-length", "Yes - Independent"))')
    subs = search(session, jql, ["parent", "issuetype"])
    parents = _by_keys(session, [s["fields"]["parent"]["key"] for s in subs if s["fields"].get("parent")],
                       ["status", F_EXT, F_PARTY, "customfield_10032"])
    out = {}
    for s in subs:
        pk = (s["fields"].get("parent") or {}).get("key")
        p = parents.get(pk, {}).get("fields", {})
        ext, party = _val(p.get(F_EXT)), _val(p.get(F_PARTY))
        ok = (ext.startswith("Yes") and party and party.upper() != "SIVACOR") or ext == REQUESTED
        if pk and not ok:
            d = out.setdefault(pk, {"Key": pk, "parent_external": ext, "parent_party": party,
                                    "Manuscript Central identifier": _val(p.get("customfield_10032")),
                                    "subtasks": []})
            d["subtasks"].append(s["key"])
    for d in out.values():
        d["subtasks"] = ";".join(d["subtasks"])
    return list(out.values())


F_REPLURL, F_REPODOI = "customfield_10040", "customfield_10070"


def is_wb_deposit(url):
    u = (url or "").lower()
    return "10.60572/" in u or "reproducibility.worldbank.org" in u


def wb_deposit_unflagged(session, period):
    """Main Tasks pointing at a World Bank deposit without an external check recorded."""
    rows = search(session, f'{period} AND {EXCLUDE} AND issuetype = Task AND '
                           f'("Replication package URL" is not EMPTY OR RepositoryDOI is not EMPTY)',
                  ["status", F_REPLURL, F_REPODOI, F_EXT, F_PARTY, "customfield_10032"])
    out = []
    for r in rows:
        f = r["fields"]
        if not (is_wb_deposit(_val(f.get(F_REPLURL))) or is_wb_deposit(_val(f.get(F_REPODOI)))):
            continue
        ext, party = _val(f.get(F_EXT)), _val(f.get(F_PARTY))
        if not (ext.startswith("Yes") and party):
            out.append({"Key": r["key"], "Manuscript Central identifier": _val(f.get("customfield_10032")),
                        "status": f["status"]["name"], "External": ext, "Party": party})
    return out


def manuscript_values(rows, field, mc_of):
    """rows: dicts with 'Key', 'created', 'MCStatus', field. Returns dict
    mc -> {"value", "ticket", "filled_from"} following the manuscript-level rule above."""
    by = {}
    for r in rows:
        by.setdefault(mc_of(r) or r["Key"], []).append(r)
    out = {}
    for m, rs in by.items():
        rs = sorted(rs, key=lambda r: r["created"])
        cas = [r for r in rs if "CA" in r["MCStatus"].split(";")]
        main = cas[-1] if cas else rs[-1]
        val, filled = main[field], ""
        if not val:
            earlier = [r for r in rs if r is not main and r[field]]
            if earlier:
                val, filled = earlier[-1][field], earlier[-1]["Key"]
        out[m] = {"value": val, "ticket": main["Key"], "filled_from": filled}
    return out
