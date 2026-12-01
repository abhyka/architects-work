/*
  led_pin_test.ino - which GPIO is the LED strip's data wire really on?

  Sends the strip signal to one pin at a time, each in its own colour, 2 s each, forever.
  The colour the strip shows = the pin its data wire (through the resistor) is connected to.
  If the strip never lights up, the problem is power / GND / the connector, not the pin.

    GPIO 15 red      GPIO 16 green    GPIO 17 blue     GPIO 18 white
    GPIO 8  yellow   GPIO 7  purple   GPIO 6  cyan     GPIO 5  orange

  Then flash keystone_esp32 again.
*/
#include <Adafruit_NeoPixel.h>

const int PINS[] = {15, 16, 17, 18, 8, 7, 6, 5};
const char *NAMES[] = {"red", "green", "blue", "white", "yellow", "purple", "cyan", "orange"};
const uint8_t RGB[][3] = {{255, 0, 0}, {0, 255, 0}, {0, 0, 255}, {255, 255, 255},
                          {255, 180, 0}, {200, 0, 255}, {0, 255, 255}, {255, 80, 0}};
const int N = sizeof(PINS) / sizeof(PINS[0]);
const int NUM_LEDS = 8;

void setup() {
  Serial.begin(115200);
  for (int i = 0; i < N; i++) { pinMode(PINS[i], OUTPUT); digitalWrite(PINS[i], LOW); }
}

void loop() {
  for (int i = 0; i < N; i++) {
    Adafruit_NeoPixel strip(NUM_LEDS, PINS[i], NEO_GRB + NEO_KHZ800);
    strip.begin();
    strip.setBrightness(40);
    strip.fill(strip.Color(RGB[i][0], RGB[i][1], RGB[i][2]));
    strip.show();
    Serial.printf("GPIO %d -> %s\n", PINS[i], NAMES[i]);
    delay(2000);
    strip.clear();
    strip.show();
    delay(200);
  }
}
