# Day 07: The Fourier Transform

## Theoretical Summary
When you look at a raw EEG waveform on a graph, the horizontal axis is "Time" and the vertical axis is "Voltage". This is called the **Time-Domain Representation.**

The time domain is excellent for seeing *when* something happened, but it makes it nearly impossible to see *how many frequencies* are mixed into the wave. 

To solve this, analyzing EEG data requires bringing signals from the **Time-Domain** into the **Frequency-Domain** using a mathematical tool called a **Fourier Transform (FFT).**
A Fourier Transform essentially does one thing: it takes a complex squiggly line and breaks it apart into its simplest, pure sine waves, telling us how much power (energy) exists at each individual frequency.

## The Code
In `fft_basics.py`, we construct a weirdly shaped time-domain signal by combining three waves (2 Hz, 10 Hz, and 20 Hz). Then, we use SciPy’s `fft` function to magically separate them out, proving which frequencies are hiding inside!

**Usage:**
```bash
pip install scipy
python fft_basics.py
```
