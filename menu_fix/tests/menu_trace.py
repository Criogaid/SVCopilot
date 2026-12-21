"""Decode an opt-in menu trace read from g_sv_menu_fix_diag on x64."""

import struct
import time
from collections.abc import Callable, Iterator
from typing import NamedTuple

HEADER = struct.Struct("<IIIIQ")
EVENT = struct.Struct("<QQ5Ii32s16s11B5x")
PREFIX_SIZE = struct.calcsize("<IIQQQQQ")


class TraceHeader(NamedTuple):
    version: int
    size: int
    capacity: int
    enabled: int
    epoch: int


class MenuEvent(NamedTuple):
    sequence: int
    window: int
    parent: int
    ms: int
    message_ms: int
    created_ms: int
    focused_ms: int
    detail: int
    result: int
    stack_bytes: bytes
    name_bytes: bytes
    juce_down: int
    physical_down: int
    was_down: int
    over: int
    visible: int
    dismissed: int
    modal: int
    lost_focus: int
    foreground: int
    highlighted: int
    sources: int

    @property
    def callers(self) -> tuple[int, ...]:
        frames: tuple[int, ...] = struct.unpack("<8I", self.stack_bytes)
        return tuple(pc for pc in frames if pc)

    @property
    def name(self) -> str:
        return self.name_bytes.rstrip(b"\0").decode("ascii")


def read_trace(read: Callable[[int, int], bytes], diag: int) -> list[MenuEvent]:
    """Take one coherent snapshot. Never retry by stopping the UI thread."""
    addr = diag + PREFIX_SIZE
    for _ in range(20):
        header = read(addr, HEADER.size)
        version, size, capacity, enabled, epoch = TraceHeader._make(HEADER.unpack(header))
        if version != 1 or size != EVENT.size or not 0 < capacity <= 4096:
            raise ValueError(f"Unsupported menu trace layout: {version=}, {size=}, {capacity=}")
        if not enabled:
            raise ValueError("Menu trace is disabled. Start the dedicated host with --manual.")
        if not epoch & 1:
            total = epoch // 2
            data = read(addr + HEADER.size, min(total, capacity) * size) if total else b""
            if read(addr, HEADER.size) == header:
                events: list[MenuEvent] = []
                for i in range(max(0, total - capacity), total):
                    row = EVENT.unpack_from(data, (i % capacity) * size)
                    events.append(MenuEvent._make((i + 1, *row)))
                return events
        time.sleep(0.001)
    raise RuntimeError("Menu trace changed during every read. Retry after the menu settles.")


def format_trace(events: list[MenuEvent]) -> Iterator[str]:
    """Use local menu numbers and relative millisecond timestamps."""
    if not events:
        return
    windows = {0: 0}
    start = events[0].ms
    if events[0].sequence > 1:
        yield f"Overwritten events: {events[0].sequence - 1}"
    yield "seq +ms menu event msgAge age focusAge buttons(J/P/was) over/highlight visible/closed fg loss sources result detail callers"
    for e in events:
        if e.name == "open" or e.window not in windows:
            windows[e.window] = e.sequence
        menu = str(windows[e.window])
        if e.parent:
            menu += f"/{windows.get(e.parent, '?')}"
        state = ""
        if e.window:
            result = ("-", "active", str(e.result))[e.modal]
            state = (f" {(e.ms - e.created_ms) & 0xffffffff} {(e.ms - e.focused_ms) & 0xffffffff}"
                     f" {e.juce_down}{e.physical_down}{e.was_down} {e.over}{e.highlighted}"
                     f" {e.visible}{e.dismissed} {e.foreground} {e.lost_focus} {e.sources} {result}")
        stack = " ".join(f"{pc:x}" for pc in e.callers)
        # Win32 message time and the JUCE clock can differ by a system clock tick.
        msg_age = ((e.ms - e.message_ms + 0x80000000) & 0xffffffff) - 0x80000000
        yield (f"{e.sequence} +{(e.ms - start) & 0xffffffff} {menu} {e.name}"
               f" {msg_age}{state} {e.detail:#x} {stack}").rstrip()
