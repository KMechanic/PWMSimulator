# Day 17 — PWMSimulator Setup Guide (macOS M4)

## Step 0 — Prerequisites (one-time, already done if you've done previous days)
Make sure you have Python 3 installed. Check it:
```bash
python3 --version
```
You should see Python 3.11 or 3.12. If not, install it from python.org.

---

## Step 1 — Create a virtual environment (venv)

A virtual environment is a **private sandbox** for your project's packages.
It keeps your system Python clean and prevents version conflicts between projects.

```bash
# Go to your project folder first (change this path to wherever you keep your days)
cd ~/Desktop/buildcored/day17

# Create the virtual environment
# "venv" is the built-in Python tool. ".venv" is the folder name (hidden by default)
python3 -m venv .venv
```

You should now see a `.venv` folder in that directory.

---

## Step 2 — Activate the venv

Every time you open a new terminal and want to work on this project, run:

```bash
source .venv/bin/activate
```

Your terminal prompt will change to show `(.venv)` at the start:
```
(.venv) yourname@MacBook day17 %
```

That `(.venv)` prefix = you are INSIDE the sandbox. Anything you install
now goes into `.venv/` and doesn't touch the rest of your system.

---

## Step 3 — Install the packages

```bash
# Install matplotlib (plots), numpy (math arrays)
pip install matplotlib numpy

# Install mediapipe at the exact version required by this course
pip install mediapipe==0.10.33
```

> Note: mediapipe 0.10.33 is a large package (~500 MB). Be patient.
> On M4 it installs the Apple Silicon (arm64) wheel automatically.

Verify the installs:
```bash
pip list | grep -E "matplotlib|numpy|mediapipe"
```

---

## Step 4 — Copy the simulator file here

Place `main.py` into your `day17` folder.

---

## Step 5 — Run it

```bash
python dmain.py
```

A window will open with two PWM channels, two sliders, two LEDs,
and a stats bar at the bottom.

---

## Step 6 — Deactivate when done

```bash
deactivate
```

The prompt goes back to normal. Your system Python is untouched.

---

## Common fixes

| Problem | Fix |
|---|---|
| `ModuleNotFoundError: No module named 'tkinter'` | `brew install python-tk` |
| Plot window doesn't open | Make sure you're NOT in a SSH session. Run locally. |
| Animation flickers badly | Add `blit=True` to `FuncAnimation` if you add one |
| `mediapipe` build error on M4 | Upgrade pip first: `pip install --upgrade pip` then retry |

---

## README — Project Summary

**What it does:**
Interactive PWM (Pulse Width Modulation) simulator. Two independent channels
at 1000 Hz and 300 Hz. Each slider controls duty cycle from 0–100%.
The square wave updates live. Average voltage is computed and displayed.
A virtual LED brightens and dims proportionally.

**Your addition (TODO #1):**
Added Channel 2 at 300 Hz with its own slider, waveform panel, and LED.
Demonstrates that PWM channels are independent and different frequencies
produce visually different pulse widths on screen.

**Hardware connection:**
On a Raspberry Pi Pico, this code directly maps to:
```python
from machine import Pin, PWM
pwm1 = PWM(Pin(15))
pwm1.freq(1000)
pwm1.duty_u16(32767)   # 50% duty cycle (32767 / 65535 ≈ 0.5)
```
The `duty_u16()` value shown in the stats bar IS the real Pico command.

**Tech stack:** Python 3, matplotlib, numpy, tkinter (via matplotlib backend)