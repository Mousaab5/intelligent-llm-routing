# Routing decision record

The default is logistic regression with a five-point tolerance and both gates off. Each fold holds out one database. The fixed comparator is chosen in hindsight by most matches within the slice, with mean work as tie-breaker. The fold-trained comparator in [evaluation](evaluation.md) avoids that retrospective choice.

## BIRD

- Fixed reference **qwen2.5-coder:7b** matched 4/55. Logistic routing matched 0/55.
- The router gained 0 matches and lost 4. Accuracy changed by -7.3 percentage points. A descriptive database bootstrap gives a 95% interval from -16.4 to +0.0 points.
- The estimated work proxy changed by -29.9%. The highest possible match count from these recorded answers is 5.
- Model selections — qwen2.5-coder:3b (25), qwen2.5-coder:7b (16), qwen2.5:3b (6), qwen2.5:7b (5), sqlcoder:7b (3)

## Controlled

- Fixed reference **qwen2.5-coder:3b** matched 76/88. Logistic routing matched 74/88.
- The router gained 2 matches and lost 4. Accuracy changed by -2.3 percentage points. A descriptive database bootstrap gives a 95% interval from -8.0 to +2.3 points.
- The estimated work proxy changed by +49.1%. The highest possible match count from these recorded answers is 84.
- Model selections — qwen2.5-coder:3b (55), qwen2.5-coder:7b (9), qwen2.5:7b (10), qwen2.5:3b (11), sqlcoder:7b (3)

## Combined

- Fixed reference **qwen2.5-coder:7b** matched 77/143. Logistic routing matched 74/143.
- The router gained 4 matches and lost 7. Accuracy changed by -2.1 percentage points. A descriptive database bootstrap gives a 95% interval from -7.0 to +2.1 points.
- The estimated work proxy changed by -33.7%. The highest possible match count from these recorded answers is 89.
- Model selections — qwen2.5-coder:3b (80), qwen2.5-coder:7b (25), qwen2.5:3b (17), qwen2.5:7b (15), sqlcoder:7b (6)

## Interpretation

The intervals resample 11 held-out database blocks 5,000 times with seed 42. They describe variability in the recorded paired differences. They do not refit classifiers or reselect the reference. Folds share training rows, and these databases are not a random production sample.

The [tolerance sweep](sensitivity.csv) is exploratory. No setting in that file has been validated on a new workload. For a release decision, define a minimum quality requirement and measure power or billed cost on representative unseen questions first.
