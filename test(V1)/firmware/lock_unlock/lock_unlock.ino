// ShareBox26 开锁程序。
// 只允许打开 0 号板已经接锁的 16 路和 32 路。一次只执行一条命令，不发送全开或连开指令。
// 串口：9600 8N1。Wi-Fi 和设备凭据放在本地 config.h。

#include <Arduino.h>
#include <WiFi.h>
#include <WiFiClientSecure.h>
#include <HTTPClient.h>
#include <ArduinoJson.h>

#if __has_include("config.h")
#include "config.h"
#else
#include "config.example.h"
#endif

static const int PIN_RS485_TX = 17;
static const int PIN_RS485_RX = 18;
static const int PIN_RS485_DIR = 21;

static const uint8_t BOARD_ADDR = 0x00;
static const uint8_t ALLOWED_CHANNELS[] = {16, 32};
static const uint32_t LOCK_BAUD = 9600;
static const uint32_t QUERY_TIMEOUT_MS = 500;
static const uint32_t UNLOCK_TIMEOUT_MS = 800;
static const uint32_t COMMAND_GAP_MS = 400;
static const uint32_t POLL_GAP_MS = 500;

static const uint8_t CMD_UNLOCK_ONE = 0x82;
static const uint8_t CMD_QUERY_ONE = 0x83;

HardwareSerial LockSerial(1);

static String bootId;
static String lastCommandId;
static uint32_t lastPollAt = 0;
static bool serverLinked = false;
static WiFiClientSecure secureClient;
static bool secureReady = false;

static uint8_t xorChecksum(const uint8_t *data, size_t length) {
  uint8_t value = 0;
  for (size_t i = 0; i < length; i++) {
    value ^= data[i];
  }
  return value;
}

static void setReceiveMode() {
  digitalWrite(PIN_RS485_DIR, LOW);
}

static void setTransmitMode() {
  digitalWrite(PIN_RS485_DIR, HIGH);
}

static void sendFrame(uint8_t *frame, size_t length) {
  frame[length - 1] = xorChecksum(frame, length - 1);
  while (LockSerial.available() > 0) {
    LockSerial.read();
  }
  setTransmitMode();
  delayMicroseconds(50);
  LockSerial.write(frame, length);
  LockSerial.flush();
  delayMicroseconds(1200);
  setReceiveMode();
}

static bool readExact(uint8_t *data, size_t length, uint32_t timeoutMs) {
  size_t got = 0;
  uint32_t start = millis();
  while (got < length) {
    if (LockSerial.available() > 0) {
      data[got++] = (uint8_t)LockSerial.read();
      start = millis();
      continue;
    }
    if (millis() - start >= timeoutMs) {
      return false;
    }
    delay(1);
  }
  return true;
}

static bool readFrame(uint8_t *frame, size_t *length, uint32_t timeoutMs) {
  uint32_t start = millis();
  uint8_t window[4] = {0, 0, 0, 0};
  size_t filled = 0;

  while (millis() - start < timeoutMs) {
    if (LockSerial.available() <= 0) {
      delay(1);
      continue;
    }
    uint8_t value = (uint8_t)LockSerial.read();
    if (filled < 4) {
      window[filled++] = value;
    } else {
      window[0] = window[1];
      window[1] = window[2];
      window[2] = window[3];
      window[3] = value;
    }
    if (filled == 4 && window[0] == 0x57 && window[1] == 0x4B && window[2] == 0x4C && window[3] == 0x59) {
      frame[0] = window[0];
      frame[1] = window[1];
      frame[2] = window[2];
      frame[3] = window[3];
      if (!readExact(frame + 4, 1, timeoutMs)) {
        return false;
      }
      uint8_t frameLength = frame[4];
      if (frameLength < 8 || frameLength > 64) {
        return false;
      }
      if (!readExact(frame + 5, frameLength - 5, timeoutMs)) {
        return false;
      }
      *length = frameLength;
      return true;
    }
  }
  return false;
}

static bool frameValid(const uint8_t *frame, size_t length, uint8_t command) {
  if (length < 8 || frame[4] != length) {
    return false;
  }
  if (frame[0] != 0x57 || frame[1] != 0x4B || frame[2] != 0x4C || frame[3] != 0x59) {
    return false;
  }
  if (frame[5] != BOARD_ADDR || frame[6] != command) {
    return false;
  }
  return frame[length - 1] == xorChecksum(frame, length - 1);
}

static bool channelAllowed(int channel) {
  for (size_t i = 0; i < sizeof(ALLOWED_CHANNELS); i++) {
    if (ALLOWED_CHANNELS[i] == channel) {
      return true;
    }
  }
  return false;
}

static bool queryLock(uint8_t channel, uint8_t *lockState) {
  uint8_t request[9] = {0x57, 0x4B, 0x4C, 0x59, 0x09, BOARD_ADDR, CMD_QUERY_ONE, channel, 0x00};
  uint8_t reply[16];
  size_t replyLength = 0;
  sendFrame(request, sizeof(request));
  if (!readFrame(reply, &replyLength, QUERY_TIMEOUT_MS)) {
    return false;
  }
  if (!frameValid(reply, replyLength, CMD_QUERY_ONE) || replyLength != 11) {
    return false;
  }
  if (reply[7] != 0x00 || reply[8] != channel) {
    return false;
  }
  *lockState = reply[9];
  return true;
}

static bool unlockLock(uint8_t channel, uint8_t *execState, uint8_t *lockState) {
  uint8_t request[9] = {0x57, 0x4B, 0x4C, 0x59, 0x09, BOARD_ADDR, CMD_UNLOCK_ONE, channel, 0x00};
  uint8_t reply[16];
  size_t replyLength = 0;
  sendFrame(request, sizeof(request));
  if (!readFrame(reply, &replyLength, UNLOCK_TIMEOUT_MS)) {
    return false;
  }
  if (!frameValid(reply, replyLength, CMD_UNLOCK_ONE) || replyLength != 11) {
    return false;
  }
  if (reply[8] != channel) {
    return false;
  }
  *execState = reply[7];
  *lockState = reply[9];
  return true;
}

static bool configReady() {
  return strlen(WIFI_SSID) > 0 && strlen(WIFI_PASSWORD) > 0 && strlen(DEVICE_TOKEN) >= 24;
}

#ifndef DEVICE_TLS
#define DEVICE_TLS 0
#endif

static String deviceUrl(const char *endpoint) {
  String url = String(DEVICE_TLS ? "https://" : "http://") + DEVICE_HOST;
  const bool defaultPort = (DEVICE_TLS && DEVICE_PORT == 443) || (!DEVICE_TLS && DEVICE_PORT == 80);
  if (!defaultPort) {
    url += ":";
    url += String(DEVICE_PORT);
  }
  url += "/v1/devices/";
  url += DEVICE_ID;
  url += "/";
  url += endpoint;
  return url;
}

static bool postJson(const char *endpoint, const String &body, String *responseBody) {
  if (WiFi.status() != WL_CONNECTED) {
    return false;
  }
  HTTPClient http;
  http.setTimeout(8000);
  http.setConnectTimeout(8000);
  http.setReuse(true);
  bool begun = false;
  if (DEVICE_TLS) {
    if (!secureReady) {
      secureClient.setInsecure();
      secureClient.setHandshakeTimeout(8);
      secureReady = true;
    }
    begun = http.begin(secureClient, deviceUrl(endpoint));
  } else {
    begun = http.begin(deviceUrl(endpoint));
  }
  if (!begun) {
    return false;
  }
  http.addHeader("Content-Type", "application/json");
  http.addHeader("Authorization", String("Bearer ") + DEVICE_TOKEN);
  int status = http.POST(body);
  if (status != 200) {
    Serial.print("HTTP ");
    Serial.print(endpoint);
    Serial.print(" 失败: ");
    Serial.println(status);
    http.end();
    if (DEVICE_TLS) {
      secureClient.stop();
      secureReady = false;
    }
    return false;
  }
  *responseBody = http.getString();
  http.end();
  if (!serverLinked) {
    serverLinked = true;
    Serial.println("已连上网站服务，等待开锁命令");
  }
  return true;
}

static void reportResult(const String &commandId, int channel, const char *status, const char *doorState) {
  JsonDocument doc;
  doc["bootId"] = bootId;
  doc["id"] = commandId;
  doc["channel"] = channel;
  doc["status"] = status;
  doc["doorState"] = doorState;
  String body;
  serializeJson(doc, body);
  String response;
  if (postJson("results", body, &response)) {
    Serial.print("回执 ");
    Serial.print(status);
    Serial.print(" 门状态 ");
    Serial.println(doorState);
  }
}

static void executeUnlock(const String &commandId, uint8_t channel) {
  uint8_t execState = 0xFF;
  uint8_t lockState = 0xFF;
  Serial.print("收到开锁命令，打开 ");
  Serial.print(channel);
  Serial.println(" 路");

  if (!unlockLock(channel, &execState, &lockState)) {
    reportResult(commandId, channel, "io_error", "unknown");
    return;
  }
  if (execState == 0xFF) {
    reportResult(commandId, channel, "rejected", "unknown");
    return;
  }
  if (execState != 0x00) {
    reportResult(commandId, channel, "io_error", "unknown");
    return;
  }

  delay(COMMAND_GAP_MS);
  uint8_t queried = 0xFF;
  bool queriedOk = queryLock(channel, &queried);
  uint8_t finalState = queriedOk ? queried : lockState;

  if (finalState == 0x00) {
    reportResult(commandId, channel, "door_open_confirmed", "open");
  } else if (finalState == 0x01) {
    reportResult(commandId, channel, "controller_ack", "closed");
  } else {
    reportResult(commandId, channel, "controller_ack", "unknown");
  }
}

static void pollOnce() {
  JsonDocument request;
  request["bootId"] = bootId;
  String body;
  serializeJson(request, body);
  String response;
  if (!postJson("poll", body, &response)) {
    return;
  }

  JsonDocument doc;
  if (deserializeJson(doc, response)) {
    Serial.println("轮询回复不是有效 JSON");
    return;
  }
  if (doc["command"].isNull()) {
    return;
  }

  const char *commandId = doc["command"]["id"] | "";
  const char *action = doc["command"]["action"] | "";
  int channel = doc["command"]["channel"] | -1;
  int ttlMs = doc["command"]["ttlMs"] | 0;
  uint32_t receivedAt = millis();

  if (strlen(commandId) == 0 || strcmp(action, "unlock") != 0) {
    reportResult(commandId, channel, "rejected", "unknown");
    return;
  }
  if (!channelAllowed(channel)) {
    Serial.print("拒绝未接线通道 ");
    Serial.println(channel);
    reportResult(String(commandId), channel, "rejected", "unknown");
    return;
  }
  if (lastCommandId == commandId) {
    Serial.println("重复命令，不再开锁");
    return;
  }
  if (ttlMs <= 0 || millis() - receivedAt >= (uint32_t)ttlMs) {
    lastCommandId = commandId;
    reportResult(String(commandId), channel, "expired", "unknown");
    return;
  }

  lastCommandId = commandId;
  executeUnlock(lastCommandId, (uint8_t)channel);
}

static void connectWifi() {
  if (!configReady()) {
    return;
  }
  if (WiFi.status() == WL_CONNECTED) {
    return;
  }
  Serial.print("连接 Wi-Fi: ");
  Serial.println(WIFI_SSID);
  WiFi.mode(WIFI_STA);
  WiFi.begin(WIFI_SSID, WIFI_PASSWORD);
  uint32_t start = millis();
  while (WiFi.status() != WL_CONNECTED && millis() - start < 15000) {
    delay(250);
    Serial.print('.');
  }
  Serial.println();
  if (WiFi.status() == WL_CONNECTED) {
    Serial.print("Wi-Fi 已连接，IP ");
    Serial.println(WiFi.localIP());
    Serial.print("正在连接网站 ");
    Serial.print(DEVICE_TLS ? "https://" : "http://");
    Serial.print(DEVICE_HOST);
    if (!((DEVICE_TLS && DEVICE_PORT == 443) || (!DEVICE_TLS && DEVICE_PORT == 80))) {
      Serial.print(":");
      Serial.print(DEVICE_PORT);
    }
    Serial.println();
  } else {
    Serial.println("Wi-Fi 连接失败。ESP32 只能连 2.4GHz");
  }
}

void setup() {
  pinMode(PIN_RS485_DIR, OUTPUT);
  setReceiveMode();
  Serial.begin(115200);
  delay(400);
  LockSerial.begin(LOCK_BAUD, SERIAL_8N1, PIN_RS485_RX, PIN_RS485_TX);

  bootId = String("esp-") + String((uint32_t)esp_random(), HEX);
  Serial.println();
  Serial.println("ShareBox26 开锁程序已启动");
  Serial.println("只允许打开 0 号板 16 路和 32 路");
  Serial.println("上电和重启都不会自动开锁");

  if (!configReady()) {
    Serial.println("请先在 config.h 填写 WIFI_SSID、WIFI_PASSWORD 和 DEVICE_TOKEN");
    return;
  }
  connectWifi();
}

void loop() {
  if (!configReady()) {
    delay(1000);
    return;
  }
  if (WiFi.status() != WL_CONNECTED) {
    serverLinked = false;
    if (secureReady) {
      secureClient.stop();
      secureReady = false;
    }
    connectWifi();
    delay(1000);
    return;
  }
  if (millis() - lastPollAt >= POLL_GAP_MS) {
    lastPollAt = millis();
    pollOnce();
  }
}
