"""
Emotiv Real-Time EEG Visualization
Day 10: Powerline Noise
"""

import json
import os
import threading
import ssl
from collections import deque
from typing import List, Optional, Dict, Any

from dotenv import load_dotenv
load_dotenv(os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '.env'))

import numpy as np
import websocket
import pyqtgraph as pg
from pyqtgraph.Qt import QtCore, QtWidgets

CORTEX_URL = "wss://localhost:6868"
CLIENT_ID = os.getenv("CORTEX_CLIENT_ID", "")
CLIENT_SECRET = os.getenv("CORTEX_CLIENT_SECRET", "")
USE_ROOT_CA = True
ROOT_CA_PATH = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'rootCA.pem')

CHANNEL_NAMES = ["AF3", "T7", "Pz", "T8", "AF4"]
CHANNEL_START_INDEX = 2
CHANNEL_COUNT = len(CHANNEL_NAMES)
SECONDS_VISIBLE = 10  # DAY 10 REQUEST: SLOWED DOWN BY EXPANDING X-AXIS
UI_FPS = 30
SAMPLING_RATE_FALLBACK = 128
CHANNEL_OFFSET = 200.0

_global_timer = QtCore.QElapsedTimer()
_global_timer.start()
def get_time_monotonic(): return _global_timer.nsecsElapsed() / 1e9
def sleep_ms(ms): QtCore.QThread.msleep(ms)

class CortexSocketClient:
    def __init__(self, ws):
        self._ws = ws
        self._current_request_id = 1
        self._id_lock = threading.Lock()
        self._response_lock = threading.Lock()
        self._responses_by_id = {}
        self._warning_lock = threading.Lock()
        self._warnings = deque()
        self._stream_lock = threading.Lock()
        self._eeg_messages = deque()
        self._stop_requested = False
        self._listener_thread = threading.Thread(target=self._listen, daemon=True)
        self._listener_thread.start()

    def close(self):
        self._stop_requested = True
        try: self._ws.close()
        except: pass

    def send_request(self, method, params=None, request_id=None):
        if request_id is None:
            with self._id_lock:
                request_id = self._current_request_id
                self._current_request_id += 1
        payload = {"jsonrpc": "2.0", "id": request_id, "method": method}
        if params: payload["params"] = params
        self._ws.send(json.dumps(payload))
        return request_id

    def wait_for_response(self, request_id, timeout=30):
        deadline = get_time_monotonic() + timeout
        while get_time_monotonic() < deadline:
            with self._response_lock:
                if request_id in self._responses_by_id:
                    msg = self._responses_by_id.pop(request_id)
                    if "error" in msg: raise RuntimeError(msg["error"])
                    return msg.get("result")
            sleep_ms(10)
        raise TimeoutError()

    def wait_for_warning(self, code, timeout=30):
        deadline = get_time_monotonic() + timeout
        while get_time_monotonic() < deadline:
            with self._warning_lock:
                for w in list(self._warnings):
                    if w.get("code") == code:
                        self._warnings.remove(w)
                        return w
            sleep_ms(10)
        raise TimeoutError()

    def extract_eeg_messages(self, max_msg=2000):
        msgs = []
        with self._stream_lock:
            while self._eeg_messages and len(msgs) < max_msg:
                msgs.append(self._eeg_messages.popleft())
        return msgs

    def _listen(self):
        while not self._stop_requested:
            try:
                raw = self._ws.recv()
                if not raw: continue
                msg = json.loads(raw)
            except: break
            if "id" in msg and ("result" in msg or "error" in msg):
                with self._response_lock: self._responses_by_id[msg["id"]] = msg
            elif "warning" in msg:
                with self._warning_lock: self._warnings.append(msg["warning"])
            elif "eeg" in msg:
                with self._stream_lock: self._eeg_messages.append(msg)

class CortexSessionManager(threading.Thread):
    def __init__(self, shared_state):
        super().__init__(daemon=True)
        self.shared_state = shared_state
        self.stop_requested = False
        self.cortex_client = None
        self.auth_token = None
        self.session_id = None

    def run(self):
        try:
            ssl_opt = {"cert_reqs": ssl.CERT_REQUIRED, "ca_certs": ROOT_CA_PATH} if USE_ROOT_CA else {"cert_reqs": ssl.CERT_NONE}
            ws = websocket.create_connection(CORTEX_URL, sslopt=ssl_opt, timeout=30)
            self.cortex_client = CortexSocketClient(ws)
            
            # Request Access
            req = self.cortex_client.send_request("requestAccess", {"clientId": CLIENT_ID, "clientSecret": CLIENT_SECRET})
            self.cortex_client.wait_for_response(req)
            
            # Authorize
            req = self.cortex_client.send_request("authorize", {"clientId": CLIENT_ID, "clientSecret": CLIENT_SECRET})
            self.auth_token = self.cortex_client.wait_for_response(req).get("cortexToken")
            
            # Headset Connect
            req = self.cortex_client.send_request("controlDevice", {"command": "refresh"})
            self.cortex_client.wait_for_response(req)
            self.cortex_client.wait_for_warning(142, 60)
            
            req = self.cortex_client.send_request("queryHeadsets", {})
            headsets = self.cortex_client.wait_for_response(req)
            hw = headsets[0]
            if hw.get("status") != "connected":
                req = self.cortex_client.send_request("controlDevice", {"command": "connect", "headset": hw.get("id")})
                self.cortex_client.wait_for_response(req)
                self.cortex_client.wait_for_warning(104, 60)
                
            # Create Session
            req = self.cortex_client.send_request("createSession", {"cortexToken": self.auth_token, "headset": hw.get("id"), "status": "active"})
            self.session_id = self.cortex_client.wait_for_response(req).get("id")
            
            # Subscribe
            req = self.cortex_client.send_request("subscribe", {"cortexToken": self.auth_token, "session": self.session_id, "streams": ["eeg"]})
            self.cortex_client.wait_for_response(req)
            
            with self.shared_state["lock"]:
                self.shared_state["cortex_client"] = self.cortex_client
                self.shared_state["ready"] = True
                
            while not self.stop_requested:
                sleep_ms(50)
        except Exception as e:
            with self.shared_state["lock"]: self.shared_state["error"] = str(e)
        finally:
            if self.auth_token and self.session_id and self.cortex_client:
                req = self.cortex_client.send_request("updateSession", {"cortexToken": self.auth_token, "session": self.session_id, "status": "close"})
                try: self.cortex_client.wait_for_response(req, 10)
                except: pass
            if self.cortex_client: self.cortex_client.close()

def extract_channels(msg):
    if not isinstance(msg, dict): return None
    eeg = msg.get("eeg")
    if not isinstance(eeg, list): return None
    if len(eeg) < CHANNEL_START_INDEX + CHANNEL_COUNT: return None
    return [float(x) for x in eeg[CHANNEL_START_INDEX:CHANNEL_START_INDEX+CHANNEL_COUNT]]

class RealtimeEEGPlotter:
    def __init__(self):
        from eeg_filters import EEGFilterPipeline
        self.filter_pipeline = EEGFilterPipeline()
        self.shared_state = {"lock": threading.Lock(), "ready": False, "error": None, "cortex_client": None}
        self.session_manager = CortexSessionManager(self.shared_state)
        self.session_manager.start()
        self.setup_ui()
        self.setup_timer()

    def setup_ui(self):
        self.app = QtWidgets.QApplication.instance()
        if self.app is None: self.app = QtWidgets.QApplication([])
        self.main_widget = QtWidgets.QWidget()
        self.layout = QtWidgets.QVBoxLayout(self.main_widget)
        self.main_widget.setWindowTitle("Day 10: Toggle Powerline Noise (Slower Stream)")
        self.main_widget.resize(1200, 800)
        
        self.notch_status = False   # Start DISABLED so students see the noise immediately!
        self.filter_pipeline.notch_enabled = False
        self.toggle_btn = QtWidgets.QPushButton("⚡ NOTCH FILTER IS OFF — 50Hz Grid Noise is visible in PSD! Click to enable filter. ⚡")
        self.toggle_btn.setStyleSheet("font-size: 14pt; font-weight: bold; background-color: #aa1111; color: white; padding: 10px;")
        self.toggle_btn.clicked.connect(self.toggle_notch)
        self.layout.addWidget(self.toggle_btn)
        
        self.window = pg.GraphicsLayoutWidget()
        self.layout.addWidget(self.window)
        
        self.status_label = pg.LabelItem(justify="left")
        self.window.addItem(self.status_label, row=0, col=0)
        
        self.plot_area = self.window.addPlot(row=1, col=0)
        self.plot_area.setLabel("left", "EEG (raw units)")
        self.plot_area.setLabel("bottom", f"Samples ({SECONDS_VISIBLE}s visible)")
        self.plot_area.showGrid(x=True, y=True)
        self.plot_area.addLegend()
        
        self.psd_plot = self.window.addPlot(row=2, col=0)
        self.psd_plot.setLabel("left", "Log Power Density")
        self.psd_plot.setLabel("bottom", "Frequency (Hz)")
        self.psd_plot.showGrid(x=True, y=True, alpha=0.3)
        self.psd_plot.setXRange(0, 64, padding=0)
        self.psd_plot.addLegend()
        
        self.feature_label = pg.LabelItem(justify="center")
        self.window.addItem(self.feature_label, row=3, col=0)
        
        self.curves = []
        self.psd_curves = []
        self.data_buffer = None
        self.visible_samples = int(SECONDS_VISIBLE * SAMPLING_RATE_FALLBACK)
        self.total_packets = 0
        self.sample_counter = 0  # Used to generate continuous 50Hz sine wave

    def toggle_notch(self):
        self.notch_status = not self.notch_status
        self.filter_pipeline.notch_enabled = self.notch_status
        if self.notch_status:
            self.toggle_btn.setText("🛑 TURN OFF NOTCH FILTER (Show 50Hz/60Hz Electrical Grid Noise) 🛑")
            self.toggle_btn.setStyleSheet("font-size: 14pt; font-weight: bold; background-color: #55aa55; color: white; padding: 10px;")
        else:
            self.toggle_btn.setText("⚡ NOTCH FILTER DISABLED! (Notice the huge spike in the PSD Graph!) ⚡")
            self.toggle_btn.setStyleSheet("font-size: 14pt; font-weight: bold; background-color: #aa1111; color: white; padding: 10px;")

    def setup_timer(self):
        self.timer = QtCore.QTimer()
        self.timer.timeout.connect(self.update_plot)
        self.timer.start(int(1000/UI_FPS))
        self.app.aboutToQuit.connect(lambda: setattr(self.session_manager, 'stop_requested', True))

    def update_plot(self):
        with self.shared_state["lock"]:
            if self.shared_state["error"]:
                self.status_label.setText(f"Error: {self.shared_state['error']}")
                return
            if not self.shared_state["ready"]:
                self.status_label.setText("Connecting...")
                return
            client = self.shared_state["cortex_client"]
            
        raw = client.extract_eeg_messages(500)
        if not raw: return
        self.total_packets += len(raw)
        
        rows = [extract_channels(m) for m in raw if extract_channels(m)]
        if not rows: return
        
        if self.data_buffer is None:
            self.data_buffer = np.zeros((CHANNEL_COUNT, self.visible_samples), dtype=np.float32)
            colors = ['#00FFFF', '#FF00FF', '#FFFF00', '#00FF00', '#FF8000']
            for i, name in enumerate(CHANNEL_NAMES):
                pen = pg.mkPen(color=colors[i], width=1.5)
                self.curves.append(self.plot_area.plot(name=name, pen=pen))
                self.psd_curves.append(self.psd_plot.plot(name=name, pen=pen))
        
        block = np.asarray(rows, dtype=np.float32).T
        n = block.shape[1]
        
        # ============================================================
        # DAY 10: INJECT ARTIFICIAL 50Hz POWERLINE NOISE
        # This simulates what a real headset picks up from electrical
        # walls, power sockets, and lights in the room.
        # Amplitude of 300 µV makes it clearly visible in PSD.
        # ============================================================
        NOISE_AMPLITUDE = 8.0  # microvolts - subtle in waveform but clearly visible as a spike in PSD
        t = np.arange(self.sample_counter, self.sample_counter + n) / SAMPLING_RATE_FALLBACK
        noise_50hz = (NOISE_AMPLITUDE * np.sin(2 * np.pi * 50 * t)).astype(np.float32)
        # Add the noise to ALL channels to simulate realistic grid interference
        block = block + noise_50hz[np.newaxis, :]
        self.sample_counter += n
        
        if n >= self.visible_samples:
            self.data_buffer[:] = block[:, -self.visible_samples:]
        else:
            self.data_buffer[:, :-n] = self.data_buffer[:, n:]
            self.data_buffer[:, -n:] = block
            
        filt = self.filter_pipeline.process(self.data_buffer)
        for i, c in enumerate(self.curves): c.setData(filt[i] + i * CHANNEL_OFFSET)
        
        from scipy.signal import welch
        if self.data_buffer.shape[1] > 128:
            nperseg = min(filt.shape[1], 256)
            freqs, psd = welch(filt, 128, nperseg=nperseg, axis=1)
            for i, c in enumerate(self.psd_curves):
                c.setData(x=freqs, y=np.log10(psd[i] + 1e-10))
                
            delta = np.where((freqs>=1)&(freqs<=4))[0]
            theta = np.where((freqs>=4)&(freqs<=8))[0]
            alpha = np.where((freqs>=8)&(freqs<=12))[0]
            beta  = np.where((freqs>=12)&(freqs<=30))[0]
            gamma = np.where((freqs>=30)&(freqs<=45))[0]
            
            front = [0, 4]
            d = np.mean([np.trapz(psd[ch][delta], freqs[delta]) for ch in front]) if len(delta)else 0
            t = np.mean([np.trapz(psd[ch][theta], freqs[theta]) for ch in front]) if len(theta)else 0
            a = np.mean([np.trapz(psd[ch][alpha], freqs[alpha]) for ch in front]) if len(alpha)else 0
            b = np.mean([np.trapz(psd[ch][beta], freqs[beta]) for ch in front]) if len(beta)else 0
            g = np.mean([np.trapz(psd[ch][gamma], freqs[gamma]) for ch in front]) if len(gamma)else 0
            
            self.feature_label.setText(
                f"<div style='text-align:center; padding:10px; font-weight:bold;'>"
                f"   <div style='font-size:14pt; color:white;'>Live Spectral Bands (Frontal µV²)</div>"
                f"   <div><span style='color:#ff9999;'>Delta: {d:.1f}</span> | <span style='color:#ffcc99;'>Theta: {t:.1f}</span> | <span style='color:#ffff99;'>Alpha: {a:.1f}</span></div>"
                f"   <div style='margin-top:5px;'><span style='color:#ccffcc;'>Beta: {b:.1f}</span> | <span style='color:#99ccff;'>Gamma: {g:.1f}</span></div>"
                f"</div>"
            )

    def run(self):
        self.main_widget.show()
        if hasattr(QtWidgets.QApplication, "exec"): self.app.exec()
        else: self.app.exec_()

if __name__ == "__main__":
    plotter = RealtimeEEGPlotter()
    plotter.run()
