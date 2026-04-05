# Day 15: Spatial Topoplots

## Theoretical Summary
We have analyzed the Time Domain (when things happen) and the Frequency Domain (what speeds they happen at). 

But in EEG, we also care about the **Spatial Domain**: *where* in the brain did it happen? Did the Alpha wave come from the back of the head (Occipital, vision idling) or the top of the head (Central, motor idling)?

Because human brains are mostly generic shapes, we can take the readings from our 5 electrodes (AF3, T7, Pz, T8, AF4), pin them to their known 10-20 locations on a 2D circle, and mathematically interpolate the blank spaces between them. This creates a beautifully colored "Heatmap" of the top of the head showing active brain regions, formally known as a **Topographical Plot (Topoplot)**.

## The Code
In `topoplot.py`, we supply mock power readings for the 5 Emotiv Insight channels and use MNE to generate a standard spatial heat map. *E.g., if we tell it Pz is highly active, it will turn the back/mid of the head bright red.*

**Usage:**
```bash
python topoplot.py
```
