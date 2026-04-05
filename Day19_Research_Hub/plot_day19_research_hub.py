"""
Day 19: The Professional Research Hub (High-Intensity Visuals)
Featuring a Waterfall Spectrogram, Mental State Timeline, and Live Analytics.
Designed for maximum 'showability' and professional research feedback.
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

# Spectrogram config
FREQ_BINS = 45 # 0-45Hz
HISTORY_LENGTH = 100 # Scroll time-slices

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

class ResearchHubVisualizer:
    def __init__(self):
        from eeg_filters import EEGFilterPipeline
        self.filter_pipeline = EEGFilterPipeline()
        self.shared_state = {"lock": threading.Lock(), "ready": False, "error": None, "client": None}
        self.session_manager = CortexSessionManager(self.shared_state)
        self.session_manager.start()

        self.smooth_focus = 0.0
        self.smooth_calm = 0.0
        self.focus_history = deque([0]*600, maxlen=600) # 20 seconds at 30fps
        self.calm_history = deque([0]*600, maxlen=600)
        
        self.waterfall_data = np.zeros((HISTORY_LENGTH, FREQ_BINS))
        self.blink_warn_frames = 0
        self.jaw_warn_frames = 0
        self.inject_blink_frames = 0
        self.inject_jaw_frames = 0
        self.gamma_baseline = None
        self.peak_focus = 0.0

        self.setup_ui()
        self.setup_timer()

    def setup_ui(self):
        self.app = QtWidgets.QApplication.instance() or QtWidgets.QApplication([])
        self.main_widget = QtWidgets.QWidget()
        self.layout = QtWidgets.QVBoxLayout(self.main_widget)
        self.layout.setContentsMargins(5, 5, 5, 5)
        self.main_widget.setWindowTitle("Day 19: Professional Research Analytics Hub")
        self.main_widget.resize(1200, 850)
        self.main_widget.setStyleSheet("background-color: #0b0b14;")

        # HEADER
        top_bar = QtWidgets.QHBoxLayout()
        title = QtWidgets.QLabel("SYSTEM-9 PRO: BRAIN ANALYTICS HUB")
        title.setStyleSheet("color: #00d4ff; font-weight: bold; font-size: 13pt; letter-spacing: 1px;")
        top_bar.addWidget(title, 1)
        
        self.status_label = QtWidgets.QLabel("READY")
        self.status_label.setStyleSheet("color: #777; font-family: Consolas;")
        top_bar.addWidget(self.status_label)

        self.cq_indicators = {}
        for ch in CHANNEL_NAMES:
            lbl = QtWidgets.QLabel(ch)
            lbl.setFixedSize(45, 20); lbl.setAlignment(QtCore.Qt.AlignCenter)
            lbl.setStyleSheet("background: #222; color: #555; border-radius: 3px; font-weight: bold; font-size: 8pt;")
            self.cq_indicators[ch] = lbl
            top_bar.addWidget(lbl)
        self.layout.addLayout(top_bar)

        # SCORECARD (PRO DASH)
        pro_dash = QtWidgets.QFrame()
        pro_dash.setStyleSheet("background: #16162a; border-radius: 10px; border: 1px solid #30475e; padding: 10px;")
        pro_layout = QtWidgets.QHBoxLayout(pro_dash)
        
        def make_stat(title, color):
            box = QtWidgets.QVBoxLayout()
            t = QtWidgets.QLabel(title)
            t.setStyleSheet(f"color: #aaa; font-size: 8pt; font-weight: bold;")
            v = QtWidgets.QLabel("0.0")
            v.setStyleSheet(f"color: {color}; font-size: 16pt; font-weight: bold; font-family: Consolas;")
            box.addWidget(t); box.addWidget(v)
            return box, v

        box_f, self.stat_focus = make_stat("CURRENT FOCUS (%)", "#00d4ff")
        pro_layout.addLayout(box_f)
        pro_layout.addSpacing(30)
        box_c, self.stat_calm = make_stat("CURRENT CALM (%)", "#55ff55")
        pro_layout.addLayout(box_c)
        pro_layout.addSpacing(30)
        box_p, self.stat_peak = make_stat("PEAK PERFORMANCE", "#ffcc00")
        pro_layout.addLayout(box_p)

        pro_layout.addStretch()

        # Artifact Pill (Incorporated into dash)
        self.pill = QtWidgets.QLabel("SIGNAL CLEAN ✅")
        self.pill.setAlignment(QtCore.Qt.AlignCenter)
        self.pill.setStyleSheet("background: #001a00; color: #55ff55; font-weight: bold; border-radius: 5px; padding: 10px;")
        self.pill.setFixedWidth(180)
        pro_layout.addWidget(self.pill)
        
        self.layout.addWidget(pro_dash)

        # MAIN PLOT AREA (Waterfall + History)
        self.canvas = pg.GraphicsLayoutWidget()
        self.layout.addWidget(self.canvas)
        
        # Plot 1: Waterfall Spectrogram
        self.p_waterfall = self.canvas.addPlot(row=0, col=0)
        self.p_waterfall.setTitle("BRAIN WATERFALL SPECTROGRAM (0-45Hz)", color="#fff", size="10pt")
        self.p_waterfall.setLabel('left', 'Frequency (Hz)')
        self.p_waterfall.setLabel('bottom', 'Time History (Scrolls Right)')
        self.p_waterfall.hideAxis('bottom')
        
        self.img = pg.ImageItem()
        self.p_waterfall.addItem(self.img)
        # Apply Heatmap 'Inferno' style
        pos = np.array([0.0, 0.25, 0.5, 0.75, 1.0])
        color = np.array([[0,0,0,255], [64,0,128,255], [255,0,0,255], [255,255,0,255], [255,255,255,255]], dtype=np.ubyte)
        cmap = pg.ColorMap(pos, color)
        self.lut = cmap.getLookupTable(0.0, 1.0, 256)
        self.img.setLookupTable(self.lut)
        self.img.setLevels([0, 5]) # Intensity clipping
        
        # Plot 2: State History
        self.p_hist = self.canvas.addPlot(row=1, col=0)
        self.p_hist.setFixedHeight(200)
        self.p_hist.setLabel('left', 'Score %')
        self.p_hist.setYRange(0, 100)
        self.p_hist.setTitle("MENTAL STATE TIMELINE (LAST 20 SECONDS)", color="#fff", size="9pt")
        self.curve_focus = self.p_hist.plot(pen=pg.mkPen('#00d4ff', width=2), name="Focus")
        self.curve_calm = self.p_hist.plot(pen=pg.mkPen('#55ff55', width=2), name="Calm")

        # CONTROLS (Simulation)
        dash_btm = QtWidgets.QHBoxLayout()
        btn_blink = QtWidgets.QPushButton("👁 BLINK SIMULATOR")
        btn_blink.setStyleSheet("background: #850; color: white; padding: 8px; border-radius: 4px; font-weight: bold;")
        btn_blink.clicked.connect(lambda: setattr(self, 'inject_blink_frames', 8))
        dash_btm.addWidget(btn_blink)

        btn_jaw = QtWidgets.QPushButton("😬 JAW SIMULATOR")
        btn_jaw.setStyleSheet("background: #800; color: white; padding: 8px; border-radius: 4px; font-weight: bold;")
        btn_jaw.clicked.connect(lambda: setattr(self, 'inject_jaw_frames', 20))
        dash_btm.addWidget(btn_jaw)
        
        self.layout.addLayout(dash_btm)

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
        
        v_s = int(5 * SAMPLING_RATE_FALLBACK)
        if self.data_buf is None: self.data_buf = np.zeros((CHANNEL_COUNT, v_s), dtype=np.float32)

        blk = np.asarray(rows, dtype=np.float32).T
        n = blk.shape[1]

        # Simulation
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
            
            # Update Waterfall Data
            # Map P (0-45Hz) to current waterfall slice
            avg_p = np.mean(p, axis=0) # Average across channels
            self.waterfall_data[:-1, :] = self.waterfall_data[1:, :]
            self.waterfall_data[-1, :] = np.clip(avg_p[:FREQ_BINS], 0, 100)
            self.img.setImage(self.waterfall_data.T)

            # --- Indices ---
            t_f, a_f, b_f, g_f = np.where((fx>=4)&(fx<=7))[0], np.where((fx>=8)&(fx<=13))[0], np.where((fx>=14)&(fx<=30))[0], np.where((fx>=30)&(fx<=45))[0]
            if len(t_f)>0 and len(a_f)>0 and len(b_f)>0:
                tp, ap, bp, gp = np.mean(p[:, t_f]), np.mean(p[:, a_f]), np.mean(p[:, b_f]), np.mean(p[:, g_f])
                
                f_norm = np.clip((bp/(tp+ap+0.1) - 0.2) * 80.0, 0, 100)
                c_norm = np.clip((ap/(bp+0.1) - 0.3) * 100.0, 0, 100)
                
                self.smooth_focus = 0.8 * self.smooth_focus + 0.2 * f_norm
                self.smooth_calm = 0.8 * self.smooth_calm + 0.2 * c_norm
                
                self.focus_history.append(self.smooth_focus)
                self.calm_history.append(self.smooth_calm)
                
                self.curve_focus.setData(list(self.focus_history))
                self.curve_calm.setData(list(self.calm_history))
                
                # Update Stats
                self.stat_focus.setText(f"{self.smooth_focus:.1f}")
                self.stat_calm.setText(f"{self.smooth_calm:.1f}")
                if self.smooth_focus > self.peak_focus: self.peak_focus = self.smooth_focus
                self.stat_peak.setText(f"{self.peak_focus:.1f}")

            # --- Artifact Detection ---
            peak = np.max(f_data[[0,4], -15:]) - np.min(f_data[[0,4], -15:])
            if peak > BLINK_THRESHOLD_UV: self.blink_warn_frames = WARNING_DISPLAY_FRAMES
            if self.gamma_baseline is None: self.gamma_baseline = gp
            else:
                self.gamma_baseline = 0.95 * self.gamma_baseline + 0.05 * gp
                if gp > self.gamma_baseline * JAW_CLENCH_GAMMA_THRESHOLD:
                    self.jaw_warn_frames = WARNING_DISPLAY_FRAMES

            if self.blink_warn_frames > 0:
                self.pill.setText("⚠️ EYE BLINK"); self.pill.setStyleSheet("background: #aa5500; color: white; font-weight: bold; border-radius: 5px;")
                self.blink_warn_frames -= 1
            elif self.jaw_warn_frames > 0:
                self.pill.setText("⚠️ JAW CLENCH"); self.pill.setStyleSheet("background: #aa0000; color: white; font-weight: bold; border-radius: 5px;")
                self.jaw_warn_frames -= 1
            else:
                self.pill.setText("SIGNAL CLEAN ✅"); self.pill.setStyleSheet("background: #001a00; color: #55ff55; font-weight: bold; border-radius: 5px;")

        # CQ logic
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
    ResearchHubVisualizer().run()
