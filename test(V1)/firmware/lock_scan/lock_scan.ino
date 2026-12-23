// ShareBox26 锁控板通道扫描程序。
// 只发送查询指令，不发送任何开锁指令。
// 板地址 0。串口 9600 8N1。协议只能读到打开或关闭，没有“是否插锁”这一项。
// 本板此前未接锁的通道回报为打开；接了反馈且锁关着的通道回报为关闭。

#include <Arduino.h>

static const int PIN_RS485_TX = 17;
static const int PIN_RS485_RX = 18;
static const int PIN_RS485_DIR = 21;

static const uint8_t BOARD_ADDR = 0x00;
static const uint32_t LOCK_BAUD = 9600;
static const uint32_t REPLY_TIMEOUT_MS = 500;
static const uint32_t QUERY_GAP_MS = 300;
static const uint32_t LOOP_GAP_MS = 2000;
static const uint8_t MAX_CHANNELS = 32;

static const uint8_t CMD_QUERY_ONE = 0x83;
static const uint8_t CMD_QUERY_ALL = 0x84;

HardwareSerial LockSerial(1);

static uint8_t xorChecksum(const uint8_t *data, size_t length) {
  uint8_t value = 0;
  for (size_t i = 0; i < length; i++) {
    value ^= data[i];
  }
  return value;
}

static void printHex(const uint8_t *data, size_t length) {
  for (size_t i = 0; i < length; i++) {
    if (data[i] < 16) {
      Serial.print('0');
    }
    Serial.print(data[i], HEX);
    if (i + 1 < length) {
      Serial.print(' ');
    }
  }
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

static bool readFrame(uint8_t *frame, size_t *length) {
  uint32_t start = millis();
  uint8_t window[4] = {0, 0, 0, 0};
  size_t filled = 0;

  while (millis() - start < REPLY_TIMEOUT_MS) {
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
      if (!readExact(frame + 4, 1, REPLY_TIMEOUT_MS)) {
        return false;
      }
      uint8_t frameLength = frame[4];
      if (frameLength < 8 || frameLength > 64) {
        Serial.print("帧长度异常: ");
        Serial.println(frameLength);
        return false;
      }
      if (!readExact(frame + 5, frameLength - 5, REPLY_TIMEOUT_MS)) {
        return false;
      }
      *length = frameLength;
      return true;
    }
  }
  return false;
}

static bool frameValid(const uint8_t *frame, size_t length, uint8_t command) {
  if (length < 8) {
    return false;
  }
  if (frame[0] != 0x57 || frame[1] != 0x4B || frame[2] != 0x4C || frame[3] != 0x59) {
    return false;
  }
  if (frame[4] != length) {
    return false;
  }
  if (frame[5] != BOARD_ADDR) {
    Serial.print("板地址不符，收到 ");
    Serial.println(frame[5]);
    return false;
  }
  if (frame[6] != command) {
    Serial.print("指令字不符，收到 0x");
    Serial.println(frame[6], HEX);
    return false;
  }
  uint8_t expect = xorChecksum(frame, length - 1);
  if (frame[length - 1] != expect) {
    Serial.print("校验失败，收到 0x");
    Serial.print(frame[length - 1], HEX);
    Serial.print("，计算值 0x");
    Serial.println(expect, HEX);
    return false;
  }
  return true;
}

static const char *lockStateText(uint8_t state) {
  if (state == 0x00) {
    return "打开";
  }
  if (state == 0x01) {
    return "关闭";
  }
  if (state == 0xFF) {
    return "越界";
  }
  return "未知";
}

static bool queryOne(uint8_t channel, uint8_t *lockState) {
  uint8_t request[9] = {0x57, 0x4B, 0x4C, 0x59, 0x09, BOARD_ADDR, CMD_QUERY_ONE, channel, 0x00};
  uint8_t reply[16];
  size_t replyLength = 0;

  sendFrame(request, sizeof(request));
  if (!readFrame(reply, &replyLength)) {
    Serial.print("查询 ");
    Serial.print(channel);
    Serial.println(" 路：没有收到完整回复");
    return false;
  }
  if (!frameValid(reply, replyLength, CMD_QUERY_ONE) || replyLength != 11) {
    Serial.print("查询 ");
    Serial.print(channel);
    Serial.println(" 路：回复格式不对");
    return false;
  }
  if (reply[7] != 0x00 || reply[8] != channel) {
    Serial.print("查询 ");
    Serial.print(channel);
    Serial.print(" 路失败，执行状态 ");
    Serial.print(reply[7], HEX);
    Serial.print("，通道 ");
    Serial.println(reply[8]);
    return false;
  }
  *lockState = reply[9];
  return true;
}

static bool queryAll(uint8_t *states, uint8_t *channelCount) {
  uint8_t request[8] = {0x57, 0x4B, 0x4C, 0x59, 0x08, BOARD_ADDR, CMD_QUERY_ALL, 0x00};
  uint8_t reply[64];
  size_t replyLength = 0;

  sendFrame(request, sizeof(request));
  if (!readFrame(reply, &replyLength)) {
    Serial.println("查询全部锁：没有收到完整回复");
    return false;
  }
  if (!frameValid(reply, replyLength, CMD_QUERY_ALL) || replyLength < 10) {
    Serial.println("查询全部锁：回复格式不对");
    Serial.print("收到: ");
    printHex(reply, replyLength);
    Serial.println();
    return false;
  }
  if (reply[7] != 0x00) {
    Serial.println("查询全部锁：执行失败");
    return false;
  }

  *channelCount = reply[8];
  if (*channelCount == 0 || *channelCount > MAX_CHANNELS) {
    Serial.print("通道总数异常: ");
    Serial.println(*channelCount);
    return false;
  }
  if (replyLength != (size_t)(10 + *channelCount)) {
    Serial.println("查询全部锁：通道数量和帧长度不一致");
    return false;
  }

  for (uint8_t i = 0; i < *channelCount; i++) {
    states[i] = reply[9 + i];
  }
  return true;
}

static void printChannelList(const char *title, const uint8_t *channels, uint8_t count) {
  Serial.print(title);
  if (count == 0) {
    Serial.println("无");
    return;
  }
  for (uint8_t i = 0; i < count; i++) {
    if (i > 0) {
      Serial.print(", ");
    }
    Serial.print(channels[i]);
  }
  Serial.println();
}

static void scanOnce() {
  uint8_t states[MAX_CHANNELS];
  uint8_t channelCount = 0;
  if (!queryAll(states, &channelCount)) {
    Serial.println("结果: 查询未成功。先核对接线、板地址和 485A/485B");
    return;
  }

  uint8_t closed[MAX_CHANNELS];
  uint8_t opened[MAX_CHANNELS];
  uint8_t unknown[MAX_CHANNELS];
  uint8_t closedCount = 0;
  uint8_t openedCount = 0;
  uint8_t unknownCount = 0;
  bool mismatch = false;

  Serial.print("通道总数: ");
  Serial.println(channelCount);

  for (uint8_t i = 0; i < channelCount; i++) {
    uint8_t channel = i + 1;
    uint8_t oneState = 0xFF;
    delay(QUERY_GAP_MS);
    bool oneOk = queryOne(channel, &oneState);
    uint8_t state = states[i];

    Serial.print(channel);
    Serial.print(" 路: ");
    Serial.print(lockStateText(state));
    if (!oneOk) {
      Serial.println("  单路查询失败");
      unknown[unknownCount++] = channel;
      mismatch = true;
      continue;
    }
    if (oneState != state) {
      Serial.print("  单路查询为 ");
      Serial.println(lockStateText(oneState));
      mismatch = true;
      state = oneState;
    } else {
      Serial.println();
    }

    if (state == 0x01) {
      closed[closedCount++] = channel;
    } else if (state == 0x00) {
      opened[openedCount++] = channel;
    } else {
      unknown[unknownCount++] = channel;
    }
  }

  printChannelList("读到关闭的通道: ", closed, closedCount);
  printChannelList("读到打开的通道: ", opened, openedCount);
  if (unknownCount > 0) {
    printChannelList("状态不明的通道: ", unknown, unknownCount);
  }
  Serial.println("关闭表示这一路读到锁关着，反馈已接通。");
  Serial.println("打开可能是没接锁，也可能是锁开着，或反馈没接上。");
  if (mismatch) {
    Serial.println("结果: 全部查询和单路查询不完全一致，以上面单路结果为准。");
  } else {
    Serial.println("结果: 扫描完成，这个程序没有开锁。");
  }
}

void setup() {
  pinMode(PIN_RS485_DIR, OUTPUT);
  setReceiveMode();

  Serial.begin(115200);
  delay(500);
  Serial.println();
  Serial.println("ShareBox26 通道扫描程序已启动");
  Serial.println("这个程序不会开锁");
  Serial.println("串口: 9600 8N1");
  Serial.println("板地址: 0");
  Serial.println("请先把已接上的锁都关上，再看关闭的通道");

  LockSerial.begin(LOCK_BAUD, SERIAL_8N1, PIN_RS485_RX, PIN_RS485_TX);
}

void loop() {
  scanOnce();
  Serial.println();
  delay(LOOP_GAP_MS);
}
