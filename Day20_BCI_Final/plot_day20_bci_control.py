"""
Day 20: Real-time BCI Control (The Final Mental Command)
Transform Focus and Calm indices into Physical Movement of a virtual object.
The ultimate demonstration of Brain-Computer Interfacing (BCI).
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

class BCIControlVisualizer:
    def __init__(self):
        from eeg_filters import EEGFilterPipeline
        self.filter_pipeline = EEGFilterPipeline()
        self.shared_state = {"lock": threading.Lock(), "ready": False, "error": None, "client": None}
        self.session_manager = CortexSessionManager(self.shared_state)
        self.session_manager.start()

        # State Variables
        self.smooth_focus = 0.0
        self.smooth_calm = 0.0
        self.ball_x = 0.0 # Center
        self.score_focus = 0.0
        self.score_calm = 0.0
        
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
        self.layout.setContentsMargins(10, 10, 10, 10)
        self.main_widget.setWindowTitle("Day 20: Final Mental Challenge - Real-time BCI Control")
        self.main_widget.resize(1100, 850)
        self.main_widget.setStyleSheet("background-color: #050510;")
        # Fix Keyboard Focus
        self.main_widget.setFocusPolicy(QtCore.Qt.StrongFocus)
        self.main_widget.keyPressEvent = self.on_key_press

        # HEADER (PRO)
        top_bar = QtWidgets.QHBoxLayout()
        title = QtWidgets.QLabel("THE FINAL CHALLENGE: MENTAL CONTROL ARENA")
        title.setStyleSheet("color: #00d4ff; font-weight: bold; font-size: 14pt; letter-spacing: 2px;")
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

        # TARGET DASH
        score_dash = QtWidgets.QFrame()
        score_dash.setStyleSheet("background: #101026; border-radius: 10px; border: 1px solid #30475e; padding: 15px;")
        score_layout = QtWidgets.QHBoxLayout(score_dash)
        
        def make_score(label, color):
            box = QtWidgets.QVBoxLayout()
            l = QtWidgets.QLabel(label)
            l.setStyleSheet("color: #aaa; font-weight: bold; font-size: 9pt;")
            v = QtWidgets.QLabel("00:00")
            v.setStyleSheet(f"color: {color}; font-weight: bold; font-size: 20pt; font-family: Consolas;")
            box.addWidget(l); box.addWidget(v)
            return box, v

        box_f, self.score_f_label = make_score("TIME IN FOCUS ZONE", "#00d4ff")
        score_layout.addLayout(box_f)
        score_layout.addSpacing(50)
        
        # Center Status
        self.state_pill = QtWidgets.QLabel("READY TO PLAY")
        self.state_pill.setAlignment(QtCore.Qt.AlignCenter)
        self.state_pill.setStyleSheet("color: #ffffff; font-weight: bold; font-size: 16pt; padding: 10px; background: #222; border-radius: 10px; border: 2px solid #444;")
        self.state_pill.setFixedHeight(60)
        score_layout.addWidget(self.state_pill, 1)
        
        score_layout.addSpacing(50)
        box_c, self.score_c_label = make_score("TIME IN CALM ZONE", "#55ff55")
        score_layout.addLayout(box_c)
        
        self.layout.addWidget(score_dash)

        # MENTAL ARENA (The Game)
        self.canvas = pg.GraphicsLayoutWidget()
        self.layout.addWidget(self.canvas)
        
        self.p_arena = self.canvas.addPlot()
        self.p_arena.setXRange(-5, 5); self.p_arena.setYRange(-3, 3)
        self.p_arena.hideAxis('left'); self.p_arena.hideAxis('bottom')
        self.p_arena.setAspectLocked()
        
        # Gates (Targets)
        focus_gate = QtWidgets.QGraphicsRectItem(3.5, -2, 1, 4)
        focus_gate.setPen(pg.mkPen('#00d4ff', width=3))
        focus_gate.setBrush(pg.mkBrush('#00d4ff', alpha=40))
        self.p_arena.addItem(focus_gate)
        
        calm_gate = QtWidgets.QGraphicsRectItem(-4.5, -2, 1, 4)
        calm_gate.setPen(pg.mkPen('#55ff55', width=3))
        calm_gate.setBrush(pg.mkBrush('#55ff55', alpha=40))
        self.p_arena.addItem(calm_gate)
        
        # Labels for Gates
        lbl_f = pg.TextItem("PUSH (FOCUS)", color="#00d4ff", anchor=(0.5, 0))
        lbl_f.setPos(4, 2.2); self.p_arena.addItem(lbl_f)
        lbl_c = pg.TextItem("PULL (CALM)", color="#55ff55", anchor=(0.5, 0))
        lbl_c.setPos(-4, 2.2); self.p_arena.addItem(lbl_c)
        
        # THE BRAIN BALL
        self.ball = pg.ScatterPlotItem(size=60, brush=pg.mkBrush('#fff', alpha=200))
        self.p_arena.addItem(self.ball)
        self.ball.setData([0], [0])
        
        # Center Line
        self.p_arena.addItem(pg.InfiniteLine(pos=0, angle=90, pen=pg.mkPen('#333', width=1, style=QtCore.Qt.DashLine)))

        # CONTROLS
        ctrl_bar = QtWidgets.QHBoxLayout()
        btn_reset = QtWidgets.QPushButton("RESET CHALLENGE")
        btn_reset.setStyleSheet("background: #333; color: white; padding: 10px; border-radius: 5px;")
        btn_reset.clicked.connect(self.reset_challenge)
        ctrl_bar.addWidget(btn_reset)
        ctrl_bar.addStretch()
        
        btn_blink = QtWidgets.QPushButton("👁 BLINK")
        btn_blink.setFixedHeight(40); btn_blink.setFixedWidth(80)
        btn_blink.setStyleSheet("background: #850; color: white; border-radius: 5px;")
        btn_blink.clicked.connect(lambda: setattr(self, 'inject_blink_frames', 8))
        ctrl_bar.addWidget(btn_blink)
        
        btn_jaw = QtWidgets.QPushButton("😬 JAW")
        btn_jaw.setFixedHeight(40); btn_jaw.setFixedWidth(80)
        btn_jaw.setStyleSheet("background: #800; color: white; border-radius: 5px;")
        btn_jaw.clicked.connect(lambda: setattr(self, 'inject_jaw_frames', 20))
        ctrl_bar.addWidget(btn_jaw)
        
        self.layout.addLayout(ctrl_bar)

        self.data_buf = None
        self.total_packets = 0

    def on_key_press(self, event):
        """Simulation keys for Virtual Device interaction."""
        if event.key() == QtCore.Qt.Key_F: # Focus
            self.smooth_focus = 85.0
            self.smooth_calm = 10.0
        elif event.key() == QtCore.Qt.Key_C: # Calm
            self.smooth_calm = 85.0
            self.smooth_focus = 10.0
        elif event.key() == QtCore.Qt.Key_B: # Blink
            self.inject_blink_frames = 8
        elif event.key() == QtCore.Qt.Key_J: # Jaw
            self.inject_jaw_frames = 20
        elif event.key() == QtCore.Qt.Key_R: # Reset
            self.reset_challenge()

    def reset_challenge(self):
        self.score_focus = 0.0
        self.score_calm = 0.0
        self.ball_x = 0.0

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
        # Even if no messages, we update the ball physics
        self.physics_step()
        
        if not raw: return
        self.total_packets += len(raw)
        self.status_label.setText(f"ONLINE | {self.total_packets:,} pkts")

        rows = [extract_channels(m) for m in raw if extract_channels(m)]
        if not rows: return
        
        v_s = int(5 * SAMPLING_RATE_FALLBACK)
        if self.data_buf is None: self.data_buf = np.zeros((CHANNEL_COUNT, v_s), dtype=np.float32)

        blk = np.asarray(rows, dtype=np.float32).T
        n = blk.shape[1]

        # Artifact Simulation (Increased Intensity for Showability)
        if self.inject_blink_frames > 0:
            amp = 500.0 * np.sin(np.pi * (1.0 - self.inject_blink_frames/15.0))
            # Inject into more samples and more channels (AF3=0, AF4=4, T7=1, T8=3)
            blk[[0, 1, 3, 4], -min(n, 20):] += amp
            self.inject_blink_frames -= 1
        if self.inject_jaw_frames > 0:
            # High frequency noise injection
            blk[:, -min(n, 20):] += np.random.randn(CHANNEL_COUNT, min(n, 20)) * 250.0
            self.inject_jaw_frames -= 1

        if n >= v_s: self.data_buf[:] = blk[:, -v_s:]
        else:
            self.data_buf[:, :-n] = self.data_buf[:, n:]
            self.data_buf[:, -n:] = blk

        f_data = self.filter_pipeline.process(self.data_buf)
        
        from scipy.signal import welch
        if f_data.shape[1] >= 128:
            fx, p = welch(f_data, SAMPLING_RATE_FALLBACK, nperseg=128, axis=1)
            
            t_f, a_f, b_f, g_f = np.where((fx>=4)&(fx<=7))[0], np.where((fx>=8)&(fx<=13))[0], np.where((fx>=14)&(fx<=30))[0], np.where((fx>=30)&(fx<=45))[0]
            
            if all(len(f)>0 for f in [t_f, a_f, b_f]):
                tp, ap, bp, gp = np.mean(p[:, t_f]), np.mean(p[:, a_f]), np.mean(p[:, b_f]), np.mean(p[:, g_f])
                
                f_norm = np.clip((bp/(tp+ap+0.1) - 0.2) * 80.0, 0, 100)
                c_norm = np.clip((ap/(bp+0.1) - 0.3) * 100.0, 0, 100)
                
                self.smooth_focus = 0.9 * self.smooth_focus + 0.1 * f_norm
                self.smooth_calm = 0.9 * self.smooth_calm + 0.1 * c_norm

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

    def physics_step(self):
        """Update the ball position based on the mental command."""
        # Sensitivity scaling
        v_f = (self.smooth_focus / 100.0)
        v_c = (self.smooth_calm / 100.0)
        
        # Net Force
        # If both are active, they cancel out. 
        # Focus pushes Right (+), Calm pushes Left (-)
        force = (v_f * 0.15) - (v_c * 0.15)
        
        self.ball_x += force
        
        # Friction (Drift back to center)
        drift = self.ball_x * 0.03
        self.ball_x -= drift
        
        # Limit Arena Bounds
        self.ball_x = np.clip(self.ball_x, -4.2, 4.2)
        
        # Jitter Effect (If artifact detected, ball shakes)
        offset_y = 0.0
        if self.blink_warn_frames > 0 or self.jaw_warn_frames > 0:
            offset_y = (np.random.random() - 0.5) * 0.5 # Shake Y
            self.ball_x += (np.random.random() - 0.5) * 0.5 # Shake X (adds disruption)
        
        self.ball.setData([self.ball_x], [offset_y])
        
        # Scoring Logic
        if self.ball_x > 3.0: # Focus Gate
            self.score_focus += (1.0 / UI_FPS)
            self.state_pill.setText("🎯 PUSHING: FOCUS ZONE")
            self.state_pill.setStyleSheet("color: #00d4ff; font-weight: bold; font-size: 16pt; background: #002233; border: 2px solid #00d4ff; border-radius: 10px;")
            self.ball.setBrush(pg.mkBrush('#00d4ff'))
        elif self.ball_x < -3.0: # Calm Gate
            self.score_calm += (1.0 / UI_FPS)
            self.state_pill.setText("🧘 PULLING: CALM ZONE")
            self.state_pill.setStyleSheet("color: #55ff55; font-weight: bold; font-size: 16pt; background: #002200; border: 2px solid #55ff55; border-radius: 10px;")
            self.ball.setBrush(pg.mkBrush('#55ff55'))
        else:
            self.state_pill.setText("CENTERED: CONCENTRATE TO MOVE")
            self.state_pill.setStyleSheet("color: #aaa; font-weight: bold; font-size: 16pt; background: #222; border: 2px solid #444; border-radius: 10px;")
            self.ball.setBrush(pg.mkBrush('#fff', alpha=150))

        # Update Labels
        self.score_f_label.setText(f"{int(self.score_focus // 60):02d}:{int(self.score_focus % 60):02d}")
        self.score_c_label.setText(f"{int(self.score_calm // 60):02d}:{int(self.score_calm % 60):02d}")

    def run(self):
        self.main_widget.show()
        self.app.exec_()

if __name__ == "__main__":
    BCIControlVisualizer().run()
