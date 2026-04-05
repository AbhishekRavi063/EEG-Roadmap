# Day 19: Deep Learning (1D CNNs)

## Theoretical Summary
Classical ML (like KNN or SVM) requires an engineer to manually build a "Feature Extractor." You have to calculate the Alpha and Beta powers yourself and feed them to the model.

**Deep Learning** skips the feature extractor entirely. In an end-to-end Neural Network, you use a **Convolutional Neural Network (CNN)**. Rather than feeding it a tiny feature array of 10 numbers, you forcefully shove all 3,200 raw data points straight into the first layer of the network.

A CNN uses tiny mathematically moving windows called "Kernels" to scan horizontally across the brainwaves, figuring out its own features on the fly. In EEG, because data is just voltage moving over time, we use a **1D CNN** (as opposed to 2D CNNs used for images, or 3D CNNs used for video).

## The Code
In `cnn_eeg.py`, we construct the PyTorch architecture for a blazing-fast, lightweight 1D CNN tailored perfectly for the Emotiv Insight's 5 channels and 128Hz sampling rate. It scans the raw temporal data across all 5 spatial sensors independently!

**Usage:**
```bash
pip install torch
python cnn_eeg.py
```
