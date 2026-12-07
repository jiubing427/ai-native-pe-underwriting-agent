# Reproduction evidence

| Environment and evidence | Result |
|---|---|
| Initial Windows / Python 3.14.7 export | Nine test methods and both CLI demos passed |
| Initial isolated copy | Suite/demos passed with site initialization disabled; a Python audit hook denied private-project reads and network access |
| Independent Linux / Python 3.13.5 review | Owner reports the suite and both demos passed; raw Linux logs are not included in retained evidence |
| Licensed release finalization / Python 3.14.7 | All nine test methods, scenario subtests and both CLI demos passed |

The final local run uses documented commands from the public project directory, with environment-path overrides removed and bytecode generation disabled. Both examples return0/PASS with validated conditional calculations. Tests preserve BLOCKED/FAIL states for unsupported funding/returns and remove stale validated output. No financial formulas, gates, examples or test expectations are changed.

Current commands, sanitized logs and values are in audits/publication_readiness.json. Earlier reproduction and numerical parity records remain unchanged historical evidence. Generated outputs are removed after verification; README commands recreate them.

Linux results retain owner-reported provenance. Python 3.10+ is an inferred minimum, not a fully tested matrix. The earlier audit-hook fence was a Python-level control, not an OS sandbox. Broader platform/input-domain correctness and actual investment underwriting remain unverified.
