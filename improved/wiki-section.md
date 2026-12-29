## Improvement log (2026-12-29)
- Build (Opus): route 3, code from the paper; data private (the firm's session log of its support bot). Level sought 4, mark "our code, never run on the authors' data".
- Search, 10 requests: GitHub (title, subject, author accounts), DataCite, the first author's Microsoft Research profile and personal research page (paper not listed; the data file there is the Copilot paper's), the last author's pages: no code or data for this paper.
- Chain: session log -> experiment window -> arm (classical 0, GPT 1) -> engaged sessions -> Escalation on Version, HC2 errors, t-test as R sandwich/lmtest; also engagement, GPT3.5 vs GPT4 with tokens and cost, first-session check.
- Every open choice a switch in code/settings.json, place in the paper in out/choices.tsv (12 switches).
- Checks on made-up logs: counts equal an independent count; HC2 se, t and p equal R sandwich/lmtest and statsmodels to 10 decimals; large log within 3 se of the truth; 5 planted errors all caught; clean copy identical.
- Step check on printed counts: main t -5.0525 and p 4.93e-07 against printed -5.05 and 4.9e-07 (match); GPT4 vs GPT3.5 t 0.556, p 0.579 (match); first sessions t -3.19 (match), p 0.0016 against printed 0.001 (side-number miss, not tuned).
- Frozen note written before any code (log/frozen.txt). Second check: not yet run.

## Second check (2026-12-29)
- New agent (Opus). Own version of the main step from the paper, log/frozen.txt and the made-up log only, written before the build's code was opened (3679-check/mine.txt, clock from date, 01:49:02 PST).
- Same result as the build on the made-up log: GPT 76/753 vs classical 91/589, coefficient -0.05357, HC2 se 0.018516, t -2.893, p 0.00387, df 1340; first-session check 17/105 vs 5/37 also the same.
- Clean copy: made-up log, main.txt, results.json, analysis file and checks.txt byte-identical. No printed target in code/ or the generator (its rates are its own); printed counts sit in test/printed.json only.
- Planted errors of the check, run through the build's C1 to C3: window's last day dropped (caught, C1), first session among engaged only (caught, C1), blank escalation dropped (caught, C1), df n instead of n-2 (caught, C3 against R).
- Not caught: GPT engagement from the prompt alone. The generator always writes prompt and response together and its flag always equals the derived engagement, so the "derive" switch is untested. Stated in the report.
- The step check on printed counts (t -5.05 matched; first-session p 0.0016 vs 0.001 missed; no reading such as normal p or truncation gives all three printed p) is a check on printed results only and gives no level; the report now says so.
- Choices judged: window dates, arm map, HC2, comparison and alias dates are the paper's words; inclusive ends, engagement flag, blank escalation = 0, duplicates, first-session rule and df n-2 (R coeftest default) are our readings, all in out/choices.tsv. Two code-only readings added there (alias case ignored; duplicates before the window). No number moved.
- Level 4, "our code, never run on the authors' data": confirmed. Keep search/ and log/clean-copy-diff.txt (a local temporary path) out of the public copy.
