// =============================================================================
// 10 spi_shift_register (C): drive a 74HC595 shift register with 8 LEDs over
// SPI0 and show a running light.
// GP18 = SCK -> SHCP, GP19 = TX (COPI) -> DS, GP17 = latch -> STCP
//
// The 74HC595 is an 8 bit shift register plus an 8 bit output latch:
//  - on every rising edge of SHCP (shift clock) it takes the bit at DS and
//    shifts the other bits one position further,
//  - a rising edge on STCP (storage clock, "latch") copies the 8 shifted
//    bits to the outputs Q0..Q7 at once.
// This is exactly SPI mode 0 (data sampled on the rising clock edge), so the
// SPI block can do the shifting in hardware. 3 pins give 8 outputs.
// =============================================================================

// spi_* functions of the SDK.
#include "hardware/spi.h"

// Pin numbers. COPI = controller out, peripheral in (old name: MOSI).
const uint PIN_SCK = 18, PIN_COPI = 19, PIN_LATCH = 17;

void setup() {
  // Release SPI0 from reset, enable it with a 1 MHz clock (1 bit per us).
  spi_init(spi0, 1000 * 1000);              // 1 MHz
  // Frame format: 8 bits per frame, CPOL = 0 (clock idles low), CPHA = 0
  // (sample on the first = rising edge) -> SPI mode 0; MSB is sent first.
  spi_set_format(spi0, 8, SPI_CPOL_0, SPI_CPHA_0, SPI_MSB_FIRST);   // mode 0
  // Connect the clock and data pins to the SPI0 block.
  gpio_set_function(PIN_SCK, GPIO_FUNC_SPI);
  gpio_set_function(PIN_COPI, GPIO_FUNC_SPI);
  // The latch is a plain software controlled output (starts low).
  gpio_init(PIN_LATCH);
  gpio_set_dir(PIN_LATCH, GPIO_OUT);
}

// Show one 8 bit pattern on the LEDs (bit 0 = Q0 ... bit 7 = Q7).
void show(uint8_t pattern) {
  // Send 1 byte: 8 clock pulses on SCK, the bits appear on COPI. "blocking"
  // = the function returns only when the byte has been sent completely,
  // so the latch pulse cannot come too early.
  spi_write_blocking(spi0, &pattern, 1);    // 8 clocks shift the byte in
  // Latch pulse: low -> high -> low. The rising edge copies the byte to Q0..Q7.
  gpio_put(PIN_LATCH, 1);                       // rising edge on STCP copies the
  gpio_put(PIN_LATCH, 0);                       // shift register to the outputs
}

void loop() {
  // "static" variables keep their value between the calls of loop().
  static uint8_t pattern = 0x01;   // one LED on, starting at Q0
  static bool left = true;         // current direction
  show(pattern);
  // Move the lit LED one position: << 1 = towards Q7, >> 1 = towards Q0.
  pattern = left ? pattern << 1 : pattern >> 1;   // running light
  // At either end, reverse the direction.
  if (pattern == 0x80 || pattern == 0x01) left = !left;
  // 10 steps per second.
  sleep_ms(100);
}
