//! 09 i2c_mpu6050 (Rust): read the MPU6050 acceleration sensor over I2C0
//! (GP4 = SDA, GP5 = SCL) and print the acceleration twice per second.
//! I2C address 0x68 (AD0 = low).
//!
//! I2C: two open-drain lines shared by all devices. The controller (RP2040)
//! starts every transfer with START, sends the 7 bit address plus a
//! read/write bit; every byte is acknowledged (ACK). The MPU6050 is organised
//! as numbered 8 bit registers (datasheet "MPU-6000/MPU-6050 Register Map").
//! Click on the sensor in Wokwi to change the acceleration.

// No standard library (no OS), start-up via #[entry] (see 01-gpio_blink).
#![no_std]
#![no_main]

// core::fmt::Write: the trait behind writeln!() - the UART implements it.
use core::fmt::Write;
// The hardware-independent I2C trait: write(), read(), write_read().
// A sensor driver written against this trait works on every microcontroller.
use embedded_hal::i2c::I2c;
use embedded_hal::delay::DelayNs;
// Panic handler: stop in an endless loop.
use panic_halt as _;
// RateExtU32 adds .Hz() / .kHz() to integers (frequency type with unit).
use rp_pico::hal::fugit::RateExtU32;
// UART driver and its configuration types.
use rp_pico::hal::uart::{DataBits, StopBits, UartConfig, UartPeripheral};
// gpio module; Clock trait = provides .freq() on the clocks.
use rp_pico::hal::{gpio, Clock};
use rp_pico::{entry, hal, hal::pac};

// 7 bit I2C address and register numbers (u8 = unsigned 8 bit).
const MPU6050: u8 = 0x68;
const REG_ACCEL_XOUT_H: u8 = 0x3B; // first of 6 acceleration bytes
const REG_PWR_MGMT_1: u8 = 0x6B; // power management (sleep bit)
const REG_WHO_AM_I: u8 = 0x75; // identification, always 0x68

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

    // UART0 on GP0/GP1 for the output, 8N1 at 115200 baud
    // (into_function::<..>() = pin function, enable() -> Result, see 08-uart_echo).
    let uart_pins = (
        pins.gpio0.into_function::<gpio::FunctionUart>(),
        pins.gpio1.into_function::<gpio::FunctionUart>(),
    );
    let mut uart = UartPeripheral::new(pac.UART0, uart_pins, &mut pac.RESETS)
        .enable(
            UartConfig::new(115_200.Hz(), DataBits::Eight, None, StopBits::One),
            clocks.peripheral_clock.freq(),
        )
        .unwrap();

    // I2C lines are open drain: the pins need pull-up resistors.
    // reconfigure::<Function, Pull>() changes both type parameters at once:
    // pin function I2C and internal pull-up (a real board adds external ones).
    let sda = pins.gpio4.reconfigure::<gpio::FunctionI2C, gpio::PullUp>();
    let scl = pins.gpio5.reconfigure::<gpio::FunctionI2C, gpio::PullUp>();
    // Create the I2C0 driver. The pin types are checked at compile time:
    // only pins that can be SDA/SCL of I2C0 are accepted.
    let mut i2c = hal::I2C::i2c0(
        pac.I2C0, sda, scl, 400.kHz(), // fast mode
        &mut pac.RESETS, clocks.system_clock.freq(),
    );

    // Register read = write the register address, then (repeated start) read.
    // [0u8; 1] = array of 1 byte, initialised with 0 (u8 suffix gives the type).
    let mut id = [0u8; 1];
    // write_read(): START, address+W, register number, repeated START,
    // address+R, read id.len() bytes, STOP. &[REG_WHO_AM_I] is a slice
    // (a borrowed view) of a one-element array; &mut id lends the buffer.
    // Result: Err e.g. on NACK, if no device answers at this address
    // (try 0x69) - then unwrap() stops the program.
    i2c.write_read(MPU6050, &[REG_WHO_AM_I], &mut id).unwrap();
    // {:02X} = hexadecimal, upper case, 2 digits with leading zero.
    writeln!(uart, "WHO_AM_I = 0x{:02X}\r", id[0]).unwrap();

    // Leave sleep mode: write 0 to PWR_MGMT_1.
    // write(): START, address+W, register number, value, STOP.
    i2c.write(MPU6050, &[REG_PWR_MGMT_1, 0x00]).unwrap();

    loop {
        // Burst read: 6 bytes from ACCEL_XOUT_H (X, Y, Z as big endian i16).
        // The sensor increments the register number after every byte.
        let mut buf = [0u8; 6];
        i2c.write_read(MPU6050, &[REG_ACCEL_XOUT_H], &mut buf).unwrap();
        // Results in milli-g, i32 = signed 32 bit.
        let mut a = [0i32; 3];
        // a.iter_mut() gives a mutable reference to each element in turn,
        // .enumerate() pairs it with its index: (0, &mut a[0]), (1, &mut a[1]) ...
        for (i, v) in a.iter_mut().enumerate() {
            // Range +-2 g -> 16384 LSB per g; print in milli-g
            // from_be_bytes([high, low]) builds a signed 16 bit value from two
            // bytes, big endian = high byte first. `as i32` widens it, so
            // * 1000 cannot overflow. `*v = ...` writes through the reference.
            *v = i16::from_be_bytes([buf[2 * i], buf[2 * i + 1]]) as i32 * 1000 / 16384;
        }
        // {:5} = at least 5 characters wide. At rest Z shows ~1000 mg (gravity).
        writeln!(uart, "ax = {:5} mg  ay = {:5} mg  az = {:5} mg\r", a[0], a[1], a[2]).unwrap();
        delay.delay_ms(500);
    }
}
