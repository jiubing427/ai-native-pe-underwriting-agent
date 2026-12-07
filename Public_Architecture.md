# Public architecture

This is a supervised annual LBO calculation framework with agent instructions. It is not an autonomous or IC-ready investment system.

```text
Human-approved normalized inputs
             |
    pe_lbo.runner (controlled I/O)
             |
    pe_lbo.core (preflight + calculator)
             |
    pe_lbo.verification (identities + states)
             |
    PASS: conditional validated calculation
    BLOCKED/FAIL: diagnostic evidence only
```

AGENTS.md defines human authority, evidence, missing-data and validation principles. ROUTER.md selects the one public operating-model skill; unsupported research, extraction, legal and memo tasks return to human review. These instructions support supervised operation; they are not an installed autonomous orchestrator or approval database. The CLI does not authenticate whether an authority string constitutes a real human approval.

## Modules and transformations

- pe_lbo/core.py contains only general_lbo_preflight and calculate_general_lbo, extracted verbatim from the existing annual implementation; module-level date is supplied from the standard library.
- pe_lbo/verification.py contains only verify_general_lbo; its preflight import is rebased to the public package. It checks arithmetic/state identities and does not invoke the calculator. It shares schema parsing with the core, so independent expectations and negative tests are additional controls, not an assertion of fully independent source verification.
- pe_lbo/runner.py extracts the generic runner and serialization/verified-backup helpers, rebases imports/code-hash paths, records relative provenance, confines inputs/outputs and adds a public-only CLI. The financial gate expressions remain unchanged. No legacy dispatch, source case workflow or deal data is included.
- examples/ contains invented3Y/5Y inputs. tests/ contains independently frozen analytic expectations, tests and sanitized export-time evidence. The ordinary CLI never reads expected_results.json.

## Financial contract

Explicit model_version3, general-lbo-v1, a positive annual holding_periods, single currency, units millions and a defined EBITDA basis are required. Money/rates are finite decimal strings or null. Absence/null is inventoried and never replaced with zero. Supplied annual EBITDA, depreciation, signed cash adjustments, capex, ending NWC and cash-tax amount or simplified tax-proxy parameters feed the shared calculation. No revenue or industry forecast is generated here.

Transaction inputs specify entry EV, existing debt/cash, fees, opening/minimum cash, other equity and sponsor exit ownership. Debt tranches specify funded balance, capacity, rates, original-balance amortization, priority and maturity period. Synthetic periods require dates null; optional Actual/365 boundaries do not prove intraperiod legal order. Interest uses beginning balances; repayments/draws occur at annual period end. Operating cash flow, principal, retained cash and transaction settlement are distinct.

MATURITY_BEFORE_EXIT is the unchanged default. Explicit SETTLEMENT_AT_EXIT_CLOSING can defer eligible terminal balloons only with supplied timing authority/status; earlier maturities remain payable before sale. Contractual amortization and ordinary sweeps still occur. Ending annual debt/cash are pre-closing balances. The closing ledger pays all outstanding modeled debt once before equity. Insufficient proceeds preserve negative raw equity diagnostically, block sponsor returns and cannot publish. Hypothetical/legal-order labels are supplied conditions, not verified financing.

The simplified tax proxy is max(0, EBITDA-DA-cash interest) times tax rate; it omits NOLs and interest-deduction restrictions. Exit EV is terminal EBITDA times supplied multiple. Positive gross sponsor proceeds and explicit ownership support MOIC and single-entry/single-exit IRR. Zero-proceeds has no finite IRR in this contract and remains BLOCKED. No fees/carry, interim equity flows, preferred rights, purchase accounting or full linked financial statements are added.

## Publication and limitations

PASS requires calculation checks and all required operating, financial, funding, closing and return gates to agree. Missing return inputs do not invalidate otherwise supported operating results. BLOCKED and FAIL remove a stale validated publication after a verified historical backup. calculated_model.json always remains DIAGNOSTIC_UNVALIDATED; validated_model.json is labeled VALIDATED_CONDITIONAL_CALCULATIONS, never an approved investment.

Output is confined to output/generalized-lbo. Relative input/code hashes provide reproducibility without embedding a developer machine path. Generated outputs are ignored by Git and should not be committed. Annual tests cannot establish quarterly seasonal liquidity, executed debt availability, legal covenant compliance, commercial diligence, net fund returns or investment merit.
