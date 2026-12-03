//! 03 button_debounce (Rust): toggle the LED (GP15) on every press of the
//! button (GP14).
//! The button bounces (Wokwi simulates this), so the input is debounced
//! in software: a new level is accepted only after it was stable for 20 ms.

// No standard library (no OS), start-up via #[entry] (see 01-gpio_blink).
#![no_std]
#![no_main]

// Traits whose methods we call (they must be in scope to be usable):
//   InputPin          is_high() / is_low()
//   StatefulOutputPin toggle() - an output pin that remembers its level
//   DelayNs           delay_ms()
use embedded_hal::digital::{InputPin, StatefulOutputPin};
use embedded_hal::delay::DelayNs;
// Panic handler: stop in an endless loop.
use panic_halt as _;
// Board support crate: start attribute, HAL, register structs (PAC).
use rp_pico::{entry, hal, hal::pac};

// Number of 1 ms samples a new level must stay unchanged. u32 = unsigned 32 bit.
const STABLE_MS: u32 = 20;

// Program start; `-> !` = never returns.
#[entry]
fn main() -> ! {
    // The single owner of all peripherals. take() gives Some(..) only once;
    // unwrap() takes the value out of the Option (panics on None).
    let mut pac = pac::Peripherals::take().unwrap();
    // Clocks: 12 MHz crystal -> PLL -> 125 MHz. pac.XOSC etc. are moved into
    // the function, pac.RESETS and watchdog are only borrowed (&mut).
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
    // GPIO: take the SIO block, release the IO banks from reset, one value per pin.
    let sio = hal::Sio::new(pac.SIO);
    let pins = rp_pico::Pins::new(pac.IO_BANK0, pac.PADS_BANK0, sio.gpio_bank0, &mut pac.RESETS);

    // GP15 becomes a push-pull output (type state: the type says "output").
    let mut led = pins.gpio15.into_push_pull_output();
    // Button connects the pin to GND -> use the internal pull-up, pressed = low.
    // GP14 becomes an input with pull-up; output methods are not available
    // on this type - calling set_high() on it would not compile.
    let mut button = pins.gpio14.into_pull_up_input();

    // Local state of the debouncer. The types are inferred by the compiler:
    // bool from `false`, u32 for `counter` because it is compared with STABLE_MS.
    let mut stable_pressed = false; // debounced state
    let mut counter = 0; // how long the raw level differs from the stable state

    loop {
        // is_low() returns Result<bool, Error>. On the RP2040 the error type
        // is Infallible (reading a pin cannot fail), so unwrap() never panics.
        // It needs `mut button`: in embedded-hal 1.0 reading takes &mut self.
        let raw_pressed = button.is_low().unwrap();
        if raw_pressed != stable_pressed {
            // The raw level differs from the accepted state: count the ms.
            counter += 1;
            if counter >= STABLE_MS {
                // Different for 20 samples in a row -> accept it.
                stable_pressed = raw_pressed;
                counter = 0;
                if stable_pressed {
                    // Only on the press, not on the release: invert the LED.
                    // toggle() returns Result as well (Infallible here).
                    led.toggle().unwrap(); // react on the press edge only
                }
            }
        } else {
            // Back to the accepted level: it was only a bounce, start again.
            counter = 0;
        }
        // Wait 1 ms, so that counter counts milliseconds.
        delay.delay_ms(1); // sample every 1 ms
    }
}
