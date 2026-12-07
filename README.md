# PE Underwriting Agent

**A supervised annual LBO framework with explicit assumptions, reproducible calculations and controlled publication.**

An LBO result is only useful when a reviewer can trace its assumptions, reconcile its cash flows and see where the analysis stops. This project makes those boundaries explicit: one calculation core, a separate verifier and a runner that withholds validated results when financing or returns are unsupported.

The public demo uses fictional data and runs entirely on Python's standard library. It is **not an autonomous or IC-ready investment system**. It does not perform document extraction, research or investment memo generation.

> **Sanitized public annual LBO demo.** Fictional three-year and five-year examples demonstrate validated conditional calculations and human-review controls. Released under the [MIT License](LICENSE); see [Rights review](RIGHTS_REVIEW.md) for authorization and provenance.

## Try it

Requires **Python 3.10+**; no packages, API keys, Excel or network connection are needed. From this directory, run the same commands in PowerShell or a POSIX shell (`python3` may be your Python command on Linux):

```sh
python -B -m unittest discover -s tests -v
python -B -m pe_lbo --inputs examples/three_year.json --output-dir output/generalized-lbo/three-year
python -B -m pe_lbo --inputs examples/five_year.json --output-dir output/generalized-lbo/five-year
```

Each demo prints `PASS: validated publication=True` and writes its model and validation report under the specified output directory. Prefer a fresh destination for a fresh run. Reusing a destination preserves verified backups before replacing evidence or removing stale validated output. Generated outputs are ignored by Git; do not commit real inputs or their results.

An optional environment can be created with `python -m venv .venv`. No pip installation is needed. See [Dependencies](Dependencies.md) for setup and tested environments.

### Fictional results

Amounts below are USD millions. The examples are teaching assumptions, not company forecasts. Both assume concurrent sale and terminal debt settlement; cash remains $4.00m before closing. Figures are rounded here; tests and model outputs retain full precision.

| Example | Sources & Uses | Sponsor equity | Pre-exit debt | Sponsor proceeds | MOIC | IRR |
|---|---:|---:|---:|---:|---:|---:|
| Three years | 90.00 | 40.00 | 20.86 | 71.14 | 1.78x | 21.16% |
| Five years | 90.00 | 40.00 | 22.36 | 49.64 | 1.24x | 4.41% |

These are different operating assumptions, not a holding-period sensitivity: annual EBITDA is $18.00m in the three-year example and $14.00m in the five-year example. See the [independent derivation](tests/Independent_Derivation.md) and [fixed expectations](tests/expected_results.json).

## What is built

- **Annual LBO core:** configurable holding periods, Sources & Uses, sponsor equity, operating cash conversion, debt and cash roll-forwards, exit equity, gross MOIC and IRR.
- **Financing controls:** multiple debt tranches, beginning-balance interest, contractual amortization, cash sweeps, minimum cash and explicit funding gaps.
- **Terminal timing:** maturity before exit or explicitly authorized settlement at closing. Earlier maturities cannot silently be deferred to a later sale.
- **Validation and publication:** financial identities, component-state checks, independent synthetic expectations, deliberate corruption tests and stale-publication removal.
- **Human-review instructions:** governance, bounded routing and one annual modeling skill. These guide supervised use; they are not an autonomous orchestration service or an approval-authentication system.

## Architecture

```text
Approved normalized inputs
          |
     Controlled runner
          |
     Annual LBO core
          |
     Identity and state verifier
          |
     Conditional publication gate
```

The implementation lives in `pe_lbo/`; fictional inputs are in `examples/`; independent expectations and runnable tests are in `tests/`. [Public_Architecture.md](Public_Architecture.md) describes the input contract, timing conventions and module boundaries.

| Workflow status | Exit code | Result |
|---|---:|---|
| PASS | 0 | `validated_model.json`: validated **conditional calculations** |
| BLOCKED | 2 | Diagnostic evidence only; unsupported sponsor returns remain null |
| FAIL | 1 | Failure report; no validated publication |

Every completed run retains `validation_report.json`; calculated candidates are labeled `DIAGNOSTIC_UNVALIDATED`. Argument-usage errors also return 2 before a financial run, so inspect the report/status as well as the exit code. An otherwise valid operating calculation cannot override blocked financing or returns. Investment approval and fully supported underwriting remain false even on PASS.

## Developed through benchmark feedback

Earlier underwriting prototypes were tested against held-out reference work. Those reviews exposed practical weaknesses: fixed forecast horizons, inconsistent financial definitions, missing-input propagation and the order of debt maturity versus exit settlement.

The reusable response was to separate company forecasts from the annual transaction core, make timing conventions explicit and turn failure modes into synthetic regression tests. This public candidate contains that bounded core and its controls—not the underlying cases, confidential materials, benchmark answers or case-specific models. The development history explains the design; it is not a public benchmark score or a claim of investment performance.

## Evidence and portability

The export matched its source implementation exactly across 15 synthetic variants and three corrupted-output checks. The public suite has nine test methods, with additional scenario subtests, covering independent expected results, missing inputs, funding gaps, debt settlement, corrupted outputs and publication gates.

- **Windows / Python 3.14.7:** locally executed and retested; the initial export also passed in an isolated copy with private-project file access denied.
- **Linux / Python 3.13.5:** independent validation of the public suite and both demos is reported by the project owner. Raw Linux execution logs are not included in the retained review evidence.

See [Numerical parity](Numerical_Parity_Report.md), [Reproduction](Reproduction_Test_Report.md) and [Sanitization](Sanitization_Audit.md). Other interpreter/platform combinations and the broader input domain remain unverified.

## Boundaries and human decisions

This demo consumes supplied EBITDA, capex, NWC, tax and transaction assumptions. It does not establish their commercial validity. Annual cash adequacy is not quarterly liquidity proof; simplified taxes are not a full tax schedule; covenant screens are not legal compliance. Hypothetical settlement timing is not evidence of executed debt terms.

Document extraction, industry forecasting, commercial diligence, autonomous orchestration, investment memo generation, full accounting schedules, net fund waterfalls and Excel/PDF output are **outside this public implementation**. They are potential extensions, not bundled capabilities or delivery commitments.

Humans approve scope, evidence, material assumptions, financing, ownership and timing. Missing inputs stay missing; no debt or equity rescue is invented. An authority string does not prove approval. Final Invest / Pass / Size / Negotiate / Sign / Send decisions remain human.

Copyright (c) 2026 Garrett Gui. The project owner has confirmed the copyright holder and authorized the MIT license for this sanitized release. See the [release checklist](Public_Release_Checklist.md) and [upload allowlist](UPLOAD_FILES.txt). This repository contains the sanitized release of the annual LBO framework, with fictional examples, independent verification and reproducible execution instructions. The sanitized annual LBO demo is published on GitHub with owner-authorized public visibility.
