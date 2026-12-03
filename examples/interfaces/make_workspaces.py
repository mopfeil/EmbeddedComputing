#!/usr/bin/env python3
"""Generates the boilerplate of the ten example workspaces (Wokwi for VS Code).

Only the sources are written by hand:
    NN-name/c/src/name.ino      C (Arduino-Pico core + Pico SDK), PlatformIO
    NN-name/rust/src/main.rs    Rust (rp-pico / rp2040-hal), cargo
and the circuit diagram.json in this folder (one circuit for all examples).

Everything else (workspace file, platformio.ini, wokwi.toml, tasks.json,
Cargo.toml, build.rs, the diagram.json copies) is generated here, so the ten
folders stay consistent. Run after changing the circuit or adding an example:
    python3 make_workspaces.py
Pure Python, no packages needed.
"""
import json
import shutil
from pathlib import Path

HERE = Path(__file__).resolve().parent

# folder, topic, what to look for in the simulation
EXAMPLES = [
    ("01-gpio_blink", "GPIO output with the SDK / HAL",
     "LED on GP15 toggles every 500 ms"),
    ("02-gpio_blink_registers", "the same with raw register accesses",
     "LED toggles every 500 ms (C: GP15, Rust: on-board LED GP25)"),
    ("03-button_debounce", "GPIO input, pull-up, software debouncing",
     "every press of the green button toggles the LED exactly once"),
    ("04-button_irq", "GPIO interrupt, sharing data with an ISR",
     "C: serial monitor counts the interrupts - one press gives dozens (bouncing)"),
    ("05-pwm_fade", "PWM slice, divider, TOP, duty cycle",
     "LED fades in and out; logic analyzer channel D6 shows the duty cycle"),
    ("06-watchdog", "watchdog timeout and reset reason",
     "hold the button -> loop hangs -> watchdog reset (not simulated by Wokwi, see README)"),
    ("07-adc_uart", "ADC, temperature sensor, UART output",
     "turn the potentiometer: ADC0 value in the serial monitor (temperature reads nonsense in Wokwi)"),
    ("08-uart_echo", "UART receive and transmit",
     "type into the serial monitor: the text comes back in upper case"),
    ("09-i2c_mpu6050", "I2C register read/write, repeated start",
     "WHO_AM_I = 0x68, then accelerations; click the MPU6050 to change them"),
    ("10-spi_shift_register", "SPI mode 0, 74HC595 shift register",
     "a running light on the LED bar"),
]

CARGO_CONFIG = """\
# Shared by all Rust examples of this chapter (cargo looks upwards for .cargo/).
[build]
target = "thumbv6m-none-eabi"      # Cortex-M0+ (RP2040)

[target.thumbv6m-none-eabi]
rustflags = ["-C", "link-arg=--nmagic", "-C", "link-arg=-Tlink.x"]
"""

BUILD_RS = """\
//! Puts memory.x (in the chapter folder, shared by all examples) where the
//! linker (cortex-m-rt's link.x) can find it.
use std::{env, fs, path::PathBuf};

fn main() {
    let out = PathBuf::from(env::var_os("OUT_DIR").unwrap());
    fs::copy("../../memory.x", out.join("memory.x")).unwrap();
    println!("cargo:rustc-link-search={}", out.display());
    println!("cargo:rerun-if-changed=../../memory.x");
}
"""

MEMBER_TOML = """\
# Part of the cargo workspace in examples/interfaces (Cargo.toml there:
# versions of the dependencies, build profiles; target/ is shared, too).
[package]
name = "{name}"
version = "0.1.0"
edition = "2024"

[dependencies]
cortex-m.workspace = true
cortex-m-rt.workspace = true
critical-section.workspace = true
embedded-hal.workspace = true
embedded-hal-nb.workspace = true
embedded-hal-0-2.workspace = true
panic-halt.workspace = true
rp-pico.workspace = true
"""

PLATFORMIO_INI = """\
; PlatformIO build for the Wokwi simulator (and a real Raspberry Pi Pico).
; Board: Pico (RP2040) = wokwi-pi-pico in diagram.json; firmware path in wokwi.toml.
; The arduino-pico core (Earle Philhower) brings the Pico SDK along, so the
; sketch can use hardware/gpio.h, hardware/pwm.h, ... next to the Arduino API.
; Build: PlatformIO toolbar (check mark) or Terminal > Run Build Task.
; Then F1 -> "Wokwi: Start Simulator".
[env:pico]
platform = https://github.com/maxgerhardt/platform-raspberrypi.git
board = rpipico
framework = arduino
board_build.core = earlephilhower
monitor_speed = 115200
; newlib-nano leaves out float support in printf; this pulls it in
; (otherwise "%.1f" prints nothing, as in 07-adc_uart).
build_flags = -Wl,-u,_printf_float
"""

WOKWI_TOML = """\
# Wokwi for VS Code: {build}, then F1 -> "Wokwi: Start Simulator".
# {expect}
# Serial monitor: UART0 on GP0/GP1, 115200 baud.
# gdbServerPort: only used with F1 -> "Wokwi: Start Simulator and Wait for Debugger".
# vcdFile: the logic analyzer recording (written when the simulation stops),
#          open it with PulseView or GTKWave.
[wokwi]
version = 1
firmware = "{fw}"
elf = "{elf}"
gdbServerPort = 3333
vcdFile = "logic-capture.vcd"
"""

GITIGNORE_C = ".pio/\nlogic-capture.vcd\n"
GITIGNORE_RUST = "logic-capture.vcd\n"


def tasks(label, command, matcher):
    return {
        "version": "2.0.0",
        "tasks": [{
            "label": label, "type": "shell", "command": command,
            "group": {"kind": "build", "isDefault": True},
            "problemMatcher": [matcher],
        }],
    }


def workspace(folder, topic, expect):
    num, name = folder.split("-", 1)
    head = (
        f"  // Example {num} of chapter 'Peripherals and Interfaces': {name} - {topic}\n"
        f"  // Open with: code {folder}.code-workspace (or File > Open Workspace from File).\n"
        "  // Pick C or Rust: open a file of that folder, Terminal > Run Build Task\n"
        "  // (Ctrl+Shift+B), then F1 -> \"Wokwi: Start Simulator\".\n"
        f"  // What to look for: {expect}.\n"
        "  // Circuit (the same for all ten examples): diagram.json, see ../README.md.\n"
        "  // Generated by ../make_workspaces.py.\n"
    )
    body = {
        "folders": [
            {"name": f"{num} C · PlatformIO", "path": "c"},
            {"name": f"{num} Rust · cargo", "path": "rust"},
        ],
        "settings": {"files.exclude": {"**/.pio": True, "**/target": True}},
        "extensions": {"recommendations": [
            "wokwi.wokwi-vscode", "platformio.platformio-ide", "rust-lang.rust-analyzer"]},
    }
    text = json.dumps(body, indent=2, ensure_ascii=False)
    return "{\n" + head + text[2:] + "\n"


def write(path, text):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text, encoding="utf-8")


def main():
    write(HERE / ".cargo" / "config.toml", CARGO_CONFIG)
    write(HERE / ".gitignore", "target/\n")
    for folder, topic, expect in EXAMPLES:
        name = folder.split("-", 1)[1]
        d = HERE / folder
        assert (d / "c" / "src" / f"{name}.ino").exists(), folder
        assert (d / "rust" / "src" / "main.rs").exists(), folder
        write(d / f"{folder}.code-workspace", workspace(folder, topic, expect))
        # C
        c = d / "c"
        write(c / "platformio.ini", PLATFORMIO_INI)
        write(c / "wokwi.toml", WOKWI_TOML.format(
            build="build with PlatformIO (Ctrl+Shift+B)", expect=f"Expected: {expect}.",
            fw=".pio/build/pico/firmware.uf2", elf=".pio/build/pico/firmware.elf"))
        write(c / ".vscode" / "tasks.json", json.dumps(
            tasks(f"{folder}: C - build with PlatformIO", "pio run", "$gcc"), indent=2) + "\n")
        write(c / ".gitignore", GITIGNORE_C)
        shutil.copyfile(HERE / "diagram.json", c / "diagram.json")
        # Rust
        r = d / "rust"
        elf = f"../../target/thumbv6m-none-eabi/release/{name}"
        write(r / "Cargo.toml", MEMBER_TOML.format(name=name))
        write(r / "build.rs", BUILD_RS)
        write(r / "wokwi.toml", WOKWI_TOML.format(
            build="cargo build --release (Ctrl+Shift+B)", expect=f"Expected: {expect}.",
            fw=elf, elf=elf))
        write(r / ".vscode" / "tasks.json", json.dumps(
            tasks(f"{folder}: Rust - cargo build --release", "cargo build --release", "$rustc"),
            indent=2) + "\n")
        write(r / ".gitignore", GITIGNORE_RUST)
        shutil.copyfile(HERE / "diagram.json", r / "diagram.json")
    print(f"{len(EXAMPLES)} workspaces written")


if __name__ == "__main__":
    main()
