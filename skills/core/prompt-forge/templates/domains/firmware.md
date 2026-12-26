# Domain Overlay — Firmware

## Targeted Alignment Questions (Use Only What Is Missing)
1. Exact target MCU/board, framework (ESP-IDF, Arduino, Zephyr, Klipper, MicroPython, Rust), and locked pinout/bus/voltage map?
2. Timing, concurrency, and power constraints (real-time deadlines, ISR budgets, sleep/battery limits)?
3. Fault & recovery expectations (sensor disconnect, comms drop, brownout, watchdog) and bench-test verification method?

## Domain Guardrails & Precision Levers
- Lock MCU model, logic voltage (`3.3V` vs `5V`), exact GPIO/bus pins, pull-up/strapping pin rules, and clock/baud rates upfront.
- Mandate **non-blocking execution** (state timers / RTOS tasks — no blocking `delay()` in active loops) and **predictable memory usage** (avoid unbounded dynamic heap allocation in hot loops).
- Specify control flow as an explicit **Finite State Machine (FSM)** (`INIT -> IDLE -> ACTIVE -> FAULT -> RECOVERY`) with clear transitions, timeouts, and safe-output defaults on fault.
- Require explicit peripheral error handling, watchdog feeding rules, and ISR-safe boundaries.

## Verification & Regression Oracle
- Clean firmware build (`0` warnings on critical paths), RAM/flash footprint check, state-transition trace review, hardware-in-loop / serial-log bench criteria.

## Traps Blocked
- Blocking loops starving comms/watchdogs, floating/conflicting strapping pins, silent I2C/SPI hangs, heap fragmentation crashes, unsafe actuator states on boot/fault.
