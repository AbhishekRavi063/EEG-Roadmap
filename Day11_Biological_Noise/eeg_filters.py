import numpy as np
from scipy.signal import iirnotch, butter, lfilter, sosfilt, filtfilt

class EEGFilterPipeline:
    def __init__(self, sampling_rate: float=128, notch_freq: float=50.0):
        self.fs = sampling_rate
        self.nyq = 0.5 * sampling_rate
        
        # Configure Notch Filter (Removes powerline noise)
        self.b_notch, self.a_notch = iirnotch(notch_freq, 30.0, self.fs)
            
        # Configure Bandpass (Day 10 Extension to 63Hz to allow 50Hz noise to show clearly!)
        self.b_band, self.a_band = butter(4, [1.0, 63.0], btype='bandpass', fs=self.fs)
        
        self.notch_enabled = True

    def process(self, data: np.ndarray) -> np.ndarray:
        if data.shape[-1] < 15:
            return data
            
        filtered_data = np.copy(data)
        
        # Mean-centering (Remove DC offset)
        filtered_data = filtered_data - np.mean(filtered_data, axis=-1, keepdims=True)
        
        # 1. Apply Notch Filter if Toggle is Enabled
        if getattr(self, 'notch_enabled', True):
            filtered_data = filtfilt(self.b_notch, self.a_notch, filtered_data, axis=-1)
            
        # 2. Apply Bandpass Filter
        filtered_data = filtfilt(self.b_band, self.a_band, filtered_data, axis=-1)
            
        return filtered_data
