// =============================================================================
// 06 watchdog (C): the main loop feeds the watchdog every 100 ms.
// Hold the button (GP14) longer than 1 s -> the program "hangs" and the
// watchdog resets the chip. After the reset the cause is printed.
//
// A watchdog is a hardware counter that counts down. If the software does not
// restart ("feed") it in time, it resets the whole chip. This brings a hung
// system back into a defined state.
// Note: Wokwi did not perform the watchdog reset in our tests - try it on a
// real Pico.
// =============================================================================

// watchdog_* functions of the SDK.
#include "hardware/watchdog.h"

const uint LED = 15, BUTTON = 14;

void setup() {
  // UART0 on GP0/GP1 for the messages, 115200 baud.
  Serial1.begin(115200);
  // LED: software controlled output.
  gpio_init(LED);
  gpio_set_dir(LED, GPIO_OUT);
  // Button: gpio_init() leaves the pin an input; add the pull-up
  // (released = high, pressed = low).
  gpio_init(BUTTON);
  gpio_pull_up(BUTTON);

  // Why did the chip start? The watchdog's REASON register tells whether the
  // last reset came from the watchdog timer (it survives that reset).
  if (watchdog_caused_reboot()) {
    Serial1.println("Restarted by the WATCHDOG");
  } else {
    Serial1.println("Power-on reset");
  }
  // Start the watchdog: timeout 1000 ms. "true" = pause the counter while a
  // debugger halts the CPU, otherwise every breakpoint would cause a reset.
  watchdog_enable(1000, true);   // 1 s timeout, paused while debugging
}

void loop() {
  // While the button is held (pin reads 0), stay in this empty loop.
  // This simulates a program that hangs, e.g. waiting for a sensor that never
  // answers. The watchdog is not fed in here.
  while (!gpio_get(BUTTON)) {
    // simulated "hang": the watchdog is no longer fed
  }
  // Restart the watchdog counter at 1000 ms. Feed it at exactly one place in
  // the main loop - never from a timer interrupt, which would keep running
  // even if the main loop hangs.
  watchdog_update();             // feed the watchdog
  // Toggle the LED as a sign of life (writes GPIO_OUT_XOR).
  gpio_xor_mask(1u << LED);
  // 100 ms per loop pass: well below the 1 s timeout.
  sleep_ms(100);
}
