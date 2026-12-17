# Logic analyzer recordings of the serial interface examples

The figures on the slides "... in the logic analyzer" and "... error: ..."
(chapter Peripherals and Interfaces, UART / I2C / SPI) are drawn from these
recordings by `make_figures.py` (pure Python, no packages):

```
python3 make_figures.py      # writes ../../../figures/serial/*.tex and measured.txt
```

`measured.txt` lists the values that the slides and notes quote.

| File | Recorded from | What it shows |
|---|---|---|
| `uart_echo.vcd` | `08-uart_echo` (C), serial input `aZ7`, D7 moved to RX (GP1) | bit time, back-to-back frames, echo delay, TX low before `uart_init()` |
| `i2c_mpu6050.vcd` | `09-i2c_mpu6050` (C) | WHO_AM_I register read, wake-up write, 6-byte burst reads |
| `spi_shift_register.vcd` | `10-spi_shift_register` (C) | 8 clocks + latch pulse per pattern |
| `spi_q_outputs.vcd` | variant `spi0` (= the example + printf), D0..D2, D6, D7 on Q0..Q3, Q7 | reference for the outputs |
| `err_uart_112000.vcd` / `err_uart_108000.vcd` | variants `uart_m3` / `uart_m6` | transmitter 2.8 % / 6.25 % too slow, decoded at 115 200 baud |
| `err_i2c_address.vcd` | variant `i2c_addr` (address 0x69) | address NACK |
| `err_spi_latch_early.vcd` | variant `spi_nowait` (write to the data register, latch at once) | latch before the byte is shifted out; Q0..Q3, Q7 recorded |

`variants/` is a PlatformIO project with one environment per faulty variant
(`pio run -e i2c_addr`, ...). The variants `i2c_nopull` (pull-ups disabled) and
`spi_mode1` (SPI mode 1) were tried as well: Wokwi shows no difference to the
correct version, because it simulates neither rise times nor setup/hold times.

How the recordings were made (wokwi-cli 0.29, token in `WOKWI_CLI_TOKEN`):

```
wokwi-cli . --timeout 3000 --vcd-file t.vcd --serial-log-file s.log \
          --scenario uart_echo_scenario.yaml   # uart_echo only
```

`uart_echo_scenario.yaml` stands in for a person at the serial terminal: it
waits for the greeting and then sends `aZ7`; the firmware only echoes.
Each recording uses a copy of the example's `diagram.json` (logic analyzer channels changed as
listed above) and a `wokwi.toml` that points to the firmware.

Things the simulator gets wrong (see the notes on the slides): the SPI clock
runs at 2 MHz although `spi_init()` reports 1 MHz, COPI changes exactly at the
sampling edge, missing I2C pull-ups and SPI mode errors have no effect, and
after an address NACK the C program stalls instead of getting
`PICO_ERROR_GENERIC`. Timing must be measured on real hardware.
