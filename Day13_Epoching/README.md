# Day 13: Epoching Data (Time Slices)

## Theoretical Summary
We now know how to extract brain rhythms from a continuous data stream, but how do we connect those rhythms to specific actions in the real world?

Imagine an experiment: you sit a user in front of a computer, and randomly flash a picture of a cat on the screen 50 times over an hour. You have 60 straight minutes of EEG recording. How do you find the brain's reaction to the cat?

To solve this, BCI systems use **Event Markers** (also known as Triggers). Every time the cat appears, the computer sends a silent digital timestamp ("Marker #1") into the EEG data stream.

**Epoching** is the process of writing code that searches the entire 1-hour recording for the word "Marker #1", and then literally chops out a tiny slice of data right around that exact millisecond (usually starting 0.2 seconds *before* the cat appeared, and stopping 0.8 seconds *after* it appeared). 

## The Code
In `epoching.py`, we construct a 2-minute dataset, scatter 3 fake "flash" timestamps irregularly through time, and write a simple slicing function to chop out those 3 distinct 1-second Epochs.

**Usage:**
```bash
python epoching.py
```
