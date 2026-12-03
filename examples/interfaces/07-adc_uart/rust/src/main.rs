//! 07 adc_uart (Rust): read the potentiometer (GP26 = ADC0) and the internal
//! temperature sensor (ADC4) and print the values on UART0 (GP0 = TX, GP1 = RX).
//!
//! The RP2040 has one 12 bit ADC with a multiplexer in front: inputs 0..3 =
//! GP26..GP29, input 4 = temperature sensor. 12 bit -> 0..4095 for 0..3.3 V.
//! Note: Wokwi does not simulate the temperature sensor (it reads 0 -> the
//! formula gives about 437 C). Always check measured values for plausibility.

// No standard library (no OS), start-up via #[entry] (see 01-gpio_blink).
#![no_std]
#![no_main]

// core::fmt::Write: the trait behind writeln!() - the UART implements it.
use core::fmt::Write;
// OneShot: the ADC trait of embedded-hal 0.2 (version 1.0 has no ADC trait
// yet; rp2040-hal 0.10 still implements the old one). It provides adc.read().
// In Cargo.toml the old version is renamed to embedded-hal-0-2, so both
// versions can be used in the same program.
use embedded_hal_0_2::adc::OneShot;
use embedded_hal::delay::DelayNs;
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
    // Clocks: 12 MHz crystal -> PLL -> 125 MHz; the USB PLL (48 MHz) also
    // clocks the ADC.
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

    // UART0: 115200 baud, 8 data bits, no parity, 1 stop bit (8N1)
    // Switch GP0/GP1 to the UART function; the tuple is moved into the driver.
    let uart_pins = (
        pins.gpio0.into_function::<gpio::FunctionUart>(),
        pins.gpio1.into_function::<gpio::FunctionUart>(),
    );
    // new() -> disabled UART; enable() -> Result<enabled UART, Error>
    // (fails only if the baud rate cannot be reached); unwrap() gets the UART.
    let mut uart = UartPeripheral::new(pac.UART0, uart_pins, &mut pac.RESETS)
        .enable(
            UartConfig::new(115_200.Hz(), DataBits::Eight, None, StopBits::One),
            clocks.peripheral_clock.freq(),
        )
        .unwrap();

    // ADC: 12 bit SAR converter, reference = 3.3 V
    // Takes the ADC registers (moved in), resets and enables the converter.
    let mut adc = hal::Adc::new(pac.ADC, &mut pac.RESETS);
    // Wrap GP26 as analog input: disables its digital input buffer and pulls.
    // Returns Result: Err if the pin has no ADC channel (only GP26..GP29 have
    // one). GP26 has, so unwrap() is safe.
    let mut pot = hal::adc::AdcPin::new(pins.gpio26).unwrap();
    // Switch on the temperature sensor and get a handle for ADC input 4.
    // Returns Option: Some only the first time (there is only one sensor).
    let mut temp_sensor = adc.take_temp_sensor().unwrap();

    loop {
        // read() selects the input, starts one conversion and waits for the
        // result. The return type is nb::Result<u16, Infallible>; the RP2040
        // driver always waits itself and cannot fail, so unwrap() never panics.
        // `: u16` tells read() which integer type to return.
        let raw: u16 = adc.read(&mut pot).unwrap(); // 0 ..= 4095
        // `as u32` converts first (u16 * 3300 would overflow u16), then
        // multiply, then divide - integer arithmetic, result in mV.
        let millivolt = raw as u32 * 3300 / 4095;

        // Datasheet: T = 27 - (V_sense - 0.706 V) / 0.001721 V/K
        let raw_t: u16 = adc.read(&mut temp_sensor).unwrap();
        // f32 = 32 bit float (the Cortex-M0+ has no FPU: computed in software).
        let v_sense = raw_t as f32 * 3.3 / 4095.0;
        let celsius = 27.0 - (v_sense - 0.706) / 0.001721;

        // Formatted output. {raw:4} = variable raw, at least 4 characters
        // wide; {celsius:.1} = one decimal. writeln! returns fmt::Result.
        writeln!(uart, "ADC0 = {raw:4} ({millivolt:4} mV)   chip temperature = {celsius:.1} C\r").unwrap();
        // Two measurements per second.
        delay.delay_ms(500);
    }
}
