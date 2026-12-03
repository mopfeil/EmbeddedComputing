//! 10 spi_shift_register (Rust): drive a 74HC595 shift register (8 LEDs) over
//! SPI0 and show a running light.
//! GP18 = SCK -> SHCP, GP19 = TX (COPI) -> DS, GP17 = latch -> STCP
//!
//! The 74HC595 shifts in the bit at DS on every rising edge of SHCP; a rising
//! edge on STCP ("latch") copies the 8 shifted bits to the outputs Q0..Q7.
//! That is SPI mode 0, so the SPI block does the shifting in hardware.

// No standard library (no OS), start-up via #[entry] (see 01-gpio_blink).
#![no_std]
#![no_main]

// Traits: OutputPin (set_high/set_low), SpiBus (write/flush) and the
// constant MODE_0 (CPOL = 0, CPHA = 0), DelayNs (delay_ms).
use embedded_hal::digital::OutputPin;
use embedded_hal::spi::{SpiBus, MODE_0};
use embedded_hal::delay::DelayNs;
// Panic handler: stop in an endless loop.
use panic_halt as _;
// RateExtU32 adds .Hz() / .MHz() to integers (frequency type with unit).
use rp_pico::hal::fugit::RateExtU32;
// gpio module; Clock trait = provides .freq() on the clocks.
use rp_pico::hal::{gpio, Clock};
use rp_pico::{entry, hal, hal::pac};

#[entry]
fn main() -> ! {
    // The single owner of all peripherals (take() once, unwrap() the Option).
    let mut pac = pac::Peripherals::take().unwrap();
    // Clocks: 12 MHz crystal -> PLL -> 125 MHz.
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

    // Clock and data pins get the SPI function ("turbofish" ::<..> names it).
    let sck = pins.gpio18.into_function::<gpio::FunctionSpi>();
    let copi = pins.gpio19.into_function::<gpio::FunctionSpi>();
    // The latch is a normal software-controlled output.
    let mut latch = pins.gpio17.into_push_pull_output();

    // SPI mode 0 (CPOL = 0, CPHA = 0), 1 MHz, 8 bit frames, MSB first
    // Spi::<_, _, _, 8>: the type has 4 parameters (state, SPI block, pins,
    // bits per frame). `_` = "compiler, infer this one"; only the frame size
    // 8 is given. new() takes SPI0 and the (tx, sck) pins (no RX pin: we only
    // send) and returns a disabled SPI; init() resets and enables it and
    // returns the enabled type with the SpiBus methods.
    let mut spi = hal::spi::Spi::<_, _, _, 8>::new(pac.SPI0, (copi, sck)).init(
        &mut pac.RESETS,
        clocks.peripheral_clock.freq(), // input clock for the baud rate divider
        1.MHz(),                        // SCK frequency
        MODE_0,
    );

    // 0b... = binary literal; one LED on, at Q0. `: u8` fixes the type.
    let mut pattern: u8 = 0b0000_0001;
    let mut left = true; // current direction
    loop {
        // write(&[pattern]): send a slice of one byte. It may return as soon as
        // the byte is in the transmit FIFO. Result: Infallible here.
        spi.write(&[pattern]).unwrap(); // 8 clock pulses shift the byte in
        // flush(): wait until the SPI is no longer busy, i.e. the last bit has
        // left the shift register. Without it the latch pulse could come
        // before all 8 bits are in the 74HC595.
        spi.flush().unwrap(); // wait until the last bit has left the FIFO
        // Latch pulse (Infallible, unwrap() never panics).
        latch.set_high().unwrap(); // rising edge on STCP copies the
        latch.set_low().unwrap(); //  shift register to the outputs

        // "Knight rider" running light
        // `if` is an expression in Rust: it returns the value of the branch.
        // << 1 moves the lit LED towards Q7, >> 1 back towards Q0.
        pattern = if left { pattern << 1 } else { pattern >> 1 };
        // At either end reverse the direction (|| = logical or).
        if pattern == 0b1000_0000 || pattern == 0b0000_0001 {
            left = !left;
        }
        // 10 steps per second.
        delay.delay_ms(100);
    }
}
