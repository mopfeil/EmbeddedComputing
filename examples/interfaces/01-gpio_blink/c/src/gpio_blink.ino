// =============================================================================
// 01 gpio_blink (C): blink the LED on GP15 with the Pico SDK GPIO functions.
//
// Circuit: GP15 -> 220 Ohm resistor -> LED -> GND. A high level (3.3 V) on
// GP15 lets a current flow through the LED, a low level (0 V) switches it off.
//
// Program structure (Arduino): the core first initialises the chip (clocks,
// flash, USB, ...), then calls setup() once and after that loop() again and
// again. There is no main() in the sketch - the Arduino core provides it.
//
// The arduino-pico core is built on top of the Pico SDK, so we can use the
// SDK functions (gpio_init, gpio_put, ...) directly. They are thin wrappers
// around the GPIO registers that 02-gpio_blink_registers writes by hand.
// =============================================================================

// Declarations of the SDK's GPIO functions (gpio_init, gpio_set_dir, ...).
#include "hardware/gpio.h"

// Pin number of the LED. "uint" is the SDK's short name for unsigned int.
// "const" lets the compiler check that we never change it by mistake and
// put it directly into the machine code instead of a RAM variable.
const uint LED = 15;

// setup(): runs once after reset.
void setup() {
  // gpio_init() prepares the pin for software control:
  //  - function select (FUNCSEL) = SIO, i.e. the pin is driven by the
  //    "single-cycle I/O" block that the CPU writes, not by UART, SPI, PWM, ...
  //  - output driver disabled (pin is an input for now)
  //  - output value 0 (so the LED starts dark once the driver is enabled)
  gpio_init(LED);
  // Switch the direction to output: this enables the push-pull output
  // driver of the pin (output enable = 1). From now on the pin drives
  // the level that we write with gpio_put().
  gpio_set_dir(LED, GPIO_OUT);
}

// loop(): called again and again, forever.
void loop() {
  // Drive GP15 high (3.3 V): the LED lights up.
  // Internally this writes (1 << 15) to the register GPIO_OUT_SET.
  gpio_put(LED, 1);
  // Wait 500 ms. sleep_ms() uses the RP2040's 1 MHz timer; the CPU only
  // waits here and does nothing useful (see the chapter on interrupts).
  sleep_ms(500);
  // Drive GP15 low (0 V): the LED goes dark (writes GPIO_OUT_CLR).
  gpio_put(LED, 0);
  // Wait another 500 ms -> one period = 1 s, i.e. the LED blinks at 1 Hz.
  sleep_ms(500);
}
