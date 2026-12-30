"""Review one synthetic night shift. The program reads local extracts only."""
import csv
import json
import re
from collections import defaultdict
from datetime import datetime, timedelta
from pathlib import Path

ROOT = Path(__file__).resolve().parent
STAMP = "%Y-%m-%dT%H:%MZ"
START = datetime.strptime("2026-12-18T22:00Z", STAMP)
HANDOVER = START + timedelta(hours=8)
RETEST = HANDOVER + timedelta(hours=2)
SLA = timedelta(minutes=15)
LEADS = {"LEAD1", "LEAD2"}

CONTROLS = [
    dict(id="MF01", name="Escalation SLA", owner="Shift lead",
         rule="Escalate every non-accepted result within 15 minutes of the run ending.",
         risk="Delayed response can affect dependent jobs and customer deadlines.",
         proof="An incident reference, escalation timestamp and matching failed run ID."),
    dict(id="MF02", name="Restart approval", owner="Duty manager",
         rule="An independent duty lead must approve each retry after failure and before restart.",
         risk="An unapproved replay can post duplicate entries.",
         proof="A dated approval tied to the retry, with the lead and operator identified."),
    dict(id="MF03", name="Completion cutoff", owner="Batch service owner",
         rule="Each job must finish with a result allowed by its schedule by the cutoff.",
         risk="A missing or delayed output can leave downstream reports incomplete.",
         proof="A scheduler run ID, an accepted result and an end time by the cutoff."),
    dict(id="MF04", name="Output reconciliation", owner="Data control lead",
         rule="For jobs with a manifest, confirm the final accepted output row count by handover.",
         risk="A successful return code can conceal missing or duplicated records.",
         proof="A control total matching the manifest, tied to the accepted run."),
]


def require(condition, message):
    if not condition:
        raise ValueError(message)


def clock(t):
    return t.strftime("%H:%M")


def read(path, fields, optional=()):
    with path.open(encoding="utf-8-sig", newline="") as stream:
        rows = csv.DictReader(stream, strict=True)
        require(rows.fieldnames == fields.split(), f"Unexpected header in {path.name}")
        for row in rows:
            where = f"{path.name} line {rows.line_num}"
            require(None not in row and None not in row.values(), f"Malformed row in {where}")
            for key, val in row.items():
                require(val == val.strip() and (val or key in optional), f"Invalid {key} in {where}")
                if key in {"occurred", "received", "started", "ended", "cutoff"}:
                    row[key] = datetime.strptime(val, STAMP)
                    require(row[key].strftime(STAMP) == val, f"Use UTC minutes in {where}")
                if key in {"expected_rows", "rows"} and val:
                    require(re.fullmatch(r"[0-9]+", val), f"Invalid count in {where}")
                    row[key] = int(val)
                if key in {"job", "run_id", "operator", "actor", "reference"}:
                    require(re.fullmatch(r"[A-Z0-9][A-Z0-9_-]*", val), f"Invalid ID in {where}")
            yield row


def load(folder):
    jobs, runs, grouped, proof = {}, {}, defaultdict(list), {}
    for j in read(folder / "schedule.csv", "job stream cutoff accepted expected_rows", {"expected_rows"}):
        name = j["job"]
        require(name not in jobs, f"Duplicate job {name}")
        require(START < j["cutoff"] <= HANDOVER, f"Cutoff outside shift for {name}")
        require(j["accepted"] in {"RC00", "RC00|RC04"}, f"Invalid acceptance rule for {name}")
        j["accepted"] = j["accepted"].split("|")
        jobs[name] = j
    require(jobs, "Empty schedule")
    for r in read(folder / "runs.csv", "run_id job started ended result operator"):
        key, job = r["run_id"], r["job"]
        require(job in jobs and key not in runs, f"Unknown job or duplicate run {key}")
        require(START <= r["started"] < r["ended"] <= HANDOVER, f"Invalid run times for {key}")
        require(re.fullmatch(r"RC[0-9]{2}|ABEND", r["result"]), f"Invalid result for {key}")
        r["ok"] = r["result"] in jobs[job]["accepted"]
        runs[key] = r
        grouped[job].append(r)
    for job, attempts in grouped.items():
        attempts.sort(key=lambda r: r["started"])
        for previous, current in zip(attempts, attempts[1:]):
            require(previous["ended"] <= current["started"], f"Overlapping attempts for {job}")
            require(not previous["ok"], f"Unexpected rerun after success for {job}")
            current["failed_at"] = previous["ended"]
    refs = set()
    for e in read(folder / "evidence.csv", "reference run_id kind occurred received actor rows", {"rows"}):
        ref, run_id, kind = e["reference"], e["run_id"], e["kind"]
        require(run_id in runs and kind in {"ESC", "AUTH", "TOTAL"}, f"Unknown evidence link {ref}")
        require(ref not in refs and (run_id, kind) not in proof, f"Duplicate evidence {ref}")
        require(START <= e["occurred"] <= e["received"] <= RETEST, f"Invalid timestamps for {ref}")
        r = runs[run_id]
        require((e["rows"] != "") == (kind == "TOTAL"), f"Unexpected or missing count for {ref}")
        if kind == "AUTH":
            require("failed_at" in r, f"Approval requires a retry for {ref}")
        else:
            require(e["occurred"] >= r["ended"], f"Evidence predates completion for {ref}")
            if kind == "ESC":
                require(not r["ok"], f"Escalation requires an exception for {ref}")
            else:
                require(r["ok"] and jobs[r["job"]]["expected_rows"] != "", f"No total expected for {ref}")
        refs.add(ref)
        proof[run_id, kind] = e
    return jobs, grouped, proof


def timeline(job, attempts, proof):
    entries = [(job["cutoff"], "Scheduled completion cutoff"), (HANDOVER, "Shift handover")]
    for r in attempts:
        key = r["run_id"]
        entries.append((r["started"], f"{key} started by {r['operator']}"))
        outcome = "accepted" if r["ok"] else "exception"
        entries.append((r["ended"], f"{key} ended {r['result']} ({outcome})"))
        for kind, title in [("ESC", "Escalation"), ("AUTH", "Approval"), ("TOTAL", "Output check")]:
            e = proof.get((key, kind))
            if e:
                note = f"{title} {e['reference']} by {e['actor']}"
                if kind == "TOTAL":
                    note += f" · {e['rows']:,} of {job['expected_rows']:,} rows"
                entries.append((e["occurred"], note))
                if e["received"] > HANDOVER:
                    entries.append((e["received"], f"{e['reference']} received for retest"))
    return [dict(time=clock(t), text=note) for t, note in sorted(entries, key=lambda x: x[0])]


def checks(job, attempts, proof, at):
    """Emit every applicable check, including passes, using evidence available at 'at'."""
    def available(key, kind):
        e = proof.get((key, kind))
        return e if e and e["received"] <= at else None

    def result(code, key, time, passed, fact, action, severity="High"):
        return dict(id=f"{code}-{key}", control=code, time=clock(time), passed=passed,
                    evidence=fact, action=action, severity=severity, stamp=time)

    for run in attempts:
        key = run["run_id"]
        if not run["ok"]:
            ended = run["ended"]
            e = available(key, "ESC")
            ok = bool(e and e["occurred"] <= ended + SLA)
            fact = f"{key} ended {run['result']} at {clock(ended)}. "
            if e:
                elapsed = (e["occurred"] - ended) // timedelta(minutes=1)
                fact += f"{e['reference']} at {clock(e['occurred'])}, {elapsed} min against a 15 min limit."
            else:
                fact += f"No escalation record available. Due by {clock(ended + SLA)}."
            yield result("MF01", key, ended, ok, fact,
                         "Check the incident log and escalate any unresolved delay to the shift lead.")
        if "failed_at" in run:
            start = run["started"]
            e = available(key, "AUTH")
            ok = bool(e and run["failed_at"] <= e["occurred"] < start
                      and e["actor"] in LEADS and e["actor"] != run["operator"])
            fact = f"{key} restarted by {run['operator']} at {clock(start)}. "
            fact += (f"{e['reference']} from {e['actor']} at {clock(e['occurred'])}."
                     if e else "No approval available.")
            yield result("MF02", key, start, ok, fact,
                         "Verify independent prior approval and review any replay impact with the duty manager.")
    last = attempts[-1] if attempts else None
    due = job["cutoff"]
    on_time = bool(last and last["ok"] and last["ended"] <= due)
    outcome = (f"{last['run_id']} ended {last['result']} at {clock(last['ended'])}."
               if last else "No run in the scheduler extract.")
    yield result("MF03", job["job"], due, on_time, f"Due by {clock(due)}. {outcome}",
                 "Confirm completion with scheduling, assess downstream impact and record the handover decision.")
    if last and last["ok"] and job["expected_rows"] != "":
        key = last["run_id"]
        e = available(key, "TOTAL")
        expected = job["expected_rows"]
        ok = bool(e and e["rows"] == expected and e["occurred"] <= HANDOVER)
        fact = f"{key} expected {expected:,} rows. "
        fact += (f"{e['reference']} shows {e['rows']:,} at {clock(e['occurred'])}."
                 if e else "No output total available.")
        yield result("MF04", key, last["ended"], ok, fact,
                     "Reconcile the output against the source manifest before downstream release.", "Medium")


def review(folder=ROOT / "data"):
    jobs, grouped, proof = load(folder)
    findings = []
    tested = {control["id"]: 0 for control in CONTROLS}
    for name, job in jobs.items():
        attempts = grouped[name]
        later = {c["id"]: c for c in checks(job, attempts, proof, RETEST)}
        for check in checks(job, attempts, proof, HANDOVER):
            tested[check["control"]] += 1
            if check.pop("passed"):
                continue
            updated = later[check["id"]]
            closed = updated["passed"]
            check.update(subject=name, label=job["stream"], status="Closed" if closed else "Open",
                         retest=("Verified at 08:00. " if closed else "Unresolved at 08:00. ") + updated["evidence"],
                         events=timeline(job, attempts, proof))
            findings.append(check)
    findings.sort(key=lambda f: (f["stamp"], f["id"]))
    for finding in findings:
        del finding["stamp"]
    return dict(as_of=HANDOVER.date().isoformat(), population=len(jobs), controls=CONTROLS,
                attempts=sum(map(len, grouped.values())), evidence_records=len(proof), tested=tested,
                start=START.strftime(STAMP), handover=HANDOVER.strftime(STAMP),
                retest_at=RETEST.strftime(STAMP), findings=findings)


def write_reports(data, folder=ROOT / "reports"):
    folder.mkdir(exist_ok=True, parents=True)
    (folder / "review.json").write_text(json.dumps(data, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    fields = "id control subject label time severity status evidence action retest".split()
    with (folder / "findings.csv").open("w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=fields, extrasaction="ignore", lineterminator="\n")
        writer.writeheader()
        writer.writerows(data["findings"])


if __name__ == "__main__":
    report = review()
    write_reports(report)
    active = sum(f["status"] == "Open" for f in report["findings"])
    print(f"{report['population']} jobs | {len(report['findings'])} findings | {active} open at retest")
