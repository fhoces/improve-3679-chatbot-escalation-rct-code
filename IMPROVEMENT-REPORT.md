# Improvement report: AI Revolution on Chat Bot

| | |
|---|---|
| Study | AI Revolution on Chat Bot: Evidence from a Randomized Controlled Experiment |
| Authors | Sida Peng, Wojciech Swiatek, Allen Gao, Paul Cullivan and Haoge Chang, 2024 |
| Version used | arXiv version 1 (title page dated November 2023), https://arxiv.org/abs/2401.10956 |
| Census score before | 2 of 6: method described in detail; no code or data published |
| Census score after | 3 of 6: code written from the paper, from the session records to the main estimate and its standard error; mark "our code, never run on the authors' data" |
| Date | 29 December 2026 |
| Done by | Claude Opus 5.5, under the census project's improvement protocol |
| Cost | 3.72 dollars at API list prices: 2.21 for the searches, the code and its checks and 1.51 for the second check and this repository |

## 1. Summary
The authors published no code and no data; their session records of an internal support bot are the firm's own. This repository adds code, written from the paper, that goes from such a session log to the main result (the change in the share of engaged sessions passed on to an engineer, with its HC2 standard error) and to every other result of the paper. The code was tested on made-up logs only, so it gives no number of the paper: it is a ready path for anyone who holds the records.

## 2. What the authors published
The paper only. Searched on 29 December 2026: GitHub (two repository searches on the title and subject, none; the first author's account holds four older econometrics repositories, none for this paper; no account found for the last author); DataCite, which covers Zenodo, Harvard Dataverse, openICPSR, Dryad, figshare and OSF registrations (title, first two surnames, the arXiv DOI: none); the first author's Microsoft Research profile and personal site, including its research page (the paper is not listed; the data file posted there belongs to another paper of the first author); two web searches, including the last author's institutional pages (none). Earlier, at scoring: the arXiv page and source files, Zenodo, Hugging Face and a Crossref search, none. OSF's own search was not run again.

## 3. What was improved
`code/` holds the chain. `run_all.py` reads one session log, keeps sessions of the experiment's window (5 May to 12 October 2023), codes the arm (classical bot 0, either GPT-based bot 1), and regresses the escalation dummy on the arm among engaged sessions, with HC2 errors and a t-test as R's sandwich and lmtest give them (section 4 of the paper). It prints the rates by arm, the difference in points, the standard error, t, p and the relative change. The same code gives the paper's other results: the engagement regression on all sessions (section 3.1), GPT3.5 against GPT4 in the second wave with token means and cost per question (section 3.3 and Table 1), and the first-session check on sessions with a user alias (section 3.4).

`code/settings.json` holds every choice the paper leaves open as a named switch, and the column names of the log, which the paper does not give.

`test/` holds a generator of made-up session logs that look like the log the paper describes (one row per session, blanks where a field does not apply, a few test sessions, duplicate rows and sessions outside the window, a larger GPT share in the second wave), and the checks.

## 4. How it was checked
All checks were run by the builder; the list with each pair of numbers is `out/checks.txt`.
- Counts by arm for all four comparisons equal an independent count written apart from the chain: passed.
- The coefficient equals the difference of rates: passed.
- The HC2 standard error, t and p equal those of R (sandwich and lmtest, the software the paper names) and of statsmodels on the same analysis file, to 10 decimals: passed.
- On a large made-up log, the estimate lies within 3 standard errors of the generator's true difference: passed.
- The regression step run on 0/1 vectors built from the counts the paper prints gives the printed t and p: main result t -5.05 and p 4.9e-07 (ours -5.0525 and 4.93e-07), GPT4 against GPT3.5 t 0.556 and p 0.579 (ours 0.5556 and 0.579), first sessions t -3.19 (ours -3.1937). The p of the first-session check misses: ours 0.0016, printed 0.001. A normal approximation would give 0.0014 but then the main p would be 4.4e-07, not the printed 4.9e-07; no single reading gives both. Reported as a miss of a side number, not tuned. This is a check of one step on results the paper prints: it gives no number of the paper and no level.
- Five planted errors, each caught: escalation on all sessions instead of engaged ones; GPT3.5 coded as control; HC0 in place of HC2; the last session of each user in place of the first; a window cut at 20 July (the chain stops).
- A run from a clean copy gave the same made-up log, output and checks.
A second check by a new agent (29 December 2026) wrote its own version of the main step from the paper and the frozen note, before it opened this code. On the made-up log it gave the same counts, coefficient, HC2 standard error, t, p and degrees of freedom. It planted five more errors. Four were caught: the window's last day dropped, the first session taken among engaged sessions only, blank escalations dropped, and the wrong degrees of freedom. The fifth, engagement of a GPT session taken from the prompt alone, cannot be caught: the made-up logs always hold a prompt and a response together, so the rebuilt engagement is not tested.

## 5. What it does not do
It does not reproduce the paper's numbers: the session log is not public, and made-up logs give no result of the paper. It has never been run on the authors' records, whose column names and labels may differ. It cannot check how the firm's log records engagement, escalation or the user alias.

## 6. Choices the paper does not state
Each is a switch in `code/settings.json`, listed with its place in the paper in `out/choices.tsv`: the window (both end days included); the arm map; engagement from the recorded decision (default) or rebuilt from prompt and response or functions used; a blank escalation in an engaged session counted as no escalation; duplicate session IDs (keep the first); the error type (HC2, t distribution with n minus 2 degrees of freedom); the relative change from unrounded rates (the paper divides the rounded 9.2 by 17.1; both are printed); the dates of the GPT3.5 against GPT4 comparison (21 July to 11 October, as printed, one day short of the window's end); the alias window (12 September to 12 October); a user's first session taken among all that user's sessions and kept if engaged (default) or among engaged sessions only; times read as written; token prices as printed on page 9. Two readings sit in the code, not in a switch: user aliases are matched with case and surrounding spaces ignored, and duplicate session IDs are removed before the window cut.

## 7. How to get the data
The session log of the Work Management Support Bot belongs to the firm where the experiment ran. The paper gives no access route and no data availability statement. Nothing was obtained. The repository holds no data; the made-up logs are made by `test/make_fake.py`.

## 8. How to run it
Python 3.11 with numpy, scipy (and statsmodels for one check); R with sandwich and lmtest for the cross-check.
`python3 code/run_all.py <folder holding the session log>` writes `out/main.txt`, `out/results.json` and `out/analysis_escalation.csv`.
`python3 test/run_tests.py` makes the made-up logs, runs every check and the planted errors, and writes `out/checks.txt`.

## 9. Files
original/: nothing (the authors published no code or data). improved/: `code/` (chain and settings), `test/` (generator, checks, the printed counts used by the step check), `out/` (checks, choices, the output on a made-up log), `inputs/` (what the chain needs).
