# Day 05: Signal vs. Noise

## Theoretical Summary
If you look at the raw data streaming from the Cortex API, it just looks like chaos. Because sensors are incredibly delicate, they pick up thousands of tiny environmental voltage changes along with the brain signals. 

This causes raw EEG data to look like **noise**. 
However, hidden inside that noise is a predictable, patterned signal. 

Before we can do anything with BCI, our most critical theoretical requirement is learning the difference between:
- "Signal": Meaningful, structured EEG information created by synchronized neural networks.
- "Noise": Random fluctuations caused by power lines, cable movement, poor sensor contact, or the amplifier itself.

## The Code
In `visualize_raw.py`, we create a beautiful sine wave representing a pure brain state, but we bury it inside raw sensor noise. This gives you a taste of what your filtering pipelines in Module 3 will have to overcome.

**Usage:**
```bash
python visualize_raw.py
```
