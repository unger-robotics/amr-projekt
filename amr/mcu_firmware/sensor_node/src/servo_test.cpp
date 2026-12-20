/**
 * @file servo_test.cpp
 * @brief Interaktive Pan/Tilt-Servo Kalibrierung (ohne micro-ROS)
 *
 * Befehle ueber Serial (USB-CDC):
 *   p  /  t    Achse wechseln (Pan / Tilt)
 *   +  /  -    Winkel um 1° erhoehen / verringern
 *   f  /  b    Winkel um 0.5° feinjustieren (forward / back)
 *   c          Aktuellen Winkel als Neutral-Mitte ausgeben
 *   Zahl+Enter Winkel direkt setzen (z.B. "92")
 */
#include <Arduino.h>
#include <Wire.h>
#include "config_sensors.h"
#include "pca9685.hpp"

amr::drivers::PCA9685 pca9685;

static bool wire_ok = false, ready = false;
static uint8_t active_ch = amr::servo::ch_pan;
static float current_angle[2] = {90.0f, 90.0f};

static const char *chName() {
    return active_ch == amr::servo::ch_pan ? "Pan" : "Tilt";
}

static void printAngle() {
    Serial.printf("%s = %.1f\xC2\xB0\n", chName(), current_angle[active_ch]);
}

static void setAndPrint(float angle) {
    angle = constrain(angle, 45.0f, 135.0f);
    if (!ready)
        return;
    float pan = active_ch == amr::servo::ch_pan ? angle : current_angle[amr::servo::ch_pan];
    float tilt = active_ch == amr::servo::ch_tilt ? angle : current_angle[amr::servo::ch_tilt];
    if (!pca9685.calibrate(pan, tilt)) {
        ready = false;
        Serial.println("I2C-Fehler, Kalibrierung abgebrochen.");
        return;
    }
    current_angle[active_ch] = angle;
    printAngle();
}

static void printHelp() {
    Serial.println("=== Pan/Tilt-Servo Kalibrierung ===");
    Serial.println("Befehle:");
    Serial.println("  p/t    : Achse wechseln (Pan/Tilt)");
    Serial.println("  +/-    : +/- 1\xC2\xB0");
    Serial.println("  f/b    : +/- 0.5\xC2\xB0 (fein)");
    Serial.println("  c      : Neutral-Winkel ausgeben");
    Serial.println("  Zahl   : Winkel direkt setzen");
    Serial.println("Bereich: 45\xC2\xB0 .. 135\xC2\xB0");
    Serial.println();
}

void setup() {
    Serial.begin(921600);
    delay(2000);
    printHelp();

    pinMode(amr::hal::pin_led_internal, OUTPUT);
    digitalWrite(amr::hal::pin_led_internal, HIGH);

    wire_ok = Wire.begin(amr::hal::pin_i2c_sda, amr::hal::pin_i2c_scl, amr::i2c::master_freq_hz);
    Wire.setTimeOut(amr::i2c::timeout_ms);
    ready = wire_ok && pca9685.init();
    Serial.printf("PCA9685 init: %s\n", ready ? "OK" : "FEHLER");
    if (ready)
        setAndPrint(90.0f);
    if (ready)
        Serial.printf("Aktive Achse: %s. Justiere mit +/-/f/b.\n", chName());
}

void loop() {
    if (!ready) {
        static bool confirmed = false;
        if (wire_ok && !confirmed && (confirmed = pca9685.allOff()))
            Serial.println("PWM aus. Zum Neustart Reset ausloesen.");
        delay(100);
        return;
    }
    static String buf;

    while (ready && Serial.available()) {
        char c = Serial.read();

        if (c == 'p') {
            active_ch = amr::servo::ch_pan;
            Serial.printf(">>> Achse: %s (%.1f\xC2\xB0)\n", chName(), current_angle[active_ch]);
        } else if (c == 't') {
            active_ch = amr::servo::ch_tilt;
            Serial.printf(">>> Achse: %s (%.1f\xC2\xB0)\n", chName(), current_angle[active_ch]);
        } else if (c == '+') {
            setAndPrint(current_angle[active_ch] + 1.0f);
        } else if (c == '-') {
            setAndPrint(current_angle[active_ch] - 1.0f);
        } else if (c == 'f') {
            setAndPrint(current_angle[active_ch] + 0.5f);
        } else if (c == 'b') {
            setAndPrint(current_angle[active_ch] - 0.5f);
        } else if (c == 'c') {
            Serial.printf(
                ">>> %s Neutral-Winkel: %.1f\xC2\xB0 (Offset zu 90\xC2\xB0: %+.1f\xC2\xB0)\n",
                chName(), current_angle[active_ch], current_angle[active_ch] - 90.0f);
        } else if (c == '\n' || c == '\r') {
            buf.trim();
            if (buf.length() > 0) {
                float val = buf.toFloat();
                if (val >= 45.0f && val <= 135.0f) {
                    setAndPrint(val);
                } else {
                    Serial.println("Ausserhalb 45-135\xC2\xB0");
                }
            }
            buf = "";
        } else {
            buf += c;
        }
    }
}
