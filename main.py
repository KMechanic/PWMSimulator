"""
╔══════════════════════════════════════════════════════════════╗
║   BUILDCORED ORCAS — Day 17: PWMSimulator (FULL SOLUTION)   ║
║   v2.0-ready | Dual-Channel | Beginner-Annotated            ║
╚══════════════════════════════════════════════════════════════╝

WHAT IS PWM? (Pulse Width Modulation)
──────────────────────────────────────
A microcontroller pin is DIGITAL — it can only be fully ON (3.3V)
or fully OFF (0V). There is no "middle" value.

But what if you want a dimmer LED, or a motor at half speed?

PWM is the trick: the pin switches ON and OFF VERY FAST.
So fast (hundreds to thousands of times per second) that:
  - The human eye sees the average brightness, not the blinking.
  - A motor sees an average force.
  - A capacitor/filter sees an average voltage.

DUTY CYCLE is the star of PWM:
  Duty Cycle (%) = (Time the pin is HIGH / Total period) × 100

  50% duty → pin is HIGH half the time → average = VCC / 2 = 1.65V
  25% duty → pin is HIGH 1/4 of the time → average = VCC / 4 = 0.825V
  100% duty → always HIGH → average = VCC = 3.3V

This simulator shows you Channel 1 (1000 Hz) and Channel 2 (300 Hz)
side by side — each with its own slider, waveform, and LED.

Run: python day17_pwm_simulator.py
"""

# ── IMPORTS ────────────────────────────────────────────────────────────────
# numpy   → fast math; used to build the waveform arrays
# matplotlib → draws all the plots, axes, and animations
# matplotlib.widgets → Slider widget lives here
# matplotlib.patches → Circle and Rectangle shapes for the LED visuals

import numpy as np
import matplotlib.pyplot as plt
import matplotlib.gridspec as gridspec
from matplotlib.widgets import Slider
from matplotlib.patches import Circle, FancyArrow


# ══════════════════════════════════════════════════════════════════════════
# SECTION 1 — CONSTANTS
# These are fixed values that don't change while the program runs.
# ══════════════════════════════════════════════════════════════════════════

VCC = 3.3           # Supply voltage in Volts (Raspberry Pi Pico runs at 3.3V)
                    # On Arduino Uno it would be 5.0V

DISPLAY_CYCLES = 4  # How many full PWM cycles (on/off repetitions) to draw
                    # More cycles → wave looks "zoomed out"
                    # Fewer cycles → wave looks "zoomed in"

SAMPLE_POINTS = 800 # How many dots we calculate per wave
                    # Higher = smoother line, but slightly slower

# ── CHANNEL 1 ─────────────────────────────────────────────────────────────
CH1_FREQ = 1000     # Channel 1 frequency: 1000 Hz = 1 kHz
                    # Typical frequency for dimming an LED
                    # The Pico's analogWrite() defaults are often 1 kHz

CH1_DUTY_INIT = 50  # Starting duty cycle for channel 1 (50%)

# ── CHANNEL 2 (YOUR ADDITION — TODO #1 completed) ─────────────────────────
CH2_FREQ = 300      # Channel 2 frequency: 300 Hz — DIFFERENT from channel 1
                    # On the Pico: machine.PWM(pin2).freq(300)
                    # Notice that with fewer Hz, each period is LONGER
                    # so you see wider pulses on the graph

CH2_DUTY_INIT = 25  # Starting duty cycle for channel 2 (25%)


# ══════════════════════════════════════════════════════════════════════════
# SECTION 2 — MUTABLE STATE
# These are the values that CHANGE when the user drags a slider.
# We keep them as simple floats in global variables.
# (In bigger programs you'd use a class — but globals are fine here.)
# ══════════════════════════════════════════════════════════════════════════

ch1_duty = float(CH1_DUTY_INIT)   # Live duty cycle for channel 1
ch2_duty = float(CH2_DUTY_INIT)   # Live duty cycle for channel 2


# ══════════════════════════════════════════════════════════════════════════
# SECTION 3 — MATH / PHYSICS FUNCTIONS
# Pure functions: they take inputs and return outputs. No side effects.
# ══════════════════════════════════════════════════════════════════════════

def generate_pwm_wave(duty_percent, freq, cycles=DISPLAY_CYCLES, points=SAMPLE_POINTS):
    """
    Build a square-wave array for a single PWM channel.

    HOW IT WORKS (step by step):
    1. Calculate the period: period = 1 / frequency
       e.g. 1000 Hz → period = 0.001 seconds (1 ms)

    2. total_time = cycles × period
       e.g. 4 cycles × 0.001 s = 0.004 s

    3. Create a time array 't' from 0 to total_time with 'points' steps
       e.g. [0.000, 0.000005, 0.000010, … 0.004]

    4. For each time point, find WHERE in its current period it falls:
       position = (t % period) / period → gives a value from 0.0 to 1.0

    5. If position < duty_fraction → the pin is HIGH (VCC)
       If position >= duty_fraction → the pin is LOW (0V)

    Returns:
        t_ms (array) — time values converted to milliseconds (for x-axis)
        voltage (array) — voltage values (for y-axis)
    """
    period = 1.0 / freq                     # Duration of one complete cycle (seconds)
    total_time = cycles * period             # Total time window to display
    t = np.linspace(0, total_time, points)   # Array of evenly-spaced time points

    # Where in the current period are we? (0.0 → start of period, 1.0 → end)
    position_in_period = (t % period) / period

    duty_fraction = duty_percent / 100.0     # Convert % to decimal (50% → 0.5)

    # np.where: like a vectorised if/else across the whole array at once
    # When position < duty_fraction → VCC (pin is HIGH)
    # Otherwise → 0.0 (pin is LOW)
    voltage = np.where(position_in_period < duty_fraction, VCC, 0.0)

    t_ms = t * 1000  # Convert seconds → milliseconds for a readable x-axis label
    return t_ms, voltage


def compute_average_voltage(duty_percent):
    """
    Calculate the DC average (mean) voltage of a PWM signal.

    WHY DOES THIS FORMULA WORK?
    ───────────────────────────
    Imagine a 1 ms period at 50% duty:
      - First 0.5 ms: pin is at 3.3 V
      - Last 0.5 ms:  pin is at 0.0 V

    Average = (3.3 × 0.5 + 0.0 × 0.5) / 1.0  =  1.65 V

    Generalising:
      Average = VCC × duty_fraction + 0 × (1 - duty_fraction)
              = VCC × duty_fraction
              = VCC × (duty_percent / 100)

    This is why a 50%-duty-cycle PWM "looks like" 1.65 V to an LED.
    The LED physically flickers ON/OFF 1000× per second — too fast to see —
    but it receives an AVERAGE of 1.65 V worth of energy.
    """
    return VCC * (duty_percent / 100.0)


def duty_to_led_color(brightness):
    """
    Map a 0-to-1 brightness value to an RGB colour string.

    We shift from dim-red/orange (low duty) → amber → bright yellow (high duty).
    This mimics the colour temperature shift of a real incandescent bulb:
    dim = reddish, bright = yellowish-white.

    brightness: float from 0.0 (fully off) to 1.0 (fully on)
    Returns: a hex colour string like '#ff6600'
    """
    if brightness < 0.01:
        return '#1a1a1a'          # Essentially off — very dark gray
    elif brightness < 0.30:
        return '#bf360c'          # Dim orange-red
    elif brightness < 0.60:
        return '#ff8f00'          # Amber
    else:
        return '#ffee58'          # Bright warm yellow


def brightness_label(duty_percent):
    """Return a short text description of the LED state."""
    if duty_percent == 0:
        return "OFF"
    elif duty_percent < 20:
        return "BARELY ON"
    elif duty_percent < 45:
        return "DIM"
    elif duty_percent < 70:
        return "MEDIUM"
    elif duty_percent < 90:
        return "BRIGHT"
    else:
        return "FULL BLAST"


# ══════════════════════════════════════════════════════════════════════════
# SECTION 4 — FIGURE & AXES SETUP
# We build the entire window layout here ONCE before any animation.
# matplotlib layout: "axes" = a single plot panel inside the figure.
# ══════════════════════════════════════════════════════════════════════════

# Create the main window (figure).
# figsize=(width, height) in inches. The DPI determines actual pixel size.
fig = plt.figure(figsize=(15, 9), facecolor='#1e1e2e')
fig.suptitle(
    "PWMSimulator — Day 17  |  Dual Channel",
    fontsize=15,
    fontweight='bold',
    color='#cdd6f4',
    y=0.98
)

# ── GRID LAYOUT ────────────────────────────────────────────────────────────
# GridSpec divides the figure into a grid of rows × columns.
# We use it so we can place plots exactly where we want.
#
# Layout plan (left→right, top→bottom):
#   Row 0 (top):    [CH1 waveform plot] | [CH2 waveform plot]
#   Row 1:          [CH1 LED]           | [CH2 LED]
#   Row 2:          [CH1 slider]        | [CH2 slider]
#   Row 3 (bottom): [shared stats bar spanning both columns]
#
# height_ratios: row 0 is tallest (waveforms), rows 1&2 are shorter

gs = gridspec.GridSpec(
    4, 2,
    figure=fig,
    height_ratios=[4, 2.5, 0.7, 0.9],
    hspace=0.55,          # Vertical spacing between rows
    wspace=0.35,          # Horizontal spacing between columns
    left=0.07, right=0.97,
    top=0.93, bottom=0.04
)

# ── COMMON AXIS STYLE ──────────────────────────────────────────────────────
# A helper so we don't repeat the same 10 style lines for each axis.
def style_ax(ax, title, xlabel, ylabel):
    ax.set_facecolor('#181825')
    ax.set_title(title, color='#cdd6f4', fontsize=11, pad=6)
    ax.set_xlabel(xlabel, color='#a6adc8', fontsize=9)
    ax.set_ylabel(ylabel, color='#a6adc8', fontsize=9)
    ax.tick_params(colors='#585b70', labelsize=8)
    for spine in ax.spines.values():
        spine.set_edgecolor('#313244')
    ax.grid(True, alpha=0.15, color='#cdd6f4')


# ══════════════════════════════════════════════════════════════════════════
# CHANNEL 1 WAVEFORM AXIS  (row 0, column 0)
# ══════════════════════════════════════════════════════════════════════════
ax_wave1 = fig.add_subplot(gs[0, 0])
style_ax(ax_wave1, "Channel 1 — 1000 Hz (LED dimming)", "Time (ms)", "Voltage (V)")
ax_wave1.set_ylim(-0.4, VCC + 0.5)

# x-axis limit: total time window for CH1 in milliseconds
ax_wave1.set_xlim(0, DISPLAY_CYCLES / CH1_FREQ * 1000)

# The waveform line — starts empty, filled in update_display()
wave_line1, = ax_wave1.plot([], [], color='#89dceb', linewidth=2.0, label='PWM signal')

# Dashed horizontal line showing the average (mean) voltage
avg_line1 = ax_wave1.axhline(
    y=compute_average_voltage(ch1_duty),
    color='#f38ba8', linestyle='--', linewidth=1.5, label='Average V'
)

# Text label showing the average voltage value, positioned just above the avg line
avg_text1 = ax_wave1.text(
    0.72, compute_average_voltage(ch1_duty) + 0.12,   # (x, y) in data coords
    f"avg={compute_average_voltage(ch1_duty):.2f}V",
    color='#f38ba8', fontsize=8, transform=ax_wave1.transData
)

# Horizontal reference line at VCC (the maximum possible voltage)
ax_wave1.axhline(y=VCC, color='#a6e3a1', linestyle=':', linewidth=0.8, alpha=0.5)
ax_wave1.text(0.01, VCC + 0.08, f"VCC = {VCC}V", color='#a6e3a1', fontsize=7,
              transform=ax_wave1.transData)
ax_wave1.legend(loc='upper right', fontsize=8, facecolor='#313244', labelcolor='#cdd6f4')


# ══════════════════════════════════════════════════════════════════════════
# CHANNEL 2 WAVEFORM AXIS  (row 0, column 1)
# ══════════════════════════════════════════════════════════════════════════
ax_wave2 = fig.add_subplot(gs[0, 1])
style_ax(ax_wave2, "Channel 2 — 300 Hz (servo/motor)", "Time (ms)", "Voltage (V)")
ax_wave2.set_ylim(-0.4, VCC + 0.5)
ax_wave2.set_xlim(0, DISPLAY_CYCLES / CH2_FREQ * 1000)  # 300 Hz → longer periods

wave_line2, = ax_wave2.plot([], [], color='#cba6f7', linewidth=2.0, label='PWM signal')

avg_line2 = ax_wave2.axhline(
    y=compute_average_voltage(ch2_duty),
    color='#fab387', linestyle='--', linewidth=1.5, label='Average V'
)

avg_text2 = ax_wave2.text(
    0.72, compute_average_voltage(ch2_duty) + 0.12,
    f"avg={compute_average_voltage(ch2_duty):.2f}V",
    color='#fab387', fontsize=8, transform=ax_wave2.transData
)

ax_wave2.axhline(y=VCC, color='#a6e3a1', linestyle=':', linewidth=0.8, alpha=0.5)
ax_wave2.text(0.01, VCC + 0.08, f"VCC = {VCC}V", color='#a6e3a1', fontsize=7,
              transform=ax_wave2.transData)
ax_wave2.legend(loc='upper right', fontsize=8, facecolor='#313244', labelcolor='#cdd6f4')


# ══════════════════════════════════════════════════════════════════════════
# CHANNEL 1 LED AXIS  (row 1, column 0)
# ══════════════════════════════════════════════════════════════════════════
ax_led1 = fig.add_subplot(gs[1, 0])
ax_led1.set_facecolor('#181825')
ax_led1.set_xlim(-2, 2)
ax_led1.set_ylim(-2, 2)
ax_led1.set_aspect('equal')
ax_led1.axis('off')
ax_led1.set_title("Virtual LED — Ch1", color='#cdd6f4', fontsize=10)

# Outer glow ring (larger, more transparent circle)
led1_glow = Circle((0, 0), 1.5, color='#ffee58', alpha=0.0)
ax_led1.add_patch(led1_glow)

# Inner LED body (the main circle)
led1_body = Circle((0, 0), 1.0, color=duty_to_led_color(0.5))
ax_led1.add_patch(led1_body)

# LED "socket" rectangle at the bottom
ax_led1.add_patch(plt.Rectangle((-0.3, -1.9), 0.6, 0.5, color='#6c7086'))

# Duty cycle percentage shown inside the LED
led1_pct_text = ax_led1.text(
    0, 0.1, f"{int(ch1_duty)}%",
    ha='center', va='center', fontsize=16, fontweight='bold',
    color='#1e1e2e'
)

# Status label below LED
led1_state_text = ax_led1.text(
    0, -1.45, brightness_label(ch1_duty),
    ha='center', fontsize=9, color='#a6adc8'
)


# ══════════════════════════════════════════════════════════════════════════
# CHANNEL 2 LED AXIS  (row 1, column 1)
# ══════════════════════════════════════════════════════════════════════════
ax_led2 = fig.add_subplot(gs[1, 1])
ax_led2.set_facecolor('#181825')
ax_led2.set_xlim(-2, 2)
ax_led2.set_ylim(-2, 2)
ax_led2.set_aspect('equal')
ax_led2.axis('off')
ax_led2.set_title("Virtual LED — Ch2", color='#cdd6f4', fontsize=10)

led2_glow = Circle((0, 0), 1.5, color='#ffee58', alpha=0.0)
ax_led2.add_patch(led2_glow)

led2_body = Circle((0, 0), 1.0, color=duty_to_led_color(ch2_duty / 100.0))
ax_led2.add_patch(led2_body)

ax_led2.add_patch(plt.Rectangle((-0.3, -1.9), 0.6, 0.5, color='#6c7086'))

led2_pct_text = ax_led2.text(
    0, 0.1, f"{int(ch2_duty)}%",
    ha='center', va='center', fontsize=16, fontweight='bold',
    color='#1e1e2e'
)

led2_state_text = ax_led2.text(
    0, -1.45, brightness_label(ch2_duty),
    ha='center', fontsize=9, color='#a6adc8'
)


# ══════════════════════════════════════════════════════════════════════════
# SLIDERS  (row 2, columns 0 and 1)
# ══════════════════════════════════════════════════════════════════════════
# We use fig.add_axes([left, bottom, width, height]) for precise positioning.
# All values are fractions of the figure size (0.0 to 1.0).
#
# Because GridSpec doesn't give us sliders directly, we calculate the
# bounding box of each GridSpec cell and place the slider inside it.

# Channel 1 slider — placed inside gs[2, 0]
ss1 = gs[2, 0].get_position(fig)   # Get bounding box of that grid cell
slider1_ax = fig.add_axes(
    [ss1.x0 + 0.02, ss1.y0 + 0.005, ss1.width - 0.04, ss1.height - 0.01],
    facecolor='#313244'
)
slider_ch1 = Slider(
    ax=slider1_ax,
    label='Ch1 Duty %',
    valmin=0, valmax=100,
    valinit=CH1_DUTY_INIT,
    valstep=1,
    color='#89dceb'     # The filled bar color (matches waveform colour)
)
slider_ch1.label.set_color('#cdd6f4')
slider_ch1.valtext.set_color('#cdd6f4')

# Channel 2 slider — placed inside gs[2, 1]
ss2 = gs[2, 1].get_position(fig)
slider2_ax = fig.add_axes(
    [ss2.x0 + 0.02, ss2.y0 + 0.005, ss2.width - 0.04, ss2.height - 0.01],
    facecolor='#313244'
)
slider_ch2 = Slider(
    ax=slider2_ax,
    label='Ch2 Duty %',
    valmin=0, valmax=100,
    valinit=CH2_DUTY_INIT,
    valstep=1,
    color='#cba6f7'
)
slider_ch2.label.set_color('#cdd6f4')
slider_ch2.valtext.set_color('#cdd6f4')


# ══════════════════════════════════════════════════════════════════════════
# STATS BAR  (row 3, spanning both columns)
# ══════════════════════════════════════════════════════════════════════════
# A single text box at the bottom showing the live stats for both channels.
ax_stats = fig.add_subplot(gs[3, :])  # [:] = span all columns
ax_stats.set_facecolor('#181825')
ax_stats.axis('off')

stats_text = ax_stats.text(
    0.5, 0.5,
    "",                          # Filled in by update_display()
    ha='center', va='center',
    fontsize=9,
    fontfamily='monospace',
    color='#cdd6f4',
    transform=ax_stats.transAxes,
    bbox=dict(boxstyle='round,pad=0.6', facecolor='#313244', edgecolor='#585b70')
)


# ══════════════════════════════════════════════════════════════════════════
# SECTION 5 — UPDATE FUNCTIONS
# These run every time a slider is moved.
# They re-draw waveforms, update LED visuals, and refresh the stats.
# ══════════════════════════════════════════════════════════════════════════

def update_channel1(val):
    """
    Called automatically by matplotlib every time the CH1 slider moves.
    'val' is the new slider value (0–100).
    """
    global ch1_duty
    ch1_duty = float(val)   # Save the new duty cycle in our global variable

    # ── Waveform ─────────────────────────────────────────────────────────
    # Re-generate the square wave with the new duty cycle
    t, v = generate_pwm_wave(ch1_duty, CH1_FREQ)
    wave_line1.set_data(t, v)   # Update the line on the plot

    # ── Average voltage line ──────────────────────────────────────────────
    avg_v = compute_average_voltage(ch1_duty)
    avg_line1.set_ydata([avg_v, avg_v])       # Move the dashed line up/down

    # Move and re-label the text that shows the average value
    avg_text1.set_position((0.72, avg_v + 0.12))
    avg_text1.set_text(f"avg={avg_v:.2f}V")

    # ── LED visual ────────────────────────────────────────────────────────
    brightness = ch1_duty / 100.0             # 0.0 to 1.0

    # Change the LED circle's fill colour (off/dim/bright)
    led1_body.set_color(duty_to_led_color(brightness))

    # Alpha (opacity) controls how visible the glow ring is
    # At 0% duty → glow is invisible. At 100% → glow is quite visible.
    led1_glow.set_alpha(brightness * 0.45)

    # Update percentage text inside the LED
    led1_pct_text.set_text(f"{int(ch1_duty)}%")

    # Dark text on bright LED, light text on dark LED
    led1_pct_text.set_color('#1e1e2e' if brightness > 0.4 else '#cdd6f4')

    # Status label beneath the LED
    led1_state_text.set_text(brightness_label(ch1_duty))

    # ── Redraw & stats ────────────────────────────────────────────────────
    _refresh_stats()
    fig.canvas.draw_idle()   # Ask matplotlib to repaint only the changed parts


def update_channel2(val):
    """Same as update_channel1 but for Channel 2."""
    global ch2_duty
    ch2_duty = float(val)

    t, v = generate_pwm_wave(ch2_duty, CH2_FREQ)
    wave_line2.set_data(t, v)

    avg_v = compute_average_voltage(ch2_duty)
    avg_line2.set_ydata([avg_v, avg_v])
    avg_text2.set_position((0.72, avg_v + 0.12))
    avg_text2.set_text(f"avg={avg_v:.2f}V")

    brightness = ch2_duty / 100.0
    led2_body.set_color(duty_to_led_color(brightness))
    led2_glow.set_alpha(brightness * 0.45)
    led2_pct_text.set_text(f"{int(ch2_duty)}%")
    led2_pct_text.set_color('#1e1e2e' if brightness > 0.4 else '#cdd6f4')
    led2_state_text.set_text(brightness_label(ch2_duty))

    _refresh_stats()
    fig.canvas.draw_idle()


def _refresh_stats():
    """
    Re-build the stats text at the bottom of the window.
    Called from both update functions so it always reflects both channels.

    We compute:
    - Period (how long one full cycle takes, in microseconds µs)
    - Time HIGH (how many µs the pin sits at VCC per cycle)
    - Time LOW  (the rest of the period)
    - Average voltage
    """
    # ── Channel 1 math ───────────────────────────────────────────────────
    period1_us = 1_000_000 / CH1_FREQ                      # period in µs
    t_high1    = period1_us * (ch1_duty / 100.0)           # µs HIGH
    t_low1     = period1_us - t_high1                      # µs LOW
    avg1       = compute_average_voltage(ch1_duty)

    # ── Channel 2 math ───────────────────────────────────────────────────
    period2_us = 1_000_000 / CH2_FREQ
    t_high2    = period2_us * (ch2_duty / 100.0)
    t_low2     = period2_us - t_high2
    avg2       = compute_average_voltage(ch2_duty)

    # ── Build the display string ──────────────────────────────────────────
    # We use f-strings with fixed widths so columns line up nicely.
    line = (
        f"CH1 ({CH1_FREQ} Hz) │ "
        f"Duty: {int(ch1_duty):>3}% │ "
        f"Period: {period1_us:>4.0f} µs │ "
        f"HIGH: {t_high1:>6.1f} µs │ "
        f"LOW: {t_low1:>6.1f} µs │ "
        f"Avg: {avg1:.3f} V"
        f"\n"
        f"CH2 ({CH2_FREQ} Hz) │ "
        f"Duty: {int(ch2_duty):>3}% │ "
        f"Period: {period2_us:>4.0f} µs │ "
        f"HIGH: {t_high2:>6.1f} µs │ "
        f"LOW: {t_low2:>6.1f} µs │ "
        f"Avg: {avg2:.3f} V"
        f"\n"
        f"VCC = {VCC} V  │  "
        f"Pico equivalent → CH1: pwm1.duty_u16({int(ch1_duty * 65535 / 100)})  "
        f"│  CH2: pwm2.duty_u16({int(ch2_duty * 65535 / 100)})"
    )
    # The last line shows the EXACT value you'd pass to pwm.duty_u16()
    # on a real Raspberry Pi Pico! duty_u16() takes 0–65535.
    # So 50% duty → 32767,  25% duty → 16383,  100% duty → 65535.

    stats_text.set_text(line)


# ══════════════════════════════════════════════════════════════════════════
# SECTION 6 — WIRE UP SLIDERS TO CALLBACKS
# matplotlib calls our function automatically when the slider value changes.
# ══════════════════════════════════════════════════════════════════════════

slider_ch1.on_changed(update_channel1)  # Slider 1 triggers update_channel1()
slider_ch2.on_changed(update_channel2)  # Slider 2 triggers update_channel2()


# ══════════════════════════════════════════════════════════════════════════
# SECTION 7 — INITIAL RENDER
# Call the update functions once so the plots aren't blank on startup.
# Passing the initial duty values as if the slider just moved there.
# ══════════════════════════════════════════════════════════════════════════

update_channel1(CH1_DUTY_INIT)
update_channel2(CH2_DUTY_INIT)


# ══════════════════════════════════════════════════════════════════════════
# SECTION 8 — STARTUP TERMINAL OUTPUT & LAUNCH
# ══════════════════════════════════════════════════════════════════════════

print()
print("╔══════════════════════════════════════════════════════╗")
print("║         PWMSimulator — Day 17  DUAL CHANNEL         ║")
print("╚══════════════════════════════════════════════════════╝")
print()
print("  Drag the sliders to change each channel's duty cycle.")
print()
print("  CH1 → 1000 Hz  (typical for an LED)")
print("  CH2 →  300 Hz  (typical for a servo or motor)")
print()
print("  Watch:")
print("   • The square wave updates in real time")
print("   • The dashed line tracks the average voltage")
print("   • The virtual LED brightens and dims")
print("   • The stats bar shows the Pico duty_u16() value")
print()
print("  On a real Pico you'd write:")
print("   from machine import Pin, PWM")
print("   pwm1 = PWM(Pin(15)); pwm1.freq(1000)")
print("   pwm1.duty_u16(32767)  # ← that bottom number in real time!")
print()
print("  Close the window to quit.")
print()

# plt.show() hands control to matplotlib's event loop.
# The window stays open and responds to user input until closed.
plt.show()

print()
print("PWMSimulator ended. See you on Day 18! 🚀")