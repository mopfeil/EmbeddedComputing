// =============================================================================
// 07 adc_uart (C): read the potentiometer (GP26 = ADC0) and the internal
// temperature sensor (ADC4) and print the values on UART0 (GP0 = TX,
// GP1 = RX) twice per second.
//
// The RP2040 has one 12 bit ADC (analog-to-digital converter) with a
// multiplexer in front: inputs 0..3 = GP26..GP29, input 4 = temperature
// sensor. 12 bit -> values 0..4095 for 0..3.3 V.
// Note: Wokwi does not simulate the temperature sensor (it reads 0 -> the
// formula gives about 437 C). Always check measured values for plausibility.
// =============================================================================

// adc_* functions of the SDK.
#include "hardware/adc.h"

void setup() {
  // Serial1 = UART0 on GP0/GP1, 115200 baud, 8 data bits, no parity,
  // 1 stop bit (8N1). In Wokwi it is shown in the serial monitor.
  Serial1.begin(115200);           // UART0, 8N1
  // Release the ADC from reset and switch it on.
  adc_init();
  // Prepare GP26 for analog use: disconnect the digital input buffer and the
  // pull resistors, which would disturb (and load) the analog voltage.
  adc_gpio_init(26);               // disable digital input buffer on GP26
  // Switch on the temperature sensor (a diode inside the chip, ADC input 4).
  adc_set_temp_sensor_enabled(true);
}

void loop() {
  // Select input 0 of the multiplexer = GP26, the potentiometer.
  adc_select_input(0);             // multiplexer -> channel 0 (GP26)
  // Start one conversion and wait for the result (about 2 us).
  uint16_t raw = adc_read();       // 12 bit: 0 .. 4095
  // Convert to millivolts: 4095 corresponds to 3300 mV. Multiply first, then
  // divide - integer division would otherwise lose the precision.
  // raw * 3300u is computed in 32 bit, so it cannot overflow.
  uint32_t millivolt = raw * 3300u / 4095u;

  // Select input 4 = temperature sensor and convert again.
  adc_select_input(4);             // channel 4 = temperature sensor
  // Raw value -> voltage (float; the "f" makes the constants float, not
  // double, which is faster without an FPU).
  float vSense = adc_read() * 3.3f / 4095.0f;
  // RP2040 datasheet: 0.706 V at 27 C, slope -1.721 mV per degree.
  float celsius = 27.0f - (vSense - 0.706f) / 0.001721f;   // datasheet formula

  // Print one line. %4u = unsigned, at least 4 characters wide; %4lu =
  // unsigned long; %.1f = float with one decimal (needs float printf, see
  // platformio.ini).
  Serial1.printf("ADC0 = %4u (%4lu mV)   chip temperature = %.1f C\n",
                 raw, (unsigned long)millivolt, celsius);
  // Two measurements per second.
  sleep_ms(500);
}
