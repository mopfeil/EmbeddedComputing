# Lab task 2: programming the ET1 robot - MicroPython version
#
# Build: Terminal > Run Build Task ("Python: build main.uf2"), then
# F1 -> "Wokwi: Start Simulator". Output: serial monitor (USB).
#
# Work through the TODOs in the order of their numbers. Set TASK to the task
# you are working on; the main loop at the end then runs that task over and over.
#
# How the program runs: after reset MicroPython executes this file from top to
# bottom. The lines at module level (wiring, the main loop at the end) run
# once; a def only defines a function, it runs when it is called. The
# "while True" at the end never ends, so the program runs until reset.

import time                  # sleep_ms(), ticks_ms(), ticks_diff(): waiting and measuring time
from machine import Pin, PWM # classes for the hardware of the microcontroller: GPIO pins and PWM

TASK = 2        # 2, 3 or 4 (task 1 is used by 3 and 4, task 5 extends 3 and 4)
                # Names in CAPITALS are constants by convention; Python does not enforce it.

# ---- given: wiring (see diagram.json) -------------------------------------
# The numbers are the GPIO numbers of the Pico (GPx), not the pin numbers of
# the package. Each line creates one object that stands for a pin; the object
# configures the pin when it is created.
led = Pin(7, Pin.OUT)                   # red LED, 1 = on
button = Pin(5, Pin.IN, Pin.PULL_UP)    # START button to GND: 0 = pressed
                                        # (the internal pull-up resistor holds the pin at 1 while the button is open)

# PWM = pulse width modulation: the pin switches on and off 1000 times per
# second (freq=1000); the share of "on" time (duty cycle) sets the speed.
# duty_u16=0: start with 0 % so that the motors do not move after reset.
ena = PWM(Pin(18), freq=1000, duty_u16=0)               # left motor: speed
in1, in2 = Pin(17, Pin.OUT, value=0), Pin(16, Pin.OUT, value=0)   # direction
enb = PWM(Pin(19), freq=1000, duty_u16=0)               # right motor: speed
in3, in4 = Pin(20, Pin.OUT, value=0), Pin(21, Pin.OUT, value=0)  # direction
# "a, b = x, y" assigns two names at once (tuple unpacking).
# value=0 sets the direction pins low right away: both low = brake.

LEFT, RIGHT = 0, 1   # names for the two sides: motor(LEFT, 50) reads better than motor(0, 50)


def button_down():
    """Raw level of the button, without debouncing."""
    # True while the button is held down. The pin reads 0 when pressed (button
    # to GND, pull-up), so the comparison with 0 turns it into True = pressed.
    # No debouncing: right after a press or release the contacts bounce and
    # the value may flip a few times within some milliseconds. That is why
    # task 2 builds button_clicked() on top of it.
    return button.value() == 0


# ===========================================================================
# Task 1: motor driver
# ===========================================================================
# This is the only function that touches the motor pins: all later tasks just
# call motor(side, speed), so the details of the H-bridge are written down in
# one place.
def motor(side, speed):
    """speed in percent: -100 = full speed backward, 0 = brake, +100 = full forward.

    The H-bridge: IN1 IN2 = 1 0 forward, 0 1 backward, 0 0 brake (IN3/IN4 the
    same for the right motor). The speed is the PWM duty cycle on ENA / ENB:
    ena.duty_u16(0 ... 65535) = 0 ... 100 %.
    """
    # TODO 1a: limit speed to -100..100 (a caller may pass 150).
    #          More than 100 % duty cycle does not exist. Overwrite the
    #          parameter speed itself, so that the following steps can rely on
    #          the range. min() and max() help.

    # TODO 1b: pick the PWM and the two direction pins of this side.
    #          Give three local names (e.g. pwm, a, b) the objects of the left
    #          motor (ena, in1, in2) or of the right one (enb, in3, in4),
    #          depending on side. Then 1c and 1d need to be written only once.

    # TODO 1c: set the two direction pins from the sign of speed.
    #          Three cases: speed > 0 forward, speed < 0 backward, speed == 0
    #          brake. Look up the levels in the H-bridge table in the docstring;
    #          a.value(1) sets a pin high, a.value(0) low.

    # TODO 1d: write the magnitude of speed to the PWM (convert % to 0..65535).
    #          The direction is already set by 1c, so the PWM only needs the
    #          amount without the sign: abs(speed). 100 % is 65535, so scale
    #          and convert to an int (duty_u16 does not take a float).
    pass    # placeholder: an empty function body needs at least one statement


def stop():
    # Stops both motors: speed 0 means "brake" (both direction pins low, PWM 0).
    # Given, because it is used at the start and at the end of every drive.
    motor(LEFT, 0)
    motor(RIGHT, 0)


# ===========================================================================
# Task 2: button and LED
# ===========================================================================
# Why button_clicked(): a program that reacts to "button is down" would toggle
# the LED a thousand times per second while the button is held. It must react
# to the moment of the change (the edge), and only once, even though the
# contacts bounce.
def button_clicked():
    """True exactly once per press: when the button goes from released to
    pressed. Call it often (every millisecond or so)."""
    # TODO 2a: remember the previous state of the button in a global variable
    #          and return True only on the change released -> pressed.
    #          Create the variable at module level, above the function (e.g.
    #          last_down = False). To assign to it inside the function, the
    #          function needs the line "global last_down" first; without it,
    #          Python creates a new local variable. Compare the new reading of
    #          button_down() with the stored one, then store the new reading.

    # TODO 2b: the contacts bounce: ignore changes that come less than 30 ms
    #          after the last accepted change (time.ticks_ms(), time.ticks_diff()).
    #          Remember the time of the last accepted change in a second global
    #          variable. A change earlier than 30 ms after it is a bounce: do not
    #          accept it (do not update the stored state, return False).
    #          ticks_ms() wraps around after a while; always compute the time
    #          between two ticks with ticks_diff(new, old), never with new - old.
    return False    # placeholder until you have written 2a and 2b


def task2():
    # Task 2 itself: called by the main loop about every millisecond. Must not
    # block (no sleep), so that it can see every click.
    # TODO 2c: every click toggles the LED; print "LED on" / "LED off".
    #          Check: holding the button down toggles only once.
    #          Ask button_clicked() once per call. On a click, switch the LED
    #          to the opposite state: led.toggle() does it, or read the current
    #          level with led.value() and write the opposite. Then print the
    #          new state.
    pass


# ===========================================================================
# Task 5: emergency stop (do this after tasks 3 and 4)
# ===========================================================================
# Why: time.sleep_ms() blocks completely - while ET1 drives for 10 s, the
# program cannot see the button at all. A wait that keeps polling the button
# lets the user stop the robot at any time.
def wait_ms(ms):
    """Waits ms milliseconds. Returns True if the time has passed and False if
    the button was clicked during the wait."""
    # TODO 5a: replace sleep_ms() by a loop that runs until ms have passed and
    #          checks button_clicked() every millisecond. On a click: stop the
    #          motors, print "EMERGENCY STOP" and return False at once.
    #          Note the start time with time.ticks_ms() before the loop. Loop
    #          while time.ticks_diff(time.ticks_ms(), start) < ms; inside the
    #          loop call button_clicked() and then time.sleep_ms(1).
    time.sleep_ms(ms)   # given placeholder: waits, but cannot be interrupted
    return True         # placeholder: "the full time has passed"

# TODO 5b: use wait_ms() in task 3 and task 4 for every wait while the robot
#          moves. When it returns False, end the whole sequence at once
#          (motors off, LED off) - a second click during the drive stops ET1.
#          Replace every sleep_ms() inside task3(), ramp() and task4() by
#          wait_ms() and check its result. ramp() must then tell its caller
#          that it was interrupted: let it return True or False as well.
#          A typical pattern:  if not wait_ms(500): return False


# ===========================================================================
# Task 3: turning
# ===========================================================================
# One drive sequence per click: ET1 turns a full circle around one wheel and
# then around the other. It is the first test of motor() from task 1.
def task3():
    # TODO 3: wait for a click (button_clicked()), then:
    #   - LED on
    #   - only the left wheel drives forward at 50 % for 10 s
    #     (the right one brakes: ET1 turns around the right wheel)
    #   - then only the right wheel at 50 % for 10 s
    #   - stop, LED off, print the time the sequence took (time.ticks_ms())
    #   Watch the track on the display: which way does ET1 turn first?
    #
    #   "Wait for a click": the main loop calls task3() every millisecond, so
    #   simply return when button_clicked() is False - the next call asks
    #   again. For the 10 s use time.sleep_ms() for now; task 5 replaces it by
    #   wait_ms(). Time: save ticks_ms() at the start and print the
    #   ticks_diff() to it at the end.
    pass


# ===========================================================================
# Task 4: accelerate and brake
# ===========================================================================
# Why a ramp: a real motor that jumps from 0 to 80 % draws a high current and
# makes the wheels slip; a gentle ramp is easier on the mechanics. And task 4
# checks that forward and backward cover the same distance.
def ramp(direction):
    """direction = +1 forward, -1 backward"""
    # TODO 4a: speed 10, 20, ... 80 %, each step held for 0.5 s,
    #          then back down 70, 60, ... 0 %, each held for 0.5 s.
    #          Two for loops over range(start, stop, step): one counting up,
    #          one counting down (negative step; note that stop is excluded).
    #          In each step set BOTH motors to the same speed; multiply the
    #          speed by direction, so the same function drives forward and
    #          backward.
    pass


def task4():
    # Task 4 itself: one click starts forward ramp, pause, backward ramp.
    # TODO 4b: wait for a click, LED on, ramp(+1), 1 s pause, ramp(-1), LED off.
    #   ET1 should end where it started: check D on the display and in the
    #   "ET1 stopped at" message.
    #   "Wait for a click" works as in task 3: return if there was none.
    #
    # TODO 4c: real motors are never equal. In the simulator, click the ET1
    #   chip and set "Left motor weaker by" to 10 %: ET1 now drives a curve
    #   (H changes). Add a trim factor to motor() for the left side so that
    #   ET1 drives straight again (H stays within +-5 degrees at the end of
    #   ramp(+1)); find the factor by trying. Make it a constant at the top.
    #   Idea: inside motor(), for the left side only, multiply the speed by a
    #   factor a little above 1.0 (e.g. TRIM_LEFT = 1.0 next to TASK) before
    #   the PWM is written. Think about where in motor() this must happen so
    #   that the limit of 1a still applies. Start with 1.0, watch H, adjust.
    pass


# ---- given -----------------------------------------------------------------
# The main program: runs once after the definitions above.
stop()                              # start with both motors braked
print("ET1 ready, task", TASK)      # sign of life: shows main.py runs and which task is active
while True:                         # endless loop: the program never ends on its own
    # Each pass runs one step of the selected task. The task functions must
    # therefore return quickly while they only wait for a click; they block
    # only while the robot drives.
    if TASK == 2:
        task2()
    elif TASK == 3:
        task3()
    elif TASK == 4:
        task4()
    time.sleep_ms(1)    # about one pass per millisecond: fast enough for the button
