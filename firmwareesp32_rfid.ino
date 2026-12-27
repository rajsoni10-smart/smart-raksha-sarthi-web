#include <Arduino.h>
#include <WiFi.h>
#include <HTTPClient.h>
#include <SPI.h>
#include <MFRC522.h>

const char* WIFI_SSID      = "sonysign";
const char* WIFI_PASS      = "";
const char* API_URL        = "https://smart-raksha-sarthi.onrender.com/api/device/rfid-scan";
const char* DEVICE_API_KEY = "";

#define SS_PIN      5
#define RST_PIN     22
#define BUZZER_PIN  27

MFRC522 rfid(SS_PIN, RST_PIN);

String lastUid = "";
unsigned long lastSentAt = 0;
const unsigned long COOLDOWN_MS = 8000;

String readUidHex() {
  String uid = "";
  for (byte i = 0; i < rfid.uid.size; i++) {
    if (rfid.uid.uidByte[i] < 0x10) uid += "0";
    uid += String(rfid.uid.uidByte[i], HEX);
  }
  uid.toUpperCase();
  return uid;
}

void beep(int times, int ms = 130) {
  for (int i = 0; i < times; i++) {
    digitalWrite(BUZZER_PIN, HIGH);
    delay(ms);
    digitalWrite(BUZZER_PIN, LOW);
    if (i < times - 1) delay(90);
  }
}

void connectWiFi() {
  if (WiFi.status() == WL_CONNECTED) return;
  WiFi.mode(WIFI_STA);
  WiFi.begin(WIFI_SSID, WIFI_PASS);
  unsigned long start = millis();
  while (WiFi.status() != WL_CONNECTED && millis() - start < 15000) {
    delay(400);
  }
}

void sendScan(const String& uid, const String& eventName) {
  connectWiFi();
  if (WiFi.status() != WL_CONNECTED) {
    beep(3, 80);
    return;
  }

  HTTPClient http;
  http.begin(API_URL);
  http.setTimeout(12000);
  http.addHeader("Content-Type", "application/json");
  http.addHeader("X-Device-Key", DEVICE_API_KEY);

  String body = "{\"student_uid\":\"" + uid + "\",\"event\":\"" + eventName + "\"}";
  int code = http.POST(body);
  Serial.printf("Scan %s -> HTTP %d\n", uid.c_str(), code);
  http.end();

  if (code == 200) {
    beep(1, 180);
  } else {
    beep(2, 120);
  }
}

void setup() {
  Serial.begin(115200);
  pinMode(BUZZER_PIN, OUTPUT);
  digitalWrite(BUZZER_PIN, LOW);

  SPI.begin();
  rfid.PCD_Init();
  connectWiFi();
}

void loop() {
  if (!rfid.PICC_IsNewCardPresent() || !rfid.PICC_ReadCardSerial()) {
    delay(50);
    return;
  }

  String uid = readUidHex();
  unsigned long now = millis();
  if (uid == lastUid && (now - lastSentAt) < COOLDOWN_MS) {
    rfid.PICC_HaltA();
    rfid.PCD_StopCrypto1();
    return;
  }

  lastUid = uid;
  lastSentAt = now;
  sendScan(uid, "BOARDED");

  rfid.PICC_HaltA();
  rfid.PCD_StopCrypto1();
}