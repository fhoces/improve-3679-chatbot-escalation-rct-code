# Improvement of "AI Revolution on Chat Bot: Evidence from a Randomized Controlled Experiment" (Peng, Swiatek, Gao, Cullivan and Chang)

arXiv 2401.10956, version 1, https://arxiv.org/abs/2401.10956

**What was improved, and how it was checked: see the report, [IMPROVEMENT-REPORT.md](IMPROVEMENT-REPORT.md).**

This repository holds one improvement made by the census of quantitative analyses of AI and the US economy: Python code, written from the
paper by the census project, that goes from the session log of a support chatbot to the share of sessions passed on to a person in each arm
of the experiment and to the regression with robust errors behind the paper's main result, with tests on made-up logs. Everything is in
`improved/`. It holds none of the authors' materials and no data: `improved/test/fake` is a made-up log.

## Where to get the original materials

- **The paper**: https://arxiv.org/abs/2401.10956. The authors published no code and no data that the census project could find. Section 2
  of the report lists the places searched.
- **The session log** of the experiment: held by the company that ran it.

## Running

Python 3 with numpy and scipy; R with the packages sandwich and lmtest for one cross-check. From `improved/`:

    python3 test/make_fake.py test/fake            # rebuilds the made-up log
    python3 test/run_tests.py                      # the checks and planted errors (writes out/checks.txt)

On the real log: map its column names in `code/settings.json`, then `python3 code/run_all.py <inputs folder>`.
