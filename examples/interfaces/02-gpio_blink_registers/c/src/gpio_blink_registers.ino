// =============================================================================
// 02 gpio_blink_registers (C): blink the LED on GP15 by writing the RP2040
// registers directly - no SDK function, no Arduino function except delay().
// This is what gpio_init()/gpio_set_dir()/gpio_put() in 01-gpio_blink do.
//
// Memory-mapped I/O: every peripheral register has an address. Reading or
// writing that address through a pointer reads or writes the hardware.
// Addresses and bit numbers: RP2040 datasheet, chapter 2.3 (SIO) and 2.19
// (GPIO). The Arduino core has already released IO_BANK0 and PADS_BANK0
// from reset; without the core we would have to do that first (see the Rust
// version of this example).
// =============================================================================

// Fixed-width integer types such as uint32_t (exactly 32 bit, unsigned).
#include <stdint.h>

// Base addresses of two register blocks (the "u" makes the constant unsigned).
#define IO_BANK0_ADDR   0x40014000u   // IO_BANK0: function select per pin
#define SIO_ADDR        0xd0000000u   // SIO: GPIO input/output registers of the CPU

// GPIO_CTRL(n): the control register of pin n.
// IO_BANK0 has 8 bytes per pin: GPIOn_STATUS at offset 0, GPIOn_CTRL at 4.
// So the address is base + 4 + 8 * n. The expression
//   *(volatile uint32_t *)(address)
// reads: "convert the number to a pointer to a 32 bit value, then dereference
// it" - an assignment to it becomes a 32 bit store to that address.
// "volatile" tells the compiler that every access has a side effect in the
// hardware: it must not remove, merge or reorder these accesses.
#define GPIO_CTRL(n)    (*(volatile uint32_t *)(IO_BANK0_ADDR + 0x04u + 8u * (n)))
// GPIO_OE_SET: writing a 1 to bit n enables the output driver of pin n.
// Bits written as 0 are not changed - no read-modify-write needed.
#define SIO_GPIO_OE_SET (*(volatile uint32_t *)(SIO_ADDR + 0x024u))
// GPIO_OUT_XOR: writing a 1 to bit n inverts the output value of pin n.
#define SIO_GPIO_OUT_XOR (*(volatile uint32_t *)(SIO_ADDR + 0x01cu))

// Value of the FUNCSEL field in GPIOn_CTRL that connects the pin to the SIO
// (datasheet table "GPIO function selection": F5 = SIO).
#define FUNCSEL_SIO     5u
// Pin number of the LED.
#define LED             15u

void setup() {
  // Store 5 into GPIO15_CTRL: FUNCSEL = SIO. All other fields of the register
  // (output/input overrides, interrupt inversion) become 0 = "normal".
  GPIO_CTRL(LED)  = FUNCSEL_SIO;   // pin is controlled by software (SIO)
  // 1u << LED is a number with only bit 15 set (0x00008000).
  // Writing it to GPIO_OE_SET enables the output driver of GP15 only.
  SIO_GPIO_OE_SET = 1u << LED;     // enable output driver (atomic set)
}

void loop() {
  // Invert bit 15 of the output register: on -> off -> on ...
  // With a plain GPIO_OUT register we would have to read the value, flip the
  // bit and write it back (three steps, which an interrupt could disturb).
  // The XOR alias does it in one single store.
  SIO_GPIO_OUT_XOR = 1u << LED;    // toggle - no read-modify-write needed
  // Arduino delay: wait 500 ms -> the LED changes twice per second.
  delay(500);
}
