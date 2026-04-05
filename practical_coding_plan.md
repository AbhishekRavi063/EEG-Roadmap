# Practical Coding Plan: EEG & BCI with Virtual Emotiv Insight

This document provides a day-by-day practical coding plan aligned with your theoretical 10-day roadmap. Since you are using the **Emotiv Launcher** and the **Virtual Emotiv Insight** (which gives you 5 channels of raw data: AF3, T7, Pz, T8, AF4 for free), we will write practical Python code for each day. You can run these snippets entirely on your computer using libraries like `numpy`, `matplotlib`, `scipy`, and `mne`.

## Prerequisite: Emotiv Cortex API Connection
To get the actual data from your Virtual Emotiv Insight, you need to connect to the Emotiv Cortex API via WebSockets.
**Setup:** You will need Python and basic packages. `pip install numpy scipy matplotlib mne websockets`

```python
# Reference snippet for connecting to Cortex API
import asyncio
import websockets
import json

async def stream_virtual_insight():
    # Emotiv Cortex API runs locally on port 6868
    async with websockets.connect("wss://localhost:6868") as ws:
        # NOTE: You need to send authorize, createSession, and subscribe requests first.
        # Below represents the moment you start receiving data.
        while True:
            res = await ws.recv()
            data = json.loads(res)
            if 'eeg' in data:
                # data['eeg'] array format for Insight: [COUNTER, INTERPOLATED, AF3, T7, Pz, T8, AF4, ...]
                eeg_values = data['eeg'][2:7] # Extracting just the 5 Insight channels
                print("Insight Channels (AF3, T7, Pz, T8, AF4):", eeg_values)
```
*(For the following daily practicals, we will use `numpy` to generate simulated signals so your students can test the processing logic even when not connected to the API).*

---

## Day 1 – Absolute Beginner Foundations
**Objective:** Visualize why "synchronized" postsynaptic potentials are measurable (EEG) but random firing cancels out.
**Practical Code:** Simulate and plot random noise vs. synchronized sine waves.

```python
import numpy as np
import matplotlib.pyplot as plt

# Simulate 100 neurons firing randomly
time = np.linspace(0, 1, 500)
random_neurons = np.random.randn(100, 500)
desynchronized_eeg = np.sum(random_neurons, axis=0)

# Simulate 100 neurons firing in sync (e.g., matching rhythm)
sync_neurons = np.sin(2 * np.pi * 10 * time) + np.random.randn(100, 500) * 0.5
synchronized_eeg = np.sum(sync_neurons, axis=0)

plt.figure(figsize=(10, 4))
plt.subplot(1, 2, 1)
plt.plot(time, desynchronized_eeg)
plt.title("Desynchronized Neurons = Flat/Noisy EEG")

plt.subplot(1, 2, 2)
plt.plot(time, synchronized_eeg)
plt.title("Synchronized Neurons = Visible Waves")
plt.show()
```

---

## Day 2 – EEG History and Brain Anatomy
**Objective:** Familiarize with the 10-20 system and where the Emotiv Insight channels are located physically.
**Practical Code:** Plot the standard 10-20 layout and highlight the 5 Emotiv Insight channels (AF3, T7, Pz, T8, AF4).

```python
import mne

# Create a standard 10-20 montage
montage = mne.channels.make_standard_montage('standard_1020')
info = mne.create_info(ch_names=montage.ch_names, sfreq=128., ch_types='eeg')
info.set_montage(montage)

# Identify Emotiv Insight Channels
insight_channels = ['AF3', 'T7', 'Pz', 'T8', 'AF4']
fig = mne.viz.plot_montage(montage, show_names=True)
print("Look for the specific Insight channels scattered across frontal, temporal, and parietal lobes.")
```

---

## Day 3 – EEG Hardware and Sampling Theory
**Objective:** Understand the Nyquist theorem and ADC quantization.
**Practical Code:** Show what happens if you sample a 40 Hz brain wave too slowly (Aliasing).

```python
import numpy as np
import matplotlib.pyplot as plt

# Real "continuous" brain signal (40 Hz Beta/Gamma wave)
t_continuous = np.linspace(0, 0.1, 1000)
true_signal = np.sin(2 * np.pi * 40 * t_continuous)

# Good Sampling (Emotiv Insight runs at 128 Hz, > Nyquist rate of 80Hz)
t_good = np.arange(0, 0.1, 1/128)
good_sample = np.sin(2 * np.pi * 40 * t_good)

# Bad Sampling (30 Hz, < Nyquist rate, causes aliasing!)
t_bad = np.arange(0, 0.1, 1/30)
bad_sample = np.sin(2 * np.pi * 40 * t_bad)

plt.plot(t_continuous, true_signal, label='True 40Hz Wave', color='lightgray')
plt.plot(t_good, good_sample, 'o-', label='Sampled at 128 Hz (Good)')
plt.plot(t_bad, bad_sample, 'rx-', label='Sampled at 30 Hz (Aliased!)')
plt.legend()
plt.title("Sampling Theory & Aliasing")
plt.show()
```

---

*(Note: Day 4 was skipped in the theoretical roadmap text, moving directly to Day 5)*

## Day 5 – EEG Signals and Brain Rhythms
**Objective:** Extract Alpha, Beta, Theta, and Delta frequency bands using Power Spectral Density (PSD).
**Practical Code:** Apply Fourier Transform (Welch's method) to see frequency components.

```python
from scipy.signal import welch
import numpy as np
import matplotlib.pyplot as plt

# Simulate 10 seconds of EEG data at 128 Hz with dominant Alpha (10Hz) and Beta (20Hz)
fs = 128
time = np.linspace(0, 10, 10 * fs)
# Mock data: 10Hz sine + 20Hz sine + noise
mock_eeg = np.sin(2 * np.pi * 10 * time) + 0.5 * np.sin(2 * np.pi * 20 * time) + np.random.randn(len(time))

# Compute Power Spectral Density
frequencies, psd = welch(mock_eeg, fs, nperseg=256)

plt.plot(frequencies, psd)
plt.xlim(0, 40) # Only care about 0-40 Hz
plt.axvspan(8, 12, alpha=0.3, color='yellow', label='Alpha (8-12 Hz)')
plt.axvspan(12, 30, alpha=0.3, color='orange', label='Beta (12-30 Hz)')
plt.title("Power Spectral Density (PSD) of Mock EEG")
plt.xlabel("Frequency (Hz)")
plt.ylabel("Power")
plt.legend()
plt.show()
```

---

## Day 6 – EEG Preprocessing and Artifact Removal
**Objective:** Apply Bandpass and Notch filters to clean the signal before using it.
**Practical Code:** Filter out 50/60 Hz power-line noise and keep only 1-45 Hz brain signals.

```python
from scipy.signal import iirnotch, butter, filtfilt

# Create a noisy signal (true 10Hz signal + 50Hz powerline noise)
noisy_eeg = np.sin(2 * np.pi * 10 * time) + 2.0 * np.sin(2 * np.pi * 50 * time)

# 1. Notch Filter (Remove 50 Hz powerline noise)
b_notch, a_notch = iirnotch(w0=50.0, Q=30.0, fs=fs)
notched_eeg = filtfilt(b_notch, a_notch, noisy_eeg)

# 2. Bandpass Filter (Keep 1 Hz to 45 Hz)
b_band, a_band = butter(N=4, Wn=[1.0, 45.0], btype='bandpass', fs=fs)
cleaned_eeg = filtfilt(b_band, a_band, notched_eeg)

plt.plot(time[:200], noisy_eeg[:200], label="Raw Noisy Signal (has 50Hz)")
plt.plot(time[:200], cleaned_eeg[:200], label="Cleaned Signal (only 10Hz)", linewidth=2)
plt.legend()
plt.title("Preprocessing Pipeline")
plt.show()
```

---

## Day 7 – Epoching, ERP, and Spatial Filtering
**Objective:** Cut continuous EEG into "trials" (Epochs) when an event happens (e.g., user clicked a button).
**Practical Code:** Slicing an array based on timestamps.

```python
# Array of timestamps where an event occurred (in samples)
event_markers = [128, 512, 896] # e.g. at 1s, 4s, 7s
epoch_range = [-25, 128] # Take -200ms before event to +1000ms after (128 samples is 1s)

epochs = []
for marker in event_markers:
    start_idx = marker + epoch_range[0]
    end_idx = marker + epoch_range[1]
    # Slice the data to get the epoch
    single_epoch = cleaned_eeg[start_idx:end_idx]
    epochs.append(single_epoch)

# Average all trials to get the Event-Related Potential (ERP)
erp = np.mean(epochs, axis=0)

plt.plot(np.linspace(-0.2, 1.0, len(erp)), erp)
plt.title("Event-Related Potential (ERP) - Averaged across trials")
plt.axvline(0, color='r', linestyle='--', label='Stimulus Onset')
plt.xlabel("Time (s)")
plt.legend()
plt.show()
```

---

## Day 8 – Feature Extraction and Classical ML
**Objective:** Extract features (Band Power) and classify using a classical algorithm (SVM).
**Practical Code:** Create a simple dataset and train a model.

```python
from sklearn.svm import SVC
from sklearn.model_selection import train_test_split
from sklearn.metrics import accuracy_score

# Imagine we have 100 trials. 50 Relaxing (Class 0), 50 Focusing (Class 1)
# Feature 1: Alpha Power, Feature 2: Beta Power
# Relaxing: High Alpha, Low Beta
relaxing_features = np.random.normal(loc=[10, 2], scale=1, size=(50, 2)) 
# Focusing: Low Alpha, High Beta
focusing_features = np.random.normal(loc=[3, 8], scale=1, size=(50, 2))

X = np.vstack([relaxing_features, focusing_features])
y = np.array([0]*50 + [1]*50) # Labels

X_train, X_test, y_train, y_test = train_test_split(X, y, test_size=0.2)
model = SVC(kernel='linear')
model.fit(X_train, y_train)

predictions = model.predict(X_test)
print(f"Classification Accuracy: {accuracy_score(y_test, predictions) * 100}%")
```

---

## Day 9 – BCI Paradigms and Deep Learning
**Objective:** Write the architecture for a simple Deep Learning EEG model (1D CNN).
**Practical Code:** Using PyTorch to build a generic deep learning model for EEG data.

```python
import torch
import torch.nn as nn

class SimpleEEGNet(nn.Module):
    def __init__(self, n_channels=5, n_classes=2):
        super(SimpleEEGNet, self).__init__()
        # 1D Convolution over time for the 5 Emotiv Insight channels
        self.conv1 = nn.Conv1d(in_channels=n_channels, out_channels=16, kernel_size=64)
        self.relu = nn.ReLU()
        self.pool = nn.MaxPool1d(kernel_size=4)
        self.fc = nn.Linear(16 * 15, n_classes) # Example placeholder size

    def forward(self, x):
        # x input shape should be (Batch Size, Channels, Time Samples)
        x = self.pool(self.relu(self.conv1(x)))
        x = torch.flatten(x, 1)
        x = self.fc(x)
        return x

model = SimpleEEGNet()
print("Initialized simple PyTorch CNN architecture for EEG.")
```

---

## Day 10 – Evaluation, Real-Time Systems, and Ethics
**Objective:** Evaluate an online real-time system appropriately using advanced metrics.
**Practical Code:** Calculate F1-Score and Cohen's Kappa, which are better than pure memory for unbalanced classes.

```python
from sklearn.metrics import f1_score, cohen_kappa_score, confusion_matrix

# Mock true labels vs what our real-time system predicted
y_true =     [0, 1, 1, 0, 0, 1, 0, 1, 1, 0]
y_predicted = [0, 1, 0, 0, 0, 1, 1, 1, 1, 0]

print("Confusion Matrix:\n", confusion_matrix(y_true, y_predicted))
print("F1-Score:", f1_score(y_true, y_predicted))
print("Cohen's Kappa (Accounts for chance):", cohen_kappa_score(y_true, y_predicted))
```
