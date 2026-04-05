@echo off
echo ====================================================
echo   EMOTIV BCI COURSE - Interactive Runner
echo ====================================================
echo Press "Enter" to run each day's Python script.
echo Close the graph window when you are done to continue.
echo.

echo --- Day 01: Neurons and Synchronization ---
pause
python Day01_Neurons_Sync\simulate_sync.py

echo.
echo --- Day 02: History of Alpha Waves ---
pause
python Day02_History_Alpha\simulate_alpha.py

echo.
echo --- Day 03: The 10-20 Anatomy ---
pause
python Day03_Emotiv_1020\plot_channels.py

echo.
echo --- Day 04: Cortex API Setup ---
echo (Note: We skip Day 04 in this automated runner because it runs forever waiting for the headset!)
echo To test Day 04, open a separate terminal and run: python Day04_Cortex_API\cortex_stream.py
pause

echo.
echo --- Day 05: Signal vs. Noise ---
pause
python Day05_Signal_Noise\visualize_raw.py

echo.
echo --- Day 06: Sampling and Aliasing ---
pause
python Day06_Sampling_Aliasing\aliasing_demo.py

echo.
echo --- Day 07: The Fourier Transform ---
pause
python Day07_Fourier_Transform\fft_basics.py

echo.
echo --- Day 08: Alpha and Beta Rhythms ---
pause
python Day08_Alpha_Beta\alpha_beta.py

echo.
echo --- Day 09: Delta, Theta, Gamma ---
pause
python Day09_Delta_Theta_Gamma\full_bands.py

echo.
echo --- Day 10: Powerline Noise (Notch Filter) ---
pause
python Day10_Powerline_Noise\notch_filter.py

echo.
echo --- Day 11: Biological Noise (Artifacts) ---
pause
python Day11_Biological_Noise\eog_artifact.py

echo.
echo --- Day 12: Generic Bandpass Filtering ---
pause
python Day12_Bandpass_Filter\bandpass.py

echo.
echo --- Day 13: Epoching Data ---
pause
python Day13_Epoching\epoching.py

echo.
echo --- Day 14: Event-Related Potentials (ERPs) ---
pause
python Day14_ERP\erp.py

echo.
echo --- Day 15: Spatial Topoplots ---
pause
python Day15_Topoplots\topoplot.py

echo.
echo --- Day 16: Feature Extraction ---
pause
python Day16_Feature_Extraction\feature_extraction.py

echo.
echo --- Day 17: Simple ML (KNN Classifier) ---
pause
python Day17_Simple_ML\knn_classifier.py

echo.
echo --- Day 18: Support Vector Machines (SVM) ---
pause
python Day18_SVM\svm_pipeline.py

echo.
echo --- Day 19: Deep Learning (1D CNN) ---
pause
python Day19_Deep_Learning\cnn_eeg.py

echo.
echo --- Day 20: Real-time Evaluation ---
pause
python Day20_Realtime_Evaluation\metrics.py

echo.
echo ====================================================
echo   COURSE COMPLETE!
echo ====================================================
pause
