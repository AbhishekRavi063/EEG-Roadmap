# Day 06: Sampling & Aliasing (The Nyquist Theorem)

## Theoretical Summary
Analog-to-Digital Conversion (ADC) is required to take the continuous electrical voltage on the scalp and turn it into numbered steps that your computer can read.

The **Sampling Rate** dictates how many times per second the computer takes a snapshot of the voltage. The Emotiv Insight has a sampling rate of **128 Hz** (it measures 128 times per second).

**The Nyquist Theorem** is the key rule of sampling:
> To accurately capture a frequency without distorting it, you must sample at a rate that is at least *twice* the speed of that frequency.

So, at 128 Hz, the absolute maximum brain frequency we can accurately measure is `128 / 2 = 64 Hz`.

**What is Aliasing?**
If a brainwave occurs at 90 Hz, but our sampling rate is only 128 Hz, the ADC takes snapshots too slowly. When you connect the dots, the wave looks like it's travelling much slower than it actually is, creating a "fake" ghost signal called an Alias. 

## The Code
In `aliasing_demo.py`, we simulate a fast 40Hz Gamma wave, and intentionally sample it terribly (at 30Hz) to demonstrate how skipping frames mathematically generates a fake, slow wave that was never actually present in the data!

**Usage:**
```bash
python aliasing_demo.py
```
