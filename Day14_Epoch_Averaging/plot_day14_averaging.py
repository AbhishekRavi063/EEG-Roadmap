"""
Day 14: Epoch Averaging (ERP Construction)
The most powerful tool in EEG. By averaging multiple trials, random 
noise cancels out, revealing the 'Event-Related Potential' (ERP).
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
SECONDS_VISIBLE = 10
UI_FPS = 30
SAMPLING_RATE_FALLBACK = 128
CHANNEL_OFFSET = 200.0

EPOCH_PRE_STIM_S = 0.2
EPOCH_POST_STIM_S = 0.8
TOTAL_EPOCH_S = EPOCH_PRE_STIM_S + EPOCH_POST_STIM_S
EPOCH_LEN_SAMPLES = int(TOTAL_EPOCH_S * SAMPLING_RATE_FALLBACK)
PRE_SAMPLES = int(EPOCH_PRE_STIM_S * SAMPLING_RATE_FALLBACK)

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
    def wait_for_response(self, rid, timeout=30):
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
            resp = client.wait_for_response(client.send_request("authorize", {"clientId": CLIENT_ID, "clientSecret": CLIENT_SECRET}))
            token = resp.get("cortexToken")
            headsets = client.wait_for_response(client.send_request("queryHeadsets"))
            hw = headsets[0]
            sid = client.wait_for_response(client.send_request("createSession", {"cortexToken": token, "headset": hw.get("id"), "status": "active"})).get("id")
            client.send_request("subscribe", {"cortexToken": token, "session": sid, "streams": ["eeg", "dev"]})
            with self.shared_state["lock"]:
                self.shared_state["client"] = client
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

        # Averaging state
        self.markers = deque()        # buffer pointers
        self.all_epochs = []          # list of all collected epochs for averaging
        self.scrolling_markers = []   # InfiniteLine objects for upper plot
        self.total_packets = 0
        self.flash_timer = 0          # UI effect

        self.setup_ui()
        self.setup_timer()

    def setup_ui(self):
        self.app = QtWidgets.QApplication.instance() or QtWidgets.QApplication([])
        self.main_widget = QtWidgets.QWidget()
        self.layout = QtWidgets.QVBoxLayout(self.main_widget)
        self.layout.setContentsMargins(5, 5, 5, 5)
        self.layout.setSpacing(2)
        self.main_widget.setWindowTitle("Day 14: Epoch Averaging (Signal Extraction)")
        self.main_widget.resize(1100, 900)
        self.main_widget.setStyleSheet("background-color: #0b0b14;")

        # SLIM HEADER
        top_bar = QtWidgets.QHBoxLayout()
        title = QtWidgets.QLabel("DAY 14: EPOCH AVERAGER")
        title.setStyleSheet("color: #00d4ff; font-weight: bold; font-size: 11pt;")
        top_bar.addWidget(title)
        top_bar.addStretch()
        self.status_label = QtWidgets.QLabel("CONNECTING...")
        self.status_label.setStyleSheet("color: #777; font-family: Consolas; font-size: 9pt;")
        top_bar.addWidget(self.status_label)
        top_bar.addSpacing(20)
        self.cq_indicators = {}
        for ch in CHANNEL_NAMES:
            lbl = QtWidgets.QLabel(ch)
            lbl.setFixedSize(45, 18)
            lbl.setAlignment(QtCore.Qt.AlignCenter)
            lbl.setStyleSheet("background-color: #222; color: #555; border-radius: 3px; font-size: 8pt; font-weight: bold;")
            self.cq_indicators[ch] = lbl
            top_bar.addWidget(lbl)
        self.layout.addLayout(top_bar)

        # AVERAGING DASHBOARD
        dash = QtWidgets.QFrame()
        dash.setStyleSheet("background-color: #16162a; border-radius: 8px; border: 1px solid #30475e; padding: 5px;")
        dash_layout = QtWidgets.QHBoxLayout(dash)

        self.stim_box = QtWidgets.QFrame()
        self.stim_box.setFixedSize(60, 40)
        self.stim_box.setStyleSheet("background-color: #000; border: 2px solid #555; border-radius: 5px;")
        dash_layout.addWidget(self.stim_box)
        
        trigger_btn = QtWidgets.QPushButton("⚡ TRIGGER FLASH")
        trigger_btn.setMinimumSize(160, 40)
        trigger_btn.setStyleSheet("background-color: #0088aa; color: white; font-weight: bold; font-size: 10pt; border-radius: 5px;")
        trigger_btn.setCursor(QtCore.Qt.PointingHandCursor)
        trigger_btn.clicked.connect(self.trigger_flash)
        dash_layout.addWidget(trigger_btn)

        self.trial_counter = QtWidgets.QLabel("TRIALS: 0")
        self.trial_counter.setStyleSheet("color: #ffffff; font-weight: bold; font-size: 12pt; margin-left: 15px;")
        self.trial_counter.setMinimumWidth(100)
        dash_layout.addWidget(self.trial_counter)

        reset_btn = QtWidgets.QPushButton("↺ RESET AVERAGE")
        reset_btn.setMinimumSize(130, 30)
        reset_btn.setStyleSheet("background-color: #444; color: #ccc; font-weight: bold; font-size: 8pt; border-radius: 4px;")
        reset_btn.setCursor(QtCore.Qt.PointingHandCursor)
        reset_btn.clicked.connect(self.reset_average)
        dash_layout.addWidget(reset_btn)

        dash_layout.addStretch()
        self.layout.addWidget(dash)

        # PLOT AREA
        self.canvas = pg.GraphicsLayoutWidget()
        self.layout.addWidget(self.canvas)
        
        # Upper Main Plot
        self.p1 = self.canvas.addPlot(row=0, col=0)
        self.p1.setLabel("left", "Continuous Stream")
        self.p1.showGrid(x=True, y=True, alpha=0.3)
        self.p1.setYRange(-200, 1000)
        
        # Lower Averaging Plot
        self.p2 = self.canvas.addPlot(row=1, col=0)
        self.p2.setLabel("left", "Grand Average (ERP Construction)")
        self.p2.setLabel("bottom", "Time (Samples / ms)")
        self.p2.showGrid(x=True, y=True, alpha=0.3)
        self.p2.setXRange(0, EPOCH_LEN_SAMPLES)
        self.p2.setYRange(-50, 50)
        self.p2.addLegend()

        # Stimulus Vertical Line
        v_line = pg.InfiniteLine(pos=PRE_SAMPLES, angle=90, pen=pg.mkPen('#ff3333', width=2, style=QtCore.Qt.DashLine))
        self.p2.addItem(v_line)

        self.curves = []
        self.avg_curves = []
        self.buf = None
        self.visible_samples = int(SECONDS_VISIBLE * SAMPLING_RATE_FALLBACK)

    def trigger_flash(self):
        self.flash_timer = 5
        if self.buf is not None:
            self.markers.append(self.visible_samples - 1)
            line = pg.InfiniteLine(pos=self.visible_samples - 1, angle=90, pen=pg.mkPen('#ff4444', width=2))
            self.p1.addItem(line)
            self.scrolling_markers.append(line)

    def reset_average(self):
        self.all_epochs = []
        self.trial_counter.setText("TRIALS: 0")
        for c in self.avg_curves:
            c.setData([])

    def setup_timer(self):
        self.timer = QtCore.QTimer()
        self.timer.timeout.connect(self.update_plot)
        self.timer.start(int(1000/UI_FPS))

    def update_plot(self):
        with self.shared_state["lock"]:
            sr, err, client = self.shared_state["ready"], self.shared_state["error"], self.shared_state["client"]
        if err: self.status_label.setText(f"ERR: {err}"); return
        if not sr: self.status_label.setText("CONNECTING..."); return
            
        raw = client.get_eeg_messages()
        if not raw: return
        self.total_packets += len(raw)
        self.status_label.setText(f"{self.total_packets:,} pkts | AVERAGING IN PROGRESS")

        # UI Flash
        if self.flash_timer > 0:
            self.stim_box.setStyleSheet("background-color: #ffffff; border: 2px solid #00ffff;")
            self.flash_timer -= 1
        else:
            self.stim_box.setStyleSheet("background-color: #000; border: 2px solid #555;")

        rows = [extract_channels(m) for m in raw if extract_channels(m)]
        if not rows: return
        
        if self.buf is None:
            v_s = int(SECONDS_VISIBLE * SAMPLING_RATE_FALLBACK)
            self.buf = np.zeros((CHANNEL_COUNT, v_s), dtype=np.float32)
            pals = ['#0FF', '#F0F', '#FF0', '#0F0', '#F80']
            for i in range(CHANNEL_COUNT):
                self.curves.append(self.p1.plot(pen=pg.mkPen(pals[i], width=0.8)))
                self.avg_curves.append(self.p2.plot(name=CHANNEL_NAMES[i], pen=pg.mkPen(pals[i], width=2.5)))

        blk = np.asarray(rows, dtype=np.float32).T
        n = blk.shape[1]
        if n >= self.buf.shape[1]: self.buf[:] = blk[:, -self.buf.shape[1]:]
        else:
            self.buf[:, :-n] = self.buf[:, n:]
            self.buf[:, -n:] = blk
            for i in range(len(self.markers)): self.markers[i] -= n
            for line in self.scrolling_markers[:]:
                new_pos = line.value() - n
                if new_pos < 0:
                    self.p1.removeItem(line); self.scrolling_markers.remove(line)
                else: line.setValue(new_pos)

        filt = self.filter_pipeline.process(self.buf)
        for i, c in enumerate(self.curves): c.setData(filt[i] + i * CHANNEL_OFFSET)

        # Averaging Logic
        if self.markers:
            m_idx = self.markers[0]
            if m_idx + int(EPOCH_POST_STIM_S * SAMPLING_RATE_FALLBACK) < self.visible_samples:
                start = m_idx - PRE_SAMPLES
                end = start + EPOCH_LEN_SAMPLES
                if start >= 0 and end <= self.visible_samples:
                    epoch = filt[:, start:end]
                    # Baseline Correct
                    epoch = epoch - np.mean(epoch[:, :PRE_SAMPLES], axis=1, keepdims=True)
                    self.all_epochs.append(epoch)
                    self.markers.popleft()
                    self.trial_counter.setText(f"TRIALS: {len(self.all_epochs)}")

                    # Update the Grand Average
                    if len(self.all_epochs) > 0:
                        grand_average = np.mean(self.all_epochs, axis=0)
                        for i, c in enumerate(self.avg_curves):
                            c.setData(grand_average[i])

        # CQ Indicators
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
        self.app.exec_() if hasattr(QtWidgets.QApplication, "exec") else self.app.exec_()

if __name__ == "__main__":
    RealtimeEEGPlotter().run()
