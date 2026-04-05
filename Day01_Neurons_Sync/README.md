# Day 01: Neurons & Synchronization

## Theoretical Summary
The brain operates using electrical impulses. While a single neuron's charge is incredibly small, our brains have billions of them. 

Electroencephalography (EEG) does not measure individual neurons. Instead, it measures **postsynaptic potentials**—slow electrical changes that happen when a neuron receives an incoming signal. 

For an EEG sensor on your scalp to pick up anything meaningful, thousands of neurons must fire **synchronously** (at the same time and in the same pattern). If they fire randomly, their microscopic electrical charges cancel each other out, resulting in a "flat" or "noisy" signal.

## The Code
In `simulate_sync.py`, we simulate 1,000 neurons. First, we let them fire completely at random. Then, we force them to follow a shared rhythm. You will see how synchronization creates the classic "waves" we look for in EEG!

**Usage:**
```bash
pip install numpy matplotlib
python simulate_sync.py
```
