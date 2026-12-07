# Independent teaching expectations

All money is fictional USD millions. Purchase equity =80-8+2=74; uses =74+8+4+4=90. New debt48 plus available cash2 plus sponsor40 equals90. No reference transaction supplied these numbers.

Both examples keep NWC6, taxes2, capex3 and cash4. With full sweep, zero signed cash adjustments and10% interest, debt follows D(t)=1.1D(t-1)-(EBITDA-5). The independently evaluated closed form is D(t)=(48-10(EBITDA-5))*1.1^t+10(EBITDA-5). All teaching balances remain positive and repayments exceed contractual amortization2.4, so no cap changes this expression. Final debt is settled once at closing. Equity =5*EBITDA-debt+4-2. MOIC =equity/40. Single-entry/single-exit IRR is the independent analytic Nth root of MOIC minus1. `expected_results.json` is frozen before either calculator is called. These acceptance answers are read by tests, never by the production runner.
