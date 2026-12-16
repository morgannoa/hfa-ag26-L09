# Confusion matrices (positive = meaning kept)

**These are not human labels.** They were given by a stand-in model (claude-opus-5-5), blind to every score. The numbers show how far the judge agrees with another model, not with a person.

## The prescribed sheet: 10 rows of A.csv (seed 1, 2 per noise condition)

| | TP | FP | FN | TN | acc | prec | rec |
|---|---:|---:|---:|---:|---:|---:|---:|
| judge agent | 0 | 1 | 0 | 9 | 0.900 | 0.000 | n/a |
| cosine >= 0.85 | 0 | 2 | 0 | 8 | 0.800 | 0.000 | n/a |

- **judge agent** passed these broken outputs (FP): A t2-none-0 (cosine 0.96)
- **cosine >= 0.85** passed these broken outputs (FP): A t1-char-20 (cosine 0.90), A t2-none-0 (cosine 0.96)

## Supplement: all 40 loops of A and B, labelled by claude-opus-5-5

| | TP | FP | FN | TN | acc | prec | rec |
|---|---:|---:|---:|---:|---:|---:|---:|
| judge agent | 3 | 1 | 0 | 36 | 0.975 | 0.750 | 1.000 |
| cosine >= 0.85 | 3 | 6 | 0 | 31 | 0.850 | 0.333 | 1.000 |

- **judge agent** passed these broken outputs (FP): A t2-none-0 (cosine 0.96)
- **cosine >= 0.85** passed these broken outputs (FP): A t1-char-20 (cosine 0.90), A t2-none-0 (cosine 0.96), B t1-char-20 (cosine 0.91), B t2-none-0 (cosine 0.97), B t2-char-20 (cosine 0.92), B t4-none-0 (cosine 0.95)

`n/a` = division by zero. On a sheet with no "yes" label, recall has nothing to measure.
