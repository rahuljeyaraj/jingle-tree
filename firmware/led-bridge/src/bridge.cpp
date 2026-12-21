// One USB cable from the Pi does both jobs: servos and LEDs.
// Board: Seeed XIAO ESP32-S3 Sense on the Seeed Bus Servo Driver Board for XIAO.
//
//   Pi --USB--> XIAO --D6/D7 (1 Mbaud)--> servo bus (6 x ST3215)
//                    --D10--------------> LED strip (WS2812B)
//
// Servo packets (FF FF id len ...) pass straight through, byte for byte, and the servo
// replies go straight back. So the Feetech SDK on the Pi works unchanged on this port.
// LED frames are picked out of the same stream and never reach the bus:
//
//   'L' 'D' n_lo n_hi  r g b  r g b ...  (n lamps)  chk     chk = sum of n_lo..last b, low byte
//   'L' 'S'                                                  reply: one text line of counters
//   'L' 'X'                                                  swap the bus TX/RX pins (wiring test)
//   'L' 'Q'                                                  reply: level of each XIAO pin D0-D9 read with
//                                                            pull-down then pull-up (11 driven high, 00 low, 01 free)
//   'L' 'T' tx rx                                            bus on these GPIOs (wiring test)
//
// Nothing else is ever written to USB, so the Pi's servo reads stay clean.
// The strip is shown by a task on the other core, so a 6 ms show never holds up the servos.

#include <Arduino.h>
#include <Adafruit_NeoPixel.h>

const int LED_PIN = 9;          // D10
const int BUS_TX = 43;          // D6
const int BUS_RX = 44;          // D7
const uint32_t BUS_BAUD = 1000000;
const int MAX_LEDS = 300;
const uint32_t STALL_MS = 50;   // a half-sent packet older than this is dropped

Adafruit_NeoPixel strip(MAX_LEDS, LED_PIN, NEO_GRB + NEO_KHZ800);

// Two frame buffers: the parser fills one while the LED task shows the other.
static uint8_t frames[2][MAX_LEDS * 3];
static volatile int ready = -1;            // buffer waiting to be shown, -1 = none
static volatile uint16_t readyN = 0;
static portMUX_TYPE mux = portMUX_INITIALIZER_UNLOCKED;
static TaskHandle_t ledTask;
static bool swapped = false;
static int busTx = BUS_TX, busRx = BUS_RX;
static void busBegin() {
  Serial1.end();
  Serial1.setRxBufferSize(1024);
  Serial1.begin(BUS_BAUD, SERIAL_8N1, busRx, busTx);
}
static const int DPIN[10] = {1, 2, 3, 4, 5, 6, 43, 44, 7, 8};   // XIAO ESP32-S3 D0-D9
// Hold TX (D6) low, then high, as a plain pin and read RX (D7): on a half-duplex bus RX should follow
static void echoTest(int out, int in) {
  Serial1.end();
  pinMode(in, INPUT);
  pinMode(out, OUTPUT);
  char line[96]; int k = snprintf(line, sizeof line, "ECHO");
  for (int i = 0; i < 3; i++) {
    digitalWrite(out, LOW);  delayMicroseconds(50); int lo = digitalRead(in);
    digitalWrite(out, HIGH); delayMicroseconds(50); int hi = digitalRead(in);
    k += snprintf(line + k, sizeof line - k, " tx0->rx%d tx1->rx%d", lo, hi);
  }
  pinMode(out, INPUT);
  Serial.println(line);
  busBegin();
}
static void pinLevels() {
  Serial1.end();
  char line[160]; int k = snprintf(line, sizeof line, "PINS");
  for (int i = 0; i < 10; i++) {
    pinMode(DPIN[i], INPUT_PULLDOWN); delay(3); int a = digitalRead(DPIN[i]);
    pinMode(DPIN[i], INPUT_PULLUP);   delay(3); int b = digitalRead(DPIN[i]);
    pinMode(DPIN[i], INPUT);
    k += snprintf(line + k, sizeof line - k, " D%d=%d%d", i, a, b);
  }
  Serial.println(line);
  busBegin();
}
static volatile uint32_t shown = 0, good = 0, bad = 0, toBus = 0, fromBus = 0;

static void ledLoop(void *) {
  static uint8_t copy[MAX_LEDS * 3];
  uint16_t lastN = 0;
  for (;;) {
    ulTaskNotifyTake(pdTRUE, portMAX_DELAY);
    int b; uint16_t n;
    portENTER_CRITICAL(&mux);
    b = ready; n = readyN; ready = -1;
    if (b >= 0) memcpy(copy, frames[b], n * 3);
    portEXIT_CRITICAL(&mux);
    if (b < 0) continue;
    if (n != lastN) { strip.clear(); lastN = n; }   // lamps past the end go dark
    for (int i = 0; i < n; i++) strip.setPixelColor(i, copy[3 * i], copy[3 * i + 1], copy[3 * i + 2]);
    strip.show();
    shown++;
  }
}

enum St { IDLE, SV_H2, SV_ID, SV_LEN, SV_BODY, L_CMD, L_N1, L_N2, L_DATA, L_CHK, L_T1, L_T2 };
static int newTx = 0;
static St st = IDLE;
static int remain = 0, fill = 0;            // back buffer is 1 - (last published)
static uint16_t n = 0, need = 0, idx = 0;
static uint8_t sum = 0;
static uint32_t lastByte = 0;

static uint8_t out[512];
static int outLen = 0;
static inline void fwd(uint8_t b) { out[outLen++] = b; }
static void flushOut() { if (outLen) { Serial1.write(out, outLen); toBus += outLen; outLen = 0; } }

static void status() {
  flushOut();
  Serial.printf("LEDBRIDGE tx=%d rx=%d good=%lu bad=%lu shown=%lu tobus=%lu frombus=%lu\n", busTx, busRx,
                (unsigned long)good, (unsigned long)bad, (unsigned long)shown,
                (unsigned long)toBus, (unsigned long)fromBus);
}

static void publish() {
  portENTER_CRITICAL(&mux);
  ready = fill; readyN = n;
  portEXIT_CRITICAL(&mux);
  fill = 1 - fill;                         // next frame goes in the other buffer
  good++;
  xTaskNotifyGive(ledTask);
}

static void take(uint8_t b) {
  switch (st) {
    case IDLE:
      if (b == 0xFF) { fwd(b); st = SV_H2; }
      else if (b == 'L') st = L_CMD;
      else fwd(b);                         // not ours: pass it on as it is
      break;
    case SV_H2:  fwd(b); st = (b == 0xFF) ? SV_ID : IDLE; break;
    case SV_ID:  fwd(b); st = SV_LEN; break;
    case SV_LEN: fwd(b); remain = b; st = remain ? SV_BODY : IDLE; break;
    case SV_BODY: fwd(b); if (--remain == 0) st = IDLE; break;
    case L_CMD:
      if (b == 'D') st = L_N1;
      else {
        if (b == 'S') status();
        else if (b == 'X') { flushOut(); swapped = !swapped; int t = busTx; busTx = busRx; busRx = t; busBegin(); }
        else if (b == 'Q') { flushOut(); pinLevels(); }
        else if (b == 'E') { flushOut(); echoTest(BUS_TX, BUS_RX); }
        else if (b == 'R') { flushOut(); echoTest(BUS_RX, BUS_TX); }
        else if (b == 'T') { st = L_T1; break; }
        else bad++;
        st = IDLE;
      }
      break;
    case L_T1: newTx = b; st = L_T2; break;
    case L_T2: flushOut(); busTx = newTx; busRx = b; busBegin(); st = IDLE; break;
    case L_N1: n = b; sum = b; st = L_N2; break;
    case L_N2:
      n |= (uint16_t)b << 8; sum += b;
      if (n > MAX_LEDS) { bad++; st = IDLE; break; }
      need = n * 3; idx = 0;
      st = need ? L_DATA : L_CHK;
      break;
    case L_DATA:
      frames[fill][idx++] = b; sum += b;
      if (idx == need) st = L_CHK;
      break;
    case L_CHK:
      if (b == sum) publish(); else bad++;
      st = IDLE;
      break;
  }
}

void setup() {
  Serial.setRxBufferSize(4096);
  Serial.begin(115200);                    // USB: the speed number means nothing here
  busBegin();
  strip.begin();
  strip.clear();
  strip.show();
  xTaskCreatePinnedToCore(ledLoop, "leds", 4096, nullptr, 1, &ledTask, 0);
}

void loop() {
  static uint8_t in[512];
  bool busy = false;

  int a = Serial.available();
  if (a > 0) {
    int k = Serial.read(in, min(a, (int)sizeof(in)));
    for (int i = 0; i < k; i++) {
      take(in[i]);
      if (outLen == sizeof(out)) flushOut();
    }
    flushOut();
    lastByte = millis();
    busy = true;
  } else if (st != IDLE && millis() - lastByte > STALL_MS) {
    if (st >= L_CMD) bad++;
    st = IDLE;
  }

  int r = Serial1.available();
  if (r > 0) {
    int k = Serial1.read(in, min(r, (int)sizeof(in)));
    Serial.write(in, k);
    fromBus += k;
    busy = true;
  }

  if (!busy) delayMicroseconds(50);
}
