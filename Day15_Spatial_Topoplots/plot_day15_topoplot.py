"""
Day 15: Spatial Topoplots (Mapping the Brain)
Move from 2D waves to 3D spatial mapping. Visualize WHERE the brain
activity is occurring on the scalp in real-time.
"""

import json
import os
import threading
import ssl
import time
from collections import deque
from typing import List, Optional, Dict, Any

from dotenv import load_dotenv
load_dotenv(os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '.env'))

import numpy as np
import pyqtgraph as pg
from pyqtgraph.Qt import QtCore, QtWidgets
import websocket

CORTEX_URL = "wss://localhost:6868"
CLIENT_ID = os.getenv("CORTEX_CLIENT_ID", "")
CLIENT_SECRET = os.getenv("CORTEX_CLIENT_SECRET", "")
USE_ROOT_CA = True
ROOT_CA_PATH = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'rootCA.pem')

CHANNEL_NAMES = ["AF3", "T7", "Pz", "T8", "AF4"]
CHANNEL_START_INDEX = 2
CHANNEL_COUNT = len(CHANNEL_NAMES)
SAMPLING_RATE_FALLBACK = 128
UI_FPS = 30
BLINK_THRESHOLD_UV = 120.0
JAW_CLENCH_GAMMA_THRESHOLD = 5.0
WARNING_DISPLAY_FRAMES = 45

# Normalized Coordinates for Top-down map (Head center = (0,0))
# -0.5 is left, +0.5 is right, 0.5 is front, -0.5 is back.
CH_COORDS = {
    "AF3": (-0.3, 0.45),   # Front-Left
    "AF4": (0.3, 0.45),    # Front-Right
    "T7":  (-0.55, 0.0),   # Left-Ear
    "T8":  (0.55, 0.0),    # Right-Ear
    "Pz":  (0.0, -0.45),   # Rear-Center
}

class CortexSocketClient:
    def __init__(self, ws):
        self._ws = ws
        self._req_id = 1
        self._resp_lock = threading.Lock()
        self._responses = {}
        self._stream_lock = threading.Lock()
        self._eeg_msgs = deque()
        self.latest_dev = None
        self._stop = False
        threading.Thread(target=self._listen, daemon=True).start()
    def close(self):
        self._stop = True
        try: self._ws.close()
        except: pass
    def send_request(self, method, params=None):
        rid = self._req_id
        self._req_id += 1
        payload = {"jsonrpc": "2.0", "id": rid, "method": method}
        if params: payload["params"] = params
        self._ws.send(json.dumps(payload))
        return rid
    def wait_for_response(self, rid, timeout=20):
        deadline = time.time() + timeout
        while time.time() < deadline:
            with self._resp_lock:
                if rid in self._responses:
                    msg = self._responses.pop(rid)
                    if "error" in msg: raise RuntimeError(msg["error"])
                    return msg.get("result")
            QtCore.QThread.msleep(10)
        raise TimeoutError()
    def get_eeg_messages(self, max_msg=500):
        msgs = []
        with self._stream_lock:
            while self._eeg_msgs and len(msgs) < max_msg:
                msgs.append(self._eeg_msgs.popleft())
        return msgs
    def _listen(self):
        while not self._stop:
            try:
                raw = self._ws.recv()
                if not raw: continue
                msg = json.loads(raw)
                if "id" in msg:
                    with self._resp_lock: self._responses[msg["id"]] = msg
                elif "eeg" in msg:
                    with self._stream_lock: self._eeg_msgs.append(msg)
                elif "dev" in msg:
                    with self._stream_lock: self.latest_dev = msg.get("dev")
            except: break

class CortexSessionManager(threading.Thread):
    def __init__(self, shared_state):
        super().__init__(daemon=True)
        self.shared_state = shared_state
        self.stop_requested = False
    def run(self):
        try:
            ssl_opt = {"cert_reqs": ssl.CERT_REQUIRED, "ca_certs": ROOT_CA_PATH} if USE_ROOT_CA else {"cert_reqs": ssl.CERT_NONE}
            ws = websocket.create_connection(CORTEX_URL, sslopt=ssl_opt, timeout=20)
            client = CortexSocketClient(ws)
            client.wait_for_response(client.send_request("requestAccess", {"clientId": CLIENT_ID, "clientSecret": CLIENT_SECRET}))
            token = client.wait_for_response(client.send_request("authorize", {"clientId": CLIENT_ID, "clientSecret": CLIENT_SECRET})).get("cortexToken")
            headsets = client.wait_for_response(client.send_request("queryHeadsets"))
            hw = headsets[0]
            sid = client.wait_for_response(client.send_request("createSession", {"cortexToken": token, "headset": hw.get("id"), "status": "active"})).get("id")
            client.send_request("subscribe", {"cortexToken": token, "session": sid, "streams": ["eeg", "dev"]})
            with self.shared_state["lock"]:
                self.shared_state["client"] = client
                self.shared_state["ready"] = True
            while not self.stop_requested: QtCore.QThread.msleep(100)
        except Exception as e:
            with self.shared_state["lock"]: self.shared_state["error"] = str(e)

def extract_channels(msg):
    try:
        eeg = msg.get("eeg", [])
        if len(eeg) >= CHANNEL_START_INDEX + CHANNEL_COUNT:
            return [float(x) for x in eeg[CHANNEL_START_INDEX:CHANNEL_START_INDEX+CHANNEL_COUNT]]
    except: pass
    return None

class TopoplotVisualizer:
    def __init__(self):
        from eeg_filters import EEGFilterPipeline
        self.filter_pipeline = EEGFilterPipeline()
        self.shared_state = {"lock": threading.Lock(), "ready": False, "error": None, "client": None}
        self.session_manager = CortexSessionManager(self.shared_state)
        self.session_manager.start()

        self.power_buffer = np.zeros((CHANNEL_COUNT, 1), dtype=np.float32)
        self.current_band = "ALPHA (8-13Hz)" # Default
        self.blink_warn_frames = 0
        self.jaw_warn_frames = 0
        self.inject_blink_frames = 0
        self.inject_jaw_frames = 0
        self.gamma_baseline = None
        self.smooth_powers = np.zeros(CHANNEL_COUNT) # Smoothing buffer
        self.setup_ui()
        self.setup_timer()

    def setup_ui(self):
        self.app = QtWidgets.QApplication.instance() or QtWidgets.QApplication([])
        self.main_widget = QtWidgets.QWidget()
        self.layout = QtWidgets.QVBoxLayout(self.main_widget)
        self.layout.setContentsMargins(5, 5, 5, 5)
        self.main_widget.setWindowTitle("Day 15: Spatial Distribution [Topoplots]")
        self.main_widget.resize(1000, 850)
        self.main_widget.setStyleSheet("background-color: #0b0b14;")

        # HEADER
        top_bar = QtWidgets.QHBoxLayout()
        title = QtWidgets.QLabel("DAY 15: BRAIN TOPOGRAPHY")
        title.setStyleSheet("color: #00d4ff; font-weight: bold; font-size: 11pt;")
        top_bar.addWidget(title, 1)
        
        self.status_label = QtWidgets.QLabel("READY")
        self.status_label.setStyleSheet("color: #777; font-family: Consolas;")
        top_bar.addWidget(self.status_label)

        self.cq_indicators = {}
        for ch in CHANNEL_NAMES:
            lbl = QtWidgets.QLabel(ch)
            lbl.setFixedSize(45, 18); lbl.setAlignment(QtCore.Qt.AlignCenter)
            lbl.setStyleSheet("background: #222; color: #555; border-radius: 3px; font-weight: bold; font-size: 8pt;")
            self.cq_indicators[ch] = lbl
            top_bar.addWidget(lbl)
        self.layout.addLayout(top_bar)

        # CONTROL DASH
        dash = QtWidgets.QFrame()
        dash.setStyleSheet("background: #16162a; border-radius: 8px; border: 1px solid #30475e; padding: 5px;")
        dash_layout = QtWidgets.QHBoxLayout(dash)
        
        line_lbl = QtWidgets.QLabel("Visualize Band:")
        line_lbl.setStyleSheet("color: #ffffff; font-weight: bold;")
        dash_layout.addWidget(line_lbl)
        
        self.band_select = QtWidgets.QComboBox()
        self.band_select.addItems(["ALPHA (8-13Hz)", "BETA (14-30Hz)", "GAMMA (30-45Hz)", "DELTA/THETA (1-7Hz)"])
        self.band_select.setMinimumWidth(180); self.band_select.setFixedHeight(30)
        self.band_select.setStyleSheet("background: #000; color: #fff; border: 1px solid #444;")
        self.band_select.currentTextChanged.connect(self.on_band_change)
        dash_layout.addWidget(self.band_select)
        
        dash_layout.addSpacing(40)
        
        legend = QtWidgets.QLabel("❄️ BLUE: LOW | 🔥 RED: HIGH")
        legend.setStyleSheet("color: #ffffff; font-weight: bold; background-color: #000000; padding: 4px; border-radius: 4px; border: 1px solid #555; font-size: 8pt;")
        dash_layout.addWidget(legend)
        
        dash_layout.addSpacing(20)

        # Simulation Buttons
        btn_blink = QtWidgets.QPushButton("👁 BLINK")
        btn_blink.setFixedSize(80, 30)
        btn_blink.setStyleSheet("background: #850; color: white; font-weight: bold; border-radius: 4px;")
        btn_blink.setCursor(QtCore.Qt.PointingHandCursor)
        btn_blink.clicked.connect(lambda: setattr(self, 'inject_blink_frames', 8))
        dash_layout.addWidget(btn_blink)

        btn_jaw = QtWidgets.QPushButton("😬 JAW")
        btn_jaw.setFixedSize(80, 30)
        btn_jaw.setStyleSheet("background: #800; color: white; font-weight: bold; border-radius: 4px;")
        btn_jaw.setCursor(QtCore.Qt.PointingHandCursor)
        btn_jaw.clicked.connect(lambda: setattr(self, 'inject_jaw_frames', 20))
        dash_layout.addWidget(btn_jaw)

        dash_layout.addStretch()
        instr = QtWidgets.QLabel("Select Band -> Close Eyes")
        instr.setStyleSheet("color: #00d4ff; font-style: italic; font-size: 8pt;")
        dash_layout.addWidget(instr)
        self.layout.addWidget(dash)

        # --- ARTIFACT WARNING PILL ---
        self.pill = QtWidgets.QLabel("Signal Clean ✅")
        self.pill.setAlignment(QtCore.Qt.AlignCenter)
        self.pill.setStyleSheet("background: #002200; color: #55ff55; font-weight: bold; font-size: 10pt; border-radius: 5px; padding: 4px;")
        self.pill.setFixedHeight(28)
        self.layout.addWidget(self.pill)

        # TOP PLOT (Continuous Timeline - Small)
        self.canvas = pg.GraphicsLayoutWidget()
        self.layout.addWidget(self.canvas)
        
        self.p_timeline = self.canvas.addPlot(row=0, col=0)
        self.p_timeline.setFixedHeight(150)
        self.p_timeline.setLabel("left", "Voltage")
        self.curves = [self.p_timeline.plot(pen=pg.mkPen('#0FF', width=0.8, alpha=150)) for _ in range(CHANNEL_COUNT)]

        # MAIN TOPOPLOT (Head Visualization)
        self.topo_plot = self.canvas.addPlot(row=1, col=0)
        self.topo_plot.setAspectLocked()
        self.topo_plot.hideAxis('left'); self.topo_plot.hideAxis('bottom')
        self.topo_plot.setRange(xRange=[-1, 1], yRange=[-1, 1])

        # Head Stylization (Circle + Nose)
        head_pen = pg.mkPen('#444', width=3)
        self.head_circle = QtWidgets.QGraphicsEllipseItem(-0.6, -0.6, 1.2, 1.2)
        self.head_circle.setPen(head_pen)
        self.topo_plot.addItem(self.head_circle)
        
        # Nose Triangle
        nose = pg.PlotDataItem(x=[-0.15, 0.0, 0.15], y=[0.6, 0.72, 0.6], pen=head_pen, connect='all')
        self.topo_plot.addItem(nose)

        # Electrode Markers
        self.electrode_items = {}
        for name, (x, y) in CH_COORDS.items():
            # Glowing Background
            glow = QtWidgets.QGraphicsEllipseItem(x-0.12, y-0.12, 0.24, 0.24)
            glow.setPen(pg.mkPen(None))
            glow.setBrush(pg.mkBrush('#000', alpha=50))
            self.topo_plot.addItem(glow)
            
            # Active Electrode
            item = QtWidgets.QGraphicsEllipseItem(x-0.08, y-0.08, 0.16, 0.16)
            item.setPen(pg.mkPen('#888', width=2))
            item.setBrush(pg.mkBrush('#222'))
            self.topo_plot.addItem(item)
            
            # Label
            lbl = pg.TextItem(name, color='#fff', anchor=(0.5, 0.5))
            lbl.setPos(x, y-0.2)
            self.topo_plot.addItem(lbl)
            
            self.electrode_items[name] = item

        self.data_buf = None
        self.total_packets = 0
        self.display_samples = 5 * SAMPLING_RATE_FALLBACK # Show 5 seconds instead of 1

    def on_band_change(self, text):
        self.current_band = text

    def setup_timer(self):
        self.timer = QtCore.QTimer()
        self.timer.timeout.connect(self.update_viz)
        self.timer.start(int(1000/UI_FPS))

    def update_viz(self):
        with self.shared_state["lock"]:
            sr, err, client = self.shared_state["ready"], self.shared_state["error"], self.shared_state["client"]
        if err: self.status_label.setText(f"ERR: {err}"); return
        if not sr: self.status_label.setText("CONNECTING..."); return
            
        raw = client.get_eeg_messages()
        if not raw: return
        self.total_packets += len(raw)
        self.status_label.setText(f"ONLINE | {self.total_packets:,} pkts")

        rows = [extract_channels(m) for m in raw if extract_channels(m)]
        if not rows: return
        
        v_s = int(5 * SAMPLING_RATE_FALLBACK) # 5 second buffer for display smoothing
        if self.data_buf is None: self.data_buf = np.zeros((CHANNEL_COUNT, v_s), dtype=np.float32)

        blk = np.asarray(rows, dtype=np.float32).T
        n = blk.shape[1]

        # --- SIMULATION INJECTION ---
        if self.inject_blink_frames > 0:
            # Sync pulse on Frontal channels (AF3=0, AF4=4)
            amp = 200.0 * np.sin(np.pi * (1.0 - self.inject_blink_frames/8.0))
            blk[[0, 4], -min(n, 12):] += amp
            self.inject_blink_frames -= 1
        if self.inject_jaw_frames > 0:
            # High-freq burst on all channels
            blk[:, -min(n, 12):] += np.random.randn(CHANNEL_COUNT, min(n, 12)) * 80.0
            self.inject_jaw_frames -= 1

        if n >= v_s: self.data_buf[:] = blk[:, -v_s:]
        else:
            self.data_buf[:, :-n] = self.data_buf[:, n:]
            self.data_buf[:, -n:] = blk

        # Update Timeline (Now 5 seconds wide)
        f_data = self.filter_pipeline.process(self.data_buf)
        for i, c in enumerate(self.curves): c.setData(f_data[i] + i*200)

        # --- FREQUENCY TOPOGRAPHY LOGIC ---
        from scipy.signal import welch
        if self.data_buf.shape[1] >= 128:
            fx, p = welch(f_data, SAMPLING_RATE_FALLBACK, nperseg=min(128, f_data.shape[1]), axis=1)
            
            # Select Frequency Bands
            if "ALPHA" in self.current_band: low, high = 8, 13
            elif "BETA" in self.current_band: low, high = 14, 30
            elif "GAMMA" in self.current_band: low, high = 30, 45
            else: low, high = 1, 7 # Delta/Theta
            
            band_idx = np.where((fx >= low) & (fx <= high))[0]
            if len(band_idx) > 0:
                # Integrate power in band
                powers = np.mean(p[:, band_idx], axis=1) # Mean uV^2 / Hz
                
                # Normalize for visualization (Empirical scaling)
                # Typical Alpha is 10-20 uV^2. We want a 0.0 to 1.0 range.
                norm = np.clip(powers / 18.0, 0, 1)
                
                # TEMPORAL SMOOTHING (Leaky Integrator)
                alpha_sm = 0.8 # 0.0 is instant, 1.0 is frozen. 0.8 is professional 'glow'.
                self.smooth_powers = alpha_sm * self.smooth_powers + (1.0 - alpha_sm) * norm

                for i, name in enumerate(CHANNEL_NAMES):
                    val = self.smooth_powers[i]
                    # Color Mapping: HSL(240=Blue at 0.0, 0=Red at 1.0)
                    hue = int(240 * (1.0 - val))
                    color = pg.QtGui.QColor.fromHsv(hue, 255, 200 + int(55*val))
                    self.electrode_items[name].setBrush(pg.mkBrush(color))
                    # Scale circle size slightly with power
                    size = 0.16 + (val * 0.08)
                    self.electrode_items[name].setRect(CH_COORDS[name][0]-size/2, CH_COORDS[name][1]-size/2, size, size)

            # --- ARTIFACT DETECTION (Day 15 Enhancement) ---
            # Eye Blink (Prefrontal AF3/AF4)
            peak = np.max(f_data[[0,4], -15:]) - np.min(f_data[[0,4], -15:])
            if peak > BLINK_THRESHOLD_UV: self.blink_warn_frames = WARNING_DISPLAY_FRAMES
            
            # Jaw Clench (High Gamma / EMG)
            g_f = np.where((fx >= 30) & (fx <= 45))[0]
            a_f = np.where((fx >= 8) & (fx <= 12))[0]
            if len(g_f) > 0 and len(a_f) > 0:
                gp = np.mean([np.trapz(p[i][g_f], fx[g_f]) for i in range(CHANNEL_COUNT)])
                ap = np.mean([np.trapz(p[i][a_f], fx[a_f]) for i in range(CHANNEL_COUNT)])
                if ap > 0:
                    ratio = gp / ap
                    if self.gamma_baseline is None: self.gamma_baseline = ratio
                    else:
                        self.gamma_baseline = 0.95 * self.gamma_baseline + 0.05 * ratio
                        if ratio > self.gamma_baseline * JAW_CLENCH_GAMMA_THRESHOLD:
                            self.jaw_warn_frames = WARNING_DISPLAY_FRAMES

            # Update Pill UI Overlay
            if self.blink_warn_frames > 0:
                self.pill.setText("⚠️ EYE BLINK DETECTED")
                self.pill.setStyleSheet("background: #aa5500; color: white; font-weight: bold; border-radius: 5px;")
                self.blink_warn_frames -= 1
            elif self.jaw_warn_frames > 0:
                self.pill.setText("⚠️ JAW CLENCH DETECTED")
                self.pill.setStyleSheet("background: #aa0000; color: white; font-weight: bold; border-radius: 5px;")
                self.jaw_warn_frames -= 1
            else:
                self.pill.setText("Signal Clean ✅")
                self.pill.setStyleSheet("background: #002200; color: #55ff55; font-weight: bold; border-radius: 5px;")

        # CQ Logic
        try:
            if hasattr(client, 'latest_dev') and client.latest_dev:
                cq = client.latest_dev[1]
                if isinstance(cq, list):
                    for i, name in enumerate(CHANNEL_NAMES):
                        v = cq[i+2] if len(cq) > i+2 else 0
                        bg = "#5f5" if v >= 4 else ("#fa0" if v > 0 else "#222")
                        self.cq_indicators[name].setStyleSheet(f"background: {bg}; color: {'#000' if v>0 else '#555'}; border-radius: 3px; font-weight: bold; font-size: 8pt;")
        except: pass

    def run(self):
        self.main_widget.show()
        self.app.exec_()

if __name__ == "__main__":
    TopoplotVisualizer().run()
