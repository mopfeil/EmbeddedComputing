#include <Arduino.h>
#include "hardware/spi.h"
#include "hardware/i2c.h"
#include "hardware/uart.h"
#if V <= 2
const uint PIN_SCK = 18, PIN_COPI = 19, PIN_LATCH = 17;
void setup() {
  Serial1.begin(115200);
  uint br = spi_init(spi0, 1000 * 1000);
  spi_set_format(spi0, 8, SPI_CPOL_0, V == 2 ? SPI_CPHA_1 : SPI_CPHA_0, SPI_MSB_FIRST);
  gpio_set_function(PIN_SCK, GPIO_FUNC_SPI);
  gpio_set_function(PIN_COPI, GPIO_FUNC_SPI);
  gpio_init(PIN_LATCH); gpio_set_dir(PIN_LATCH, GPIO_OUT);
  Serial1.printf("spi baud %u clk_peri %lu\n", br, (unsigned long)clock_get_hz(clk_peri));
}
void show(uint8_t p) {
#if V == 1
  spi_get_hw(spi0)->dr = p;      // only into the TX FIFO, no waiting
#else
  spi_write_blocking(spi0, &p, 1);
#endif
  gpio_put(PIN_LATCH, 1); gpio_put(PIN_LATCH, 0);
}
void loop() {
  static uint8_t pattern = 0x01; static bool left = true;
  show(pattern);
  Serial1.printf("sent 0x%02X\n", pattern);
  pattern = left ? pattern << 1 : pattern >> 1;
  if (pattern == 0x80 || pattern == 0x01) left = !left;
  sleep_ms(20);
}
#elif V <= 4
const uint8_t ADDR = (V == 3) ? 0x69 : 0x68;
void setup() {
  Serial1.begin(115200);
  i2c_init(i2c0, 400 * 1000);
  gpio_set_function(4, GPIO_FUNC_I2C); gpio_set_function(5, GPIO_FUNC_I2C);
#if V != 4
  gpio_pull_up(4); gpio_pull_up(5);
#else
  gpio_disable_pulls(4); gpio_disable_pulls(5);
#endif
  uint8_t reg = 0x75, id = 0;
  int r1 = i2c_write_blocking(i2c0, ADDR, &reg, 1, true);
  int r2 = i2c_read_blocking(i2c0, ADDR, &id, 1, false);
  Serial1.printf("write -> %d, read -> %d, WHO_AM_I = 0x%02X\n", r1, r2, id);
}
void loop() {}
#else
void setup() {
  uart_init(uart0, V == 5 ? 108000 : 112000);
  gpio_set_function(0, GPIO_FUNC_UART); gpio_set_function(1, GPIO_FUNC_UART);
  for (int i = 0; i < 3; i++) uart_puts(uart0, "Hello UART 0123456789\r\n");
}
void loop() {}
#endif
