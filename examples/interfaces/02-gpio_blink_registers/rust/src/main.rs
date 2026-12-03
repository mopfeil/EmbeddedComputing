//! 02 gpio_blink_registers (Rust): blink the on-board LED (GP25) by writing the
//! RP2040 registers directly.
//! No HAL - this is what the HAL does for us under the hood.
//!
//! Memory-mapped I/O: every register has an address. We turn the address into
//! a raw pointer and read or write through it. The compiler cannot check that
//! such an address is valid, so every access must be inside an `unsafe` block:
//! "I, the programmer, guarantee that this is correct."
//! Addresses: RP2040 datasheet, chapters 2.3 (SIO), 2.14 (RESETS), 2.19 (GPIO).

// No standard library, no OS-called main (see 01-gpio_blink for details).
#![no_std]
#![no_main]

// Here the #[entry] attribute is taken directly from cortex-m-rt (the
// start-up code for Cortex-M), because we do not use the HAL at all.
use cortex_m_rt::entry;
// Panic handler: stop in an endless loop.
use panic_halt as _;
// `as _`: we use nothing from rp_pico by name, but linking it brings in the
// 2nd stage bootloader (the first 256 bytes of flash that set up the flash
// interface). Without it the chip would not start from flash.
use rp_pico as _; // links the 2nd stage bootloader

// Every peripheral register block has atomic aliases:
// +0x1000 XOR, +0x2000 SET bits, +0x3000 CLEAR bits.
// `const NAME: Type = value;` defines a compile-time constant.
// usize = unsigned integer as wide as a pointer (32 bit here).
const RESETS_BASE: usize = 0x4000_c000; // `_` in numbers only improves readability
// `as *mut u32` converts the number into a raw pointer to a mutable u32.
// RESET register via its CLEAR alias: writing 1 to bit n takes block n out of reset.
const RESETS_RESET_CLR: *mut u32 = (RESETS_BASE + 0x3000) as *mut u32;
// RESET_DONE: bit n becomes 1 when block n has left reset. Read-only -> *const.
const RESETS_RESET_DONE: *const u32 = (RESETS_BASE + 0x8) as *const u32;
// Bit numbers of the two blocks we need in the RESET register.
const RESET_IO_BANK0: u32 = 1 << 5;
const RESET_PADS_BANK0: u32 = 1 << 8;

// IO_BANK0: function select of every pin.
const IO_BANK0_BASE: usize = 0x4001_4000;
// `const fn` = a function the compiler can evaluate at compile time.
// GPIOn_CTRL is at base + 4 + 8 * n (8 bytes per pin: STATUS, CTRL).
// The last expression of a function (without `;`) is its return value.
const fn gpio_ctrl(n: usize) -> *mut u32 {
    (IO_BANK0_BASE + 0x04 + 8 * n) as *mut u32
}
// FUNCSEL value 5 = SIO (software controlled).
const FUNCSEL_SIO: u32 = 5;

// SIO: the CPU's GPIO registers.
const SIO_BASE: usize = 0xd000_0000;
// GPIO_OE_SET: 1 in bit n enables the output driver of pin n.
const SIO_GPIO_OE_SET: *mut u32 = (SIO_BASE + 0x024) as *mut u32;
// GPIO_OUT_XOR: 1 in bit n inverts the output value of pin n.
const SIO_GPIO_OUT_XOR: *mut u32 = (SIO_BASE + 0x01c) as *mut u32;

// The on-board LED of the Pico is connected to GP25.
const LED: usize = 25;

#[entry]
fn main() -> ! {
    // Dereferencing raw pointers is only allowed in `unsafe` code.
    unsafe {
        // 1. Release IO_BANK0 and PADS_BANK0 from reset and wait until done.
        // write_volatile: a store the compiler must not remove or reorder
        // (like `volatile` in C). `|` combines the two bit masks.
        RESETS_RESET_CLR.write_volatile(RESET_IO_BANK0 | RESET_PADS_BANK0);
        // Busy wait: read RESET_DONE until both bits are 1.
        // `while condition {}` with an empty body.
        while RESETS_RESET_DONE.read_volatile() & (RESET_IO_BANK0 | RESET_PADS_BANK0)
            != (RESET_IO_BANK0 | RESET_PADS_BANK0)
        {}
        // 2. Connect the pin to the SIO (software controlled I/O).
        gpio_ctrl(LED).write_volatile(FUNCSEL_SIO);
        // 3. Enable the output driver.
        SIO_GPIO_OE_SET.write_volatile(1 << LED);
    }
    loop {
        // Invert bit 25 of the output register in one single store.
        // A block `{ ... }` as statement; unsafe again for the raw pointer.
        unsafe { SIO_GPIO_OUT_XOR.write_volatile(1 << LED) }; // toggle
        // Busy wait. Without clock setup the core runs from the ring oscillator (~6 MHz).
        // asm::delay(n) burns at least n CPU cycles -> about 0.5 s here.
        cortex_m::asm::delay(3_000_000);
    }
}
