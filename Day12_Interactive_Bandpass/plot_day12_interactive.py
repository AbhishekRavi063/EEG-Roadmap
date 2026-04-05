"""
Day 12: Professional BCI Dashboard (Streamlined)
Maximized visual real-estate for EEG signals with a compact control layer.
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
SECONDS_VISIBLE = 10
UI_FPS = 30
SAMPLING_RATE_FALLBACK = 128
CHANNEL_OFFSET = 200.0

BLINK_THRESHOLD_UV = 120.0
JAW_CLENCH_GAMMA_THRESHOLD = 5.0
WARNING_DISPLAY_FRAMES = 45

class CortexSocketClient:
    def __init__(self, ws):
        self._ws = ws
        self._req_id = 1
        self._id_lock = threading.Lock()
        self._resp_lock = threading.Lock()
        self._responses = {}
        self._warn_lock = threading.Lock()
        self._warnings = deque()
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
        with self._id_lock:
            rid = self._req_id
            self._req_id += 1
        payload = {"jsonrpc": "2.0", "id": rid, "method": method}
        if params: payload["params"] = params
        self._ws.send(json.dumps(payload))
        return rid
    def wait_for_response(self, rid, timeout=30):
        deadline = QtCore.QElapsedTimer()
        deadline.start()
        while deadline.elapsed() < timeout * 1000:
            with self._resp_lock:
                if rid in self._responses:
                    msg = self._responses.pop(rid)
                    if "error" in msg: raise RuntimeError(msg["error"])
                    return msg.get("result")
            QtCore.QThread.msleep(10)
        raise TimeoutError()
    def wait_for_warning(self, code, timeout=30):
        deadline = QtCore.QElapsedTimer()
        deadline.start()
        while deadline.elapsed() < timeout * 1000:
            with self._warn_lock:
                for w in list(self._warnings):
                    if w.get("code") == code:
                        self._warnings.remove(w)
                        return w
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
                elif "warning" in msg:
                    with self._warn_lock: self._warnings.append(msg["warning"])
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
        self.client = None
    def run(self):
        try:
            ssl_opt = {"cert_reqs": ssl.CERT_REQUIRED, "ca_certs": ROOT_CA_PATH} if USE_ROOT_CA else {"cert_reqs": ssl.CERT_NONE}
            ws = websocket.create_connection(CORTEX_URL, sslopt=ssl_opt, timeout=20)
            self.client = CortexSocketClient(ws)
            rid = self.client.send_request("requestAccess", {"clientId": CLIENT_ID, "clientSecret": CLIENT_SECRET})
            self.client.wait_for_response(rid)
            rid = self.client.send_request("authorize", {"clientId": CLIENT_ID, "clientSecret": CLIENT_SECRET})
            resp = self.client.wait_for_response(rid)
            token = resp.get("cortexToken")
            self.client.send_request("queryHeadsets")
            headsets = self.client.wait_for_response(self.client.send_request("queryHeadsets"))
            hw = headsets[0]
            rid = self.client.send_request("createSession", {"cortexToken": token, "headset": hw.get("id"), "status": "active"})
            sid = self.client.wait_for_response(rid).get("id")
            self.client.send_request("subscribe", {"cortexToken": token, "session": sid, "streams": ["eeg", "dev"]})
            with self.shared_state["lock"]:
                self.shared_state["client"] = self.client
                self.shared_state["ready"] = True
            while not self.stop_requested:
                QtCore.QThread.msleep(100)
        except Exception as e:
            with self.shared_state["lock"]: self.shared_state["error"] = str(e)

def extract_channels(msg):
    try:
        eeg = msg.get("eeg", [])
        if len(eeg) >= CHANNEL_START_INDEX + CHANNEL_COUNT:
            return [float(x) for x in eeg[CHANNEL_START_INDEX:CHANNEL_START_INDEX+CHANNEL_COUNT]]
    except: pass
    return None

class RealtimeEEGPlotter:
    def __init__(self):
        from eeg_filters import EEGFilterPipeline
        self.filter_pipeline = EEGFilterPipeline()
        self.shared_state = {"lock": threading.Lock(), "ready": False, "error": None, "client": None}
        self.session_manager = CortexSessionManager(self.shared_state)
        self.session_manager.start()

        self.blink_warn_frames = 0
        self.jaw_warn_frames = 0
        self.gamma_baseline = None
        self.inject_blink_frames = 0
        self.inject_jaw_frames = 0

        self.setup_ui()
        self.setup_timer()

    def setup_ui(self):
        self.app = QtWidgets.QApplication.instance() or QtWidgets.QApplication([])
        self.main_widget = QtWidgets.QWidget()
        self.layout = QtWidgets.QVBoxLayout(self.main_widget)
        self.layout.setContentsMargins(4, 4, 4, 4)
        self.layout.setSpacing(2)
        self.main_widget.setWindowTitle("Day 12: Streamlined BCI Dashboard")
        self.main_widget.resize(1100, 800)
        self.main_widget.setStyleSheet("background-color: #0b0b12;")

        # --- SLIM TOP BAR ---
        top_bar = QtWidgets.QHBoxLayout()
        title = QtWidgets.QLabel("DAY 12: EEG FILTERING")
        title.setStyleSheet("color: #00d4ff; font-weight: bold; font-size: 10pt; min-width: 200px;")
        top_bar.addWidget(title)
        
        self.status_label = QtWidgets.QLabel("SEARCHING...")
        self.status_label.setStyleSheet("color: #777777; font-family: Consolas; font-size: 9pt;")
        top_bar.addWidget(self.status_label, 1)

        self.cq_indicators = {}
        for ch in CHANNEL_NAMES:
            lbl = QtWidgets.QLabel(ch)
            lbl.setFixedSize(45, 18)
            lbl.setAlignment(QtCore.Qt.AlignCenter)
            lbl.setStyleSheet("background-color: #222; color: #555; border-radius: 3px; font-size: 8pt; font-weight: bold;")
            self.cq_indicators[ch] = lbl
            top_bar.addWidget(lbl)
        self.layout.addLayout(top_bar)

        # --- STREAMLINED CONTROL DASHBOARD ---
        dash = QtWidgets.QFrame()
        dash.setStyleSheet("background-color: #16162a; border-radius: 6px; padding: 2px;")
        dash_layout = QtWidgets.QHBoxLayout(dash)
        dash_layout.setContentsMargins(8, 2, 8, 2)

        # Styles
        s_style = """
        QSlider::groove:horizontal { height: 6px; background: #000; border-radius: 3px; }
        QSlider::handle:horizontal { background: %C%; width: 16px; margin: -5px 0; border-radius: 8px; }
        """

        # HP Control
        hp_h = QtWidgets.QHBoxLayout()
        self.hp_lbl = QtWidgets.QLabel("HP: 1.0Hz")
        self.hp_lbl.setStyleSheet("color: #00d4ff; font-weight: bold; font-size: 9pt; border: none;")
        hp_h.addWidget(self.hp_lbl)
        self.hp_sld = QtWidgets.QSlider(QtCore.Qt.Horizontal)
        self.hp_sld.setRange(1, 200)
        self.hp_sld.setValue(10)
        self.hp_sld.setStyleSheet(s_style.replace("%C%", "#00d4ff"))
        self.hp_sld.valueChanged.connect(self.update_params)
        hp_h.addWidget(self.hp_sld)
        dash_layout.addLayout(hp_h, 1)

        dash_layout.addSpacing(20)

        # LP Control
        lp_h = QtWidgets.QHBoxLayout()
        self.lp_lbl = QtWidgets.QLabel("LP: 45.0Hz")
        self.lp_lbl.setStyleSheet("color: #f0a500; font-weight: bold; font-size: 9pt; border: none;")
        lp_h.addWidget(self.lp_lbl)
        self.lp_sld = QtWidgets.QSlider(QtCore.Qt.Horizontal)
        self.lp_sld.setRange(200, 600)
        self.lp_sld.setValue(450)
        self.lp_sld.setStyleSheet(s_style.replace("%C%", "#f0a500"))
        self.lp_sld.valueChanged.connect(self.update_params)
        lp_h.addWidget(self.lp_sld)
        dash_layout.addLayout(lp_h, 1)

        dash_layout.addSpacing(20)

        # Simulation Buttons
        self.btn_blink = QtWidgets.QPushButton("EYE BLINK")
        self.btn_jaw = QtWidgets.QPushButton("JAW CLENCH")
        for b, c in [(self.btn_blink, "#885500"), (self.btn_jaw, "#880000")]:
            b.setFixedSize(90, 24)
            b.setCursor(QtCore.Qt.PointingHandCursor)
            b.setStyleSheet(f"background: {c}; color: white; border-radius: 4px; font-weight: bold; font-size: 8pt;")
            dash_layout.addWidget(b)
        self.btn_blink.clicked.connect(lambda: setattr(self, 'inject_blink_frames', 8))
        self.btn_jaw.clicked.connect(lambda: setattr(self, 'inject_jaw_frames', 20))

        self.layout.addWidget(dash)

        # --- FLOATING PILL ---
        self.pill = QtWidgets.QLabel("Clean Signal")
        self.pill.setAlignment(QtCore.Qt.AlignCenter)
        self.pill.setStyleSheet("background: #002200; color: #55ff55; font-weight: bold; font-size: 9pt; border-radius: 4px;")
        self.pill.setFixedHeight(20)
        self.layout.addWidget(self.pill)

        # --- GRAPHS ---
        self.canvas = pg.GraphicsLayoutWidget()
        self.layout.addWidget(self.canvas)
        self.p1 = self.canvas.addPlot(row=0, col=0)
        self.p1.setLabel("left", "uV")
        self.p1.showGrid(x=True, y=True, alpha=0.3)
        self.p2 = self.canvas.addPlot(row=1, col=0)
        self.p2.setLabel("left", "Log P")
        self.p2.setXRange(0, 60)
        
        self.curves = []
        self.psd_curves = []
        self.buf = None
        self.total_pkts = 0

    def update_params(self):
        hp, lp = self.hp_sld.value()/10.0, self.lp_sld.value()/10.0
        self.hp_lbl.setText(f"HP: {hp:.1f}Hz")
        self.lp_lbl.setText(f"LP: {lp:.1f}Hz")
        self.filter_pipeline.update_bandpass(hp, lp)

    def setup_timer(self):
        self.timer = QtCore.QTimer()
        self.timer.timeout.connect(self.update_plot)
        self.timer.start(int(1000/UI_FPS))

    def detect(self, filt, fx, p):
        try:
            peak = np.max(filt[[0,4], -15:]) - np.min(filt[[0,4], -15:])
            if peak > BLINK_THRESHOLD_UV: return "BLINK"
            g_f = np.where((fx >= 30) & (fx <= 45))[0]
            if len(g_f) > 0:
                gp = np.mean([np.trapz(p[i][g_f], fx[g_f]) for i in range(CHANNEL_COUNT)])
                if self.gamma_baseline is None: self.gamma_baseline = gp
                else: 
                    self.gamma_baseline = 0.95 * self.gamma_baseline + 0.05 * gp
                    if gp > self.gamma_baseline * 3.0: return "JAW"
        except: pass
        return None

    def update_plot(self):
        with self.shared_state["lock"]:
            sr, err, client = self.shared_state["ready"], self.shared_state["error"], self.shared_state["client"]
        if err: self.status_label.setText(f"ERROR: {err}"); return
        if not sr: self.status_label.setText("CONNECTING..."); return
            
        raw = client.get_eeg_messages()
        if not raw: return
        self.total_pkts += len(raw)
        self.status_label.setText(f"{self.total_pkts:,} packets | Emotiv Cortex")
        
        rows = [extract_channels(m) for m in raw]
        rows = [r for r in rows if r is not None]
        if not rows: return
        
        if self.buf is None:
            v_s = int(SECONDS_VISIBLE * SAMPLING_RATE_FALLBACK)
            self.buf = np.zeros((CHANNEL_COUNT, v_s), dtype=np.float32)
            pals = ['#0FF', '#F0F', '#FF0', '#0F0', '#F80']
            for i in range(CHANNEL_COUNT):
                self.curves.append(self.p1.plot(pen=pg.mkPen(pals[i], width=1.2)))
                self.psd_curves.append(self.p2.plot(pen=pg.mkPen(pals[i], width=1.0)))

        blk = np.asarray(rows, dtype=np.float32).T
        n = blk.shape[1]
        if n >= self.buf.shape[1]: self.buf[:] = blk[:, -self.buf.shape[1]:]
        else:
            self.buf[:, :-n] = self.buf[:, n:]
            self.buf[:, -n:] = blk

        if self.inject_blink_frames > 0:
            amp = 200.0 * np.sin(np.pi * (1.0 - self.inject_blink_frames/8.0))
            self.buf[[0,4], -min(n, 32):] += amp
            self.inject_blink_frames -= 1
        if self.inject_jaw_frames > 0:
            self.buf[:, -min(n, 32):] += np.random.randn(CHANNEL_COUNT, min(n,32)) * 80.0
            self.inject_jaw_frames -= 1

        f_data = self.filter_pipeline.process(self.buf)
        for i, c in enumerate(self.curves): c.setData(f_data[i] + i * CHANNEL_OFFSET)

        from scipy.signal import welch
        if self.buf.shape[1] > 128:
            fx, p = welch(f_data, SAMPLING_RATE_FALLBACK, nperseg=min(f_data.shape[1], 256), axis=1)
            for i, c in enumerate(self.psd_curves): c.setData(x=fx, y=np.log10(p[i] + 1e-10))
            
            d = self.detect(f_data, fx, p)
            if d == "BLINK": self.blink_warn_frames = WARNING_DISPLAY_FRAMES
            if d == "JAW": self.jaw_warn_frames = WARNING_DISPLAY_FRAMES
            
            if self.blink_warn_frames > 0:
                self.pill.setText("👁 BLINK")
                self.pill.setStyleSheet("background: #850; color: white; font-weight: bold;")
                self.blink_warn_frames -= 1
            elif self.jaw_warn_frames > 0:
                self.pill.setText("😬 JAW")
                self.pill.setStyleSheet("background: #800; color: white; font-weight: bold;")
                self.jaw_warn_frames -= 1
            else:
                self.pill.setText("Signal Clean ✅")
                self.pill.setStyleSheet("background: #020; color: #5f5; font-weight: bold;")

        if hasattr(client, 'latest_dev') and client.latest_dev:
            cq = client.latest_dev[1]
            for i, name in enumerate(CHANNEL_NAMES):
                v = cq[i+2] if len(cq) > i+2 else 0
                bg = "#5f5" if v >= 4 else ("#fa0" if v > 0 else "#222")
                self.cq_indicators[name].setStyleSheet(f"background: {bg}; color: {'#000' if v>0 else '#555'}; border-radius: 3px; font-weight: bold; font-size: 8pt;")

    def run(self):
        self.main_widget.show()
        self.app.exec_()

if __name__ == "__main__":
    RealtimeEEGPlotter().run()
