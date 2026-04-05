import numpy as np
from scipy.signal import iirnotch, butter, lfilter, sosfilt, filtfilt

class EEGFilterPipeline:
    def __init__(self, sampling_rate: float=128, notch_freq: float=50.0):
        self.fs = sampling_rate
        self.nyq = 0.5 * sampling_rate
        
        # Configure Notch Filter (Removes powerline noise)
        self.b_notch, self.a_notch = iirnotch(notch_freq, 30.0, self.fs)
            
        # Default Bandpass (1.0 - 45.0 Hz)
        self.b_band, self.a_band = butter(4, [1.0, 45.0], btype='bandpass', fs=self.fs)
        
        self.notch_enabled = True

    def update_bandpass(self, low: float, high: float):
        """Update bandpass filter coefficients on the fly."""
        # Ensure values are within Nyquist limits and logically correct
        low = max(0.1, min(low, self.nyq - 1.0))
        high = max(low + 1.0, min(high, self.nyq - 0.5))
        
        # Re-calc coefficients
        self.b_band, self.a_band = butter(4, [low, high], btype='bandpass', fs=self.fs)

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
