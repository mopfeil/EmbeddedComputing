//! 05 pwm_fade (Rust): fade the LED on GP15 with hardware PWM.
//! GP15 belongs to PWM slice 7, channel B.
//! f_PWM = f_sys / (DIV * (TOP + 1)) = 125 MHz / (125 * 1000) = 1 kHz
//!
//! A slice is a 16 bit counter: it counts 0, 1, ..., TOP, 0, 1, ...
//! The output is high while counter < compare value. So the duty cycle
//! (fraction of time high) = compare value / (TOP + 1), which sets the
//! average brightness of the LED.

// No standard library (no OS), start-up via #[entry] (see 01-gpio_blink).
#![no_std]
#![no_main]

// Traits whose methods we call:
//   SetDutyCycle set_duty_cycle() - the hardware-independent PWM interface
//   DelayNs      delay_us()
use embedded_hal::pwm::SetDutyCycle;
use embedded_hal::delay::DelayNs;
// Panic handler: stop in an endless loop.
use panic_halt as _;
// Board support crate: start attribute, HAL, register structs (PAC).
use rp_pico::{entry, hal, hal::pac};

// Counter end value: 0..=999 = 1000 steps per period. u16 = 16 bit counter.
const TOP: u16 = 999;

#[entry]
fn main() -> ! {
    // The single owner of all peripherals (take() once, unwrap() the Option).
    let mut pac = pac::Peripherals::take().unwrap();
    // Clocks: 12 MHz crystal -> PLL -> 125 MHz system clock.
    let mut watchdog = hal::Watchdog::new(pac.WATCHDOG);
    let clocks = hal::clocks::init_clocks_and_plls(
        rp_pico::XOSC_CRYSTAL_FREQ, pac.XOSC, pac.CLOCKS, pac.PLL_SYS, pac.PLL_USB,
        &mut pac.RESETS, &mut watchdog,
    )
    // Result -> Option -> value; stops the program if the clock setup failed.
    .ok()
    .unwrap();
    // RP2040 timer (1 MHz) as delay provider - implements embedded-hal DelayNs
    let mut delay = hal::Timer::new(pac.TIMER, &mut pac.RESETS, &clocks);
    // GPIO pins (see 01-gpio_blink).
    let sio = hal::Sio::new(pac.SIO);
    let pins = rp_pico::Pins::new(pac.IO_BANK0, pac.PADS_BANK0, sio.gpio_bank0, &mut pac.RESETS);

    // Take the PWM block, release it from reset and split it into its 8 slices.
    let slices = hal::pwm::Slices::new(pac.PWM, &mut pac.RESETS);
    // Move slice 7 out of the struct; `mut` because we configure it.
    let mut pwm = slices.pwm7;
    // Clock divider: the counter counts at 125 MHz / 125 = 1 MHz (1 us/step).
    pwm.set_div_int(125); // counter clock 125 MHz / 125 = 1 MHz
    // Wrap after TOP: 1000 steps * 1 us = 1 ms period -> 1 kHz.
    pwm.set_top(TOP); // counts 0..=999 -> period 1 ms
    // Start the counter.
    pwm.enable();

    // `&mut pwm.channel_b`: a mutable reference (borrow) to channel B of the
    // slice, so we can configure it through the short name `channel`.
    let channel = &mut pwm.channel_b;
    // Connect GP15 to this channel (FUNCSEL = PWM). The pin is moved in;
    // the compiler checks that GP15 really belongs to slice 7, channel B -
    // output_to(pins.gpio14) would not compile. The returned pin is not needed.
    channel.output_to(pins.gpio15); // FUNCSEL = PWM

    loop {
        // Duty cycle = compare value / (TOP + 1)
        // (0..=TOP) is a range 0, 1, ..., 999 (`..=` includes the end).
        // .chain(...) appends a second range, .rev() runs it backwards:
        // 0..999 then 999..0 -> fade in, then fade out. The for loop takes
        // one value after the other from this iterator.
        for duty in (0..=TOP).chain((0..=TOP).rev()) {
            // Set the compare value. set_duty_cycle() returns a Result because
            // other PWM drivers can fail (e.g. value > maximum); the RP2040
            // driver never fails, unwrap() just makes that explicit.
            channel.set_duty_cycle(duty).unwrap();
            // 1000 steps per direction, 1 ms each -> 1 s fade in, 1 s fade out.
            delay.delay_us(1000);
        }
    }
}
