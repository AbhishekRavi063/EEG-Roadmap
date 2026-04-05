# Day 09: Delta, Theta, & Gamma Rhythms

## Theoretical Summary
Beyond just Focus and Relaxation, the brain operates across the entire frequency spectrum:
- **Delta (0.5 – 4 Hz):** The slowest, most monolithic waves. Completely dominant during deep, dreamless slow-wave sleep. If you see high Delta while the subject is awake, it usually means extreme fatigue (or an artifact like eye-rolling).
- **Theta (4 – 8 Hz):** Appears during drowsiness, deep meditation. Crucially, in the Frontal lobe, Theta actually *increases* when doing intense working-memory tasks or math problems.
- **Gamma (30+ Hz):** Extremely fast, tiny oscillations. They represent higher-level cognitive processing, like piecing together complex visual puzzles, attention, and sensory integration. However, they are terribly hard to record because muscle tension (EMG) operates in the identical high-frequency range, contaminating the signal.

## The Code
In `full_bands.py`, we will write a generic Python function `get_band_power()` that you can reuse in future projects to extract any of the 5 biological brain rhythms from your Emotiv Insight cortex streams!

**Usage:**
```bash
python full_bands.py
```
