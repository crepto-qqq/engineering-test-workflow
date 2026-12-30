"""Evaluate normalized bench records with explicit inclusive limits. Python 3.9+."""

import argparse
import csv
import io
import json
import re
from collections import Counter, defaultdict
from decimal import Decimal, localcontext
from fractions import Fraction
from html import escape
from pathlib import Path

VERSION = "2.0.0"
METHODS = {
    "all": "Each", "mean": "Mean", "max": "Max", "min": "Min",
    "p95": "P95", "info": "Record only",
}
CHECKS = "id,item,condition,metric,unit,method,low,high,min_runs,source"
READINGS = "id,run,condition,value,unit,source"
SPEC = CHECKS + """
B01,Start-up,Cold boot,Time to first sample,ms,all,,80,3,Spec 2.1
B02,Regulator,Logging,Rail voltage,V,all,4.9,5.1,3,Spec 2.2
B03,Power,Standby,Supply current,mA,mean,,2,3,Spec 2.3
B04,Flash,Write burst,Commit latency,ms,max,,20,2,Spec 2.4
B05,Enclosure,Logging,Case temperature,degC,info,,,1,Log only
"""
DATA = READINGS + """
B01,R1,Cold boot,71,ms,boot L2
B01,R2,Cold boot,74,ms,boot L3
B01,R3,Cold boot,86,ms,boot L4
B02,R1,Logging,4.94,V,rail L2
B02,R2,Logging,5.06,V,rail L3
B02,R3,Logging,5.00,V,rail L4
B03,R1,Standby,1.8,mA,power L2
B03,R2,Standby,1.9,mA,power L3
B03,R3,Standby,1900,uA,power L4
B05,R1,Logging,28.4,degC,thermal L2
"""


def records(text, header, name):
    reader = csv.reader(io.StringIO(text, newline=""), strict=True)
    keys = header.split(",")
    names = [s.strip() for s in next(reader, [])]
    if sorted(names) != sorted(keys):
        raise ValueError(f"{name} needs these columns exactly once: {header}")
    for row in reader:
        if not row:
            continue
        if len(row) != len(keys) or any("\x00" in cell for cell in row):
            raise ValueError(f"{name} L{reader.line_num}: check column count and encoding")
        yield reader.line_num, dict(zip(names, (s.strip() for s in row)))


def number(s):
    if len(s) > 64 or not re.fullmatch(r"[+-]?(?:[0-9]+(?:\.[0-9]*)?|\.[0-9]+)(?:[eE][+-]?[0-9]{1,3})?", s):
        raise ValueError("expected finite decimal")
    return Decimal(s)


def compute(spec, data):
    rules, groups = {}, defaultdict(list)
    for ln, c in records(spec, CHECKS, "Checks"):
        cid, method = c["id"], c["method"]
        try:
            if cid in rules or any(not v for k, v in c.items() if k not in ("low", "high")):
                raise ValueError("duplicate ID or blank required field")
            if method not in METHODS:
                raise ValueError("invalid method")
            lo, hi = [number(c[k]) if c[k] else None for k in ("low", "high")]
            if (lo is None and hi is None) != (method == "info"):
                raise ValueError("only info may omit both limits and it must omit both")
            if lo is not None and hi is not None and lo > hi:
                raise ValueError("reversed limits")
            if not re.fullmatch("[1-9][0-9]{0,8}", c["min_runs"]):
                raise ValueError("min_runs must be a positive integer")
        except ValueError as exc:
            raise ValueError(f"Checks L{ln} ({cid}): {exc}") from exc
        rules[cid] = c, lo, hi, ln
    if not rules:
        raise ValueError("No checks supplied")
    for ln, r in records(data, READINGS, "Readings"):
        if r["id"] not in rules:
            raise ValueError(f"Readings L{ln}: unknown check {r['id']!r}")
        groups[r["id"]].append((ln, r))
    rows, trace = [], []
    for key, (c, lo, hi, ln) in rules.items():
        rows.append(evaluate(c, lo, hi, ln, groups[key], trace))
    states = {row["status"] for row in rows}
    if "FAIL" in states:
        decision = "FAIL"
    elif states & {"MISSING", "REVIEW"}:
        decision = "INCOMPLETE"
    elif "PASS" in states:
        decision = "PASS"
    else:
        decision = "MEASUREMENTS ONLY"
    return dict(decision=decision, rows=rows, evidence=trace)


def summarize(entries):
    """Keep the printable notes short. Every raw observation remains in JSON."""
    return ", ".join(entries[:4]) + (" and more." if len(entries) > 4 else ".")


def evaluate(c, lo, hi, line, entries, trace):
    unit, method, required = c["unit"], c["method"], int(c["min_runs"])
    counts = Counter(r["run"] for _, r in entries)
    good, issues, refs = [], [], []
    for ln, r in entries:
        run = r["run"]
        ref = f"{run or '?'} [CSV L{ln} · source {r['source'] or '?'}]"
        errors = []
        if not run or counts[run] > 1:
            errors.append("missing run ID" if not run else "duplicate run")
        if not r["source"]:
            errors.append("no evidence source")
        if r["condition"] != c["condition"]:
            errors.append("condition mismatch")
        if r["unit"] != unit:
            errors.append(f"unit {r['unit'] or '?'} vs {unit}")
        try:
            value = number(r["value"])
        except ValueError:
            errors.append("invalid value")
        trace.append(dict(r, line=ln, excluded=errors))
        if errors:
            issues.append(f"{ref} ({', '.join(errors)})")
        else:
            good.append((value, ref))
            refs.append(ref)

    def outside(x):
        return (lo is not None and x < lo) or (hi is not None and x > hi)

    label = METHODS[method]
    if lo is not None and hi is not None:
        label += f" in [{lo}, {hi}] {unit}"
    elif lo is not None:
        label += f" ≥ {lo} {unit}"
    elif hi is not None:
        label += f" ≤ {hi} {unit}"
    n = len(good)
    values = [x for x, _ in good]
    actual = "—"
    breach = conclusive = False
    notes = []
    if values:
        if method in ("all", "info"):
            a, b = min(values), max(values)
            actual = f"{a}" if a == b else f"{a} to {b}"
            bad = [f"{ref} ({v} {unit})" for v, ref in good if outside(v)]
            if bad:
                breach = conclusive = True
                notes.append("Outside limits " + summarize(bad))
        elif method == "mean":
            avg = sum(map(Fraction, values)) / n
            with localcontext() as ctx:
                ctx.prec = 12
                shown = Decimal(avg.numerator) / Decimal(avg.denominator)
            actual = str(shown) if shown == avg else f"≈ {shown}"
            if shown != avg:
                notes.append(f"Exact mean {avg} {unit}.")
            breach = outside(avg)
        else:
            # Missing runs cannot undo an observed maximum above its ceiling
            # or an observed minimum below its floor. Other statistics can change.
            if method == "min":
                result = min(values)
                conclusive = lo is not None and result < lo
            elif method == "max":
                result = max(values)
                conclusive = hi is not None and result > hi
            else:
                result = sorted(values)[(95 * n - 1) // 100]  # Nearest rank.
            actual, breach = str(result), outside(result)
            # The overview abbreviates long lists, so keep the selected
            # observation(s) and their raw source visible independently.
            witnesses = [ref for v, ref in good if v == result]
            notes.append(f"{METHODS[method]} {result} {unit} at " + summarize(witnesses))
        actual += " " + unit
    if issues:
        notes.append("Excluded " + summarize(issues))
    if n < required:
        notes.append(f"Need {required - n} more valid run{'s' if required - n != 1 else ''}.")
    if not entries:
        status, action = "MISSING", "Collect the specified readings."
    elif breach and (conclusive or (not issues and n >= required)):
        status, action = "FAIL", "Investigate the breach. Retain evidence on retest."
    elif issues or n < required:
        status = "REVIEW"
        action = "Verify excluded rows against the source." if issues else "Complete the run set."
        if method not in ("all", "info") and values:
            notes.append("Provisional statistic.")
    elif method == "info":
        status, action = "INFO", "No acceptance limit specified."
    else:
        status, action = "PASS", "No follow-up required."
    notes.append(f"{c['source']} · checks L{line}")
    if len(refs) > 6:
        refs = refs[:3] + [f"+{len(refs) - 5} in JSON"] + refs[-2:]
    return dict(c, status=status, rule=label, actual=actual, n=f"{n} / {required}",
                refs=", ".join(refs) or "—", note=" ".join(notes), next=action)


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("out", type=Path, help="New report directory")
    p.add_argument("--checks", type=Path)
    p.add_argument("--readings", type=Path)
    p.add_argument("--demo", action="store_true")
    p.add_argument("--title")
    args = p.parse_args()
    if args.demo and (args.checks or args.readings):
        p.error("Do not mix demo and user data")
    if not args.demo and not (args.checks and args.readings):
        p.error("Supply both --checks and --readings, or use --demo")
    try:
        if args.demo:
            title, spec, data = "Field logger · Rev B · Synthetic demo", SPEC, DATA
        else:
            title = args.title or "Bench test results"
            spec, data = (f.read_bytes().decode("utf-8-sig") for f in (args.checks, args.readings))
        result = compute(spec, data)
        result.update(title=title, version=VERSION)
        outputs = {
            "report.html": render(title, result["rows"], result["decision"]),
            "report.json": json.dumps(result, ensure_ascii=False, indent=2) + "\n",
        }
        if args.demo:
            outputs.update({"checks.csv": spec, "readings.csv": data})
        args.out.mkdir(parents=True, exist_ok=False)
        for name, body in outputs.items():
            with (args.out / name).open("x", encoding="utf-8", newline="") as dest:
                dest.write(body)
        print(result["decision"], dict(Counter(r["status"] for r in result["rows"])))
    except (OSError, ValueError, csv.Error) as exc:
        p.error(str(exc))


def render(title, rows, decision):
    counts = Counter(r['status'] for r in rows)
    states = ('FAIL', 'REVIEW', 'MISSING', 'PASS', 'INFO')
    stats = ''.join(f'<div class="{s}"><b>{counts[s]}</b>{s.title()}</div>' for s in states)
    parts = []
    index = 0
    for heading, group in [('Needs attention', states[:3]), ('Other results', states[3:])]:
        batch = [r for s in group for r in rows if r['status'] == s]
        if not batch:
            continue
        if not parts and heading == 'Other results':
            heading = 'Results'
        parts.append(f'<h2>{heading}<small>{len(batch)}</small></h2><section>')
        for r in batch:
            index += 1
            e = {k: escape(v) for k, v in r.items()}
            note = f'<p>{e["note"]}</p>' if e['note'] else ''
            task = f'<div><label>Next action</label>{e["next"]}</div>' if e['next'] else ''
            parts.append(f'''<article class="{e['status']}">
<div class="grid">
<div><code>{index:02} &nbsp; / &nbsp; {e['id']}</code><h3>{e['item']}</h3>{e['condition']}</div>
<div><label>Metric &amp; rule</label><strong>{e['metric']}</strong>{e['rule']}</div>
<div><label>Observed</label><strong>{e['actual'] or '—'}</strong></div>
<div><label>Valid / required</label><strong>{e['n']}</strong></div>
<div class="flag"><span>{e['status']}</span></div>
</div>
<aside><div><label>Evidence</label>{e['refs'] or '—'}{note}</div>{task}</aside></article>''')
        parts.append('</section>')
    return '''<!doctype html>
<html lang="en"><meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>''' + escape(title) + ''' | Bench report</title>
<style>
*{box-sizing:border-box}
body{margin:0;background:#f3f5f1;color:#163d3b;font:15px/1.4 system-ui,sans-serif;overflow-wrap:anywhere;font-variant-numeric:tabular-nums}
main{max-width:1290px;margin:auto;padding:36px 4% 50px}
header,.counts,.counts div,h2,footer{display:flex;align-items:center}
header,footer{justify-content:space-between;gap:24px}
header{padding:30px 32px;color:#fff;background:#103c3a;border-radius:14px 14px 0 0}
h1,h2,h3,p{margin:0}
h1{font-size:clamp(23px,3vw,38px);letter-spacing:-.04em;line-height:1.15}
code,label,header b,span{display:block;font:700 11px/1.4 ui-monospace,Consolas,monospace;letter-spacing:.07em;text-transform:uppercase}
header b{color:#a1e2ce;margin-bottom:12px;letter-spacing:.16em}
.flag{text-align:right}
span{display:inline-block;color:var(--ink);background:var(--paper);border-radius:5px;padding:6px 10px}
header span{font:750 18px system-ui,sans-serif;letter-spacing:.04em;padding:9px 17px}
header .flag{flex-shrink:0}
.FAIL{--ink:#a83223;--paper:#ffe3dc}
.REVIEW,.INCOMPLETE{--ink:#875300;--paper:#ffeac1}
.MISSING{--ink:#69488d;--paper:#efe6fd}
.PASS{--ink:#006856;--paper:#c9f4e7}
.INFO,.MEASUREMENTS{--ink:#445964;--paper:#eaf0f4}
.counts,section{background:white;border:1px solid #d3dfda;border-radius:12px;overflow:hidden}
.counts{border-radius:0 0 14px 14px;padding:16px 0;color:#4b6260}
.counts div{flex:1;justify-content:center;gap:12px;font-weight:500}
.counts div+div{border-left:1px solid #d9e1de}
.counts b{font-size:24px;color:var(--ink)}
h2{gap:10px;font-size:20px;letter-spacing:-.02em;margin:28px 0 12px}
small{font-size:13px;border-radius:100px;padding:2px 9px;color:#48605d;background:#e0e8e3}
article{padding:20px 24px;color:#48605d;font-size:14px;break-inside:avoid}
article+article{border-top:1px solid #ccd9d6}
.grid,aside{display:grid;gap:2.5%}
.grid{grid-template-columns:27fr 24fr 21fr 15fr 13fr}
label,code{color:#56716b;margin-bottom:5px}
code{color:var(--ink);text-transform:none}
h3,strong{display:block;font-size:16px;color:#173834;margin-bottom:3px}
aside{grid-template-columns:1fr 1fr;border-top:1px dashed #d6e1de;padding-top:12px;margin-top:14px}
aside div:only-child{grid-column:1/-1}
p{margin-top:5px}
footer{font-size:12px;color:#58726c;margin-top:22px}
@media screen and (max-width:900px){
main{padding:16px}header{flex-wrap:wrap;padding:22px}
.grid,aside{grid-template-columns:1fr 1fr;gap:14px}
.grid div:first-child{grid-column:1/-1}
.flag{text-align:left}.counts div,footer{flex-direction:column;gap:2px;font-size:12px}
}
@media screen and (max-width:480px){
main{padding:10px}article{padding:16px}.counts div{font-size:11px}
aside{grid-template-columns:1fr}
}
@page{size:A4 portrait;margin:10mm}
@media print{
body{background:white;print-color-adjust:exact}main{padding:0}
header{background:white;color:#163d3b;border:1px solid #ccd9d6;padding:15px}
header b{color:#006856}h1{font-size:24px}h2{break-after:avoid}
section{overflow:visible}article{font-size:12px;padding:8px 14px;line-height:1.3}
aside{grid-template-columns:62fr 38fr}
aside{padding-top:6px;margin-top:6px}h2{margin:12px 0 6px}
h3,strong{font-size:13px}.counts{padding:4px 0}label,code{margin-bottom:2px;font-size:10px}
.grid{grid-template-columns:21fr 26fr 20fr 17fr 16fr;gap:8px}
span{font-size:10px;padding:5px}header span{font-size:15px}footer{margin-top:12px}
}
</style><body><main><header><div><b>Engineering &nbsp; / &nbsp; Bench report</b><h1>''' + escape(title) + f'''</h1></div>
<div class="flag {decision}"><b>Overall result</b><span>{decision}</span></div></header>
<div class="counts">{stats}</div>{''.join(parts)}
<footer><div>Counts refer to checks. INFO records measurements without a verdict.</div>
<div>Bench report &nbsp; / &nbsp; {len(rows)} check{'s' if len(rows) != 1 else ''}</div></footer></main></body></html>'''


if __name__ == "__main__":
    main()
