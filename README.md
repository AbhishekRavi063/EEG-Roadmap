# 🧠 20-Day Brain-Computer Interface (BCI) Curriculum

Welcome to the **Complete Practical BCI Course**. This repository contains a professional-grade, 20-day journey from basic neural signal detection to real-time Brain-Computer Interfacing. 

Designed for use with the **Emotiv Insight** (5-channel) and the **Cortex API v2**.

---

## 🛠 1. Initial Setup & Credentials

Before running any module, you must set up your authentication credentials.

1.  **Register as a Developer**: Go to the [Emotiv Console](https://beid.emotivcloud.com/) and create a "Cortex App" to get your `Client ID` and `Client Secret`.
2.  **Create `.env` File**: Create a file named `.env` in the root of this project and paste your credentials:

```bash
CORTEX_CLIENT_ID="YOUR_ID_HERE"
CORTEX_CLIENT_SECRET="YOUR_SECRET_HERE"
```

3.  **Install Dependencies**:
```bash
pip install -r requirements.txt
```

---

## 💻 2. Running with a Virtual Device (Emulator)

If you don't have a physical headset yet, you can still run all 20 days!

1.  Open the **Emotiv App** on your desktop.
2.  Go to **Devices** and select the **"Virtual Headset"** (or Emulator).
3.  Ensure the Virtual Device is "Connected" before running the Python scripts.
4.  **Simulation Controls**: All dashboards include keyboard overrides to simulate "Focus" or "Calm" states:
    *   **Press 'F'**: Simulate Deep Focus (Push Right).
    *   **Press 'C'**: Simulate Deep Calm (Pull Left).
    *   **Press 'B'**: Simulate an Eye Blink artifact.
    *   **Press 'J'**: Simulate a Jaw Clench artifact.

---

## 📅 3. The 20-Day Curriculum

Every day is a standalone interactive dashboard. **Copy and paste the commands below** to launch each module.

| Day | Topic | Description | Run Command |
| :--- | :--- | :--- | :--- |
| **05** | **Signal & Noise** | Visualize raw EEG and identify 50Hz mains hum. | `python Day05_Signal_Noise/plot_day05_raw.py` |
| **06** | **The Filter Bridge** | Real-time Bandpass and Notch filtering (filtering noise). | `python Day06_Sampling_Aliasing/plot_day06_filtered.py` |
| **07** | **Fourier Transform** | Viewing the "Power Spectral Density" (PSD) graph. | `python Day07_Fourier_Transform/plot_day07_psd.py` |
| **08** | **Alpha & Beta** | The "History" of your primary brain bands. | `python Day08_Alpha_Beta/plot_day08_features.py` |
| **09** | **Full Band Spectrum** | Real-time Delta, Theta, Alpha, Beta, Gamma bars. | `python Day09_Delta_Theta_Gamma/plot_day09_bands.py` |
| **10** | **Powerline Notch** | Isolating and removing electrical interference. | `python Day10_Powerline_Noise/plot_day10_powerline.py` |
| **11** | **Biological Noise** | Detecting Muscle Tension (Jaw) and Eye Blinks. | `python Day11_Biological_Noise/plot_day11_artifacts.py` |
| **12** | **Design a Filter** | Interactive Bandpass Frequency selector. | `python Day12_Interactive_Bandpass/plot_day12_interactive.py` |
| **13** | **Epoching & Events** | Segmenting brain activity based on external events. | `python Day13_Epoching/plot_day13_epoch.py` |
| **14** | **ERP Averaging** | Viewing the "Event-Related Potential" (P300 Wave). | `python Day14_ERP/plot_day14_erp.py` |
| **15** | **Brain Weather Map** | Live Spatial Topoplots (2D Heatmaps). | `python Day15_Spatial_Topoplots/plot_day15_topoplot.py` |
| **16** | **Asymmetry Balance** | Measuring Hemispheric Lateralization (Left vs Right). | `python Day16_Asymmetry_Balance/plot_day16_asymmetry.py` |
| **17** | **Attention/Meditation** | Calculating the "Focus" and "Calm" Indices. | `python Day17_Attention_Meditation/plot_day17_focus.py` |
| **18** | **Auditory Bridge** | Turning your brainwaves into real-time sound. | `python Day18_Auditory_Biofeedback/plot_day18_biofeedback.py` |
| **19** | **The Research Hub** | A high-intensity Waterfall Spectrogram visualizer. | `python Day19_Research_Hub/plot_day19_research_hub.py` |
| **20** | **The Final BCI** | **The Mental Arena**: Mind-control a virtual object. | `python Day20_BCI_Final/plot_day20_bci_control.py` |

---

## 🎓 4. Completion & Next Steps

By Day 20, you have built a professional-grade BCI lab. 
- **Data Scientist**: Export saved ERP data to MNE-Python for deep analysis.
- **BCI Developer**: Use the Focus/Calm indices to drive VR games in Unity.
- **Neurohacker**: Experiment with real-time feedback to modulate your own states.

**Course Completed!** 🏆
