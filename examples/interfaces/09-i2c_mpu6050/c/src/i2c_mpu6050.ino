// =============================================================================
// 09 i2c_mpu6050 (C): read the MPU6050 acceleration sensor over I2C0
// (GP4 = SDA, GP5 = SCL) and print the acceleration twice per second.
//
// I2C: two open-drain lines (SDA = data, SCL = clock) shared by all devices
// on the bus. The controller (the RP2040) starts every transfer with START,
// sends the 7 bit address of the peripheral plus a read/write bit, and each
// byte is acknowledged (ACK) by the receiver.
// The MPU6050 is organised as numbered 8 bit registers (datasheet "MPU-6000/
// MPU-6050 Register Map"). Click on the sensor in Wokwi to change the values.
// =============================================================================

// i2c_* functions of the SDK.
#include "hardware/i2c.h"

// 7 bit I2C address of the sensor: 0x68 when its pin AD0 is low.
const uint8_t MPU6050 = 0x68;           // 7 bit address (AD0 = low)
// Register numbers from the register map:
const uint8_t REG_ACCEL_XOUT_H = 0x3B;  // first of 6 acceleration bytes
const uint8_t REG_PWR_MGMT_1 = 0x6B;    // power management (sleep bit)
const uint8_t REG_WHO_AM_I = 0x75;      // identification, always 0x68

// Read len registers starting at reg into buf.
// Register read: write the register address without STOP,
// then read with a repeated START.
void readRegs(uint8_t reg, uint8_t *buf, size_t len) {
  // Transfer 1: START, address + write, send 1 byte (the register number).
  // The last argument "true" = do not send STOP, keep the bus.
  // (The return value - number of bytes or an error code - is ignored here.)
  i2c_write_blocking(i2c0, MPU6050, &reg, 1, true);   // true = no STOP
  // Transfer 2: repeated START, address + read, receive len bytes; the sensor
  // increments the register number by itself. "false" = STOP at the end.
  i2c_read_blocking(i2c0, MPU6050, buf, len, false);
}

void setup() {
  // UART0 for the output.
  Serial1.begin(115200);
  // Release I2C0 from reset, set SCL to 400 kHz (fast mode).
  i2c_init(i2c0, 400 * 1000);           // fast mode, 400 kHz
  // Connect GP4 and GP5 to the I2C0 block.
  gpio_set_function(4, GPIO_FUNC_I2C);
  gpio_set_function(5, GPIO_FUNC_I2C);
  // Open drain: devices only pull the lines low; a resistor must pull them
  // high. Here the weak internal pull-ups; a real board uses external ones.
  gpio_pull_up(4);                      // open drain: pull-ups required
  gpio_pull_up(5);                      // (real boards: external 4.7 kOhm)

  // Read the identification register: a quick test that the sensor answers.
  uint8_t id;
  readRegs(REG_WHO_AM_I, &id, 1);
  // %02X = hexadecimal, upper case, 2 digits with leading zero.
  Serial1.printf("WHO_AM_I = 0x%02X\n", id);

  // Write register: START, address + write, register number, value, STOP.
  // After power-on the MPU6050 sleeps; PWR_MGMT_1 = 0 wakes it up.
  uint8_t wake[] = {REG_PWR_MGMT_1, 0x00};  // leave sleep mode
  i2c_write_blocking(i2c0, MPU6050, wake, 2, false);
}

void loop() {
  // 6 bytes: X high, X low, Y high, Y low, Z high, Z low.
  uint8_t b[6];
  readRegs(REG_ACCEL_XOUT_H, b, 6);         // burst read X, Y, Z
  // Results in milli-g (1 g = 9.81 m/s^2).
  int32_t a[3];
  for (int i = 0; i < 3; i++) {
    // Combine high and low byte (big endian: high byte first) and interpret
    // the 16 bits as signed two's complement value (-32768..32767).
    int16_t v = (int16_t)(b[2 * i] << 8 | b[2 * i + 1]);   // big endian
    // Default range +-2 g: 16384 counts per g. 1000L makes the product long,
    // so it cannot overflow. At rest Z shows about 1000 mg (gravity).
    a[i] = v * 1000L / 16384;               // +-2 g range: 16384 LSB/g
  }
  // %5ld = long, at least 5 characters wide.
  Serial1.printf("ax = %5ld mg  ay = %5ld mg  az = %5ld mg\n",
                 (long)a[0], (long)a[1], (long)a[2]);
  sleep_ms(500);
}
