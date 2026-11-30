//! Given: the hardware of the ET1 lab set-up (see diagram.json).
//! You do not need to change this file.
//!
//!   GP7  red LED (high = on)          GP5  START button to GND (low = pressed)
//!   GP18 ENA  left motor PWM          GP19 ENB  right motor PWM   (PWM slice 1, 1 kHz)
//!   GP17 IN1  left direction A        GP20 IN3  right direction A
//!   GP16 IN2  left direction B        GP21 IN4  right direction B
//!   GP0/GP1  UART0, 115200 baud, to the serial monitor
//!
//! Why a separate file: the set-up of an RP2040 in Rust is long, because the
//! HAL (hardware abstraction layer) checks at compile time that every
//! peripheral is used only once and every pin is in the right mode. main.rs
//! only sees the finished `Board` with ready-to-use pins.

use embedded_hal::delay::DelayNs; // trait with delay_ms(); the Timer implements it
use embedded_hal::digital::InputPin; // trait with is_low()/is_high() for the button
use rp_pico::hal::fugit::RateExtU32; // allows `115_200.Hz()`: numbers with a unit
use rp_pico::hal::gpio::{self, DynPinId, FunctionSioInput, FunctionSioOutput, Pin, PullDown, PullUp}; // pin types
use rp_pico::hal::pwm::{FreeRunning, Pwm1, Slice}; // PWM slice 1 in free-running mode
use rp_pico::hal::uart::{DataBits, Enabled, StopBits, UartConfig, UartPeripheral}; // serial interface
use rp_pico::hal::{self, Clock, pac}; // pac = peripheral access crate: the raw registers of the RP2040

// In rp2040-hal every pin has its own type (Gpio7, Gpio17, ...). That is safe
// but makes it impossible to store different pins in variables of the same
// type. into_dyn_pin() turns the pin number into a value checked at run time,
// so all outputs share the type OutPin. That lets motor() choose in1/in2 or
// in3/in4 with a simple match.
pub type OutPin = Pin<DynPinId, FunctionSioOutput, PullDown>; // a push-pull output
pub type InPin = Pin<DynPinId, FunctionSioInput, PullUp>; // an input with internal pull-up
// The full type of the UART: enabled, UART0, with GP0 (TX) and GP1 (RX).
pub type Uart = UartPeripheral<
    Enabled,
    pac::UART0,
    (
        Pin<gpio::bank0::Gpio0, gpio::FunctionUart, PullDown>,
        Pin<gpio::bank0::Gpio1, gpio::FunctionUart, PullDown>,
    ),
>;

/// Everything main.rs may use. The fields are `pub` so main.rs can reach them
/// as self.b.led etc.; the timer is private and used through millis() and
/// delay_ms().
pub struct Board {
    pub led: OutPin,
    pub button: InPin,
    /// PWM slice 1: `pwm.channel_a` drives ENA (left), `pwm.channel_b` ENB (right).
    /// Duty cycle with embedded-hal's SetDutyCycle: `set_duty_cycle_percent(0..=100)`.
    pub pwm: Slice<Pwm1, FreeRunning>,
    pub in1: OutPin,
    pub in2: OutPin,
    pub in3: OutPin,
    pub in4: OutPin,
    /// For `writeln!(board.uart, "...")` (needs `use core::fmt::Write`).
    pub uart: Uart,
    timer: hal::Timer,
}

impl Board {
    /// Sets up the whole hardware once after reset and returns it as a Board.
    /// Called exactly once at the start of main(); a second call would panic,
    /// because the peripherals can be taken only once.
    pub fn init() -> Board {
        // Take the singleton of all peripherals. unwrap(): only the first call gets them.
        let mut pac = pac::Peripherals::take().unwrap();
        // The watchdog is needed by the clock set-up (it provides the tick for the timer).
        let mut watchdog = hal::Watchdog::new(pac.WATCHDOG);
        // Start the 12 MHz crystal and the PLLs: system clock 125 MHz, USB clock 48 MHz.
        let clocks = hal::clocks::init_clocks_and_plls(
            rp_pico::XOSC_CRYSTAL_FREQ, pac.XOSC, pac.CLOCKS, pac.PLL_SYS, pac.PLL_USB,
            &mut pac.RESETS, &mut watchdog,
        )
        .ok()
        .unwrap();
        // 64-bit microsecond counter: basis for millis() and delay_ms().
        let timer = hal::Timer::new(pac.TIMER, &mut pac.RESETS, &clocks);
        // SIO (single-cycle IO) controls the GPIOs for plain digital in/out.
        let sio = hal::Sio::new(pac.SIO);
        // All pins of the Pico board, named after the Pico (gpio0 ... gpio28).
        let pins = rp_pico::Pins::new(pac.IO_BANK0, pac.PADS_BANK0, sio.gpio_bank0, &mut pac.RESETS);

        // GP0 = TX, GP1 = RX: switch both pins to the UART function.
        let uart_pins = (
            pins.gpio0.into_function::<gpio::FunctionUart>(),
            pins.gpio1.into_function::<gpio::FunctionUart>(),
        );
        // UART0 with 115200 baud, 8 data bits, no parity, 1 stop bit (8N1),
        // the same setting as the Wokwi serial monitor.
        let uart = UartPeripheral::new(pac.UART0, uart_pins, &mut pac.RESETS)
            .enable(
                UartConfig::new(115_200.Hz(), DataBits::Eight, None, StopBits::One),
                clocks.peripheral_clock.freq(), // the UART needs its input clock to compute the baud rate divider
            )
            .unwrap();

        // The RP2040 has 8 PWM slices with two channels (A, B) each. GP18 and
        // GP19 belong to slice 1 (channel A and B), so one slice drives both motors.
        let slices = hal::pwm::Slices::new(pac.PWM, &mut pac.RESETS);
        let mut pwm = slices.pwm1;
        pwm.set_div_int(125); // 125 MHz / 125 = 1 MHz counter clock
        pwm.set_top(999); // 1000 counts -> 1 kHz
        pwm.enable(); // start the counter
        pwm.channel_a.output_to(pins.gpio18); // channel A -> GP18 = ENA (left motor)
        pwm.channel_b.output_to(pins.gpio19); // channel B -> GP19 = ENB (right motor)
        // The duty cycle starts at 0, so the motors do not move yet.

        Board {
            led: pins.gpio7.into_push_pull_output().into_dyn_pin(), // LED: output
            button: pins.gpio5.into_pull_up_input().into_dyn_pin(), // button: input, pull-up (open = high)
            pwm,
            in1: pins.gpio17.into_push_pull_output().into_dyn_pin(), // direction pins of the
            in2: pins.gpio16.into_push_pull_output().into_dyn_pin(), // H-bridge: outputs,
            in3: pins.gpio20.into_push_pull_output().into_dyn_pin(), // low after reset
            in4: pins.gpio21.into_push_pull_output().into_dyn_pin(), // (= brake)
            uart,
            timer,
        }
    }

    /// Milliseconds since start.
    /// The timer counts microseconds in 64 bits: it does not overflow in the
    /// lifetime of the robot, so differences of two millis() values are safe.
    pub fn millis(&self) -> u64 {
        self.timer.get_counter().ticks() / 1000
    }

    /// Waits ms milliseconds. Blocks: nothing else happens in the meantime.
    pub fn delay_ms(&mut self, ms: u32) {
        self.timer.delay_ms(ms);
    }

    /// Raw level of the button, without debouncing: true = pressed.
    /// The button pulls the pin to GND, the pull-up holds it high while open:
    /// low = pressed. unwrap(): reading a GPIO on the RP2040 cannot fail.
    pub fn button_down(&mut self) -> bool {
        self.button.is_low().unwrap()
    }
}
