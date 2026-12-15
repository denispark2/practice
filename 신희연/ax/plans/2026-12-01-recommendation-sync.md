# OAJ recommendation data sync implementation plan

Goal: Read every verified collection part, use its classification evidence in the Apps Script recommendation, and export at most two primary taste tags per venue. Daily 100 applies only to yesterday; catch-up is separate.

Architecture: Markdown remains the source. build_data.py validates collection tables, links venue identities, preserves all evidence and selects primaryTags. Code.gs consumes primaryTags and the union of legacy tags/cls without changing review denominators or companion signals. No network collection or Google deployment is part of this change.

Spec: User approval on 2026-12-01; ax/oaj-simulation.md. Team decisions remain in root README.

- [x] Regression tests: fourth/fifth parts, future IDs, appendix/exclusion rows, duplicate URLs, unknown venues, source priority, maximum two primary tags; run failing tests first.
- [x] Generalize parser and data builder. Preserve tags/cls/sig/n. Generate Data.gs only after validation succeeds.
- [x] Execute production Code.gs in Node: classification-only eligibility, no double counting, primary cap, unchanged review denominator and group signals. Update evidence labels in Index.html.
- [x] Confirm real data output and fixed three personas before/after; verify code and UI without submitting surveys. Update policy, implementation docs and validation report.
- [x] Review scoped diff, run full Python and Node suites, commit and push only task files. Preserve the shared checkout and unrelated changes.

Checks: python3 -m unittest discover -s 신희연/project/tour-app/tests -p 'test_*.py' -v; node --test 신희연/project/tour-app/tests/*.test.cjs; python3 -m unittest discover -s 신희연/ax/automation/tests -q.

Review: final_code_review identified cross-generation duplicate URLs. Added a failing regression, then canonical legacy URL rejection; generation remains atomic. Final checks: 11 Python app tests + 5 Node tests + 45 automation tests. Production Google deployment remains out of scope.
