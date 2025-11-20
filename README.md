# Anima Locus MCU Firmware

**AGPLv3 Licensed** | STM32U585 Microcontroller Firmware

Deterministic sensor scanning, signal processing, and Linux communication for Anima Locus.

---

## Overview

This repository contains firmware for the **STM32U585** microcontroller on the Arduino UNO Q board. The MCU handles:

- **Deterministic sensor scanning** (GPIO/INT, I2C, UART)
- **Compact tinyML inference** (CMSIS-NN, TensorFlow Lite Micro)
- **Real-time envelopes/LFOs**
- **Link protocol** to Linux application processor

### Architecture Philosophy

**The MCU does what the MCU does best:**
- ISR-grade interrupt handling
- Low-jitter sensor polling at fixed rates
- Lightweight signal processing
- DMA-driven bulk transfers
- Compact on-device inference

**Linux handles everything else:**
- Audio engines and effects
- UI rendering
- Heavy ML models
- Network communication

---

## Sensor Responsibilities

### Polling Rates

| Sensor Type | Interface | Rate | Handler |
|-------------|-----------|------|---------|
| Environmental (BME688, SCD40, VEML7700) | I2C | 1-10 Hz | Slow scan timer |
| IMU (if present) | I2C/SPI | 100-200 Hz | Fast scan timer |
| mmWave radar | UART | Frame-driven | UART RX ISR |
| MGC3130 E-field | I2C + INT | Event-driven | GPIO EXTI |
| VL53L5CX ToF | I2C + INT | Event-driven | GPIO EXTI |
| Mic arrays | USB | Linux-side | N/A |

### DMA Usage

All bulk transfers use DMA to minimize ISR execution time:
- UART radar frames
- I2C multi-byte reads (chained DMA)
- ADC sampling (if analog inputs added)

---

## TinyML Models

### Inference Slots

The firmware reserves space for **up to 4 small models**:

1. **Gesture classifier** - Recognize conductor patterns (swipe, hold, tap)
2. **Environmental feature extractor** - Compress sensor readings to compact vectors
3. **Anomaly detector** - Flag unexpected sensor behavior
4. **Reserved** - Future use

### Constraints

- **Model size:** < 256 KB each
- **RAM budget:** < 64 KB inference scratch
- **Latency:** < 20 ms per inference
- **Frameworks:** CMSIS-NN (preferred), TFLite Micro (fallback)

Models **must not run in ISR context**—scheduled in main loop or dedicated task.

### Elemental Bus (MCU-generated values)
The MCU should produce an elemental bus when sensor fusion reduces environment and gesture frames into expressive control primitives. The elemental bus is sent as a compact message type (`0x20`):

Payload (example):
```
ELEM: [earth: u8, air: u8, water: u8, fire: u8]
```

Each value is a normalized 8-bit signed value representing the range [-127..127] to save bandwidth. Linux decodes these to floats and applies engine-specific scaling.

---

## Link Protocol

### MCU → Linux

Compact binary frames over UART or USB CDC:

```
[SYNC:2][TYPE:1][LEN:2][PAYLOAD:N][CRC16:2]
```

**Message Types:**
- `0x01` - Sensor snapshot (all environmental readings)
- `0x02` - Gesture event (classifier output)
- `0x03` - Radar frame (position/velocity)
- `0x04` - E-field/ToF event
- `0x10` - Inference result (model ID + output vector)
- `0x20` - Elemental bus (Earth, Air, Water, Fire) — normalized 8-bit values per element in a compact payload
- `0xF0` - Heartbeat / keepalive
- `0xFF` - Error / diagnostic

### Linux → MCU

Configuration and control commands:

- Enable/disable sensors
- Adjust polling rates
- Load inference models
- Query status

See [docs/link-protocol.md](./docs/link-protocol.md) for full spec.

---

## Build System

### Prerequisites

- **Toolchain:** ARM GCC 12+ or STM32CubeIDE
- **SDK:** STM32CubeU5 HAL
- **Build:** CMake 3.22+ or STM32CubeMX generated Makefile
- **Flash:** ST-Link, DFU, or SWD debugger

### Quick Build

```bash
mkdir build && cd build
cmake ..
make -j$(nproc)
make flash
```

### Docker Build (Reproducible)

```bash
docker build -t anima-locus-mcu .
docker run --rm -v $(pwd):/workspace anima-locus-mcu
```

---

## Directory Structure

```
mcu-stm32/
├── Core/
│   ├── Inc/              # HAL headers, app headers
│   └── Src/              # main.c, interrupts, peripherals
├── Drivers/
│   ├── STM32U5xx_HAL_Driver/
│   └── CMSIS/
├── Sensors/              # Sensor drivers
│   ├── bme688/
│   ├── scd40/
│   ├── vl53l5cx/
│   ├── mgc3130/
│   └── mmwave/
├── ML/                   # TinyML models and inference
│   ├── models/           # .tflite or CMSIS-NN weights
│   ├── inference/        # Runtime wrappers
│   └── tests/            # Model validation
├── Link/                 # Linux communication protocol
│   ├── protocol.c/h
│   └── framing.c/h
├── Tests/                # Unit tests (on-device + host)
└── CMakeLists.txt
```

---

## Testing

### Unit Tests

Firmware includes on-device unit tests:

```bash
make test-flash
make test-run  # Opens serial monitor for test output
```

### CI Pipeline

GitHub Actions runs:
- Static analysis (cppcheck, clang-tidy)
- Build for multiple configs (Debug, Release, MinSize)
- Unit test execution (QEMU or hardware-in-loop)

---

## Debugging

### Serial Debug Output

UART1 (separate from sensor UART) provides debug logging:

```c
DEBUG_LOG("Sensor BME688: T=%d.%02d°C\n", temp/100, temp%100);
```

Enable via `DEBUG_UART_ENABLED` in `Core/Inc/config.h`.

### SWD Debugging

STM32CubeIDE and OpenOCD supported. See [docs/debugging.md](./docs/debugging.md).

---

## Performance Targets

| Metric | Target | Measured |
|--------|--------|----------|
| ISR execution | < 10 µs | TBD |
| I2C transaction | < 5 ms | TBD |
| UART frame latency | < 2 ms | TBD |
| Inference latency | < 20 ms | TBD |
| Power (active) | < 200 mW | TBD |

---

## Licensing

This firmware is licensed under **GNU Affero General Public License v3.0** (AGPLv3).

See [LICENSE](./LICENSE) for full text.

### Third-Party Components

- **STM32CubeU5 HAL:** BSD-3-Clause (ST Microelectronics)
- **CMSIS:** Apache-2.0 (ARM)
- **TensorFlow Lite Micro:** Apache-2.0 (Google)
- **Sensor drivers:** Mix of vendor licenses (see individual driver READMEs)

All third-party components are compatible with AGPLv3.

---

## Contributing

See [CONTRIBUTING.md](./CONTRIBUTING.md) for:

- Coding standards (MISRA-C compliance goals)
- ISR safety rules
- DMA usage patterns
- Test requirements
- PR process

---

## Safety & Real-Time Constraints

### ISR Rules

1. **Keep ISRs minimal** - Set flags, trigger DMA, defer work
2. **Never block** - No polling, no delays, no printf
3. **Use DMA** - For all bulk transfers
4. **Atomic operations** - For shared state between ISR and main loop

### Watchdog

System watchdog enabled (IWDG) with 1-second timeout. Main loop must kick watchdog at least every 500 ms.

---

## Related Repositories

- [hw/](../hw/) - Hardware schematics and PCB
- [engine-ui/](../engine-ui/) - Linux audio engine (link protocol consumer)
- [docs-site/](../docs-site/) - Full system documentation

---

## Links

- **STM32U585 Reference:** https://www.st.com/en/microcontrollers-microprocessors/stm32u585ai.html
- **CMSIS-NN:** https://github.com/ARM-software/CMSIS-NN
- **TFLite Micro:** https://www.tensorflow.org/lite/microcontrollers

---

*Part of the [Anima Locus](../) project and [The Authentic Rebellion Framework](https://rebellion.musubiaccord.org) ecosystem.*
