"""The chain of "AI Revolution on Chat Bot" (Peng, Swiatek, Gao, Cullivan and Chang, arXiv 2401.10956),
written from the paper: session log -> engaged sessions -> escalation rates by arm -> regression with HC2 errors.

Our code, never run on the authors' data (the session log of the support bot is the firm's own).
Every open choice is a switch in settings.json, with its place in the paper in out/choices.tsv.
"""
import csv
import math
from datetime import datetime, date

import numpy as np
from scipy import stats


# ---------- reading ----------

def blank(v):
    return v is None or str(v).strip() == "" or str(v).strip().upper() in ("NA", "NAN", "NULL")


def parse_time(v):
    s = str(v).strip().replace("Z", "")
    return datetime.fromisoformat(s)


def as01(v):
    s = str(v).strip().lower()
    if s in ("1", "true", "yes", "y", "1.0"):
        return 1
    if s in ("0", "false", "no", "n", "0.0"):
        return 0
    raise ValueError(f"not a 0/1 value: {v!r}")


def read_sessions(path, st):
    """Read the log. Returns (sessions, counts). One dict per kept session."""
    c = st["columns"]
    counts = {"rows_read": 0, "dropped_no_version_or_time": 0, "dropped_unknown_version": 0,
              "dropped_duplicate_id": 0, "dropped_outside_window": 0}
    with open(path, newline="", encoding="utf-8") as f:
        rdr = csv.DictReader(f)
        need = [c["session_id"], c["start_time"], c["version"], c["escalated"]]
        if st["engagement_source"] == "flag":
            need.append(c["engaged"])
        miss = [k for k in need if k not in (rdr.fieldnames or [])]
        if miss:
            raise SystemExit(f"STOP: the session file lacks the columns {miss} (map them in settings.json)")
        rows = list(rdr)
    counts["rows_read"] = len(rows)
    w0 = date.fromisoformat(st["window_start"])
    w1 = date.fromisoformat(st["window_end"])
    vmap = st["version_values"]
    out = []
    for r in rows:
        if blank(r.get(c["version"])) or blank(r.get(c["start_time"])):
            counts["dropped_no_version_or_time"] += 1
            continue
        v = r[c["version"]].strip()
        if v not in vmap:
            counts["dropped_unknown_version"] += 1
            continue
        t = parse_time(r[c["start_time"]])
        out.append({"row": r, "id": r[c["session_id"]].strip(), "t": t, "bot": v, "version": int(vmap[v])})
    # duplicates of a session id: keep the earliest row
    if st["duplicate_session_ids"] == "keep_first":
        out.sort(key=lambda s: (s["t"], s["id"]))
        seen, kept = set(), []
        for s in out:
            if s["id"] in seen:
                counts["dropped_duplicate_id"] += 1
                continue
            seen.add(s["id"])
            kept.append(s)
        out = kept
    # experiment window, both days included
    kept = []
    for s in out:
        if w0 <= s["t"].date() <= w1:
            kept.append(s)
        else:
            counts["dropped_outside_window"] += 1
    out = kept
    for s in out:
        s["engaged"] = engagement(s, st)
        s["escalated"] = escalation(s, st)
    counts["sessions_kept"] = len(out)
    return out, counts


def engagement(s, st):
    c, r = st["columns"], s["row"]
    if st["engagement_source"] == "flag":
        return as01(r[c["engaged"]])
    if st["engagement_source"] == "derive":
        if s["version"] == 1:
            return int(not blank(r.get(c["first_prompt"])) and not blank(r.get(c["first_response"])))
        if c["functions_used"] not in r:
            raise SystemExit("STOP: engagement_source=derive needs a column of functions used for the classical bot")
        fu = r[c["functions_used"]]
        return int(not blank(fu) and float(fu) >= 1)
    raise SystemExit(f"STOP: unknown engagement_source {st['engagement_source']!r}")


def escalation(s, st):
    v = s["row"][st["columns"]["escalated"]]
    if blank(v):
        if st["escalation_blank"] == "zero":
            return 0
        return None  # "drop": left out of the escalation sample
    return as01(v)


# ---------- the regression ----------

def ols_robust(y, x, se_type="HC2"):
    """OLS of y on a constant and x; robust covariance as sandwich::vcovHC; t-test as lmtest::coeftest on lm."""
    y = np.asarray(y, float)
    X = np.column_stack([np.ones(len(y)), np.asarray(x, float)])
    n, k = X.shape
    XtX_inv = np.linalg.inv(X.T @ X)
    b = XtX_inv @ X.T @ y
    e = y - X @ b
    h = np.einsum("ij,jk,ik->i", X, XtX_inv, X)
    if se_type == "HC2":
        w = e ** 2 / (1 - h)
    elif se_type == "HC1":
        w = e ** 2 * n / (n - k)
    elif se_type == "HC0":
        w = e ** 2
    elif se_type == "classical":
        V = XtX_inv * (e @ e) / (n - k)
        w = None
    else:
        raise SystemExit(f"STOP: unknown se_type {se_type!r}")
    if w is not None:
        V = XtX_inv @ (X.T * w) @ X @ XtX_inv
    se = math.sqrt(V[1, 1])
    t = b[1] / se
    df = n - k
    p = 2 * stats.t.sf(abs(t), df)
    return {"n": int(n), "b0": float(b[0]), "b1": float(b[1]), "se": se, "t": float(t), "df": int(df), "p": float(p)}


def arm_compare(rows, outcome, arm, se_type):
    """Rates by arm (arm 0 and 1), their difference and the regression of outcome on arm."""
    y = [r[outcome] for r in rows]
    x = [r[arm] for r in rows]
    n1 = sum(1 for a in x if a == 1)
    n0 = len(x) - n1
    k1 = sum(yy for yy, a in zip(y, x) if a == 1)
    k0 = sum(yy for yy, a in zip(y, x) if a == 0)
    if n0 == 0 or n1 == 0:
        raise SystemExit(f"STOP: an arm is empty for {outcome} (n0={n0}, n1={n1})")
    reg = ols_robust(y, x, se_type)
    return {"n0": n0, "k0": k0, "rate0": k0 / n0, "n1": n1, "k1": k1, "rate1": k1 / n1,
            "diff": k1 / n1 - k0 / n0, **reg}


# ---------- the analyses of the paper ----------

def main_escalation(sessions, st):
    """Section 3.2 and 4.2: engaged sessions only, Escalation on Version."""
    eng = [s for s in sessions if s["engaged"] == 1 and s["escalated"] is not None]
    res = arm_compare(eng, "escalated", "version", st["se_type"])
    if st["relative_from"] == "unrounded":
        res["relative"] = res["diff"] / res["rate0"]
    else:
        res["relative"] = round(100 * res["diff"], 1) / round(100 * res["rate0"], 1)
    res["relative_from_rounded"] = round(100 * res["diff"], 1) / round(100 * res["rate0"], 1)
    return res, eng


def engagement_reg(sessions, st):
    """Section 3.1 and 4.1: all sessions, Engagement on Version."""
    return arm_compare(sessions, "engaged", "version", st["se_type"])


def gpt_compare(sessions, st):
    """Section 3.3 and 4.3: engaged GPT sessions of the comparison window, Escalation on GPT4."""
    a = date.fromisoformat(st["compare_start"])
    b = date.fromisoformat(st["compare_end"])
    rows = []
    for s in sessions:
        if s["bot"] in (st["gpt4_value"], st["gpt35_value"]) and s["engaged"] == 1 and a <= s["t"].date() <= b \
                and s["escalated"] is not None:
            rows.append({**s, "gpt4": int(s["bot"] == st["gpt4_value"])})
    out = {"escalation": arm_compare(rows, "escalated", "gpt4", st["se_type"])}
    # tokens (Table 1), when the log holds them
    c = st["columns"]
    tok = {}
    for name in ("input_tokens", "output_tokens"):
        col = c.get(name)
        tr = [r for r in rows if col in r["row"] and not blank(r["row"][col])]
        if len(tr) < 4:
            tok[name] = None
            continue
        for r in tr:
            r[name] = float(r["row"][col])
        reg = ols_robust([r[name] for r in tr], [r["gpt4"] for r in tr], st["se_type"])
        m35 = float(np.mean([r[name] for r in tr if r["gpt4"] == 0]))
        m4 = float(np.mean([r[name] for r in tr if r["gpt4"] == 1]))
        tok[name] = {"mean_gpt35": m35, "mean_gpt4": m4, "n": reg["n"], "diff": reg["b1"],
                     "se": reg["se"], "t": reg["t"], "p": reg["p"]}
    out["tokens"] = tok
    if tok.get("input_tokens") and tok.get("output_tokens"):
        pr = st["token_prices_per_1000"]
        out["cost_per_question_dollars"] = {
            "gpt4": pr["gpt4"][0] * tok["input_tokens"]["mean_gpt4"] / 1000 + pr["gpt4"][1] * tok["output_tokens"]["mean_gpt4"] / 1000,
            "gpt35": pr["gpt35"][0] * tok["input_tokens"]["mean_gpt35"] / 1000 + pr["gpt35"][1] * tok["output_tokens"]["mean_gpt35"] / 1000}
    return out


def first_sessions(sessions, st):
    """Section 3.4 and 4.4: sessions with a user alias in the alias window; each user's first session; engaged only."""
    c = st["columns"]
    a = date.fromisoformat(st["alias_start"])
    b = date.fromisoformat(st["alias_end"])
    alias = [s for s in sessions if c["user_alias"] in s["row"] and not blank(s["row"][c["user_alias"]])
             and a <= s["t"].date() <= b]
    for s in alias:
        s["alias"] = s["row"][c["user_alias"]].strip().lower()
    pool = alias if st["first_session_among"] == "all" else [s for s in alias if s["engaged"] == 1]
    first = {}
    for s in sorted(pool, key=lambda s: (s["t"], s["id"])):
        first.setdefault(s["alias"], s)
    firsts = [s for s in first.values() if s["engaged"] == 1 and s["escalated"] is not None]
    counts = {"alias_sessions": len(alias), "alias_engaged": sum(s["engaged"] for s in alias),
              "first_engaged": len(firsts)}
    if not firsts:
        return {"counts": counts, "escalation": None}
    return {"counts": counts, "escalation": arm_compare(firsts, "escalated", "version", st["se_type"])}
