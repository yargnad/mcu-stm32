# Contributing to Anima Locus MCU Firmware

See the main [Contributing Guide](../CONTRIBUTING.md) for general guidelines.

---

## Firmware-Specific Requirements

**License:** AGPLv3 (network copyleft - modifications must be shared)

### Code Style

- **Language:** C11 standard
- **Indentation:** 4 spaces (no tabs)
- **Line Length:** 80 characters
- **Brace Style:** K&R (opening brace on same line)

```c
// Good
if (condition) {
    do_something();
} else {
    do_other_thing();
}

// Bad
if (condition)
{
    do_something();
}
```

### Naming Conventions

- **Functions:** `snake_case` (`sensor_mgc3130_read()`)
- **Types:** `PascalCase` (`SensorData`, `LinkMessage`)
- **Macros/Constants:** `UPPER_SNAKE_CASE` (`MAX_BUFFER_SIZE`)
- **Global variables:** `g_` prefix (`g_sensor_state`)
- **Static variables:** `s_` prefix (`s_last_reading`)

### ISR Safety Rules

**Critical:** ISRs must be minimal and deterministic.

```c
// Good: Set flag, defer work
void EXTI_IRQHandler(void) {
    if (EXTI->PR & EXTI_LINE_5) {
        g_sensor_flag = true;
        EXTI->PR = EXTI_LINE_5;  // Clear pending
    }
}

// Bad: Blocking I2C read in ISR
void EXTI_IRQHandler(void) {
    uint8_t data = i2c_blocking_read();  // NO!
}
```

**Rules:**
1. No `printf`, `HAL_Delay`, or blocking calls
2. No floating-point math (use fixed-point)
3. Set flags, trigger DMA, return immediately
4. Use `volatile` for shared variables
5. Atomic operations for multi-byte state

### DMA Usage

All bulk transfers use DMA:

```c
// UART RX with DMA + circular buffer
HAL_UART_Receive_DMA(&huart1, rx_buffer, RX_BUFFER_SIZE);

// DMA complete callback
void HAL_UART_RxCpltCallback(UART_HandleTypeDef *huart) {
    if (huart == &huart1) {
        link_parse_frame(rx_buffer, RX_BUFFER_SIZE);
    }
}
```

### Testing

#### Unit Tests

```c
// tests/test_link_protocol.c
void test_frame_encode(void) {
    uint8_t buffer[128];
    LinkMessage msg = {
        .type = MSG_SENSOR_SNAPSHOT,
        .payload_len = 16,
        .payload = { /* ... */ }
    };
    
    size_t len = link_encode_frame(&msg, buffer, sizeof(buffer));
    assert(len > 0);
    assert(buffer[0] == SYNC_BYTE_1);
    assert(buffer[1] == SYNC_BYTE_2);
}
```

Run tests:
```bash
make test-flash    # Flash test binary
make test-run      # Monitor serial output
```

#### Integration Tests

Test full sensor → link protocol → Linux pipeline:

```bash
# On device
make flash-test-sensors

# On Linux
python3 tests/integration/test_link.py
```

### Performance Requirements

| Metric | Target | Verification |
|--------|--------|--------------|
| ISR execution | < 10 µs | Oscilloscope GPIO toggle |
| I2C transaction | < 5 ms | HAL_GetTick() delta |
| UART latency | < 2 ms | Loopback test |
| Inference | < 20 ms | Timer measurement |

### Pull Request Checklist

- [ ] Code follows style guidelines (run `clang-format`)
- [ ] No compiler warnings (`-Wall -Wextra`)
- [ ] Static analysis clean (cppcheck, clang-tidy)
- [ ] Unit tests pass
- [ ] Performance requirements met
- [ ] Documentation updated (comments, README)
- [ ] DCO sign-off (`git commit -s`)

### Commit Message Format

```
[mcu] Add MGC3130 E-field sensor driver

Implements I2C communication with Microchip MGC3130 gesture
controller. Supports interrupt-driven data ready and polling modes.

- Add sensor_mgc3130.c/h driver
- Configure I2C2 peripheral (400 kHz)
- Add interrupt handler for EXTI line 7
- Update link protocol to include E-field data

Tested on STM32U585 dev board with MGC3130 breakout.

Fixes #42

Signed-off-by: Your Name <your.email@example.com>
```

### Debugging Tips

**UART Debug Logs:**
```c
#ifdef DEBUG_UART_ENABLED
    DEBUG_LOG("Sensor read: T=%d.%02d°C\n", temp/100, temp%100);
#endif
```

**SWD Debugging:**
```bash
# OpenOCD + GDB
openocd -f interface/stlink.cfg -f target/stm32u5x.cfg
arm-none-eabi-gdb build/firmware.elf
(gdb) target remote :3333
(gdb) load
(gdb) break main
(gdb) continue
```

---

## DCO Sign-Off

All commits must include:

```
Signed-off-by: Your Name <your.email@example.com>
```

Use `git commit -s` to add automatically.

---

## Questions?

Open a GitHub Discussion or see [main Contributing Guide](../CONTRIBUTING.md).

---

*Firmware licensed under AGPLv3. See [LICENSE](./LICENSE).*
