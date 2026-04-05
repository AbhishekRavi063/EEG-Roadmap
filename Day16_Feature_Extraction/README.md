# Day 16: Automated Feature Extraction

## Theoretical Summary
We have arrived at the "Professional" Brain-Computer Interface module!

When transitioning from pure neuroscience (looking at graphs) to engineering (controlling a computer), we no longer care about drawing pretty plots. We need cold, hard numbers that can be fed into an AI model.

The Emotiv Insight streams 5 channels 128 times per second. In a 5-second trial, that is **3,200 data points**. That is too many for a classic Machine Learning model to make sense of quickly.

**Feature Extraction** is the process of compressing those 3,200 points into a small handful of highly potent numbers (Features). For example, rather than feeding the model all the raw voltage spikes, we run our Bandpass and PSD formulas from earlier to compute the exact power of Alpha and Beta rhythms for *each of the 5 channels*. 

By doing this, we instantly compress 3,200 useless dots into **10 incredibly powerful numbers**:
`[AF3_Alpha, AF3_Beta, T7_Alpha, T7_Beta, Pz_Alpha, Pz_Beta, T8_Alpha, T8_Beta, AF4_Alpha, AF4_Beta]`

Every single 5-second trial becomes one flat array of 10 numbers.

## The Code
In `feature_extraction.py`, we construct our first true "Preprocessing Pipeline": we take a gigantic matrix of raw 5-channel data, compress it, calculate the Alpha/Beta powers, and return a beautiful 1D flat array ready for Scikit-Learn!

**Usage:**
```bash
python feature_extraction.py
```
