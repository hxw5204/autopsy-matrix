# Holdout set B — freeze record (DS-41)

Frozen 2026-12-17, before any scored live round and before the
final AUTOPSY validation. The set lives in `build/holdout.py`
(six rounds, 101–106, with declared root-cause labels and a
declared bypass pattern).

- sha256 of `build/holdout.py` at freeze time:
  b0875522a9cc9d6dccd76addd9cc616680e02857376af5cc0fd7a85d9db8c73e
- Isolation rule: no development code path imports the set
  (`test_holdout.py` greps for it). It is read only by the final
  validation (AUTOPSY scoring checks and the submission-day
  holdout evaluation) and by its own test.
- Any change to the set after this freeze voids it: the hash above
  stops matching, the test fails, and a new set must be frozen
  under a new date with the change recorded in
  `research-integrity/DEVIATIONS.md`.
