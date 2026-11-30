// Lab task 2: programming the ET1 robot - C version (Arduino-Pico core)
//
// Build: PlatformIO check mark or Terminal > Run Build Task, then
// F1 -> "Wokwi: Start Simulator". Output: serial monitor (Serial1, 115200 baud).
//
// Work through the TODOs in the order of their numbers. Set TASK to the task
// you are working on; loop() then runs that task over and over.
//
// How the program runs: the Arduino core first calls setup() once after reset,
// then calls loop() again and again forever. There is no operating system:
// whatever loop() does (or waits for) is the only thing the Pico does.

#include <Arduino.h>    // Arduino API: pinMode, digitalWrite, analogWrite, millis, delay, Serial1, ...

#define TASK 2          // 2, 3 or 4 (task 1 is used by 3 and 4, task 5 extends 3 and 4)
                        // A #define is replaced by the preprocessor before compiling,
                        // so the compiler removes the task functions loop() does not call.

// ---- given: wiring (see diagram.json) -----------------------------------
// The numbers are the GPIO numbers of the Pico (GPx), not the pin numbers of
// the package. const int: the compiler checks the type and puts the value
// straight into the code; it costs no RAM.
const int LED = 7;      // red LED, high = on
const int BUTTON = 5;   // START button to GND, internal pull-up: LOW = pressed

const int ENA = 18, IN1 = 17, IN2 = 16;   // left motor:  PWM, direction A, direction B
const int ENB = 19, IN3 = 20, IN4 = 21;   // right motor: PWM, direction A, direction B

// An enum gives the two sides of the robot names. motor(LEFT, 50) is easier to
// read than motor(0, 50), and the compiler refuses a plain number in its place.
enum Side { LEFT, RIGHT };   // LEFT = 0, RIGHT = 1

// Reads the button once and returns true while it is held down.
// The button connects GP5 to GND; the internal pull-up resistor pulls the pin
// to 3.3 V while the button is open. So the level is LOW when pressed and HIGH
// when released - the comparison with LOW turns this into "true = pressed".
// It does no debouncing: right after a press or release the contacts bounce
// and the value may flip a few times within some milliseconds. That is why
// task 2 builds button_clicked() on top of it.
bool button_down() { return digitalRead(BUTTON) == LOW; }

// =========================================================================
// Task 1: motor driver
// =========================================================================
// Sets one motor to a speed and direction. This is the only function that
// touches the motor pins: all later tasks just call motor(side, speed), so the
// details of the H-bridge are written down in one place.
//
// speed in percent: -100 = full speed backward, 0 = brake, +100 = full forward.
// The H-bridge:  IN1 IN2 = 1 0 forward,  0 1 backward,  0 0 brake
// (IN3/IN4 the same for the right motor); the speed is the PWM duty cycle on
// ENA / ENB. setup() has set the PWM range to 0..100, so analogWrite(ENA, 50)
// gives 50 %.
void motor(Side side, int speed) {
  // TODO 1a: limit speed to -100..100 (a caller may pass 150).
  //          Values outside this range make no sense for the PWM: more than
  //          100 % duty cycle does not exist. Change the parameter speed itself,
  //          so that the following steps can rely on the range.

  // TODO 1b: pick the three pins of this side (ENA/IN1/IN2 or ENB/IN3/IN4).
  //          Declare three local int variables (e.g. en, a, b) and give them
  //          the pin numbers of the left or the right motor, depending on side.
  //          Then 1c and 1d need to be written only once, not once per side.

  // TODO 1c: set the two direction pins from the sign of speed.
  //          Three cases: speed > 0 forward, speed < 0 backward, speed == 0
  //          brake. Look up the levels in the H-bridge table above and use
  //          digitalWrite(pin, HIGH/LOW).

  // TODO 1d: write the magnitude of speed to the PWM pin.
  //          The direction is already set by 1c, so the PWM only needs the
  //          amount without the sign (-50 and +50 both mean 50 % duty cycle).
  //          Use analogWrite(pin, 0..100).

  // These two lines only tell the compiler "the parameter is used on purpose",
  // so it does not warn about an unused parameter while the function is empty.
  // Delete them when you have written the function.
  (void)side;
  (void)speed;
}

// Stops both motors: speed 0 means "brake" (both direction pins low, PWM 0).
// Given, because it is used at the start (setup) and at the end of every drive.
void stop() {
  motor(LEFT, 0);
  motor(RIGHT, 0);
}

// =========================================================================
// Task 2: button and LED
// =========================================================================
// Turns the raw, bouncing level of button_down() into single events.
// Returns true exactly once per press: when the button goes from released to
// pressed. Call it often (every millisecond or so).
// Why: a program that reacts to "button is down" would toggle the LED a
// thousand times per second while the button is held. A program must react to
// the moment of the change (the edge), and only once, even though the
// contacts bounce.
bool button_clicked() {
  // TODO 2a: remember the previous state of the button in a static variable
  //          and return true only on the change released -> pressed.
  //          A local variable declared "static" keeps its value between two
  //          calls of the function (it lives as long as a global variable, but
  //          only this function can see it). Compare the new reading of
  //          button_down() with the stored one, then store the new reading for
  //          the next call.

  // TODO 2b: the contacts bounce: ignore changes that come less than 30 ms
  //          after the last accepted change (millis()).
  //          millis() returns the milliseconds since reset as an unsigned long.
  //          Remember the time of the last accepted change in a second static
  //          variable. A change that comes earlier than 30 ms after it is a
  //          bounce: do not accept it (do not update the stored state, return
  //          false).
  return false;   // placeholder until you have written 2a and 2b
}

// Task 2 itself: called by loop() about every millisecond. Must not block
// (no delay()), so that it can see every click.
void task2() {
  // TODO 2c: every click toggles the LED; print "LED on" / "LED off"
  //          to Serial1. Check: holding the button down toggles only once.
  //          Ask button_clicked() once per call. On a click, switch the LED
  //          to the opposite state: either keep the state in a static bool or
  //          read the current level back with digitalRead(LED).
  //          Serial1.println("LED on") prints a line in the serial monitor.
}

// =========================================================================
// Task 5: emergency stop (do this after tasks 3 and 4)
// =========================================================================
// Waits ms milliseconds. Returns true if the time has passed and false if the
// button was clicked during the wait.
// Why: delay() blocks the processor completely - while ET1 drives for 10 s,
// the program cannot see the button at all. A wait that keeps polling the
// button lets the user stop the robot at any time.
bool wait_ms(uint32_t ms) {
  // TODO 5a: replace delay() by a loop that runs until ms have passed and
  //          checks button_clicked() every millisecond. On a click: stop the
  //          motors, print "EMERGENCY STOP" and return false at once.
  //          Note the start time with millis() before the loop. The loop runs
  //          while millis() - start < ms; inside it call button_clicked() and
  //          then delay(1). Writing the condition as a difference
  //          (now - start < ms) stays correct even when millis() overflows.
  delay(ms);      // given placeholder: waits, but cannot be interrupted
  return true;    // placeholder: "the full time has passed"
}

// TODO 5b: use wait_ms() in task 3 and task 4 for every wait while the robot
//          moves. When it returns false, end the whole sequence at once
//          (motors off, LED off) - a second click during the drive stops ET1.
//          Replace every delay() inside task3(), ramp() and task4() by
//          wait_ms() and check its result. For ramp() this means it must tell
//          its caller that it was interrupted: change its return type to bool.
//          A typical pattern:  if (!wait_ms(500)) return false;

// =========================================================================
// Task 3: turning
// =========================================================================
// One drive sequence per click: ET1 turns a full circle around one wheel and
// then around the other. It is the first test of motor() from task 1.
void task3() {
  // TODO 3: wait for a click (button_clicked()), then:
  //   - LED on
  //   - only the left wheel drives forward at 50 % for 10 s
  //     (the right one brakes: ET1 turns around the right wheel)
  //   - then only the right wheel at 50 % for 10 s
  //   - stop, LED off, print the time the sequence took (millis())
  //   Watch the track on the display: which way does ET1 turn first?
  //
  //   "Wait for a click": loop() calls task3() every millisecond, so you can
  //   simply return when button_clicked() is false - the next call asks again.
  //   For the 10 s use delay() for now; task 5 replaces it by wait_ms().
  //   Time: save millis() at the start, print millis() - start at the end,
  //   e.g. with Serial1.printf("took %lu ms\n", ...).
}

// =========================================================================
// Task 4: accelerate and brake
// =========================================================================
// Drives both motors in a speed ramp up and down again in one direction.
// Why a ramp: a real motor that jumps from 0 to 80 % draws a high current and
// makes the wheels slip; a gentle ramp is easier on the mechanics. And task 4
// checks that forward and backward cover the same distance.
// dir = +1 forward, -1 backward
void ramp(int dir) {
  // TODO 4a: speed 10, 20, ... 80 %, each step held for 0.5 s,
  //          then back down 70, 60, ... 0 %, each held for 0.5 s.
  //          Two for loops: one counting up in steps of 10, one counting down.
  //          In each step set BOTH motors to the same speed; multiply the
  //          speed by dir, so the same function drives forward and backward.
  (void)dir;      // remove when the function uses dir
}

// Task 4 itself: one click starts forward ramp, pause, backward ramp.
void task4() {
  // TODO 4b: wait for a click, LED on, ramp(+1), 1 s pause, ramp(-1), LED off.
  //   ET1 should end where it started: check D on the display and in the
  //   "ET1 stopped at" message.
  //   "Wait for a click" works as in task 3: return if there was none.
  //
  // TODO 4c: real motors are never equal. In the simulator, click the ET1
  //   chip and set "Left motor weaker by" to 10 %: ET1 now drives a curve
  //   (H changes). Add a trim factor to motor() for the left side so that
  //   ET1 drives straight again (H stays within +-5 degrees at the end of
  //   ramp(+1)); find the factor by trying. Make it a constant at the top.
  //   Idea: inside motor(), for the left side only, multiply the speed by a
  //   factor a little above 1.0 (e.g. const float TRIM_LEFT = 1.0) before the
  //   PWM is written. Think about where in motor() this must happen so that
  //   the limit of 1a still applies. Start with 1.0, watch H, adjust.
}

// ---- given ----------------------------------------------------------------
// Runs once after reset: puts every pin into the right mode and the motors
// into a safe state, before loop() starts.
void setup() {
  Serial1.begin(115200);              // UART0 on GP0/GP1 to the Wokwi serial monitor, 115200 baud
  pinMode(LED, OUTPUT);               // LED pin drives the LED: output
  pinMode(BUTTON, INPUT_PULLUP);      // button pin: input with internal pull-up (open = HIGH)
  const int dir_pins[] = {IN1, IN2, IN3, IN4};      // the four direction pins of the H-bridge
  for (int pin : dir_pins) pinMode(pin, OUTPUT);    // all four are outputs (range-based for loop)
  // ENA and ENB need no pinMode: analogWrite() switches them to PWM itself.
  analogWriteFreq(1000);    // PWM 1 kHz on ENA and ENB
  analogWriteRange(100);    // analogWrite(pin, 0..100) = 0..100 % duty cycle
  stop();                   // start with both motors braked, whatever the pins did before
  Serial1.printf("ET1 ready, task %d\n", TASK);   // sign of life: shows the firmware runs and which task is active
}

// Called again and again by the Arduino core. Each call runs one step of the
// selected task. The task functions must therefore return quickly while they
// only wait for a click; they block only while the robot drives.
void loop() {
  if (TASK == 2) task2();
  if (TASK == 3) task3();
  if (TASK == 4) task4();
  delay(1);   // about one pass per millisecond: fast enough for the button, no busy CPU
}
