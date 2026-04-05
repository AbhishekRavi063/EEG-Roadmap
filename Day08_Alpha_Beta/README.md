# Day 08: Alpha & Beta Rhythms

## Theoretical Summary
Now that we know how to use Fourier Transforms, we can isolate specific "Frequency Bands," also known as **Brain Rhythms.**

The two most common bands used in basic Brain-Computer Interfaces:
- **Alpha (8 – 12 Hz):** Your brain is awake, but completely relaxed and idling. When you close your eyes and stop focusing on a task, Alpha power spikes, especially over the Occipital and Parietal lobes.
- **Beta (12 – 30 Hz):** Your brain is intensely focused, problem-solving, reading, or stressed. The Alpha rhythms disappear (desynchronize) and are replaced by small, fast, active Beta waves in the Frontal lobes.

## The Code
In `alpha_beta.py`, we take a 4-second chunk of raw EEG data, calculate its Power Spectral Density (PSD - a more advanced FFT), and programmatically extract the total power level of the Alpha band vs the Beta band to see if the virtual user is "Relaxed" or "Focused."

**Usage:**
```bash
python alpha_beta.py
```
