# Dependencies and environments

The core, verifier, runner and tests use the Python standard library only. No package installation, API key, private environment, Excel, PDF library or network connection is required. requirements.txt is intentionally empty of package requirements. Python itself is not bundled.

Python 3.10+ is the documented minimum based on syntax and APIs. It is not a claim that every version has been tested.

| Environment | Evidence |
|---|---|
| Windows, Python 3.14.7 | Executed locally, including the presentation-polish rerun |
| Linux, Python 3.13.5 | Owner-reported independent review: suite and both demos passed; raw logs are not included in the retained review evidence |

Use `python` or your platform's `python3` from the project root. A virtual environment (`python -m venv .venv`) is optional; no pip install or activation is required to use the interpreter directly. Other versions/platforms remain unverified. See Reproduction_Test_Report.md and RIGHTS_REVIEW.md for evidence and unresolved rights.
