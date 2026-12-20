// Стенд для ПК. Основной сценарий пишет в stdout только строки скетча.
#include <cstdint>
#include <iomanip>
#include <iostream>
#include <sstream>
#include <stdexcept>
#include <string>

constexpr int A0 = 14, LOW = 0, HIGH = 1, OUTPUT = 1;
uint32_t clockMs;
int outputs[10], light, soundHz, adc[8], reads;

void check(bool ok, const char* message) {
    if (!ok) throw std::runtime_error(message);
}

uint32_t millis() { return clockMs; }

void pinMode(int pin, int mode) {
    check(pin == 8 || pin == 9, "Unexpected pin");
    outputs[pin] = mode;
}

void digitalWrite(int pin, int state) {
    check((pin == 8 || pin == 9) && outputs[pin] == OUTPUT, "Pin mode");
    if (pin == 9) light = state;
    else check(state == LOW, "Initial buzzer state");
}

void tone(int pin, int hz) {
    check(pin == 8 && outputs[pin] == OUTPUT, "Buzzer pin");
    soundHz = hz;
}

void noTone(int pin) { tone(pin, 0); }

int analogRead(int pin) {
    check(pin == A0 && reads < 8, "Unexpected ADC read");
    return adc[reads++];
}

struct SerialPort {
    std::ostringstream data;
    void begin(int baud) { check(baud == 9600, "Baud rate"); }
    template<typename T> void print(T value) { data << value; }
    void print(double value, int digits) {
        data << std::fixed << std::setprecision(digits) << value;
    }
    template<typename T> void println(T value) { data << value << '\n'; }
} Serial;

#include "sketch/sketch.ino"

int main() {
    // Коды задают сценарий испытания, а не физические измерения.
    const int centers[] = {
        145, 210, 301, 391, 505, 590, 613, 614, 650, 735, 812, 905,
        1017, 1018, 1023, 780, 714, 670, 614, 613, 542, 433, 300, 6,
        5, 0, 0, 260, 422, 612, 640, 703, 550, 385
    };
    const int variation[] = {-4, 2, 0, 3, 4, -2, 1, -3}; // Среднее +0.125
    for (const uint32_t start : {0U, UINT32_MAX - 1100U}) {
        Serial.data.str("");
        clockMs = start;
        setup();
        check(Serial.data.str() == "time_ms,raw,voltage,sensor_ok,alarm\n", "Header");
        check(light == LOW && soundHz == 0, "Startup");
        for (const int code : centers) {
            for (int j = 0; j < 8; ++j) {
                adc[j] = (code == 0 || code == 1023) ? code : code + variation[j];
                check(adc[j] >= 0 && adc[j] < 1024, "Invalid stimulus");
            }
            reads = 0;
            const auto prior = Serial.data.str();
            clockMs += 199;
            loop();
            check(reads == 0 && Serial.data.str() == prior, "Early sample");
            ++clockMs;
            loop();
            loop();  // Повторный оборот в ту же миллисекунду
            check(reads == 8, "Wrong batch size");
            const bool ok = code > 5 && code < 1018;
            const bool alarm = ok && code >= 614;
            check(light == int(alarm) && soundHz == (alarm ? 1000 : 0), "Outputs");
            std::ostringstream expected;
            expected << clockMs << ',' << code << ',' << std::fixed << std::setprecision(3)
                     << code / 204.6 << ',' << int(ok) << ',' << int(alarm) << '\n';
            check(Serial.data.str() == prior + expected.str(), "CSV mismatch");
        }
        if (start == 0) std::cout << Serial.data.str();
    }
}
