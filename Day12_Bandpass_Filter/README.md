# Day 12: Generic Bandpass Filtering

## Theoretical Summary
Now we combine everything we've learned about noisy frequencies into a general-purpose, robust cleaning mechanism: the **Bandpass Filter**.

A bandpass filter is like a set of walls that only allow frequencies inside a specific range (the "band") to pass through. It operates on two concepts simultaneously:
1. **High-pass filter:** Let everything *higher* than X Hz pass through (killing ultra-slow sweat artifacts and slow breathing movements).
2. **Low-pass filter:** Let everything *lower* than Y Hz pass through (killing high-frequency muscle tension/EMG noise and radio interference).

In general EEG analysis, a standard bandpass filter is set to **1.0 Hz – 45.0 Hz**. This elegantly wipes out everything we don't care about, while safely preserving the Delta, Theta, Alpha, Beta, and Gamma brain rhythms.

## The Code
In `bandpass.py`, we simulate a terrifyingly noisy signal contaminated by slow sweat drift (0.1 Hz) and fast muscle tension (80 Hz), and use an elegant one-line `scipy.signal.butter` filter to save our precious 10Hz Alpha brainwave.

**Usage:**
```bash
python bandpass.py
```
