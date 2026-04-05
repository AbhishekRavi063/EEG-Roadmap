"""
Day 16: Inter-Hemispheric Asymmetry (The Brain Balance)
Compare the power of the left hemisphere vs. the right hemisphere.
A central 'Balance Meter' tilts left or right based on which side is dominant.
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

# Hemispheric Mapping
LEFT_CH_IDX = [0, 1] # AF3, T7
RIGHT_CH_IDX = [3, 4] # T8, AF4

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

class AsymmetryVisualizer:
    def __init__(self):
        from eeg_filters import EEGFilterPipeline
        self.filter_pipeline = EEGFilterPipeline()
        self.shared_state = {"lock": threading.Lock(), "ready": False, "error": None, "client": None}
        self.session_manager = CortexSessionManager(self.shared_state)
        self.session_manager.start()

        self.current_band = "ALPHA (8-13Hz)"
        self.smooth_balance = 0.0 # -1.0 to 1.0 (Left-Right)
        
        self.blink_warn_frames = 0
        self.jaw_warn_frames = 0
        self.inject_blink_frames = 0
        self.inject_jaw_frames = 0
        self.gamma_baseline = None

        self.setup_ui()
        self.setup_timer()

    def setup_ui(self):
        self.app = QtWidgets.QApplication.instance() or QtWidgets.QApplication([])
        self.main_widget = QtWidgets.QWidget()
        self.layout = QtWidgets.QVBoxLayout(self.main_widget)
        self.layout.setContentsMargins(5, 5, 5, 5)
        self.main_widget.setWindowTitle("Day 16: Inter-Hemispheric Asymmetry")
        self.main_widget.resize(1100, 750)
        self.main_widget.setStyleSheet("background-color: #0b0b14;")

        # HEADER
        top_bar = QtWidgets.QHBoxLayout()
        title = QtWidgets.QLabel("DAY 16: BRAIN ASYMMETRY BALANCE")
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
        dash_layout.setContentsMargins(10, 5, 10, 5)
        
        lbl_band = QtWidgets.QLabel("Analyze Band:")
        lbl_band.setStyleSheet("color: white; font-weight: bold;")
        dash_layout.addWidget(lbl_band)

        self.band_select = QtWidgets.QComboBox()
        self.band_select.addItems(["ALPHA (8-13Hz)", "BETA (14-30Hz)"])
        self.band_select.setMinimumWidth(180); self.band_select.setFixedHeight(30)
        self.band_select.setStyleSheet("background: #000; color: #fff; border: 1px solid #444;")
        self.band_select.currentTextChanged.connect(self.on_band_change)
        dash_layout.addWidget(self.band_select)
        
        dash_layout.addSpacing(20)

        # Simulation Buttons
        btn_blink = QtWidgets.QPushButton("👁 BLINK")
        btn_blink.setFixedSize(80, 30)
        btn_blink.setStyleSheet("background: #850; color: white; font-weight: bold; border-radius: 4px;")
        btn_blink.clicked.connect(lambda: setattr(self, 'inject_blink_frames', 8))
        dash_layout.addWidget(btn_blink)

        btn_jaw = QtWidgets.QPushButton("😬 JAW")
        btn_jaw.setFixedSize(80, 30)
        btn_jaw.setStyleSheet("background: #800; color: white; font-weight: bold; border-radius: 4px;")
        btn_jaw.clicked.connect(lambda: setattr(self, 'inject_jaw_frames', 20))
        dash_layout.addWidget(btn_jaw)

        dash_layout.addStretch()
        self.li_text = QtWidgets.QLabel("BALANCE: 0% NEUTRAL")
        self.li_text.setStyleSheet("color: #00ffca; font-weight: bold; font-family: Consolas; font-size: 10pt;")
        dash_layout.addWidget(self.li_text)
        
        self.layout.addWidget(dash)

        # --- ARTIFACT WARNING PILL ---
        self.pill = QtWidgets.QLabel("Signal Clean ✅")
        self.pill.setAlignment(QtCore.Qt.AlignCenter)
        self.pill.setStyleSheet("background: #002200; color: #55ff55; font-weight: bold; font-size: 10pt; border-radius: 5px; padding: 4px;")
        self.pill.setFixedHeight(28)
        self.layout.addWidget(self.pill)

        # MAIN BALANCE VIEW
        self.canvas = pg.GraphicsLayoutWidget()
        self.layout.addWidget(self.canvas)
        
        # Power Chart (L vs R)
        self.p_bars = self.canvas.addPlot(row=0, col=0)
        self.p_bars.setLabel('left', 'Total Power (uV^2)')
        self.p_bars.setXRange(-1, 2)
        self.bg_left = pg.BarGraphItem(x=[0], height=[0], width=0.6, brush='#00d4ff')
        self.bg_right = pg.BarGraphItem(x=[1], height=[0], width=0.6, brush='#ff4b5c')
        self.p_bars.addItem(self.bg_left)
        self.p_bars.addItem(self.bg_right)
        self.p_bars.getAxis('bottom').setTicks([[(0, 'LEFT SIDE'), (1, 'RIGHT SIDE')]])

        # ASYMMETRY DIAL
        self.p_dial = self.canvas.addPlot(row=1, col=0)
        self.p_dial.setYRange(-1.5, 1.5); self.p_dial.setXRange(-5, 5)
        self.p_dial.hideAxis('left'); self.p_dial.hideAxis('bottom')
        
        # Scale Base
        self.p_dial.addItem(pg.InfiniteLine(pos=0, angle=0, pen=pg.mkPen('#333', width=2)))
        self.p_dial.addItem(pg.InfiniteLine(pos=0, angle=90, pen=pg.mkPen('#333', width=1, style=QtCore.Qt.DashLine)))
        
        # The Balance Arm
        self.arm = pg.PlotDataItem([0], [0], pen=pg.mkPen('#fff', width=5))
        self.p_dial.addItem(self.arm)
        
        # Indicator Bubble
        self.bubble = pg.ScatterPlotItem(size=30, brush=pg.mkBrush('#0ff'))
        self.p_dial.addItem(self.bubble)
        
        self.label_left = pg.TextItem("LEFT DOMINANT", color='#00d4ff', anchor=(1, 0.5))
        self.label_left.setPos(-4, 0.5)
        self.p_dial.addItem(self.label_left)

        self.label_right = pg.TextItem("RIGHT DOMINANT", color='#ff4b5c', anchor=(0, 0.5))
        self.label_right.setPos(4, 0.5)
        self.p_dial.addItem(self.label_right)

        self.data_buf = None
        self.total_packets = 0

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
        
        v_s = int(5 * SAMPLING_RATE_FALLBACK) # 5 second window
        if self.data_buf is None: self.data_buf = np.zeros((CHANNEL_COUNT, v_s), dtype=np.float32)

        blk = np.asarray(rows, dtype=np.float32).T
        n = blk.shape[1]

        # --- SIMULATION INJECTION ---
        if self.inject_blink_frames > 0:
            amp = 200.0 * np.sin(np.pi * (1.0 - self.inject_blink_frames/8.0))
            blk[[0, 4], -min(n, 12):] += amp
            self.inject_blink_frames -= 1
        if self.inject_jaw_frames > 0:
            blk[:, -min(n, 12):] += np.random.randn(CHANNEL_COUNT, min(n, 12)) * 80.0
            self.inject_jaw_frames -= 1

        if n >= v_s: self.data_buf[:] = blk[:, -v_s:]
        else:
            self.data_buf[:, :-n] = self.data_buf[:, n:]
            self.data_buf[:, -n:] = blk

        f_data = self.filter_pipeline.process(self.data_buf)
        
        from scipy.signal import welch
        if f_data.shape[1] >= 128:
            fx, p = welch(f_data, SAMPLING_RATE_FALLBACK, nperseg=128, axis=1)
            
            # Select Frequency Bands
            if "ALPHA" in self.current_band: low, high = 8, 13
            else: low, high = 14, 30 # Beta
            
            band_idx = np.where((fx >= low) & (fx <= high))[0]
            if len(band_idx) > 0:
                powers = np.mean(p[:, band_idx], axis=1)
                
                left_pow = np.mean(powers[LEFT_CH_IDX])
                right_pow = np.mean(powers[RIGHT_CH_IDX])
                
                # Update Bars
                self.bg_left.setOpts(height=[left_pow])
                self.bg_right.setOpts(height=[right_pow])
                
                # Calculate Asymmetry Index (Lateralization)
                # Value from -1 (Left Only) to +1 (Right Only)
                denom = (left_pow + right_pow)
                if denom > 0:
                    balance = (right_pow - left_pow) / denom
                    
                    # Temporal Smoothing
                    self.smooth_balance = 0.9 * self.smooth_balance + 0.1 * balance
                    
                    # Update Balance UI
                    x_pos = self.smooth_balance * 4.0
                    self.arm.setData([-x_pos, x_pos], [0.5, -0.5])
                    self.bubble.setData([x_pos], [-0.5])
                    
                    # Update Percentage Readout
                    side = "RIGHT" if self.smooth_balance > 0 else "LEFT"
                    perc = abs(self.smooth_balance) * 100
                    self.li_text.setText(f"BALANCE: {perc:.0f}% {side} DOMINANT")
                    self.li_text.setStyleSheet(f"color: {'#ff4b5c' if side=='RIGHT' else '#00d4ff'}; font-weight: bold; font-family: Consolas; font-size: 10pt;")

                    # Color the bubble
                    hue = 180 + int(self.smooth_balance * 60) # 180-240 or 180-120
                    col = pg.QtGui.QColor.fromHsv(np.clip(hue, 0, 359), 200, 255)
                    self.bubble.setBrush(pg.mkBrush(col))

            # --- ARTIFACT DETECTION ---
            # Eye Blink
            peak = np.max(f_data[[0,4], -15:]) - np.min(f_data[[0,4], -15:])
            if peak > BLINK_THRESHOLD_UV: self.blink_warn_frames = WARNING_DISPLAY_FRAMES
            
            # Jaw Clench
            g_f = np.where((fx >= 30) & (fx <= 45))[0]
            if len(g_f) > 0:
                gp = np.mean([np.trapz(p[i][g_f], fx[g_f]) for i in range(CHANNEL_COUNT)])
                if self.gamma_baseline is None: self.gamma_baseline = gp
                else:
                    self.gamma_baseline = 0.95 * self.gamma_baseline + 0.05 * gp
                    if gp > self.gamma_baseline * JAW_CLENCH_GAMMA_THRESHOLD:
                        self.jaw_warn_frames = WARNING_DISPLAY_FRAMES

            # Update Pill UI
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
    AsymmetryVisualizer().run()
