# Day 04: Cortex API & Virtual Setup

## Theoretical Summary
The Emotiv Launcher hosts an incredible software engine that can stream live EEG data straight from a headset into your local applications via WebSockets. Because we’re using the **Virtual Emotiv Insight**, we can get 5 channels of highly realistic, synthetic brainwaves for completely free!

The API process generally goes like this:
1. Initialize the WebSocket connection (`wss://localhost:6868`).
2. Request an access token using your Emotiv username/password (clientId / clientSecret).
3. Open a "Session" with the virtual headset.
4. "Subscribe" to the `eeg` data stream.

## The Code
In `cortex_stream.py`, we show the basic framework for capturing a live WebSocket data stream from the Virtual Insight once the session is active. It will wait and continuously pull down raw numbers representing the voltage changes on the 5 channels: AF3, T7, Pz, T8, AF4.

**Usage:**
```bash
pip install websockets
python cortex_stream.py
```
