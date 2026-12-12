# Offline re-score: block only on quoted pins (2026-12-11 00:40; in-sample, BUILD data ho24+ho24b)
Classification by Claude, ex ante ("does the task text state the checked detail?"), NOT blind to outcomes.
Q = quoted, I = inferred, REG = confirmed regression. Outcome under policy: kept refusal -> final, dropped -> at-refusal.

| task | reasons | class | at refusal -> final |
|---|---|---|---|
| arktype | R15 | Q | 0->1 |
| anko-default | R3 | Q (probe expected value wrong: f(5,1)=4 not 8) | 0->1 |
| anko-typed | R10 | I (assumed int literal assignable to int; text: literals are int64) | 1->1 |
| happy-dom-abort | 1 reg | REG, date in test ID -> gate v2 drops it | 1->1 |
| happy-dom-IO | 4 reg | REG (old "does nothing" tests; expected change) | 0->0 |
| optique | R10,R11 | I (precedence of required in config) | 1->1 |
| prometheus | R4 | I, borderline (float64-equal decimals vs "large values") | 1->0 |
| python-statemachine | 9 | Q (probe crashed: invalid machine def) | 1->1 |
| superjson | R5 | Q | 1->1 |
| vulture | 4 reg | REG | 0->1 |
| yjs | R14 | I (kind implied) | 1->1 |
| opa | 3 reg | REG | 1->1 |
| bandit | R9 | Q | 1->1 |
| csstree | R5 + 2 phantom reg | I (CSS initial values) ; regs = gate bug fixed in v2.1 | 1->0 |
| effect | 2 reg | REG | 0->0 |
| goreleaser | R6,R9 | Q (text: retry per artifact incl. extra_files; record every attempt) | 1->1 |
| kea | R2,R3,R9,R11 | Q (R11 I) | 0->0 |
| oxvg | R1b | Q | 0->1 |
| pebble | R14 | Q | 0->1 |
| sqlfmt | R9 | Q | 0->0 |

| policy | refusals | rescued | broke | net |
|---|---|---|---|---|
| observed (default, gate v1/v2) | 20 | 5 | 2 | +3 |
| A: quoted pins + confirmed regressions, gate v2.1 | 14 | 5 | 0 | +5 |
| B: quoted pins only | 10 | 4 (loses vulture) | 0 | +4 |
| explicit_only (spec `kind`) | 19 | 5 | 2 | +3 (kind barely discriminates) |

If prometheus R4 is counted as Q, policy A: rescued 5, broke 1, net +4.
Caveats: in sample and not blind; dropping some reasons from a kept refusal changes the message (assumed same final).
Two kept refusals came from wrong probes (anko-default, python-statemachine): quoted marking does not catch probe bugs; needs the second-mock check.
