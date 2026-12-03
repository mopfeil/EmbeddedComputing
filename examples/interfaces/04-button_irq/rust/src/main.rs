//! 04 button_irq (Rust): toggle the LED (GP15) from an interrupt on the
//! falling edge of GP14.
//! Run it with button bouncing enabled: one press may toggle several times!
//!
//! The interesting part is how data gets from main() to the interrupt handler.
//! In C a global variable is enough - and nothing stops main() and the ISR
//! from accessing it at the same time (data race). Rust does not allow a
//! plain mutable global (`static mut`) without `unsafe`. Instead the pins are
//! *moved* into a Mutex that can only be opened inside a critical section;
//! after the hand-over, main() owns nothing any more and cannot touch them.

// No standard library (no OS), start-up via #[entry] (see 01-gpio_blink).
#![no_std]
#![no_main]

// RefCell: a container that allows changing its content through a shared
// reference (&), checking the borrow rules at run time ("interior mutability").
use core::cell::RefCell;
// critical_section::Mutex: a value inside can only be borrowed with a
// CriticalSection token, i.e. while interrupts are disabled.
use critical_section::Mutex;
// Trait with toggle() for output pins.
use embedded_hal::digital::StatefulOutputPin;
// Panic handler: stop in an endless loop.
use panic_halt as _;
// gpio module of the HAL; `self` imports the module name itself, and
// Interrupt::EdgeLow (falling edge) is imported under its short name.
use rp_pico::hal::gpio::{self, Interrupt::EdgeLow};
// pac (register structs) and the #[interrupt] attribute for handlers.
use rp_pico::hal::pac::{self, interrupt};
use rp_pico::{entry, hal};

// `type` defines a short name (alias) for a long type.
// Pin<which pin, which function, which pull resistor>: exactly the types that
// into_push_pull_output() and into_pull_up_input() return below. The static
// variable needs the full type, the compiler cannot infer it there.
type LedPin = gpio::Pin<gpio::bank0::Gpio15, gpio::FunctionSioOutput, gpio::PullDown>;
type ButtonPin = gpio::Pin<gpio::bank0::Gpio14, gpio::FunctionSioInput, gpio::PullUp>;

// Hand-over from main() to the interrupt handler. The Mutex can only be
// accessed inside a critical section (interrupts disabled).
// Layers from outside to inside:
//   Mutex<..>   only accessible in a critical section -> no data race
//   RefCell<..> allows to change the content through the shared `static`
//   Option<..>  None until main() puts the pins in; take() leaves None behind
//   (LedPin, ButtonPin) a tuple: the two pins together
static SHARED: Mutex<RefCell<Option<(LedPin, ButtonPin)>>> = Mutex::new(RefCell::new(None));

#[entry]
fn main() -> ! {
    // The single owner of all peripherals (take() works once, unwrap() gets
    // the value out of the Option).
    let mut pac = pac::Peripherals::take().unwrap();
    // No clock setup here: the chip runs from its ring oscillator, which is
    // fine because nothing in this example depends on the clock frequency.
    let sio = hal::Sio::new(pac.SIO);
    let pins = rp_pico::Pins::new(pac.IO_BANK0, pac.PADS_BANK0, sio.gpio_bank0, &mut pac.RESETS);

    // Output for the LED, input with pull-up for the button (pressed = low).
    // No `mut`: main() does not change them any more, it only hands them over.
    let led = pins.gpio15.into_push_pull_output();
    let button = pins.gpio14.into_pull_up_input();
    // Let IO_BANK0 raise an interrupt on the falling edge (high -> low) of GP14.
    button.set_interrupt_enabled(EdgeLow, true);

    // critical_section::with(closure): disables interrupts, calls the closure
    // with a token `cs`, enables interrupts again. `|cs| ...` is a closure
    // (an anonymous function) with parameter cs.
    // SHARED.borrow(cs) opens the Mutex (only possible with the token) and gives
    // the &RefCell; replace(...) puts Some((led, button)) in.
    // led and button are *moved* here: using them in main() after this
    // line would be a compile error ("value used after move").
    critical_section::with(|cs| SHARED.borrow(cs).replace(Some((led, button))));

    // Enable the interrupt line of GPIO bank 0 in the NVIC.
    // NVIC = the interrupt controller of the Cortex-M0+. unmask() is `unsafe`
    // because enabling an interrupt can break code that relies on it being
    // masked (e.g. a critical section built by masking). Here it is fine.
    unsafe { pac::NVIC::unmask(pac::Interrupt::IO_IRQ_BANK0) };

    loop {
        // WFI = "wait for interrupt": the CPU sleeps (saves power) until an
        // interrupt arrives; after the handler it continues here.
        cortex_m::asm::wfi(); // sleep until an interrupt arrives
    }
}

// #[interrupt] makes this function the handler of the interrupt with the same
// name, IO_IRQ_BANK0 (GPIO bank 0). The name must match exactly.
#[interrupt]
fn IO_IRQ_BANK0() {
    // Handler-local state: moved out of SHARED on the first call.
    // A `static mut` inside an #[interrupt] function is special: the attribute
    // turns it into a safe `&mut` reference, because only this handler can
    // see it and a handler cannot interrupt itself. It keeps its value between
    // the calls (like a static local variable in C).
    static mut PINS: Option<(LedPin, ButtonPin)> = None;
    if PINS.is_none() {
        // First call: take the pins out of SHARED (leaves None there) and store
        // them in PINS. *PINS = ... writes through the reference.
        // From now on the handler does not need a critical section any more.
        critical_section::with(|cs| *PINS = SHARED.borrow(cs).take());
    }
    // `if let Some((led, button)) = PINS`: if PINS contains a value, take
    // mutable references to the two pins and run the block (pattern matching;
    // there is no null pointer in Rust, Option makes "maybe empty" explicit).
    if let Some((led, button)) = PINS {
        // Several pins share one interrupt line: was it the falling edge of GP14?
        if button.interrupt_status(EdgeLow) {
            // Invert the LED; Infallible on the RP2040, so unwrap() never panics.
            led.toggle().unwrap();
            // Acknowledge the edge in IO_BANK0. Without it the interrupt stays
            // pending and the handler would be called again at once, forever.
            button.clear_interrupt(EdgeLow); // otherwise the IRQ fires again at once
        }
    }
}
