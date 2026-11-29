#include "storage.h"

#include <cstdlib>

#include <LittleFS.h>

#include "lock.h"

namespace {

Lock mutex = {};
bool ready = false;

}  // namespace

bool storageBegin() {
  lockCreate(&mutex);
#if defined(ESP8266)
  // Format on first boot, matching the ESP32 mount. The filesystem region
  // comes from the linker script (eagle.flash.4m1m.ld on the D1 mini).
  LittleFSConfig config(true);
  LittleFS.setConfig(config);
  ready = LittleFS.begin();
#else
  ready = LittleFS.begin(true, "/littlefs", 10, "spiffs");
#endif
  return ready;
}

bool storageReady() { return ready; }

void storageLock() { lockTake(&mutex); }

void storageUnlock() { lockGive(&mutex); }

bool storageExists(const char* path) {
  if (!ready) {
    return false;
  }
  storageLock();
  const bool exists = LittleFS.exists(path);
  storageUnlock();
  return exists;
}

bool storageRead(const char* path, uint8_t** data, size_t* size) {
  *data = nullptr;
  *size = 0;
  if (!ready) {
    return false;
  }

  storageLock();
  File file = LittleFS.open(path, "r");
  if (!file) {
    storageUnlock();
    return false;
  }
  const size_t length = file.size();
  if (length == 0 || length > 8192) {
    file.close();
    storageUnlock();
    return false;
  }
  uint8_t* buffer = static_cast<uint8_t*>(malloc(length + 1));
  if (!buffer) {
    file.close();
    storageUnlock();
    return false;
  }
  const size_t read = file.read(buffer, length);
  file.close();
  storageUnlock();
  if (read != length) {
    free(buffer);
    return false;
  }
  buffer[length] = 0;
  *data = buffer;
  *size = length + 1;
  return true;
}

bool storageWrite(const char* path, const uint8_t* data, size_t size) {
  if (!ready) {
    return false;
  }
  storageLock();
  File file = LittleFS.open(path, "w");
  if (!file) {
    storageUnlock();
    return false;
  }
  const size_t written = file.write(data, size);
  file.close();
  storageUnlock();
  return written == size;
}
