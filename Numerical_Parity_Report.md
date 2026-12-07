# Numerical parity

**PASS at export; financial implementation unchanged by presentation polish.**

- The public schema helper and calculator were extracted verbatim. The verifier changed only its schema import. Extraction_Manifest.json records hashes and transformations; runner changes were limited to public I/O, paths and command dispatch.
- Fifteen synthetic input variants produced exactly equal complete models and verifier reports, or matching invalid-input rejections, against the source implementation. Three corrupted-output checks produced matching FAIL reports. Details remain in tests/parity_evidence.json.
- Independent expectations were derived before calculator execution using rational closed forms. The ordinary CLI never reads acceptance answers.

This presentation revision preserves every Python source file, example, test and expectation hash. It reruns public acceptance and the two demos without importing the private project. The original export-time parity evidence remains intact; no production comparison or private model was rerun for this editorial update.

Parity demonstrates extraction equivalence for tested inputs, not universal correctness, source truth, financing availability or investment merit. The verifier shares schema parsing with the core; independent expectations and negative tests are additional controls.
