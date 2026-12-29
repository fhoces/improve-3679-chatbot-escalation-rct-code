"""Checks of the chain on made-up session logs, a step check on values the paper prints, and planted errors.

    python3 test/run_tests.py            (writes out/checks.txt)

C1 counts by arm against an independent count (csv module only, no import of the chain)
C2 the coefficient equals the difference of rates
C3 HC2 error, t and p against R (sandwich, lmtest) and statsmodels
C4 a large made-up log: estimate within 3 standard errors of the generator's true difference
C5 the regression step on 0/1 vectors built from the counts the paper prints, against the printed t and p
P1 to P5 planted errors: each must make C1 or C3 fail
"""
import csv
import json
import os
import shutil
import subprocess
import sys
import tempfile
from datetime import date, datetime

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
sys.path.insert(0, HERE)
import make_fake  # noqa: E402

LINES = []


def check(name, ok, detail):
    LINES.append(f"{'PASSED' if ok else 'FAILED'}\t{name}\t{detail}")
    return ok


# ---------- independent count, written apart from the chain ----------

def independent(path, st):
    rows = list(csv.DictReader(open(path, newline="")))
    vm = st["version_values"]
    keep = [r for r in rows if r["bot_version"].strip() in vm and r["start_time"].strip()]
    keep.sort(key=lambda r: (r["start_time"], r["session_id"]))
    seen, uniq = set(), []
    for r in keep:
        if r["session_id"] not in seen:
            seen.add(r["session_id"])
            uniq.append(r)
    w0, w1 = st["window_start"], st["window_end"]
    s = [r for r in uniq if w0 <= r["start_time"][:10] <= w1]
    for r in s:
        r["v"] = vm[r["bot_version"]]
        r["e"] = int(r["engaged"])
        r["x"] = int(r["escalated"]) if r["escalated"].strip() else 0
    eng = [r for r in s if r["e"] == 1]
    out = {"main": (sum(1 for r in eng if r["v"] == 0), sum(r["x"] for r in eng if r["v"] == 0),
                    sum(1 for r in eng if r["v"] == 1), sum(r["x"] for r in eng if r["v"] == 1)),
           "engagement": (sum(1 for r in s if r["v"] == 0), sum(r["e"] for r in s if r["v"] == 0),
                          sum(1 for r in s if r["v"] == 1), sum(r["e"] for r in s if r["v"] == 1))}
    cmp_ = [r for r in eng if r["bot_version"] in ("gpt4", "gpt35") and st["compare_start"] <= r["start_time"][:10] <= st["compare_end"]]
    out["gpt"] = (sum(1 for r in cmp_ if r["bot_version"] == "gpt35"), sum(r["x"] for r in cmp_ if r["bot_version"] == "gpt35"),
                  sum(1 for r in cmp_ if r["bot_version"] == "gpt4"), sum(r["x"] for r in cmp_ if r["bot_version"] == "gpt4"))
    al = [r for r in s if r["user_alias"].strip() and st["alias_start"] <= r["start_time"][:10] <= st["alias_end"]]
    firsts = {}
    for r in al:   # already in time order
        firsts.setdefault(r["user_alias"].strip().lower(), r)
    fe = [r for r in firsts.values() if r["e"] == 1]
    out["first"] = (sum(1 for r in fe if r["v"] == 0), sum(r["x"] for r in fe if r["v"] == 0),
                    sum(1 for r in fe if r["v"] == 1), sum(r["x"] for r in fe if r["v"] == 1))
    return out


def counts_of(r):
    return (r["n0"], r["k0"], r["n1"], r["k1"])


def run_chain(code_dir, inputs, out, settings=None):
    cmd = [sys.executable, os.path.join(code_dir, "run_all.py"), inputs, "--out", out]
    if settings:
        cmd += ["--settings", settings]
    subprocess.run(cmd, check=True, capture_output=True, text=True)
    return json.load(open(os.path.join(out, "results.json")))


def r_check(csv_path):
    rs = ('d <- read.csv(commandArgs(TRUE)[1]); suppressMessages({library(sandwich); library(lmtest)}); '
          'f <- lm(Escalation ~ Version, data = d); ct <- coeftest(f, vcov = vcovHC(f, type = "HC2")); '
          'cat(sprintf("%.15g %.15g %.15g %.15g", ct[2,1], ct[2,2], ct[2,3], ct[2,4]))')
    o = subprocess.run(["Rscript", "-e", rs, csv_path], check=True, capture_output=True, text=True).stdout
    return [float(v) for v in o.split()]


def all_checks(tag, code_dir, inputs, st_path, quiet=False):
    """C1 to C3 on one made-up log; returns True when all pass."""
    st = json.load(open(st_path))
    with tempfile.TemporaryDirectory() as tmp:
        res = run_chain(code_dir, inputs, tmp, st_path)
        rb = r_check(os.path.join(tmp, "analysis_escalation.csv"))
    ind = independent(os.path.join(inputs, st["sessions_file"]), json.load(open(os.path.join(ROOT, "code", "settings.json"))))
    ok = True
    pairs = [("main", res["escalation_main"]), ("engagement", res["engagement"]),
             ("gpt", res["gpt35_vs_gpt4"]["escalation"]), ("first", res["first_sessions"]["escalation"])]
    for k, r in pairs:
        ok &= check(f"{tag} C1 counts {k} (n0,k0,n1,k1)", counts_of(r) == ind[k], f"chain {counts_of(r)} independent {ind[k]}")
    m = res["escalation_main"]
    ok &= check(f"{tag} C2 coefficient = difference of rates", abs(m["b1"] - m["diff"]) < 1e-12, f"{m['b1']:.12f} {m['diff']:.12f}")
    ok &= check(f"{tag} C3 HC2 se against R sandwich", abs(m["se"] - rb[1]) < 1e-10, f"chain {m['se']:.12g} R {rb[1]:.12g}")
    ok &= check(f"{tag} C3 t and p against R lmtest", abs(m["t"] - rb[2]) < 1e-8 and abs(m["p"] - rb[3]) <= 1e-8 * rb[3] + 1e-15,
                f"chain t {m['t']:.10g} p {m['p']:.6g}; R t {rb[2]:.10g} p {rb[3]:.6g}")
    return ok, res


def main():
    os.environ.setdefault("OMP_NUM_THREADS", "2")
    settings = os.path.join(ROOT, "code", "settings.json")
    code_dir = os.path.join(ROOT, "code")
    fake = os.path.join(HERE, "fake")
    make_fake.make(fake, seed=1, scale=1.35)
    ok, res = all_checks("fake seed 1", code_dir, fake, settings)

    # statsmodels, a third implementation of HC2
    import statsmodels.api as sm
    with tempfile.TemporaryDirectory() as tmp:
        run_chain(code_dir, fake, tmp)
        a = np.genfromtxt(os.path.join(tmp, "analysis_escalation.csv"), delimiter=",", skip_header=1, usecols=(1, 2))
    fit = sm.OLS(a[:, 0], sm.add_constant(a[:, 1])).fit(cov_type="HC2")
    m = res["escalation_main"]
    check("fake seed 1 C3 HC2 se against statsmodels", abs(fit.bse[1] - m["se"]) < 1e-10, f"chain {m['se']:.12g} statsmodels {fit.bse[1]:.12g}")

    # C4 a large log, against the generator's truth
    big = os.path.join(HERE, "fake_big")
    make_fake.make(big, seed=2, scale=20)
    with tempfile.TemporaryDirectory() as tmp:
        rb = run_chain(code_dir, big, tmp)
        ids = [row["session_id"] for row in csv.DictReader(open(os.path.join(tmp, "analysis_escalation.csv")))]
        ver = [int(row["Version"]) for row in csv.DictReader(open(os.path.join(tmp, "analysis_escalation.csv")))]
    truth = json.load(open(os.path.join(big, "truth.json")))["p_escalation_engaged"]
    p1 = np.mean([truth[i] for i, v in zip(ids, ver) if v == 1])
    p0 = np.mean([truth[i] for i, v in zip(ids, ver) if v == 0])
    mb = rb["escalation_main"]
    check("fake seed 2 (scale 20) C4 estimate within 3 se of the true difference", abs(mb["b1"] - (p1 - p0)) < 3 * mb["se"],
          f"estimate {mb['b1']:.4f} se {mb['se']:.4f} true {p1 - p0:.4f}")
    shutil.rmtree(big)

    # C5 the regression step on the counts the paper prints (values printed in the paper; test only)
    sys.path.insert(0, code_dir)
    import chain
    printed = json.load(open(os.path.join(HERE, "printed.json")))
    for name, v in printed.items():
        if name.startswith("_"):
            continue
        k1, n1, k0, n0 = v["k1"], v["n1"], v["k0"], v["n0"]
        y = [1] * k1 + [0] * (n1 - k1) + [1] * k0 + [0] * (n0 - k0)
        x = [1] * n1 + [0] * n0
        r = chain.ols_robust(y, x, "HC2")
        t_ok = f"{r['t']:.{v['t_digits']}f}" == f"{v['t']:.{v['t_digits']}f}"
        p_ok = f"{r['p']:{v['p_fmt']}}" == f"{v['p']:{v['p_fmt']}}"
        check(f"C5 printed counts, {name}: t", t_ok, f"ours {r['t']:.4f} printed {v['t']}")
        check(f"C5 printed counts, {name}: p", p_ok, f"ours {r['p']:.3g} printed {v['p']} (compared as {v['p_fmt']})")

    # planted errors: each must make a check fail
    planted = [
        ("P1 escalation on all sessions (wrong filter)", "chain.py",
         'eng = [s for s in sessions if s["engaged"] == 1 and s["escalated"] is not None]',
         'eng = [s for s in sessions if s["escalated"] is not None]', None),
        ("P2 GPT3.5 coded as control (wrong arm map)", None, None, None, {"version_values": {"classical": 0, "gpt4": 1, "gpt35": 0}}),
        ("P3 HC0 in place of HC2 (wrong error)", "chain.py", "w = e ** 2 / (1 - h)", "w = e ** 2", None),
        ("P4 last session of each user in place of the first (wrong aggregation)", "chain.py",
         'first.setdefault(s["alias"], s)', 'first[s["alias"]] = s', None),
        ("P5 window ending 2023-07-20 (wrong filter)", None, None, None, {"window_end": "2023-07-20"}),
    ]
    for name, fname, old, new, sett in planted:
        with tempfile.TemporaryDirectory() as tmp:
            cd = os.path.join(tmp, "code")
            shutil.copytree(code_dir, cd)
            sp = os.path.join(cd, "settings.json")
            if fname:
                src = open(os.path.join(cd, fname)).read()
                assert src.count(old) == 1, name
                open(os.path.join(cd, fname), "w").write(src.replace(old, new))
            if sett:
                s = json.load(open(sp))
                s.update(sett)
                json.dump(s, open(sp, "w"))
            n_before = len(LINES)
            try:
                passed, _ = all_checks(f"[{name[:2]}]", cd, fake, sp)
                how = "the checks C1 to C3 failed, as they must"
            except subprocess.CalledProcessError as e:
                passed, how = False, "the chain stopped: " + (e.stderr.strip().splitlines() or ["?"])[-1]
            failed_lines = [l.split("\t")[1] for l in LINES[n_before:] if l.startswith("FAILED")]
            del LINES[n_before:]
            check(f"{name}: caught", not passed, (how + ("; failed: " + ", ".join(failed_lines) if failed_lines else "")) if not passed else "NOT CAUGHT")

    open(os.path.join(ROOT, "out", "checks.txt"), "w").write("\n".join(LINES) + "\n")
    print("\n".join(LINES))


if __name__ == "__main__":
    main()
