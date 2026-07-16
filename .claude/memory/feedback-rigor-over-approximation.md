---
name: feedback-rigor-over-approximation
description: When explaining how OpenSkill/PlackettLuce computes a value, run the real library and trace its actual internals rather than approximating from the paper
metadata:
  type: feedback
---

When explaining how an algorithm/library works (e.g. OpenSkill's `PlackettLuce`
update math), install and actually run the real library to produce concrete
numbers, and when asked "how did you come up with these values," trace the
actual internal computation (private methods, source code) rather than reciting
the paper's formulas from memory or approximating.

**Why:** when asked "how did you come up with the values of mu and sigma," the
expectation was a derivation grounded in the actual library internals (verified
by calling `model._compute`, `model._c`, `model._sum_q`, etc. and cross-checking
against the public `.rate()` output), not a generic textbook explanation of
Plackett-Luce. This matched well — worked 5-competitor examples with real
computed mu/sigma numbers, then a follow-up trace into the exact source (`beta`,
`tau`, `c`, omega/delta) landed as the right level of rigor.

**How to apply:** for this project's quantitative/algorithmic work, prefer:
install the actual dependency into `.venv/` (see [[workflow-python-env]]), write
a small script, run it, and report real output — over explaining "how it works"
purely conceptually. If asked to justify a number, be ready to open the library
source and trace it rather than re-deriving from the paper.
