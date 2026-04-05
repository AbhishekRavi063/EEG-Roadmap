# Day 10: Environmental Noise (Powerline Interference)

## Theoretical Summary
The world around you is constantly buzzing with electrical energy at a very specific frequency. The power cables in your walls, your computer monitor, and even the lights above you emit electromagnetic interference (EMI).

Depending on where you live in the world, this powerline noise operates at exactly **50 Hz** (Europe/Asia) or **60 Hz** (North America). Because the tiny EEG sensors on your scalp act like antennas, they pick up this massive 50/60 Hz noise, which completely buries any biological brain signal.

A **Notch filter** (also known as a band-stop filter) is a surgical mathematical tool that we use right at the beginning of our preprocessing pipeline. It behaves like a tiny scalpel: it slices out exactly the 50 Hz or 60 Hz frequency while leaving the rest of the EEG data completely untouched. 

## The Code
In `notch_filter.py`, we construct an EEG signal dominated by a gigantic 50 Hz hum. Then, we construct and apply an Infinite Impulse Response (IIR) notch filter using `scipy.signal` to cleanly remove the hum and reveal the brainwave underneath.

**Usage:**
```bash
python notch_filter.py
```
