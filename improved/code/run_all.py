"""One command for the whole chain:

    python3 code/run_all.py <inputs folder> [--settings code/settings.json] [--out out]

Reads <inputs folder>/<sessions_file> (the session log of the support bot), writes out/results.json, out/main.txt and
out/analysis_escalation.csv (the engaged sessions with Escalation and Version, for a check in R).
Our code, never run on the authors' data.
"""
import argparse
import csv
import json
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import chain  # noqa: E402


def pct(x):
    return f"{100 * x:.1f}%"


def main(argv=None):
    here = os.path.dirname(os.path.abspath(__file__))
    ap = argparse.ArgumentParser()
    ap.add_argument("inputs")
    ap.add_argument("--settings", default=os.path.join(here, "settings.json"))
    ap.add_argument("--out", default=os.path.join(os.path.dirname(here), "out"))
    a = ap.parse_args(argv)
    st = json.load(open(a.settings))
    path = os.path.join(a.inputs, st["sessions_file"])
    if not os.path.isfile(path):
        raise SystemExit(f"STOP: input missing: {path} (the session log of the support bot; see inputs/README.txt)")
    os.makedirs(a.out, exist_ok=True)

    sessions, counts = chain.read_sessions(path, st)
    counts["engaged"] = sum(s["engaged"] for s in sessions)
    counts["escalations_engaged"] = sum(s["escalated"] or 0 for s in sessions if s["engaged"] == 1)
    eng_reg = chain.engagement_reg(sessions, st)
    main_res, eng_rows = chain.main_escalation(sessions, st)
    gpt = chain.gpt_compare(sessions, st)
    first = chain.first_sessions(sessions, st)

    res = {"settings": st, "counts": counts, "engagement": eng_reg, "escalation_main": main_res,
           "gpt35_vs_gpt4": gpt, "first_sessions": first}
    json.dump(res, open(os.path.join(a.out, "results.json"), "w"), indent=1)
    with open(os.path.join(a.out, "analysis_escalation.csv"), "w", newline="") as f:
        w = csv.writer(f)
        w.writerow(["session_id", "Escalation", "Version"])
        for s in eng_rows:
            w.writerow([s["id"], s["escalated"], s["version"]])

    m = main_res
    L = [f"Session file: {st['sessions_file']}; settings: {os.path.basename(a.settings)}",
         f"Rows read {counts['rows_read']}; dropped: no version or time {counts['dropped_no_version_or_time']}, "
         f"unknown version {counts['dropped_unknown_version']}, duplicate id {counts['dropped_duplicate_id']}, "
         f"outside window {counts['dropped_outside_window']}; sessions kept {counts['sessions_kept']}",
         f"Engaged {counts['engaged']} of {counts['sessions_kept']} = {pct(counts['engaged'] / counts['sessions_kept'])}; "
         f"escalations among engaged {counts['escalations_engaged']} = {pct(counts['escalations_engaged'] / max(counts['engaged'], 1))}",
         f"Engagement (all sessions): GPT {eng_reg['k1']}/{eng_reg['n1']} vs classical {eng_reg['k0']}/{eng_reg['n0']}; "
         f"difference {eng_reg['diff']:.3f}, {st['se_type']} t {eng_reg['t']:.3f}, p {eng_reg['p']:.3g}",
         f"MAIN. Escalation (engaged sessions): GPT {m['k1']}/{m['n1']} = {pct(m['rate1'])} vs classical "
         f"{m['k0']}/{m['n0']} = {pct(m['rate0'])}; difference {100 * m['diff']:.1f} points "
         f"(coefficient {m['b1']:.4f}, {st['se_type']} se {m['se']:.4f}, t {m['t']:.2f}, p {m['p']:.2g}, df {m['df']}); "
         f"relative {100 * m['relative']:.1f}% ({st['relative_from']}), from rounded figures {100 * m['relative_from_rounded']:.1f}%"]
    g = gpt["escalation"]
    L.append(f"GPT3.5 vs GPT4 ({st['compare_start']} to {st['compare_end']}, engaged): GPT3.5 {g['k0']}/{g['n0']} = {pct(g['rate0'])}, "
             f"GPT4 {g['k1']}/{g['n1']} = {pct(g['rate1'])}; t {g['t']:.3f}, p {g['p']:.3g}")
    for name, tk in gpt["tokens"].items():
        if tk:
            L.append(f"  {name}: GPT3.5 {tk['mean_gpt35']:.1f}, GPT4 {tk['mean_gpt4']:.1f}; difference {tk['diff']:.1f}, "
                     f"t {tk['t']:.3f}, p {tk['p']:.2g} (n {tk['n']})")
        else:
            L.append(f"  {name}: not in the file")
    if "cost_per_question_dollars" in gpt:
        cq = gpt["cost_per_question_dollars"]
        L.append(f"  cost per question: GPT4 {100 * cq['gpt4']:.1f} cents, GPT3.5 {100 * cq['gpt35']:.1f} cents")
    fc = first["counts"]
    L.append(f"First sessions ({st['alias_start']} to {st['alias_end']}): alias sessions {fc['alias_sessions']}, "
             f"engaged {fc['alias_engaged']}, first and engaged {fc['first_engaged']}")
    if first["escalation"]:
        f1 = first["escalation"]
        L.append(f"  GPT {f1['k1']}/{f1['n1']} = {pct(f1['rate1'])} vs classical {f1['k0']}/{f1['n0']} = {pct(f1['rate0'])}; "
                 f"difference {100 * f1['diff']:.1f} points, t {f1['t']:.2f}, p {f1['p']:.2g}")
    txt = "\n".join(L) + "\n"
    open(os.path.join(a.out, "main.txt"), "w").write(txt)
    print(txt, end="")
    return res


if __name__ == "__main__":
    main()
