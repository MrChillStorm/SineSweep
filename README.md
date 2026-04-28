# 🎧 Sine Sweep — Headphone EQ Tester

![SineSweep UI](SineSweep.png)

A minimal, no-frills sine tone generator for manually sweeping the 20 Hz–20 kHz audible band. Built in Python with PyQt6 and sounddevice. Useful for testing headphone frequency response, EQ profiles, channel balance, and driver faults by ear.

![Python](https://img.shields.io/badge/python-3.9%2B-blue) ![PyQt6](https://img.shields.io/badge/PyQt6-6.x-green) ![Platform](https://img.shields.io/badge/platform-macOS%20%7C%20Linux%20%7C%20Windows-lightgrey)

---

## Features

- **Logarithmic frequency dial** — Sweeps 20 Hz to 20 kHz on a perceptual log scale, so every decade of the spectrum gets equal rotational travel
- **Digital frequency readout** — Large, precise display in Hz (below 1 kHz) or kHz (above), monospace green-on-black
- **Per-channel mute** — Independent L / R toggles let you isolate each ear to check driver matching, channel imbalance, or EQ asymmetry
- **Scroll wheel control** — Fine-tune frequency with the scroll wheel; hold **Shift** for coarser jumps
- **Click-free start/stop** — Short linear ramp-in and ramp-out on playback toggle to avoid transient pops
- **Phase-continuous output** — Phase is preserved as you turn the dial, so there are no discontinuities mid-sweep
- **Auto sample-rate detection** — Uses your system's default output device and its native sample rate

---

## Requirements

```
Python 3.9+
numpy
sounddevice
PyQt6
```

Install dependencies with pip:

```bash
pip install numpy sounddevice PyQt6
```

On Linux you may also need PortAudio:

```bash
# Debian / Ubuntu
sudo apt install libportaudio2

# Arch
sudo pacman -S portaudio

# Fedora
sudo dnf install portaudio
```

---

## Usage

```bash
python sine_sweep.py
```

1. Click **Start** to begin tone output
2. Turn the dial (or scroll) to sweep through frequencies
3. Use **◀ L** and **R ▶** buttons to mute individual channels
4. Click **Stop** when done

### Scroll wheel shortcuts

| Action | Behaviour |
|---|---|
| Scroll up / down | Fine frequency step |
| Shift + scroll | Coarse frequency step |

---

## Typical use cases

**Frequency response check** — Slowly sweep from 20 Hz upward while listening for roll-off, resonances, or uneven loudness across the band. Compare left and right ears.

**EQ profile verification** — Apply an EQ preset in your DAW or system audio, then sweep to confirm the expected boosts and cuts are audible where they should be.

**Channel isolation** — Mute one channel at a time to verify there is no crosstalk or driver fault on the silent side.

**Driver fault detection** — Rattle, buzz, or distortion at a specific frequency often points to a loose driver component. A sine sweep makes these easy to locate precisely.

**Left/right matching** — Set a frequency, mute one channel, note perceived loudness, then swap. Repeat across the band to spot asymmetric driver aging or EQ drift.

---

## Controls reference

| Control | Range | Notes |
|---|---|---|
| Frequency dial | 20 Hz – 20 kHz | Log scale |
| Scroll (normal) | ±1 internal step | ~0.05 % of log range per notch |
| Scroll (Shift) | ±10 internal steps | Coarser sweep |
| L / R buttons | On / Off | Toggle per-channel output |
| Start / Stop | — | Ramped to avoid clicks |

---

## Notes

- Output level is fixed at a conservative gain (≈ 35 % of full scale). Be careful with high-sensitivity IEMs — start at low system volume and raise gradually.
- The tool outputs a pure sine wave only. There is no noise, distortion, or harmonic content by design.
- Sample rate is detected automatically from your system's default output device. If detection fails, it falls back to 48 000 Hz.

---

## License

MIT — do whatever you like with it.
