# Decision brief | Local SQL inference

**Recommendation.** Keep human review for complex SQL. Qwen 2.5 Coder 3B is the strongest fixed choice on the controlled tasks. It matched 76 of 88 at roughly 1,366 work units per question. Neither that result nor the combined result generalizes to ad hoc business requests. Across five models only 5 of 55 BIRD questions had any matching answer.

| Full-coverage policy | BIRD / 55 | Controlled / 88 | Total / 143 | Combined work |
|---|---:|---:|---:|---:|
| Qwen 2.5 Coder 7B | 4 | 73 | 77 | 507,584 |
| Forest, 0 points | 4 | 76 | 80 | 446,409 |
| Forest, 2.5 points | 3 | 74 | 77 | 367,258 |

Both Forest settings were examined after running the experiment. They are candidates for future independent evaluation. At 2.5 points the combined match count was unchanged and work fell 27.6%, with a one-match loss on BIRD and a one-match gain on the controlled subset. The zero-point candidate gained three matches overall at about 12% less work. The original logistic policy matched 74 of 143 and therefore did not maintain the best single-model match count.

Work multiplies nominal model size in billions by tokens. Dollar savings, power and production quality were not measured. Nine SQLCoder repeat-limit failures use imputed work. Neither Forest setting in this table selected those failures.

**Reproduce in the app.** Choose Combined, Forest and 2.5 points. Leave both gates at zero. Then switch between BIRD and Controlled to see the trade-off. Use the [sensitivity table](results/sensitivity.csv) for other settings and the [decision record](results/decision.md) for the default policy.
