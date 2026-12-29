# Archived code from Drive zips (added 29 Dec 2026)

Staged by Ed from Jake Riley's Drive archives. File-level provenance (zip name, Drive ID, path inside zip) is in `SOURCES-additions.md`.
Nothing here replaces the published top-level scripts, which remain the newest versions (25–26 Nov 2026 frozen package).
Status for every folder: **UNVERIFIED**. Syntax-checked only (`py_compile`); not run, not reproduced.

| Folder | What it is | Status |
|---|---|---|
| `v1.9-frozen/` | Source and verification scripts from the v1.9 frozen release zip. Some names match published files but are older versions. | UNVERIFIED (archival) |
| `audit-2026-10-13/` | Hash replica and independent analytic-precision audit scripts (13 Oct 2026 audit zip). | UNVERIFIED (archival) |
| `closure-2026-10-13/` | Analytic-precision audit and release-tarball hash recompute (13 Oct 2026 closure zip). | UNVERIFIED (archival) |
| `v1.9.2-crosschecks/` | Small cross-check scripts (basis, hp2, ladder, mcb, minb, w8) from the v1.9.2 zip. | UNVERIFIED (archival) |
| `v193-patch-candidate/` | Probes for a proposed v1.9.3 patch. | **EXPERIMENT** — not part of any release |

Local edit: `v193-patch-candidate/g3_sig_probe.py` line 2 hard-coded a local mpmath path; replaced with an optional `MPMATH_PATH` environment variable. No logic changed.
