# A/B test: one-line prompt (A) vs. role + task + format + self-check (B)

**H0:** version B is not better than version A.

Pairs: 20 (4 texts x 5 noise conditions, same seed). Paired permutation test, 10,000 random sign flips, seed 0, one-sided.

| metric | mean A | mean B | diff (B - A) | p | effect size | pairs up / same / down |
|---|---:|---:|---:|---:|---:|---:|
| judge_score | 1.500 | 1.450 | -0.050 | 0.699 | -0.06 | 3 / 13 / 4 |
| cosine_sim | 0.605 | 0.596 | -0.010 | 0.568 | -0.04 | 11 / 0 / 9 |

**Conclusion:** we do not reject H0 (judge_score p = 0.699, cosine_sim p = 0.568): no improvement of B over A was shown.

Floor effect: in 12 of 20 pairs both versions got the lowest judge score (1), so those pairs cannot show a difference in either direction.
