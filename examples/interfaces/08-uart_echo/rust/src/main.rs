//! 08 uart_echo (Rust): every character received on UART0 is sent back in
//! upper case. Type into the Wokwi serial monitor.
//!
//! UART = asynchronous serial: no clock line, both sides agree on the baud
//! rate. Frame 8N1: start bit, 8 data bits (LSB first), no parity, 1 stop bit.

// No standard library (no OS), start-up via #[entry] (see 01-gpio_blink).
#![no_std]
#![no_main]

// nb = "non-blocking": read()/write() return at once. If no byte is there
// yet (or the transmit FIFO is full) they return Err(nb::Error::WouldBlock)
// instead of waiting. The macro block!() repeats the call until the result is
// not WouldBlock any more - this turns them into blocking calls (polling).
use embedded_hal_nb::nb::block;
// Traits with the non-blocking serial methods read() and write().
use embedded_hal_nb::serial::{Read, Write};
// Panic handler: stop in an endless loop.
use panic_halt as _;
// RateExtU32 adds .Hz() to integers (frequency type with unit).
use rp_pico::hal::fugit::RateExtU32;
// UART driver and its configuration types.
use rp_pico::hal::uart::{DataBits, StopBits, UartConfig, UartPeripheral};
// gpio module; Clock trait = provides .freq() on the clocks.
use rp_pico::hal::{gpio, Clock};
use rp_pico::{entry, hal, hal::pac};

#[entry]
fn main() -> ! {
    // The single owner of all peripherals (take() once, unwrap() the Option).
    let mut pac = pac::Peripherals::take().unwrap();
    // Clocks: 12 MHz crystal -> PLL -> 125 MHz (the UART needs a known clock
    // to compute its baud rate divider).
    let mut watchdog = hal::Watchdog::new(pac.WATCHDOG);
    let clocks = hal::clocks::init_clocks_and_plls(
        rp_pico::XOSC_CRYSTAL_FREQ, pac.XOSC, pac.CLOCKS, pac.PLL_SYS, pac.PLL_USB,
        &mut pac.RESETS, &mut watchdog,
    )
    // Result -> Option -> value; stops the program if the clock setup failed.
    .ok()
    .unwrap();
    // GPIO pins (see 01-gpio_blink).
    let sio = hal::Sio::new(pac.SIO);
    let pins = rp_pico::Pins::new(pac.IO_BANK0, pac.PADS_BANK0, sio.gpio_bank0, &mut pac.RESETS);

    // GP0 = TX, GP1 = RX: switch both to the UART function. `::<...>`
    // ("turbofish") names the target function type explicitly.
    // The tuple (tx, rx) is moved into the UART driver below.
    let uart_pins = (
        pins.gpio0.into_function::<gpio::FunctionUart>(),
        pins.gpio1.into_function::<gpio::FunctionUart>(),
    );
    // new() -> disabled UART (type state); enable() consumes it and returns
    // Result<enabled UART, Error>. Only the enabled type has read()/write().
    // 8N1 at 115200 baud; the divider is computed from the peripheral clock.
    // unwrap(): stop if the baud rate cannot be reached (does not happen here).
    let mut uart = UartPeripheral::new(pac.UART0, uart_pins, &mut pac.RESETS)
        .enable(
            UartConfig::new(115_200.Hz(), DataBits::Eight, None, StopBits::One),
            clocks.peripheral_clock.freq(),
        )
        .unwrap();

    // b"..." is a byte string: &[u8; N] instead of a UTF-8 str. The function
    // waits until all bytes are in the transmit FIFO (no Result to unwrap).
    uart.write_full_blocking(b"UART echo ready\r\n");
    loop {
        // block!() polls the non-blocking read until a byte has arrived
        // uart.read() -> nb::Result<u8, Error>. block! loops on WouldBlock and
        // returns Result<u8, Error>. A real error (framing error, overrun:
        // e.g. wrong baud rate) would stop the program in unwrap().
        let byte = block!(uart.read()).unwrap();
        // to_ascii_uppercase(): a..z -> A..Z, every other byte unchanged.
        // write() puts the byte into the TX FIFO (WouldBlock if it is full).
        block!(uart.write(byte.to_ascii_uppercase())).unwrap();
    }
}
