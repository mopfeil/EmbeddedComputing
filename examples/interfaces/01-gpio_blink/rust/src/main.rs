//! 01 gpio_blink (Rust): blink the LED on GP15 using the rp2040-hal GPIO API.
//!
//! Circuit: GP15 -> 220 Ohm resistor -> LED -> GND.
//!
//! This first example explains every Rust construct in detail; the other
//! examples repeat the explanations in shorter form.
//! Lines starting with `//!` document the whole file (module), `//` are
//! normal comments.

// `#![...]` (with "!") is an attribute for the whole crate (= the program).
// no_std: do not link the Rust standard library `std`. It needs an operating
// system (files, threads, heap, println!). On a microcontroller there is none;
// we only get `core` (types, Option/Result, iterators, formatting).
#![no_std]
// no_main: there is no normal `main` called by an OS. The start-up code of the
// crate cortex-m-rt (reset handler) initialises RAM and then jumps to the
// function marked with #[entry] below.
#![no_main]

// `use` brings names into scope, like an import.
// Traits from the hardware-independent crate embedded-hal. A trait is an
// interface (a set of methods). The methods of a trait can only be called if
// the trait is in scope - that is why we `use` it even though its name does
// not appear again below:
//   OutputPin provides set_high() / set_low()
//   DelayNs   provides delay_ms() / delay_us() / delay_ns()
use embedded_hal::digital::OutputPin;
use embedded_hal::delay::DelayNs;
// What to do on a panic (e.g. a failed unwrap()): panic_halt stops in an
// endless loop. `as _` = link the crate, but we never use its name.
// Without any panic handler a no_std program does not compile.
use panic_halt as _;
// rp_pico = board support crate for the Raspberry Pi Pico. It re-exports
//   entry - the #[entry] attribute (marks the start function)
//   hal   - rp2040-hal, the hardware abstraction layer (safe drivers)
//   pac   - peripheral access crate: one struct per register block,
//           generated from the chip's register description (SVD file)
use rp_pico::{entry, hal, hal::pac};

// #[entry]: this function is the program start after reset.
// `-> !` is the "never" type: the function never returns. On a
// microcontroller there is nobody to return to, so it must end in a `loop`.
#[entry]
fn main() -> ! {
    // Peripherals::take() returns an Option<Peripherals>:
    //   Some(p) the first time it is called, None every later time.
    // So there is exactly one owner of the hardware in the whole program -
    // the compiler can then check who may touch which register block.
    // .unwrap() takes the value out of Some(...); on None it would panic
    // (here: stop via panic_halt). We know it is the first call, so this is safe.
    // `let mut`: variables are immutable by default; `mut` allows changes
    // (we will move parts out of `pac` and borrow pac.RESETS mutably).
    let mut pac = pac::Peripherals::take().unwrap();

    // Clock setup: 12 MHz crystal -> PLL -> 125 MHz system clock.
    // The HAL watchdog driver takes ownership of the WATCHDOG registers
    // (pac.WATCHDOG is *moved* into it and can no longer be used directly).
    // The clock setup needs it, because the watchdog block also generates the
    // 1 us tick for the timer.
    let mut watchdog = hal::Watchdog::new(pac.WATCHDOG);
    let clocks = hal::clocks::init_clocks_and_plls(
        rp_pico::XOSC_CRYSTAL_FREQ, // 12_000_000 Hz, the crystal on the Pico board
        pac.XOSC,                   // crystal oscillator   (moved into the function)
        pac.CLOCKS,                 // clock generators     (moved)
        pac.PLL_SYS,                // PLL for the system clock (moved)
        pac.PLL_USB,                // PLL for USB/ADC/peripherals (moved)
        &mut pac.RESETS,            // reset controller: only *borrowed* (&mut),
                                    // we still need it for other blocks below
        &mut watchdog,              // borrowed as well
    )
    // The function returns Result<ClocksManager, InitError>: Ok(value) or
    // Err(error). .ok() converts it into an Option (Ok -> Some, Err -> None)
    // and .unwrap() takes the value out or panics if the setup failed.
    // (A plain .unwrap() on the Result would do the same and print the
    // error in the panic message; .ok().unwrap() is how the rp-pico templates
    // write it.)
    .ok()
    .unwrap();
    // RP2040 timer (1 MHz) as delay provider - implements embedded-hal DelayNs.
    // &clocks: the timer only reads the clock configuration (shared borrow).
    let mut delay = hal::Timer::new(pac.TIMER, &mut pac.RESETS, &clocks);

    // Bring the GPIO block out of reset and split it into single pins.
    // SIO = single-cycle I/O, the CPU's fast GPIO registers.
    let sio = hal::Sio::new(pac.SIO);
    // Pins::new releases IO_BANK0 and PADS_BANK0 from reset and returns a
    // struct with one field per pin (gpio0 ... gpio28, named as on the board).
    // Each field is a value of its own type, so each pin has one owner.
    let pins = rp_pico::Pins::new(pac.IO_BANK0, pac.PADS_BANK0, sio.gpio_bank0, &mut pac.RESETS);

    // into_push_pull_output() consumes the pin value (it is moved out of
    // `pins`) and returns it with a new *type*: Pin<Gpio15, FunctionSioOutput,
    // PullDown>. This is a "type state": the compiler knows that the pin is an
    // output now. Calling an output method on an input pin, or using gpio15
    // a second time, is a compile error - not a bug at run time.
    // The type system knows that this pin is now a push-pull output.
    let mut led = pins.gpio15.into_push_pull_output();

    // Endless loop - main() must never return (type `!`).
    loop {
        // set_high() comes from the trait OutputPin. It returns
        // Result<(), Error>, because on other hardware (e.g. a pin behind an
        // I2C port expander) setting a pin can fail. On the RP2040 the error
        // type is Infallible - it can never fail - but Rust insists that a
        // Result is not silently ignored, so we unwrap() it.
        led.set_high().unwrap();
        // Wait 500 ms using the hardware timer (busy waiting).
        delay.delay_ms(500);
        led.set_low().unwrap();
        delay.delay_ms(500);
    }
}
