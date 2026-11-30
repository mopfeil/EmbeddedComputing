//! Lab task 2: programming the ET1 robot - Rust version (rp-pico / rp2040-hal)
//!
//! Build: Terminal > Run Build Task (cargo build --release), then
//! F1 -> "Wokwi: Start Simulator". Output: serial monitor (UART0, 115200 baud).
//!
//! Work through the TODOs in the order of their numbers. Set TASK to the task
//! you are working on; the main loop then runs that task over and over.
//! The hardware set-up is in board.rs (given).
//!
//! How the program runs: after reset the runtime (cortex-m-rt) jumps into the
//! function marked #[entry]. It sets up the hardware once and then runs an
//! endless loop. There is no operating system: whatever the loop does (or
//! waits for) is the only thing the Pico does.
#![no_std] // no standard library: there is no OS (no files, no heap, no println!), only `core`
#![no_main] // no normal `fn main`: the start point is the #[entry] function below
// The frame has empty functions. Remove this line once you are done:
#![allow(unused_variables, unused_imports, dead_code)]

mod board; // includes src/board.rs as the module `board`

use board::Board; // the given hardware set-up (pins, PWM, UART, timer)
use core::fmt::Write; // brings writeln!() for the UART into scope
use embedded_hal::digital::{OutputPin, StatefulOutputPin}; // set_high(), set_low(), set_state(), toggle()
use embedded_hal::pwm::SetDutyCycle; // set_duty_cycle_percent() on the PWM channels
use panic_halt as _; // on a panic (e.g. unwrap() on an error) the Pico stops in an endless loop
use rp_pico::entry; // the #[entry] attribute: marks the function that runs after reset

const TASK: u8 = 2; // 2, 3 or 4 (task 1 is used by 3 and 4, task 5 extends 3 and 4)

// Names for the two sides of the robot: motor(Side::Left, 50) is easier to read
// than motor(0, 50), and the compiler refuses a plain number in its place.
// derive: Clone + Copy let a Side be passed by value like a number;
// PartialEq allows side == Side::Left.
#[derive(Clone, Copy, PartialEq)]
enum Side {
    Left,
    Right,
}

// All state of the program in one struct. Rust has no unprotected global
// mutable variables, so what C keeps in globals or `static` variables lives
// here as fields, and the functions are methods that get `&mut self`.
struct App {
    b: Board, // the hardware: self.b.led, self.b.button, self.b.pwm, self.b.in1 ... self.b.uart
    // TODO 2a: add the fields button_clicked() needs (previous state, time).
    //          For example a bool for "was the button down at the last call"
    //          and a u64 for the time (in ms) of the last accepted change -
    //          u64 because self.b.millis() returns u64.
}

impl App {
    // =======================================================================
    // Task 1: motor driver
    // =======================================================================
    /// Sets one motor to a speed and direction. This is the only function that
    /// touches the motor pins: all later tasks just call motor(side, speed), so
    /// the details of the H-bridge are written down in one place.
    ///
    /// speed in percent: -100 = full speed backward, 0 = brake, +100 = full forward.
    /// The H-bridge: IN1 IN2 = 1 0 forward, 0 1 backward, 0 0 brake (IN3/IN4 the
    /// same for the right motor). The speed is the PWM duty cycle on ENA / ENB:
    /// self.b.pwm.channel_a.set_duty_cycle_percent(50) gives 50 % on ENA.
    fn motor(&mut self, side: Side, speed: i32) {
        // TODO 1a: limit speed to -100..=100 (a caller may pass 150): clamp().
        //          More than 100 % duty cycle does not exist. Shadow the
        //          parameter with a new `let speed = ...;` so that the
        //          following steps can rely on the range.

        // TODO 1b: set the two direction pins of this side from the sign of
        //          speed (set_state(PinState::from(...)) or set_high/set_low).
        //          Three cases: speed > 0 forward, speed < 0 backward,
        //          speed == 0 brake (see the table above). A `match side { ... }`
        //          selects in1/in2 or in3/in4. The pin functions return a
        //          Result; on the RP2040 they cannot fail, so .unwrap() or
        //          `let _ =` is fine. PinState is in embedded_hal::digital.

        // TODO 1c: write the magnitude of speed to channel_a / channel_b.
        //          The direction is already set by 1b, so the PWM only needs
        //          the amount without the sign: speed.unsigned_abs() or abs(),
        //          converted to the u8 that set_duty_cycle_percent() expects
        //          (`as u8` is safe after the clamp of 1a).
    }

    /// Stops both motors: speed 0 means "brake" (both direction pins low, PWM 0).
    /// Given, because it is used at the start and at the end of every drive.
    fn stop(&mut self) {
        self.motor(Side::Left, 0);
        self.motor(Side::Right, 0);
    }

    // =======================================================================
    // Task 2: button and LED
    // =======================================================================
    /// True exactly once per press: when the button goes from released to
    /// pressed. Call it often (every millisecond or so).
    ///
    /// Why: a program that reacts to "button is down" would toggle the LED a
    /// thousand times per second while the button is held. It must react to
    /// the moment of the change (the edge), and only once, even though the
    /// contacts bounce.
    fn button_clicked(&mut self) -> bool {
        // TODO 2a: compare self.b.button_down() with the previous state (a
        //          field of App) and return true only on released -> pressed.
        //          After the comparison store the new reading in the field
        //          for the next call.

        // TODO 2b: the contacts bounce: ignore changes that come less than
        //          30 ms after the last accepted change (self.b.millis()).
        //          A change earlier than 30 ms after the stored time is a
        //          bounce: do not accept it (do not update the stored state,
        //          return false).
        false // placeholder until you have written 2a and 2b
    }

    /// Task 2 itself: called by the main loop about every millisecond. Must
    /// not block (no delay), so that it can see every click.
    fn task2(&mut self) {
        // TODO 2c: every click toggles the LED (self.b.led.toggle()); print
        //          "LED on" / "LED off" with writeln!(self.b.uart, "...").
        //          Check: holding the button down toggles only once.
        //          Ask button_clicked() once per call. After the toggle,
        //          self.b.led.is_set_high() tells you the new state.
        //          The serial monitor expects "\r\n" at the end of a line:
        //          end the text with \r, writeln! adds the \n.
        //          writeln! returns a Result: add .unwrap().
    }

    // =======================================================================
    // Task 5: emergency stop (do this after tasks 3 and 4)
    // =======================================================================
    /// Waits ms milliseconds. Returns true if the time has passed and false if
    /// the button was clicked during the wait.
    ///
    /// Why: delay_ms() blocks completely - while ET1 drives for 10 s, the
    /// program cannot see the button at all. A wait that keeps polling the
    /// button lets the user stop the robot at any time.
    fn wait_ms(&mut self, ms: u32) -> bool {
        // TODO 5a: replace delay_ms() by a loop that runs until ms have passed
        //          and checks button_clicked() every millisecond. On a click:
        //          stop the motors, print "EMERGENCY STOP" and return false.
        //          Note the start time with self.b.millis() before the loop;
        //          loop while self.b.millis() - start < ms as u64; inside it
        //          call self.button_clicked() and then self.b.delay_ms(1).
        self.b.delay_ms(ms); // given placeholder: waits, but cannot be interrupted
        true // placeholder: "the full time has passed"
    }

    // TODO 5b: use wait_ms() in task 3 and task 4 for every wait while the
    //          robot moves. When it returns false, end the whole sequence at
    //          once (motors off, LED off) - a second click stops ET1.
    //          Tip: let ramp() return bool and chain with && .
    //          Replace every delay_ms() inside task3(), ramp() and task4() by
    //          wait_ms() and check its result, e.g.
    //          `if !self.wait_ms(500) { return false; }`. && evaluates its
    //          right side only if the left side is true, so
    //          `self.ramp(1) && self.wait_ms(1000) && self.ramp(-1)` stops at
    //          the first false.

    // =======================================================================
    // Task 3: turning
    // =======================================================================
    /// One drive sequence per click: ET1 turns a full circle around one wheel
    /// and then around the other. It is the first test of motor() from task 1.
    fn task3(&mut self) {
        // TODO 3: wait for a click (button_clicked()), then:
        //   - LED on
        //   - only the left wheel drives forward at 50 % for 10 s
        //     (the right one brakes: ET1 turns around the right wheel)
        //   - then only the right wheel at 50 % for 10 s
        //   - stop, LED off, print the time the sequence took (self.b.millis())
        //   Watch the track on the display: which way does ET1 turn first?
        //
        //   "Wait for a click": the main loop calls task3() every millisecond,
        //   so simply return when button_clicked() is false - the next call
        //   asks again. For the 10 s use self.b.delay_ms() for now; task 5
        //   replaces it by wait_ms(). Time: save self.b.millis() at the start
        //   and print the difference at the end with writeln!.
    }

    // =======================================================================
    // Task 4: accelerate and brake
    // =======================================================================
    /// Drives both motors in a speed ramp up and down again in one direction.
    /// Why a ramp: a real motor that jumps from 0 to 80 % draws a high current
    /// and makes the wheels slip; a gentle ramp is easier on the mechanics.
    /// And task 4 checks that forward and backward cover the same distance.
    ///
    /// dir = +1 forward, -1 backward
    fn ramp(&mut self, dir: i32) {
        // TODO 4a: speed 10, 20, ... 80 %, each step held for 0.5 s,
        //          then back down 70, 60, ... 0 %, each held for 0.5 s
        //          (ranges: (10..=80).step_by(10), (0..=70).rev().step_by(10)).
        //          In each step set BOTH motors to the same speed; multiply the
        //          speed by dir, so the same function drives forward and
        //          backward.
    }

    /// Task 4 itself: one click starts forward ramp, pause, backward ramp.
    fn task4(&mut self) {
        // TODO 4b: wait for a click, LED on, ramp(+1), 1 s pause, ramp(-1),
        //   LED off. ET1 should end where it started: check D on the display
        //   and in the "ET1 stopped at" message.
        //   "Wait for a click" works as in task 3: return if there was none.
        //
        // TODO 4c: real motors are never equal. In the simulator, click the
        //   ET1 chip and set "Left motor weaker by" to 10 %: ET1 now drives a
        //   curve (H changes). Add a trim factor to motor() for the left side
        //   so that ET1 drives straight again (H stays within +-5 degrees at
        //   the end of ramp(+1)); find the factor by trying. Make it a const.
        //   Idea: inside motor(), for the left side only, multiply the speed
        //   by a factor a little above 1.0 (e.g. const TRIM_LEFT: f32 = 1.0;
        //   next to TASK, convert with `as f32` and back with `as i32`) before
        //   the PWM is written. Think about where in motor() this must happen
        //   so that the limit of 1a still applies. Start with 1.0, watch H.
    }
}

// The start point of the firmware. `-> !` means "never returns": a
// microcontroller program has nowhere to return to.
#[entry]
fn main() -> ! {
    let mut app = App {
        b: Board::init(), // set up clocks, pins, PWM and UART (board.rs)
        // TODO 2a: initial values of your fields (button released, time 0)
    };
    app.stop(); // start with both motors braked
    writeln!(app.b.uart, "ET1 ready, task {TASK}\r").unwrap(); // sign of life: firmware runs, which task is active
    loop {
        // Each pass runs one step of the selected task. The task functions
        // must therefore return quickly while they only wait for a click;
        // they block only while the robot drives.
        match TASK {
            2 => app.task2(),
            3 => app.task3(),
            4 => app.task4(),
            _ => {} // any other value: do nothing
        }
        app.b.delay_ms(1); // about one pass per millisecond: fast enough for the button
    }
}
