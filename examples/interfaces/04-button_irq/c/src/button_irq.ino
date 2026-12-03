// =============================================================================
// 04 button_irq (C): toggle the LED (GP15) from an interrupt on the falling
// edge of GP14 (button pressed) and count the interrupts.
//
// No polling: the GPIO block detects the edge in hardware and interrupts the
// CPU, which then runs the interrupt service routine (ISR) onButton().
// Run it with button bouncing enabled (the default in Wokwi): one press gives
// many edges and therefore many interrupts - the serial monitor shows it.
// =============================================================================

// Pin numbers (Arduino API, plain int).
const int LED = 15, BUTTON = 14;

// Counter shared by the ISR (writes) and loop() (reads).
// "volatile": the value can change at any time "behind the back" of loop().
// Without it, the compiler could keep irqCount in a register inside loop()
// and never see the new value written by the ISR.
volatile uint32_t irqCount = 0;   // shared with the ISR -> volatile

// The interrupt service routine. It runs in interrupt context: keep it short,
// never wait or print in it (printing takes milliseconds, the next interrupt
// could already be waiting).
void onButton() {                 // interrupt service routine: keep it short
  // Read the current output level of the LED pin and write the inverse.
  digitalWrite(LED, !digitalRead(LED));
  // Count this interrupt. On a Cortex-M0+ this is load, add, store - fine
  // here, because only the ISR writes the variable.
  irqCount++;
}

void setup() {
  // Serial1 = UART0 on GP0 (TX) / GP1 (RX), 115200 baud, 8N1.
  // In Wokwi it is connected to the serial monitor (see diagram.json).
  Serial1.begin(115200);
  // LED pin as output (Arduino version of gpio_init + gpio_set_dir).
  pinMode(LED, OUTPUT);
  // Button pin as input with internal pull-up: released = high, pressed = low.
  pinMode(BUTTON, INPUT_PULLUP);
  // Register onButton() as ISR for this pin. FALLING = high -> low edge,
  // i.e. the moment the button is pressed. digitalPinToInterrupt() maps the
  // pin number to an interrupt number (on the RP2040 they are the same).
  // Internally this enables the edge detection of GP14 in IO_BANK0 and the
  // interrupt IO_IRQ_BANK0 in the NVIC (the interrupt controller of the CPU).
  attachInterrupt(digitalPinToInterrupt(BUTTON), onButton, FALLING);
}

void loop() {
  // "static": the variable is created only once and keeps its value between
  // the calls of loop() (like a global, but visible only here).
  static uint32_t last = 0;
  // Copy the shared counter once. A 32 bit read is a single load
  // instruction on the Cortex-M0+, so the ISR cannot interrupt it halfway.
  uint32_t now = irqCount;        // 32 bit read is atomic on the Cortex-M0+
  if (now != last) {
    // New interrupts since the last print: show the total count.
    // %lu expects an unsigned long, hence the cast.
    Serial1.printf("interrupts so far: %lu\n", (unsigned long)now);
    last = now;
  }
}
