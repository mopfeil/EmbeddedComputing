// =============================================================================
// 03 button_debounce (C): toggle the LED (GP15) on every press of the button
// (GP14).
//
// Circuit: the button connects GP14 to GND when pressed. Wokwi simulates
// contact bounce: for a few milliseconds after pressing or releasing, the
// contact opens and closes many times. Without debouncing, one press would
// look like several presses. So the input is debounced in software: a new
// level is accepted only after it has been stable for 20 ms.
// =============================================================================

// SDK GPIO functions (gpio_init, gpio_get, gpio_pull_up, ...).
#include "hardware/gpio.h"

// Pin numbers.
const uint LED = 15, BUTTON = 14;
// Number of 1 ms samples a new level must stay unchanged before we accept it.
const int STABLE_MS = 20;

// Global variables keep their value between the calls of loop().
bool stablePressed = false;   // debounced state: true = button is held down
int counter = 0;              // how many ms the raw level differs from it

void setup() {
  // LED pin: software controlled output, starts low (see 01-gpio_blink).
  gpio_init(LED);
  gpio_set_dir(LED, GPIO_OUT);
  // Button pin: software controlled input.
  gpio_init(BUTTON);
  gpio_set_dir(BUTTON, GPIO_IN);
  // Switch on the internal pull-up resistor (about 50-80 kOhm to 3.3 V).
  // Released button: nothing pulls the pin down -> it reads 1 (high).
  // Pressed button: the contact connects it to GND -> it reads 0 (low).
  // Without the pull-up a released button would leave the pin floating.
  gpio_pull_up(BUTTON);       // button connects to GND: pressed = low
}

void loop() {
  // Read the pin (true = high). Invert it, because pressed = low.
  bool rawPressed = !gpio_get(BUTTON);
  if (rawPressed != stablePressed) {
    // The raw level differs from the accepted state: count how long.
    // ++counter increments first and then compares the new value.
    if (++counter >= STABLE_MS) {
      // Different for 20 samples in a row -> accept the new level.
      stablePressed = rawPressed;
      counter = 0;
      if (stablePressed) {
        // Only on the change released -> pressed (not on the release):
        // invert the LED output. gpio_xor_mask() writes the mask to the
        // register GPIO_OUT_XOR, see 02-gpio_blink_registers.
        gpio_xor_mask(1u << LED);   // react on the press edge only
      }
    }
  } else {
    // Same as the accepted state: a short spike (bounce) is over, start again.
    counter = 0;
  }
  // Wait 1 ms, so the counter counts milliseconds.
  sleep_ms(1);                // sample every 1 ms
}
