//! 06 watchdog (Rust): the main loop feeds the watchdog every 100 ms.
//! Hold the button (GP14) longer than 1 s -> the program "hangs" and the
//! watchdog resets the chip. After the reset the cause is printed.
//!
//! Note: Wokwi did not perform the watchdog reset in our tests - try it on a
//! real Pico.

// No standard library (no OS), start-up via #[entry] (see 01-gpio_blink).
#![no_std]
#![no_main]

// core::fmt::Write: the trait behind writeln!(). The UART driver implements
// it, so we can print formatted text to the UART like to a file.
use core::fmt::Write;
// Traits for the pins (is_low(), toggle()) and the delay (delay_ms()).
use embedded_hal::digital::{InputPin, StatefulOutputPin};
use embedded_hal::delay::DelayNs;
// Panic handler: stop in an endless loop.
use panic_halt as _;
// fugit: types for times and frequencies. These "extension traits" add
// methods to plain integers: 1_000.millis() (ExtU32) is a duration,
// 115_200.Hz() (RateExtU32) a frequency. The unit is part of the type, so
// passing milliseconds where Hz are expected does not compile.
use rp_pico::hal::fugit::{ExtU32, RateExtU32};
// UART driver and its configuration types.
use rp_pico::hal::uart::{DataBits, StopBits, UartConfig, UartPeripheral};
// gpio module; Clock trait = provides .freq() on the clocks.
use rp_pico::hal::{gpio, Clock};
use rp_pico::{entry, hal, hal::pac};

#[entry]
fn main() -> ! {
    // The single owner of all peripherals (take() once, unwrap() the Option).
    let mut pac = pac::Peripherals::take().unwrap();

    // Read the reset reason before the HAL takes the WATCHDOG peripheral.
    // This is register access via the PAC: .reason() selects the register
    // REASON, .read() reads it, .timer() picks the bit field TIMER,
    // .bit_is_set() gives true if it is 1 (= last reset by the watchdog timer).
    // It must happen here: the next line moves pac.WATCHDOG into the driver.
    let by_watchdog = pac.WATCHDOG.reason().read().timer().bit_is_set();

    // Watchdog driver (pac.WATCHDOG moved in) and clock setup 12 MHz -> 125 MHz.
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

    // UART0 on GP0 (TX) and GP1 (RX). into_function::<FunctionUart>() switches
    // the pin function; `::<...>` ("turbofish") passes the type parameter
    // explicitly. The tuple (tx, rx) is moved into the UART driver, so no
    // other code can use these pins by mistake.
    let uart_pins = (
        pins.gpio0.into_function::<gpio::FunctionUart>(),
        pins.gpio1.into_function::<gpio::FunctionUart>(),
    );
    // UartPeripheral::new(..) gives a *disabled* UART (type state Disabled).
    // .enable(..) consumes it and returns Result<UART in state Enabled, Error>:
    // only an enabled UART has write/read methods. It fails if the baud rate
    // cannot be reached with this clock; unwrap() would then stop the program.
    // Configuration: 115200 baud, 8 data bits, no parity (None), 1 stop bit = 8N1.
    // The baud rate divider is computed from the peripheral clock frequency.
    let mut uart = UartPeripheral::new(pac.UART0, uart_pins, &mut pac.RESETS)
        .enable(
            UartConfig::new(115_200.Hz(), DataBits::Eight, None, StopBits::One),
            clocks.peripheral_clock.freq(),
        )
        .unwrap();

    // LED output and button input with pull-up (pressed = low).
    let mut led = pins.gpio15.into_push_pull_output();
    let mut button = pins.gpio14.into_pull_up_input();

    // writeln!(target, format, ...) formats the text and writes it to the
    // UART, adding "\n"; we add "\r" for the terminal. It returns a
    // core::fmt::Result; unwrap() turns a (here impossible) error into a panic.
    if by_watchdog {
        writeln!(uart, "Restarted by the WATCHDOG\r").unwrap();
    } else {
        writeln!(uart, "Power-on reset\r").unwrap();
    }

    watchdog.pause_on_debug(true); // do not reset while halted in the debugger
    // Start counting down from 1 s; it must be fed before it reaches 0.
    watchdog.start(1_000.millis()); // timeout 1 s

    loop {
        // While the button is held: stay in this empty loop - a simulated
        // hang. is_low() returns Result<bool, Infallible>, unwrap() never panics.
        while button.is_low().unwrap() {
            // simulated "hang": the watchdog is no longer fed
        }
        // Restart the countdown at 1 s. Feed at exactly one place in the main
        // loop - never from a timer interrupt, which would keep running even
        // if the main loop hangs.
        watchdog.feed();
        // Sign of life: toggle the LED (Infallible, unwrap() never panics).
        led.toggle().unwrap();
        // 100 ms per loop pass, well below the 1 s timeout.
        delay.delay_ms(100);
    }
}
