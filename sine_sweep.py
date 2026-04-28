#!/usr/bin/env python3

# Sine Tone Generator — Headphone EQ / Sweep Tester
# Pure sine wave, 20 Hz–20 kHz, per-channel enable/disable

import sys
import numpy as np
import sounddevice as sd
from PyQt6.QtWidgets import (
    QApplication, QMainWindow, QWidget, QVBoxLayout, QHBoxLayout, QLabel,
    QDial, QPushButton, QGroupBox, QCheckBox)
from PyQt6.QtCore import Qt, QRectF
from PyQt6.QtGui import (
    QColor, QPainter, QPen, QFont, QFontDatabase, QBrush
)
import math


MONO_FAMILY = "Courier"


def find_monospace_family():
    try:
        fixed = QFontDatabase.families(QFontDatabase.WritingSystem.Latin)
        preferred = ["Menlo", "Monaco", "SF Mono", "Courier New", "Courier"]
        for fam in preferred:
            if fam in fixed:
                return fam
    except Exception:
        pass
    return "Courier"


# ---------------------------------------------------------------------------
# Logarithmic dial: maps 0–1000 linearly to 20–20000 Hz (log scale)
# ---------------------------------------------------------------------------
DIAL_STEPS = 10000
FREQ_MIN = 20.0
FREQ_MAX = 20000.0
LOG_MIN = math.log10(FREQ_MIN)
LOG_MAX = math.log10(FREQ_MAX)


def dial_to_freq(val: int) -> float:
    """Map integer dial value [0, DIAL_STEPS] → frequency [20, 20000] Hz (log)."""
    t = val / DIAL_STEPS
    return 10 ** (LOG_MIN + t * (LOG_MAX - LOG_MIN))


def freq_to_dial(freq: float) -> int:
    """Map frequency [20, 20000] Hz → dial value [0, DIAL_STEPS] (log)."""
    t = (math.log10(max(FREQ_MIN, min(FREQ_MAX, freq))) - LOG_MIN) / (LOG_MAX - LOG_MIN)
    return int(round(t * DIAL_STEPS))


# ---------------------------------------------------------------------------
# Knob widget (from original, unchanged visuals)
# ---------------------------------------------------------------------------
class GlowDial(QDial):
    def __init__(self, parent=None, line_color="#4CAF50", knob_color="#1E1E1E",
                 text_color="#C7F464", accent_color="#7AFF37"):
        super().__init__(parent)
        self.line_color = QColor(line_color)
        self.knob_color = QColor(knob_color)
        self.text_color = QColor(text_color)
        self.accent_color = QColor(accent_color)
        self.setNotchesVisible(False)
        self.setMinimumSize(160, 160)
        self.setWrapping(False)
        self.setFocusPolicy(Qt.FocusPolicy.StrongFocus)

    def paintEvent(self, event):
        painter = QPainter(self)
        try:
            painter.setRenderHint(QPainter.RenderHint.Antialiasing)
            size = min(self.width(), self.height())
            center = self.rect().center()
            outer_radius = size / 2 - 4
            knob_radius = outer_radius * 0.65
            rect = QRectF(center.x() - outer_radius, center.y() - outer_radius,
                          outer_radius * 2, outer_radius * 2)
            knob_rect = QRectF(center.x() - knob_radius, center.y() - knob_radius,
                               knob_radius * 2, knob_radius * 2)
            span_angle = 270
            start_angle = 135
            angle_range = self.maximum() - self.minimum()
            angle = 0
            if angle_range > 0:
                angle = (self.value() - self.minimum()) / angle_range * span_angle

            # Background ring
            painter.setBrush(QBrush(QColor("#1A1A1A")))
            painter.setPen(QPen(QColor("#3A3A3A"), 1))
            painter.drawEllipse(rect.adjusted(2, 2, -2, -2))
            painter.setPen(QPen(QColor("#C7F464"), 1.5))
            painter.drawEllipse(rect.adjusted(-1, -1, 1, 1))

            # Sweep line
            arc_rect = rect.adjusted(6, 6, -6, -6)
            line_pen = QPen(self.line_color, 3)
            line_pen.setCapStyle(Qt.PenCapStyle.RoundCap)
            painter.setPen(line_pen)
            painter.setBrush(Qt.BrushStyle.NoBrush)
            start_arc = int((90 - (start_angle + angle)) * 16)
            span_arc = int(angle * 16)
            painter.drawArc(arc_rect, start_arc, span_arc)

            # Tick marks (log-scale aware: 20, 50, 100, 200, 500, 1k, 2k, 5k, 10k, 20k)
            tick_freqs = [20, 50, 100, 200, 500, 1000, 2000, 5000, 10000, 20000]
            tick_rect = rect.adjusted(8, 8, -8, -8)
            for tf in tick_freqs:
                t = (math.log10(tf) - LOG_MIN) / (LOG_MAX - LOG_MIN)
                tick_angle = start_angle + t * span_angle - 90
                rad = math.radians(tick_angle)
                x1 = center.x() + tick_rect.width() / 2 * math.cos(rad)
                y1 = center.y() + tick_rect.height() / 2 * math.sin(rad)
                is_decade = tf in (20, 200, 2000, 20000, 100, 1000, 10000)
                tick_len = 10 if is_decade else 6
                pen_w = 2 if is_decade else 1
                painter.setPen(QPen(self.accent_color, pen_w))
                x2 = center.x() + (tick_rect.width() / 2 - tick_len) * math.cos(rad)
                y2 = center.y() + (tick_rect.height() / 2 - tick_len) * math.sin(rad)
                painter.drawLine(int(x1), int(y1), int(x2), int(y2))

            # Main knob
            painter.setBrush(QBrush(QColor("#2A2A2A")))
            painter.setPen(QPen(QColor("#3A3A3A"), 1))
            painter.drawEllipse(knob_rect)
            painter.setPen(QPen(QColor("#C7F464"), 1.5))
            painter.drawArc(knob_rect.adjusted(1, 1, -2, -2), 0, 360 * 16)

            # Indicator line
            painter.setPen(QPen(QColor("#C7F464"), 4))
            painter.setBrush(Qt.BrushStyle.NoBrush)
            indicator_length = int(knob_radius * 0.55)
            painter.save()
            painter.translate(center)
            painter.rotate(start_angle + angle)
            painter.drawLine(0, 0, 0, -indicator_length)
            painter.restore()

            # Center dot
            painter.setBrush(QBrush(QColor("#7AFF37")))
            painter.setPen(QPen(QColor("#1E1E1E"), 1))
            painter.drawEllipse(center.x() - 3, center.y() - 3, 6, 6)

        finally:
            painter.end()

    def wheelEvent(self, event):
        delta = event.angleDelta().y()
        if delta == 0:
            return
        # Fine: 1 step; shift held: 10 steps
        mod = QApplication.keyboardModifiers()
        step = 10 if (mod & Qt.KeyboardModifier.ShiftModifier) else 1
        steps = (delta // 120) * step or (step if delta > 0 else -step)
        self.setValue(max(self.minimum(), min(self.maximum(), self.value() + steps)))
        event.accept()


# ---------------------------------------------------------------------------
# Digital frequency readout widget
# ---------------------------------------------------------------------------
class FreqReadout(QWidget):
    def __init__(self, parent=None):
        super().__init__(parent)
        self.freq = 1000.0
        self.setMinimumSize(280, 90)

    def set_freq(self, freq: float):
        self.freq = freq
        self.update()

    def paintEvent(self, _event):
        painter = QPainter(self)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)
        rect = self.rect()
        w, h = rect.width(), rect.height()

        # Background panel
        bg = QColor("#0D1A0D")
        painter.fillRect(rect, bg)
        painter.setPen(QPen(QColor("#2A4A2A"), 1))
        painter.drawRect(rect.adjusted(0, 0, -1, -1))

        # Format frequency string
        freq = self.freq
        if freq < 1000.0:
            main_text = f"{freq:.1f}"
            unit_text = " Hz"
        else:
            main_text = f"{freq / 1000:.4f}".rstrip('0').rstrip('.')
            unit_text = " kHz"

        # Main number
        num_font = QFont(MONO_FAMILY, 32, QFont.Weight.Bold)
        painter.setFont(num_font)
        painter.setPen(QColor("#7AFF37"))
        fm = painter.fontMetrics()
        num_w = fm.horizontalAdvance(main_text)

        # Unit
        unit_font = QFont(MONO_FAMILY, 16, QFont.Weight.Normal)
        painter.setFont(unit_font)
        unit_fm = painter.fontMetrics()
        unit_w = unit_fm.horizontalAdvance(unit_text)

        total_w = num_w + unit_w
        x_start = (w - total_w) // 2
        y_base = h // 2 + fm.ascent() // 2 - 4

        painter.setFont(num_font)
        painter.setPen(QColor("#7AFF37"))
        painter.drawText(x_start, y_base, main_text)

        painter.setFont(unit_font)
        painter.setPen(QColor("#4CAF50"))
        painter.drawText(x_start + num_w, y_base, unit_text)

        painter.end()


# ---------------------------------------------------------------------------
# Channel toggle button
# ---------------------------------------------------------------------------
class ChannelButton(QPushButton):
    def __init__(self, label, parent=None):
        super().__init__(label, parent)
        self.setCheckable(True)
        self.setChecked(True)
        self.setFixedSize(90, 36)
        self._update_style()
        self.toggled.connect(lambda _: self._update_style())

    def _update_style(self):
        if self.isChecked():
            self.setStyleSheet(
                "QPushButton { background: #1E3A1E; border: 1.5px solid #4CAF50; "
                "color: #7AFF37; border-radius: 4px; font-weight: bold; font-size: 13px; }"
                "QPushButton:hover { background: #2A4A2A; }"
            )
        else:
            self.setStyleSheet(
                "QPushButton { background: #1A1A1A; border: 1.5px solid #2E2E2E; "
                "color: #444; border-radius: 4px; font-weight: bold; font-size: 13px; }"
                "QPushButton:hover { background: #222; }"
            )


# ---------------------------------------------------------------------------
# Main window
# ---------------------------------------------------------------------------
class SineSweeper(QMainWindow):
    def __init__(self):
        super().__init__()
        self.setWindowTitle("Sine Tone Generator")
        self.setGeometry(100, 100, 620, 420)

        # Audio state
        try:
            idx = sd.default.device['output']
            if idx is None or idx < 0:
                for i, dev in enumerate(sd.query_devices()):
                    if dev['max_output_channels'] > 0:
                        idx = i
                        break
                else:
                    idx = 0
            self.sample_rate = sd.query_devices(idx)['default_samplerate']
        except Exception:
            print("Warning: Could not autodetect sample rate → using 48000 Hz")
            self.sample_rate = 48000.0

        self.chunk_size = 1024
        self.freq = 1000.0
        self.phase = 0.0
        self.playing = False
        self.master_gain = 0.35
        self.left_on = True
        self.right_on = True

        self.ramp_samples = int(self.sample_rate * 0.012)
        self.ramping = False
        self.ramp_pos = 0
        self.ramp_direction = 1
        self.stream = None

        self.init_ui()

    # ------------------------------------------------------------------
    def init_ui(self):
        central = QWidget()
        self.setCentralWidget(central)
        root = QVBoxLayout(central)
        root.setContentsMargins(16, 16, 16, 16)
        root.setSpacing(14)

        # ── Top: dial + readout ──────────────────────────────────────
        top = QHBoxLayout()
        top.setSpacing(20)

        # Frequency dial
        dial_box = QGroupBox("Frequency")
        dial_box.setStyleSheet(self.groupbox_style())
        dial_layout = QVBoxLayout()
        dial_layout.setAlignment(Qt.AlignmentFlag.AlignCenter)

        self.dial = GlowDial()
        self.dial.setMinimum(0)
        self.dial.setMaximum(DIAL_STEPS)
        self.dial.setValue(freq_to_dial(self.freq))
        self.dial.valueChanged.connect(self.on_dial_changed)
        dial_layout.addWidget(self.dial, alignment=Qt.AlignmentFlag.AlignCenter)

        hint = QLabel("Shift+scroll for coarse")
        hint.setAlignment(Qt.AlignmentFlag.AlignCenter)
        hint.setStyleSheet("color: #444; font-size: 9px;")
        dial_layout.addWidget(hint)
        dial_box.setLayout(dial_layout)

        # Right side: readout + channel controls
        right_col = QVBoxLayout()
        right_col.setSpacing(12)

        # Digital readout
        readout_box = QGroupBox("Frequency Readout")
        readout_box.setStyleSheet(self.groupbox_style())
        readout_layout = QVBoxLayout()
        self.readout = FreqReadout()
        readout_layout.addWidget(self.readout)
        readout_box.setLayout(readout_layout)

        # Channel enable buttons
        ch_box = QGroupBox("Channels")
        ch_box.setStyleSheet(self.groupbox_style())
        ch_layout = QHBoxLayout()
        ch_layout.setSpacing(10)
        self.left_btn = ChannelButton("◀ L")
        self.right_btn = ChannelButton("R ▶")
        self.left_btn.toggled.connect(self.on_left_toggled)
        self.right_btn.toggled.connect(self.on_right_toggled)
        ch_layout.addStretch()
        ch_layout.addWidget(self.left_btn)
        ch_layout.addWidget(self.right_btn)
        ch_layout.addStretch()
        ch_box.setLayout(ch_layout)

        right_col.addWidget(readout_box)
        right_col.addWidget(ch_box)
        right_col.addStretch()

        top.addWidget(dial_box, 2)
        top.addLayout(right_col, 3)

        # ── Bottom: play button + freq label ─────────────────────────
        bottom = QHBoxLayout()

        self.freq_fine_label = QLabel(self._make_freq_label())
        self.freq_fine_label.setFont(QFont(MONO_FAMILY, 9))
        self.freq_fine_label.setStyleSheet("color: #4CAF50;")

        self.play_btn = QPushButton("Start")
        self.play_btn.clicked.connect(self.toggle_playback)
        self.play_btn.setFixedHeight(36)
        self.play_btn.setStyleSheet(self.play_button_style())

        bottom.addWidget(self.freq_fine_label)
        bottom.addStretch()
        bottom.addWidget(self.play_btn)

        root.addLayout(top)
        root.addLayout(bottom)

        self.setStyleSheet("QMainWindow { background-color: #121212; } "
                           "QWidget { color: #C7F464; background-color: #121212; }")

        # Seed readout
        self.readout.set_freq(self.freq)

    # ------------------------------------------------------------------
    def groupbox_style(self):
        return ("QGroupBox { background: #151515; border: 1px solid #222; "
                "color: #C7F464; font-weight: bold; border-radius: 6px; margin-top: 6px; } "
                "QGroupBox::title { subcontrol-origin: margin; left: 8px; padding: 0 3px; }")

    def play_button_style(self):
        return ("QPushButton { background: qlineargradient(x1:0,y1:0,x2:0,y2:1,"
                "stop:0 #2C3E50,stop:1 #22313F); color: white; border-radius: 4px; "
                "padding: 6px 24px; } QPushButton:hover { background: #2E8B57; }")

    # ------------------------------------------------------------------
    def _make_freq_label(self):
        f = self.freq
        return f"Sine  {f:.2f} Hz  ({f/1000:.4f} kHz)"

    def on_dial_changed(self, val: int):
        self.freq = dial_to_freq(val)
        self.readout.set_freq(self.freq)
        self.freq_fine_label.setText(self._make_freq_label())

    def on_left_toggled(self, checked: bool):
        self.left_on = checked

    def on_right_toggled(self, checked: bool):
        self.right_on = checked

    # ------------------------------------------------------------------
    # Audio
    # ------------------------------------------------------------------
    def generate_audio_chunk(self):
        t = (np.arange(self.chunk_size) / self.sample_rate).astype(np.float32)
        wave = np.sin(2 * np.pi * self.freq * t + self.phase)

        self.phase += 2 * np.pi * self.freq * (self.chunk_size / self.sample_rate)
        self.phase %= 2 * np.pi

        left = wave * (1.0 if self.left_on else 0.0)
        right = wave * (1.0 if self.right_on else 0.0)
        stereo = np.column_stack((left, right)).astype(np.float32)
        stereo *= self.master_gain

        if self.ramping:
            ramp = np.ones(self.chunk_size, dtype=np.float32)
            if self.ramp_direction == 1:
                n = min(self.ramp_samples - self.ramp_pos, self.chunk_size)
                if n > 0:
                    ramp[:n] = np.linspace(self.ramp_pos / self.ramp_samples, 1.0, n)
                    self.ramp_pos += n
                if self.ramp_pos >= self.ramp_samples:
                    self.ramping = False
            else:
                n = min(self.ramp_samples - self.ramp_pos, self.chunk_size)
                if n > 0:
                    ramp[-n:] = np.linspace(1.0 - self.ramp_pos / self.ramp_samples, 0.0, n)
                    self.ramp_pos += n
                if self.ramp_pos >= self.ramp_samples:
                    self.ramping = False
                    self.playing = False
            stereo *= ramp.reshape(-1, 1)

        return stereo.tobytes()

    def _sd_callback(self, outdata, frames, time, status):
        if status:
            print(status, file=sys.stderr)
        chunk = self.generate_audio_chunk()
        audio = np.frombuffer(chunk, dtype=np.float32).reshape(-1, 2)
        outdata[:] = audio

    def start_playback(self):
        if self.stream and self.stream.active:
            return
        self.ramping = True
        self.ramp_direction = 1
        self.ramp_pos = 0
        self.stream = sd.OutputStream(
            samplerate=self.sample_rate,
            channels=2,
            blocksize=self.chunk_size,
            callback=self._sd_callback,
            dtype='float32'
        )
        self.stream.start()
        self.playing = True
        self.play_btn.setText("Stop")

    def stop_playback(self):
        if not (self.stream and self.stream.active):
            return
        self.ramping = True
        self.ramp_direction = -1
        self.ramp_pos = 0
        while self.ramping:
            sd.sleep(10)
        self.stream.stop()
        self.stream.close()
        self.stream = None
        self.playing = False
        self.phase = 0.0
        self.play_btn.setText("Start")

    def toggle_playback(self):
        if not self.playing:
            self.start_playback()
        else:
            self.stop_playback()

    def closeEvent(self, event):
        if self.stream and self.stream.active:
            self.stop_playback()
        event.accept()


# ---------------------------------------------------------------------------
if __name__ == '__main__':
    app = QApplication(sys.argv)
    MONO_FAMILY = find_monospace_family()
    window = SineSweeper()
    window.show()
    sys.exit(app.exec())
