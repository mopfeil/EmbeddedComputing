# Examples for chapter "Peripherals and Interfaces"

All examples run on a simulated Raspberry Pi Pico (RP2040) in
[Wokwi for VS Code](https://docs.wokwi.com/vscode/getting-started); the C versions also on <https://wokwi.com>.
The C and the Rust examples use the same circuit (`diagram.json`, a copy in every example folder):

| Pico pin | Connected to | Used by |
|---|---|---|
| GP0 / GP1 | Serial monitor (UART0 TX / RX) | adc_uart, uart_echo, i2c_mpu6050, watchdog, button_irq |
| GP4 / GP5 | MPU6050 SDA / SCL (I2C0) | i2c_mpu6050 |
| GP14 | Push button to GND | button_debounce, button_irq, watchdog |
| GP15 | LED with 220 Ohm resistor | gpio_blink, button_*, pwm_fade, watchdog |
| GP17 / GP18 / GP19 | 74HC595 STCP / SHCP / DS (SPI0) with LED bar | spi_shift_register |
| GP26 | Potentiometer (ADC0) | adc_uart |
| GP25 | On-board LED | gpio_blink_registers (Rust) |

A logic analyzer records on channels D0..D7: UART_TX (GP0), SDA (GP4), SCL (GP5),
SCK (GP18), COPI (GP19), LATCH (GP17), LED/PWM (GP15) and BUTTON (GP14).

## One VS Code workspace per example

| Workspace | Topic |
|---|---|
| `01-gpio_blink` | GPIO output with the SDK / HAL |
| `02-gpio_blink_registers` | the same with raw register accesses (Rust: on-board LED GP25) |
| `03-button_debounce` | GPIO input, pull-up, software debouncing |
| `04-button_irq` | GPIO interrupt, sharing data with an ISR |
| `05-pwm_fade` | PWM slice, divider, TOP, duty cycle |
| `06-watchdog` | watchdog timeout and reset reason |
| `07-adc_uart` | ADC, temperature sensor, UART output |
| `08-uart_echo` | UART receive and transmit |
| `09-i2c_mpu6050` | I2C register read/write, repeated start |
| `10-spi_shift_register` | SPI mode 0, 74HC595 |

Each folder `NN-name/` contains

```
NN-name.code-workspace   open this one in VS Code
c/                       C: src/name.ino, platformio.ini, wokwi.toml, diagram.json
rust/                    Rust: src/main.rs, Cargo.toml, wokwi.toml, diagram.json
```

Once: install VS Code with the extensions *Wokwi Simulator* (`wokwi.wokwi-vscode`,
F1 → "Wokwi: Request a New License"), *PlatformIO IDE* (for C) and *rust-analyzer*
(for Rust); for Rust also `rustup target add thumbv6m-none-eabi`.
VS Code offers the extensions itself when a workspace is opened.

1. **File → Open Workspace from File…** → `NN-name/NN-name.code-workspace`
2. open a file of the C or the Rust folder
3. **Terminal → Run Build Task** (Ctrl+Shift+B): `pio run` or `cargo build --release`
   (the first C build downloads the RP2040 platform and takes a few minutes)
4. **F1 → Wokwi: Start Simulator** (with `diagram.json` open you see the circuit)

Output appears in the serial monitor (UART0, 115200 baud). When the simulation
stops, the logic analyzer recording is in `logic-capture.vcd` (open it with
PulseView or GTKWave). For debugging use **F1 → Wokwi: Start Simulator and Wait
for Debugger** and connect GDB to port 3333.

The C sketches still run in the browser, too: new Pico project on
<https://wokwi.com/projects/new/pi-pico>, replace `sketch.ino` with
`c/src/name.ino` and `diagram.json` with the one from this folder.

### How the folders are built

* **C**: PlatformIO with the arduino-pico core (Earle Philhower), environment
  `pico`, firmware `.pio/build/pico/firmware.uf2`. The core contains the Pico SDK,
  so the sketches use `hardware/gpio.h`, `hardware/pwm.h`, ... next to the Arduino API.
* **Rust**: all ten `rust/` folders are members of one cargo workspace
  (`Cargo.toml` here). They share `Cargo.lock`, `.cargo/config.toml` (target
  `thumbv6m-none-eabi`), `memory.x` and `target/`, so the dependencies are compiled
  only once. `wokwi.toml` therefore points to `../../target/thumbv6m-none-eabi/release/<name>`.
  `cargo build --release` in this folder builds all examples.
* Only `src/` and `diagram.json` (here) are written by hand. Workspace files,
  `platformio.ini`, `wokwi.toml`, tasks, `Cargo.toml`, `build.rs` and the copies of
  `diagram.json` come from `make_workspaces.py`; edit the script and run
  `python3 make_workspaces.py` instead of editing them in ten places.

## Output stages in Falstad CircuitJS

The analog side of a GPIO pin (push-pull, open drain, 5 V pull-up, inductive load,
fast edges on a trace) is simulated in `falstad/`, see `falstad/README.md` and the
worksheet *GPIO Output Stages in Simulation*.

## Tested in the simulator

Checked with `wokwi-cli` 0.27 in October 2026 and again with 0.29 after the move to
workspaces (December 2026, PlatformIO + cargo builds; C and Rust unless noted):

| Example | Check | Result |
|---|---|---|
| gpio_blink | LED pin level over time | toggles every 500 ms |
| button_debounce | scenario: press twice | LED on, then off |
| button_irq (C) | scenario: one press | > 30 interrupts (bouncing!) |
| pwm_fade | logic analyzer D6 | ~4000 edges in 2 s |
| adc_uart | serial output | values printed, see below |
| uart_echo | serial output | ready message |
| i2c_mpu6050 | serial output | WHO_AM_I = 0x68, az = 1000 mg |
| spi_shift_register | 74HC595 outputs | exactly one output high |
| watchdog | scenario: hold button | no reset, see below |
| gpio_blink_registers (C) | LED pin level over time | toggles every 500 ms |
| button_irq (Rust) | scenario: two presses | LED toggles ~200 times (bouncing!) |

In C, PlatformIO needs `-Wl,-u,_printf_float` (set in `platformio.ini`), otherwise
`%.1f` prints nothing; the Arduino build on wokwi.com has float printf anyway.

Not checked automatically: `gpio_blink_registers` (Rust, on-board LED GP25 is not on the logic analyzer).

Three limitations of the simulation showed up:

* The RP2040 **temperature sensor** is not simulated: it reads 0, which the
  formula turns into about 437 degrees C. A nice reason to check values for plausibility.
* The SysTick based `cortex_m::delay::Delay` returns far too early in the
  simulation (1 ms took 4 us, 500 ms took 366 ms). The Rust examples therefore
  use the RP2040 timer (`hal::Timer`) as delay, which is exact - and on real
  hardware the better choice anyway, because it leaves SysTick to an RTOS.
* The **watchdog reset** did not happen in the simulation (the program keeps
  hanging in the loop). Run `watchdog` on a real Pico to see the reset.
