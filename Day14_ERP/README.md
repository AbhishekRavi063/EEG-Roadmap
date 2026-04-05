# Day 14: Event-Related Potentials (ERPs)

## Theoretical Summary
Once you have Epoched your data into 50 tiny 1-second chunks ( Trials ) around your "Cat Flash" marker, you will quickly realize something disappointing: 
The random background noise of the brain is huge, and you can't actually see a reaction to the cat in any individual trial.

**Event-Related Potentials (ERPs)** are the core neuroscience solution to this problem.
Because your brain reacts to the cat with the *exact same tiny electrical pattern, at the exact same millisecond delay* every single time you see it, that tiny pattern is "Time-Locked."

If we literally take our 50 trials, align the "Marker 0.0s" points vertically, and **Average them together**, all of the random background chatter will mathmatically cancel itself out to 0 (because noise is random). What remains is a beautiful, highly precise waveform showing the exact shape of your brain's reaction! This is an ERP.

## The Code
In `erp.py`, we construct 100 noisy trials, each hiding a tiny "P300" wave. The P300 is a famous ERP that happens 300 milliseconds after recognizing something surprising. You will see how single trials look like garbage, but the average reveals the P300 signal perfectly.

**Usage:**
```bash
python erp.py
```
