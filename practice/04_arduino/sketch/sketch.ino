// Arduino Uno R3. Пакет из восьми чтений A0 раз в 200 мс.
constexpr uint8_t lampPin = 9;
constexpr uint8_t soundPin = 8;
constexpr uint8_t batchSize = 8;
constexpr uint32_t periodMs = 200;
uint32_t previousMs;

void setup() {
  pinMode(lampPin, OUTPUT);
  pinMode(soundPin, OUTPUT);
  digitalWrite(lampPin, LOW);
  digitalWrite(soundPin, LOW);
  Serial.begin(9600);
  Serial.println("time_ms,raw,voltage,sensor_ok,alarm");
  previousMs = millis();
}

uint16_t readSensor() {
  uint16_t total = 0;  // 8 * 1023 = 8184
  for (uint8_t k = 0; k < batchSize; ++k) {
    total += analogRead(A0);
  }
  return (total + batchSize / 2) / batchSize;
}

void loop() {
  const uint32_t now = millis();
  if (uint32_t(now - previousMs) < periodMs) return;
  previousMs = now;

  const uint16_t raw = readSensor();
  const bool valid = raw >= 6 && raw <= 1017;
  // Сравниваем с 3 В до округления для вывода в CSV.
  const bool active = valid && 5U * raw > 3U * 1023;
  digitalWrite(lampPin, active ? HIGH : LOW);
  if (active) {
    tone(soundPin, 1000);
  } else {
    noTone(soundPin);
  }

  Serial.print(now);
  Serial.print(',');
  Serial.print(raw);
  Serial.print(',');
  Serial.print(5.0 * raw / 1023.0, 3);
  Serial.print(',');
  Serial.print(int(valid));
  Serial.print(',');
  Serial.println(int(active));
}
