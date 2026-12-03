// =============================================================================
// 05 pwm_fade (C): fade the LED on GP15 in and out with hardware PWM.
//
// PWM = pulse width modulation: the pin switches between high and low at a
// fixed frequency; the fraction of time it is high (duty cycle) sets the
// average power, i.e. the brightness of the LED. The PWM block does the
// switching in hardware, the CPU only changes the duty cycle now and then.
//
// GP15 belongs to PWM slice 7, channel B. A slice is a 16 bit counter that
// counts 0, 1, ..., TOP, 0, 1, ... The output is high while counter < level.
//   f_PWM = f_sys / (DIV * (TOP + 1)); with DIV = f_sys / 1 MHz -> 1 kHz
// =============================================================================

// clock_get_hz(): frequency of a clock of the chip.
#include "hardware/clocks.h"
// pwm_* functions of the SDK.
#include "hardware/pwm.h"

const uint LED = 15;
// Counter end value: the counter runs 0..999 = 1000 steps per period.
const uint16_t TOP = 999;
// PWM slice number of the LED pin, found in setup(), used in loop().
uint slice;

void setup() {
  // Connect GP15 to the PWM block instead of the SIO (FUNCSEL = PWM).
  gpio_set_function(LED, GPIO_FUNC_PWM);  // FUNCSEL = PWM
  // Which slice drives this pin? GPIO n belongs to slice (n / 2) % 8 -> 7.
  slice = pwm_gpio_to_slice_num(LED);     // = 7
  // System clock in Hz (depends on the core version, e.g. 125, 133 or
  // 200 MHz). Divided by 1 000 000 it gives the divider for a 1 MHz count.
  uint32_t div = clock_get_hz(clk_sys) / 1000000;   // e.g. 125 or 200
  // Clock divider of the slice: integer part div, fractional part 0 (in 1/16).
  pwm_set_clkdiv_int_frac(slice, div, 0); // counter clock = 1 MHz
  // Counter wraps after TOP -> period = 1000 counts * 1 us = 1 ms (1 kHz).
  pwm_set_wrap(slice, TOP);               // counts 0..TOP
  // Start the counter. The level (compare value) is 0 -> LED off for now.
  pwm_set_enabled(slice, true);
}

void loop() {
  // Fade in: duty cycle from 0 % to 100 % in 1000 steps of 1 ms = 1 s.
  for (int duty = 0; duty <= TOP; duty++) {        // fade in
    // Set the compare value of the channel that drives this pin. The pin is
    // high while the counter is below this value: duty = level / (TOP + 1).
    pwm_set_gpio_level(LED, duty);                  // duty = level / (TOP + 1)
    sleep_ms(1);
  }
  // Fade out: the same backwards (int, not uint, so that duty >= 0 can end).
  for (int duty = TOP; duty >= 0; duty--) {        // fade out
    pwm_set_gpio_level(LED, duty);
    sleep_ms(1);
  }
}
