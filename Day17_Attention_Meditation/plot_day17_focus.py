"""
Day 17: Attention & Meditation (The Focus Index)
Build real-world application metrics: FOCUS and CALM.
Uses frequency ratios (Beta/Theta and Alpha/Beta) to detect mental states.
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

class FocusVisualizer:
    def __init__(self):
        from eeg_filters import EEGFilterPipeline
        self.filter_pipeline = EEGFilterPipeline()
        self.shared_state = {"lock": threading.Lock(), "ready": False, "error": None, "client": None}
        self.session_manager = CortexSessionManager(self.shared_state)
        self.session_manager.start()

        self.smooth_focus = 0.0
        self.smooth_calm = 0.0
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
        self.main_widget.setWindowTitle("Day 17: Attention & Meditation Dashboard")
        self.main_widget.resize(1100, 800)
        self.main_widget.setStyleSheet("background-color: #0b0b14;")

        # HEADER
        top_bar = QtWidgets.QHBoxLayout()
        title = QtWidgets.QLabel("DAY 17: MENTAL STATE DASHBOARD")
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
        dash.setStyleSheet("background: #16162a; border-radius: 8px; border: 1px solid #30475e; padding: 10px;")
        dash_layout = QtWidgets.QHBoxLayout(dash)
        
        # State Pill
        self.state_pill = QtWidgets.QLabel("MIND STATE: INITIALIZING")
        self.state_pill.setAlignment(QtCore.Qt.AlignCenter)
        self.state_pill.setStyleSheet("color: #ffffff; font-weight: bold; font-family: Consolas; font-size: 14pt; background: #222; border-radius: 10px; border: 2px solid #555;")
        self.state_pill.setFixedHeight(50)
        dash_layout.addWidget(self.state_pill)
        
        dash_layout.addStretch()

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

        dash_layout.addSpacing(20)
        instr = QtWidgets.QLabel("REACH THE GOLD LINE")
        instr.setStyleSheet("color: #ffcc00; font-weight: bold; font-size: 9pt;")
        dash_layout.addWidget(instr)

        self.layout.addWidget(dash)

        # --- ARTIFACT WARNING PILL ---
        self.warn_pill = QtWidgets.QLabel("Signal Clean ✅")
        self.warn_pill.setAlignment(QtCore.Qt.AlignCenter)
        self.warn_pill.setStyleSheet("background: #002200; color: #55ff55; font-weight: bold; font-size: 10pt; border-radius: 5px; padding: 4px;")
        self.warn_pill.setFixedHeight(28)
        self.layout.addWidget(self.warn_pill)

        # MAIN METER VIEW
        self.canvas = pg.GraphicsLayoutWidget()
        self.layout.addWidget(self.canvas)
        
        # Focus Meter (L)
        self.p_focus = self.canvas.addPlot(row=0, col=0)
        self.p_focus.setYRange(0, 100); self.p_focus.setXRange(-1, 1)
        self.p_focus.hideAxis('bottom'); self.p_focus.setLabel('left', 'FOCUS (%)')
        self.p_focus.setTitle("ATTENTION / FLOW", color="#00d4ff", size="12pt")
        self.bar_focus = pg.BarGraphItem(x=[0], height=[0], width=0.8, brush='#114466', pen=pg.mkPen('#00d4ff', width=2))
        self.p_focus.addItem(self.bar_focus)
        
        # Target Line for Focus
        self.line_focus = pg.InfiniteLine(pos=65, angle=0, pen=pg.mkPen('#ffcc00', width=2, style=QtCore.Qt.DashLine))
        self.p_focus.addItem(self.line_focus)
        
        # Calm Meter (R)
        self.p_calm = self.canvas.addPlot(row=0, col=1)
        self.p_calm.setYRange(0, 100); self.p_calm.setXRange(-1, 1)
        self.p_calm.hideAxis('bottom'); self.p_calm.setLabel('left', 'CALM (%)')
        self.p_calm.setTitle("MEDITATION / ZEN", color="#55ff55", size="12pt")
        self.bar_calm = pg.BarGraphItem(x=[0], height=[0], width=0.8, brush='#114411', pen=pg.mkPen('#55ff55', width=2))
        self.p_calm.addItem(self.bar_calm)

        # Target Line for Calm
        self.line_calm = pg.InfiniteLine(pos=65, angle=0, pen=pg.mkPen('#ffcc00', width=2, style=QtCore.Qt.DashLine))
        self.p_calm.addItem(self.line_calm)

        self.data_buf = None
        self.total_packets = 0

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
            t_f = np.where((fx >= 4) & (fx <= 7))[0]  # Theta
            a_f = np.where((fx >= 8) & (fx <= 13))[0] # Alpha
            b_f = np.where((fx >= 14) & (fx <= 30))[0] # Beta
            g_f = np.where((fx >= 30) & (fx <= 45))[0] # Gamma
            
            if all(len(f)>0 for f in [t_f, a_f, b_f, g_f]):
                tp = np.mean(p[:, t_f])
                ap = np.mean(p[:, a_f])
                bp = np.mean(p[:, b_f])
                gp = np.mean(p[:, g_f])
                
                # FOCUS = Beta / (Theta + Alpha)
                focus_raw = bp / (tp + ap + 0.1)
                # CALM = Alpha / Beta
                calm_raw = ap / (bp + 0.1)
                
                # Normalize and Smooth (0-100 range)
                # Scaling constants picked for natural feel
                focus_norm = np.clip((focus_raw - 0.2) * 80.0, 0, 100)
                calm_norm = np.clip((calm_raw - 0.3) * 100.0, 0, 100)
                
                self.smooth_focus = 0.9 * self.smooth_focus + 0.1 * focus_norm
                self.smooth_calm = 0.9 * self.smooth_calm + 0.1 * calm_norm
                
                self.bar_focus.setOpts(height=[self.smooth_focus])
                self.bar_calm.setOpts(height=[self.smooth_calm])
                
                # Dynamic Coloring (Glow when in Zone)
                if self.smooth_focus > 65: self.bar_focus.setBrush(pg.mkBrush('#00d4ff'))
                else: self.bar_focus.setBrush(pg.mkBrush('#114466'))
                
                if self.smooth_calm > 65: self.bar_calm.setBrush(pg.mkBrush('#55ff55'))
                else: self.bar_calm.setBrush(pg.mkBrush('#114411'))

                # --- MIND COACH LOGIC (Respective Feedback) ---
                if self.smooth_focus > 65:
                   self.state_pill.setText("🔥 ZONE: DEEP FLOW STATE")
                   self.state_pill.setStyleSheet("color: #00d4ff; font-weight: bold; font-size: 14pt; background: #002233; border: 2px solid #00d4ff; border-radius: 10px;")
                elif self.smooth_calm > 65:
                   self.state_pill.setText("🧘 ZONE: DEEP MEDITATION")
                   self.state_pill.setStyleSheet("color: #55ff55; font-weight: bold; font-size: 14pt; background: #002200; border: 2px solid #55ff55; border-radius: 10px;")
                elif tp > (ap + bp) * 0.5: # Theoretical Theta Dominance (High TP relative to task bands)
                   self.state_pill.setText("💤 MIND WANDERING...")
                   self.state_pill.setStyleSheet("color: #ffaa00; font-weight: bold; font-size: 14pt; background: #221100; border: 2px solid #ffaa00; border-radius: 10px;")
                else:
                   self.state_pill.setText("😐 STATE: NEUTRAL")
                   self.state_pill.setStyleSheet("color: #aaa; font-weight: bold; font-size: 14pt; background: #222; border: 2px solid #444; border-radius: 10px;")

            # --- ARTIFACT DETECTION ---
            peak = np.max(f_data[[0,4], -15:]) - np.min(f_data[[0,4], -15:])
            if peak > BLINK_THRESHOLD_UV: self.blink_warn_frames = WARNING_DISPLAY_FRAMES
            if self.gamma_baseline is None: self.gamma_baseline = gp
            else:
                self.gamma_baseline = 0.95 * self.gamma_baseline + 0.05 * gp
                if gp > self.gamma_baseline * JAW_CLENCH_GAMMA_THRESHOLD:
                    self.jaw_warn_frames = WARNING_DISPLAY_FRAMES

            # Update Pill UI
            if self.blink_warn_frames > 0:
                self.warn_pill.setText("⚠️ EYE BLINK (FOCUS RESET)")
                self.warn_pill.setStyleSheet("background: #aa5500; color: white; font-weight: bold; border-radius: 5px;")
                self.blink_warn_frames -= 1
            elif self.jaw_warn_frames > 0:
                self.warn_pill.setText("⚠️ JAW CLENCH (NOISY)")
                self.warn_pill.setStyleSheet("background: #aa0000; color: white; font-weight: bold; border-radius: 5px;")
                self.jaw_warn_frames -= 1
            else:
                self.warn_pill.setText("Signal Clean ✅")
                self.warn_pill.setStyleSheet("background: #002200; color: #55ff55; font-weight: bold; border-radius: 5px;")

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
    FocusVisualizer().run()
