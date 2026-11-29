#pragma once

// The ESP32 build shares state with the HTTPS server task, so it takes a
// FreeRTOS mutex. The ESP8266 Arduino core runs the sketch, the web server,
// and the WebSocket client on one thread, so the same calls are empty there.

#if defined(ESP8266)

struct Lock {
  int unused;
};

inline void lockCreate(Lock* lock) { lock->unused = 1; }

inline void lockTake(Lock*) {}

inline void lockGive(Lock*) {}

#else

#include <freertos/FreeRTOS.h>
#include <freertos/semphr.h>

struct Lock {
  SemaphoreHandle_t handle;
};

inline void lockCreate(Lock* lock) { lock->handle = xSemaphoreCreateMutex(); }

inline void lockTake(Lock* lock) {
  if (lock->handle) {
    xSemaphoreTake(lock->handle, portMAX_DELAY);
  }
}

inline void lockGive(Lock* lock) {
  if (lock->handle) {
    xSemaphoreGive(lock->handle);
  }
}

#endif
