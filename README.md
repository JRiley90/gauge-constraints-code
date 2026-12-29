# gauge-constraints-code

Scripts for the CCA_GAUGE_GRAPH gauge paper. This is a different work from the "Certificate-Conditioned Authority" paper, even though both use the acronym CCA.

Includes Python, Bash and one Colab notebook. Where the standalone Drive copy and the newest frozen release zip (`CCA_GAUGE_GRAPH_v1.9.3_clean_release-2-frozen.zip`) differed, the zip copy was used, because the zip is newer.

**Status: UNVERIFIED.** The zip's own cover note says: "ASSEMBLED, NOT VERIFIED. NOT A RELEASE." and that `verify_all.py`, Gate 2 and Gate 3 "were NOT run on this package". Nothing here was run in this job. `py_compile` was run on the .py files as a syntax check only, which is not verification.

`publish_v193_to_github_fixed-3.sh` is written to push to GitHub. It was included because the secret scan found no secrets in it, but it must not be run without Jake's say-so.

## Files

| File | Language | Purpose | Dependencies (imports) |
|---|---|---|---|
| CCA_GAUGE — Colab Setup & v1.9.2 Bundle Verify (Oct 2026).ipynb | Jupyter notebook (Python) | Colab notebook: installs mpmath, clones the public CCA_GAUGE_GRAPH repo, verifies and fetches a v1.9.2 git bundle (from the notebook cells). | mpmath, numpy, scipy, git, google.colab |
| CCA_GAUGE_GRAPH_connected_reconciliation_preflight.sh | Bash | Read-only remote preflight and scratch-only Git DAG reconciliation; its header says it never pushes, merges, rebases or changes remote refs. | bash, git |
| basis_sampling_pipeline.py | Python | Basis-dependence sampling for the effective functional C2 (Class C, empirical). | mpmath, numpy, scipy; local: graph_data |
| build_claim_manifest.py | Python | Build CLAIM_MANIFEST.json (CLM-001..016) deterministically from fixtures. | standard library only; local: basis_sampling_pipeline, highprecision_pipeline, w8_basis_sensitivity |
| canonical_compute.py | Python | Core computations for CCA-GaugeGraph v1.9.2: graph invariants, logical masks, C2/C3, analytic crossing quantities, Rung-1 microscopic energies, and the binary64 crossing ladder. | numpy, scipy; local: graph_data |
| forensic_git_audit-1.sh | Bash | CCA_GAUGE_GRAPH forensic preflight, read-only with respect to the source repo and remote. | bash, git |
| gate1_render_figures.py | Python | Render Figures 9 and 10 from repository fixtures, never from transcribed roots. | matplotlib |
| gate3_regression_audit.py | Python | Gate 3 audit for CCA-GaugeGraph v1.9.3 working branch. | mpmath |
| generate_hashes.py | Python | Write SHA256SUMS, commit (if git repo), compute deterministic archive hash, write release_info.tex. | standard library only; local: highprecision_pipeline |
| graph_data.py | Python | Embedded copies of manuscript Appendices A/B (use your canonical_graphs.py loader if preferred). | standard library only |
| highprecision_pipeline.py | Python | v1.9.2 additions for CCA-GaugeGraph. | mpmath |
| make_fixtures.py | Python | Regenerate rung1_fixtures.json, graphs.json, and ladder_highprecision.json (40 dps, confirmed at 60). | mpmath, numpy, scipy; local: canonical_compute, graph_data, highprecision_pipeline |
| publish_v193_to_github_fixed-3.sh | Bash | Reconciles the isolated v1.9.3 release history with live GitHub main and publishes. It pushes to GitHub, so do not run it without Jake's say-so. | bash, git |
| reg.py | Python | Reads ladder_highprecision.json and prints tau0 and a1 values at 80-digit decimal precision (from the code; no docstring). | standard library only |
| run_gate2_safe.sh | Bash | Gate 2 harness that checks fixture integrity after verify_all.py exits (header notes a fix dated 25 Nov 2026). | bash, git |
| verify_all.py | Python | Verification suite for CCA-GaugeGraph v1.9.2. | mpmath, numpy; local: basis_sampling_pipeline, build_claim_manifest, canonical_compute, highprecision_pipeline, w8_basis_sensitivity |
| w8_basis_sensitivity.py | Python | W8 basis sensitivity of the Rung-1 microscopic benchmark (Class B, supplementary). | numpy, scipy; local: graph_data |

Third-party Python packages imported: matplotlib, mpmath, numpy, scipy.

See SOURCES.md for the Drive file ID of each file.
