# Confusion matrices (positive = meaning kept)

The 10-row sheet was labelled by a human, but **not blind**: the labeller had already seen an AI assistant's suggested labels, and all ten answers match them. The results were already published. The supplement of 40 loops was labelled by a model, not by a human.

## The prescribed sheet: 10 rows of A.csv (seed 1, 2 per noise condition)

| | TP | FP | FN | TN | acc | prec | rec |
|---|---:|---:|---:|---:|---:|---:|---:|
| judge agent | 1 | 0 | 0 | 9 | 1.000 | 1.000 | 1.000 |
| cosine >= 0.85 | 1 | 1 | 0 | 8 | 0.900 | 0.500 | 1.000 |

- **judge agent** passed these broken outputs (FP): none
- **cosine >= 0.85** passed these broken outputs (FP): A t1-char-20 (cosine 0.90)

## Supplement: all 40 loops of A and B, labelled by claude-opus-5-5

| | TP | FP | FN | TN | acc | prec | rec |
|---|---:|---:|---:|---:|---:|---:|---:|
| judge agent | 3 | 1 | 0 | 36 | 0.975 | 0.750 | 1.000 |
| cosine >= 0.85 | 3 | 6 | 0 | 31 | 0.850 | 0.333 | 1.000 |

- **judge agent** passed these broken outputs (FP): A t2-none-0 (cosine 0.96)
- **cosine >= 0.85** passed these broken outputs (FP): A t1-char-20 (cosine 0.90), A t2-none-0 (cosine 0.96), B t1-char-20 (cosine 0.91), B t2-none-0 (cosine 0.97), B t2-char-20 (cosine 0.92), B t4-none-0 (cosine 0.95)

`n/a` = division by zero (no row to measure).
