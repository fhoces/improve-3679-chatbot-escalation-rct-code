The chain needs one file, the session log of the Work Management Support Bot described in section 2 of the paper:
one row per session with session ID, start time, bot version (classical, GPT4-based, GPT3.5-based), engagement decision,
duration, escalation decision, and for GPT sessions the first prompt and first response; a user alias from 12 September 2023;
input and output tokens of GPT sessions (Table 1). The authors did not publish it. Whoever holds it maps its column names
and version labels in code/settings.json and runs: python3 code/run_all.py <folder holding the log>
