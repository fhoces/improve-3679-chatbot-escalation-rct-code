"""Made-up session logs that look like the one the paper describes (section 2): one row per session, session ID, start
time, engagement decision, duration, escalation decision, first prompt and first response for GPT sessions, the bot version,
a user alias from 12 September 2023, tokens for GPT sessions. No number printed in the paper is used here: the rates below
are the generator's own. The true escalation probability of each session goes to a separate truth file.

    python3 test/make_fake.py <out folder> [--seed 1] [--scale 1]
"""
import argparse
import csv
import json
import os
import uuid
from datetime import date, datetime, timedelta

import numpy as np

P_ENGAGE = {"classical": 0.46, "gpt4": 0.41, "gpt35": 0.43}
P_ESC = {"classical": 0.14, "gpt4": 0.085, "gpt35": 0.07}
TOK = {"gpt35": (2400.0, 170.0), "gpt4": (1900.0, 260.0)}
PROMPTS = ["I need access", "cannot log in to the portal", "how do I request permission for the repo",
           "my account was removed after the reorg", "who approves access to the build server"]


def make(out, seed=1, scale=1):
    rng = np.random.default_rng(seed)
    os.makedirs(out, exist_ok=True)
    rows, truth = [], {}
    users = [f"user{n:04d}" for n in range(int(400 * scale))]
    d = date(2023, 5, 1)                       # a few days before the window, and a few after
    while d <= date(2023, 10, 15):
        mean = 22 if d.weekday() == 0 else (17 if d.weekday() < 5 else 5)
        for _ in range(rng.poisson(mean * scale)):
            t = datetime(d.year, d.month, d.day) + timedelta(seconds=int(rng.integers(6 * 3600, 22 * 3600)))
            if d < date(2023, 7, 21):
                bot = rng.choice(["classical", "gpt4"], p=[0.6, 0.4])
            else:
                bot = rng.choice(["classical", "gpt4", "gpt35"], p=[0.25, 0.375, 0.375])
            u = rng.random()
            if u < 0.004:
                bot = "test"                   # internal test sessions
            elif u < 0.006:
                bot = ""                       # version not logged
            eng = int(rng.random() < P_ENGAGE.get(bot, 0.4))
            sid = str(uuid.UUID(int=int(rng.integers(0, 2 ** 63)) << 64 | int(rng.integers(0, 2 ** 63))))
            r = {"session_id": sid, "start_time": t.strftime("%Y-%m-%dT%H:%M:%S"), "bot_version": bot,
                 "engaged": eng, "engagement_duration_sec": "", "escalated": "", "first_prompt": "",
                 "first_response": "", "functions_used": "", "user_alias": "", "input_tokens": "", "output_tokens": ""}
            p = P_ESC.get(bot, 0.1)
            if eng:
                r["engagement_duration_sec"] = int(rng.gamma(2.0, 60.0)) + 5
                esc = int(rng.random() < p)
                r["escalated"] = esc if (esc or rng.random() > 0.1) else ""   # some non-escalations left blank
                truth[sid] = p
                if bot in ("gpt4", "gpt35"):
                    r["first_prompt"] = PROMPTS[int(rng.integers(len(PROMPTS)))]
                    r["first_response"] = "To request access, follow the steps in the documentation."
                    ti, to = TOK[bot]
                    r["input_tokens"] = int(rng.lognormal(np.log(ti), 0.45))
                    r["output_tokens"] = int(rng.lognormal(np.log(to), 0.4))
                elif bot == "classical":
                    r["functions_used"] = int(rng.integers(1, 5))
            elif bot == "classical":
                r["functions_used"] = 0
            if d >= date(2023, 9, 12) and rng.random() < 0.85:
                r["user_alias"] = users[int(rng.integers(len(users)))]
            rows.append(r)
            if rng.random() < 0.003:            # the logger wrote the session twice
                r2 = dict(r)
                r2["start_time"] = (t + timedelta(seconds=3)).strftime("%Y-%m-%dT%H:%M:%S")
                rows.append(r2)
        d += timedelta(days=1)
    with open(os.path.join(out, "sessions.csv"), "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0]))
        w.writeheader()
        w.writerows(rows)
    json.dump({"p_escalation_engaged": truth}, open(os.path.join(out, "truth.json"), "w"))
    return len(rows)


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("out")
    ap.add_argument("--seed", type=int, default=1)
    ap.add_argument("--scale", type=float, default=1)
    a = ap.parse_args()
    print(make(a.out, a.seed, a.scale), "rows")
