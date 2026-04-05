# Day 20: Real-time Evaluation & Metrics

## Theoretical Summary
Congratulations, you've reached the end of the roadmap! You now have a working machine learning BCI.

However, in the real world of BCI engineering, raw **Accuracy** is actually a terrible, dangerous metric. If a user is "Relaxed" 90% of the time they interact with your app, and "Focused" only 10% of the time, an AI could literally just guess "Relaxed" blindly on every single trial and achieve *90% mathematical accuracy* without ever actually looking at the brain data at all!

To prevent this, BCI engineers deploy three professional metrics to evaluate the safety and true performance of a model:
1. **Confusion Matrix:** Shows exactly what the model guessed vs what really happened in a 2x2 grid.
2. **F1-Score:** The harmonic mean between Precision and Recall. Heavily punishes a model that blindly guesses the majority class.
3. **Cohen's Kappa:** The ultimate BCI metric. It mathematically calculates how much "Better than blind guessing" your model performed. Anything above 0.6 Kappa is considered a strong, usable system.

## The Code
In `metrics.py`, we construct a horribly unbalanced scenario, proving that an incredibly high "Accuracy" score completely hides a broken, useless BCI that is rescued only by computing its F1 and Kappa variables.

**Usage:**
```bash
python metrics.py
```
