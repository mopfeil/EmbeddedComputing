// =============================================================================
// 08 uart_echo (C): every character received on UART0 is sent back in upper
// case. Type into the Wokwi serial monitor.
//
// Here we use the SDK's UART functions directly instead of Arduino's Serial1,
// to see the hardware: UART0 has a transmit FIFO and a receive FIFO (32
// bytes each); the uart_* functions read and write them.
// UART = asynchronous serial: no clock line, both sides agree on the baud
// rate. Frame 8N1: start bit, 8 data bits (LSB first), no parity, 1 stop bit.
// =============================================================================

// toupper()
#include <ctype.h>
// uart_* functions of the SDK.
#include "hardware/uart.h"

void setup() {
  // Release UART0 from reset, set the baud rate divider for 115200 baud and
  // enable it. The default frame format is 8N1.
  uart_init(uart0, 115200);                 // 8N1 is the default format
  // Connect the pins to the UART instead of the SIO: GP0 sends, GP1 receives.
  gpio_set_function(0, GPIO_FUNC_UART);     // GP0 = TX
  gpio_set_function(1, GPIO_FUNC_UART);     // GP1 = RX
  // Send a string. \r\n = carriage return + line feed (new line in terminals).
  uart_puts(uart0, "UART echo ready\r\n");
}

void loop() {
  // Polling: is at least one received byte waiting in the RX FIFO?
  if (uart_is_readable(uart0)) {            // RX FIFO not empty?
    // Take the byte out of the FIFO.
    char c = uart_getc(uart0);
    // Convert a..z to A..Z (other characters stay) and send it back.
    // "raw": no translation of \n into \r\n.
    uart_putc_raw(uart0, toupper(c));
  }
}
