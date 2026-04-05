# Day 03: The Emotiv 10-20 Anatomy

## Theoretical Summary
To ensure scientists around the world record from the exact same brain regions, the **International 10-20 System** was created.

The names of the sensors tell you where they are located:
- **F** = Frontal lobe (planning, decision making)
- **C** = Central region (motor cortex, movement)
- **T** = Temporal lobe (hearing, memory)
- **P** = Parietal lobe (sensory processing, spatial awareness)
- **O** = Occipital lobe (vision)
- Odd numbers (1, 3, 5) are on the **Left** hemisphere.
- Even numbers (2, 4, 6) are on the **Right** hemisphere.
- "z" means zero/midline.

The **Emotiv Insight** headset has 5 specific channels: `AF3`, `T7`, `Pz`, `T8`, and `AF4`.

## The Code
In `plot_channels.py`, we use the `mne` library (the gold-standard open-source EEG library in Python) to plot a 3D head model and highlight exactly where the Emotiv Insight's 5 sensors wrap around a user's head.

**Usage:**
```bash
pip install mne
python plot_channels.py
```
