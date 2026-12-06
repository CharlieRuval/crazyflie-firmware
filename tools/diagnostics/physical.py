"""Bench diagnostics using only the cflib radio transport, without Commander."""

import json
import math
from importlib.metadata import version
from pathlib import Path
import secrets
import signal
import statistics
import struct
import sys
import time

# Readable log variables in order of priority. One block holds at most six.
SIGNALS = (
    "pm.vbat", "liteDiag.observation", "kalman.varPX", "acc.z", "gyro.z",
    "stateEstimate.yaw",
)
RESOURCES = (
    "liteRes.heapFree", "liteRes.heapMin", "liteRes.stabStack",
    "liteRes.ekfStack", "liteRes.idleUs", "liteRes.clockUs",
)
FORMATS = {1: "B", 2: "H", 3: "I", 4: "b", 5: "h", 6: "i", 7: "f"}
# Include only firmware identification, link echo, parameter reads and our log block.
COMMANDS = {
    (15, 0): {None}, (13, 1): {0, 1, 2}, (2, 0): {2, 3}, (2, 1): {None},
    (5, 0): {2, 3}, (5, 1): {6, 3, 2}, (9, 0): {12},
}


class Diagnostics:
    def __init__(self, link, packet_factory):
        self.link = link
        self.packet_factory = packet_factory

    def request(self, port, channel, payload, prefix, timeout=0.25):
        allowed = COMMANDS.get((port, channel), ())
        command = None if (port, channel) in ((15, 0), (2, 1)) else payload[0]
        if command not in allowed:
            raise ValueError("Operación CRTP fuera del diagnóstico")
        packet = self.packet_factory()
        packet.set_header(port, channel)
        packet.data = payload
        if not self.link.send_packet(packet):
            raise OSError("No se pudo encolar la consulta CRTP")
        deadline = time.monotonic() + timeout
        while (remaining := deadline - time.monotonic()) > 0:
            response = self.link.receive_packet(remaining)
            if response is not None and (response.port, response.channel) == (port, channel):
                data = bytes(response.data)
                if data.startswith(prefix):
                    return data
        return None

    def identify(self):
        def read(command):
            prefix = bytes([command])
            response = self.request(13, 1, prefix, prefix)
            return response[1:] if response else b""

        protocol = read(0)
        return {
            "protocol": int.from_bytes(protocol, "little") if len(protocol) == 4 else None,
            "firmware": read(1).partition(b"\0")[0].decode("ascii", "replace") or None,
            "device": read(2).partition(b"\0")[0].decode("ascii", "replace") or None,
        }

    def measure_echo(self, count=30):
        rtt = []
        nonce = secrets.token_bytes(4)
        for index in range(count):
            payload = nonce + struct.pack("<H", index)
            start = time.monotonic_ns()
            if self.request(15, 0, payload, payload) == payload:
                rtt.append((time.monotonic_ns() - start) / 1e6)
            time.sleep(0.02)
        ordered = sorted(rtt)
        return {
            "sent": count, "received": len(rtt), "missing": count - len(rtt),
            "rtt_ms": rtt,
            "median_ms": statistics.median(rtt) if rtt else None,
            "p95_ms": ordered[math.ceil(0.95 * len(rtt)) - 1] if rtt else None,
            "stdev_ms": statistics.pstdev(rtt) if rtt else None,
        }

    def toc_entries(self, port):
        info = self.request(port, 0, b"\x03", b"\x03")
        if not info or len(info) < 3:
            return
        count = int.from_bytes(info[1:3], "little")
        deadline = time.monotonic() + 10
        for index in range(count):
            if time.monotonic() >= deadline:
                return
            key = struct.pack("<BH", 2, index)
            item = self.request(port, 0, key, key, timeout=0.08)
            if item is None or len(item) < 7:
                continue
            fields = item[4:].split(b"\0")
            if len(fields) >= 3:
                yield b".".join(fields[:2]).decode("ascii", "replace"), index, item[3]

    def read_byte_parameter(self, name, kind):
        for entry, index, entry_kind in self.toc_entries(2):
            if entry == name and (entry_kind & 0x0F) == kind:
                key = struct.pack("<H", index)
                reply = self.request(2, 1, key, key + b"\0")
                return reply[3] if reply and len(reply) == 4 else None
        return None

    def read_stm32_uid(self):
        """Read the three documented, read-only application UID words."""
        names = ("cpu.id0", "cpu.id1", "cpu.id2")
        entries = {}
        for name, index, kind in self.toc_entries(2):
            if name in names:
                if name in entries or kind & 0x4F != 0x4A:
                    return None
                entries[name] = index
        if entries.keys() != set(names) or len(set(entries.values())) != len(names):
            return None
        words = []
        for name in names:
            key = struct.pack("<H", entries[name])
            reply = self.request(2, 1, key, key + b"\0")
            if reply is None or len(reply) != 7:
                return None
            words.append(reply[3:])
        uid = b"".join(words)
        return uid if uid not in (bytes(12), b"\xff" * 12) else None

    def read_estimator(self):
        return self.read_byte_parameter("stabilizer.estimator", 0x08)

    def read_supervisor(self):
        reply = self.request(9, 0, b"\x0c", b"\x8c")
        return int.from_bytes(reply[1:], "little") if reply and len(reply) == 3 else None

    def find_signals(self):
        found = {}
        for name, index, kind in self.toc_entries(5):
            if name in SIGNALS + RESOURCES and kind in FORMATS:
                found[name] = (index, kind)
                if len(found) == len(SIGNALS + RESOURCES):
                    break
        return found

    def telemetry(self, report, available, names, duration=5, period_ms=100):
        signals = {name: available[name] for name in names if name in available}
        report.update(variables=list(signals), unavailable=sorted(set(names) - signals.keys()))
        if not signals:
            report.update(status="not_run", reason="No se encontraron variables en la tabla de log")
            return
        block = secrets.randbelow(256)
        settings = b"".join(struct.pack("<BH", typ, index) for index, typ in signals.values())
        create = bytes([6, block])
        reply = self.request(5, 1, create + settings, create)
        if not reply or reply[2:] != b"\0":
            report.update(status="failed", reason="No se confirmó la creación del bloque de log",
                          block_id=block, create_reply=reply.hex() if reply else None)
            return
        try:
            self.collect(report, block, signals, duration, period_ms)
        finally:
            delete = bytes([2, block])
            reply = self.request(5, 1, delete, delete)
            report["log_block_deleted"] = bool(reply and reply[2:] == b"\0")

    def collect(self, report, block, signals, duration, period_ms):
        start = bytes([3, block])
        reply = self.request(5, 1, start + bytes([period_ms // 10]), start)
        if not reply or reply[2:] != b"\0":
            report.update(status="failed", reason="No se confirmó el inicio del bloque de log")
            return
        fmt = struct.Struct("<" + "".join(FORMATS[typ] for _, typ in signals.values()))
        started = time.monotonic()
        samples = []
        while (remaining := started + duration - time.monotonic()) > 0:
            packet = self.link.receive_packet(remaining)
            if packet is None or (packet.port, packet.channel) != (5, 2):
                continue
            data = bytes(packet.data)
            if len(data) == 4 + fmt.size and data[0] == block:
                values = [value if math.isfinite(value) else None for value in fmt.unpack_from(data, 4)]
                samples.append({
                    "host_elapsed_ms": (time.monotonic() - started) * 1000,
                    "firmware_tick_ms": int.from_bytes(data[1:4], "little"),
                    "values": dict(zip(signals, values)),
                })
        report.update(status="passed" if samples else "failed", period_ms=period_ms,
                      duration_s=duration, samples=samples, effective_hz=len(samples) / duration)


def interrupted(signum, frame):
    raise TimeoutError("El diagnóstico fue interrumpido")


def main(uri, destination):
    report = {
        "status": "failed", "conditions": {"uri": uri, "propellers_removed_confirmed": True},
        "link_errors": [],
        "dynamic_resources": {
            name: "unavailable_without_confirmed_instrumentation"
            for name in ("heap", "stack", "cpu")
        },
    }
    link = None
    opened = False
    try:
        from cflib.crtp.crtpstack import CRTPPacket
        from cflib.crtp.radiodriver import RadioDriver

        report["cflib_version"] = version("cflib")
        link = RadioDriver()
        link.connect(uri, None, report["link_errors"].append)
        opened = True
        diagnostic = Diagnostics(link, CRTPPacket)
        report["identity"] = diagnostic.identify()
        # Validate the target before configuring even a temporary log block.
        if report["identity"]["device"] not in ("Crazyflie 2.1", "Crazyflie 2.1+", "CF21"):
            raise ValueError("El destino no confirmó un Crazyflie 2.1")
        report["echo"] = diagnostic.measure_echo()
        report["estimator_id"] = diagnostic.read_estimator()
        report["telemetry"] = {}
        available = diagnostic.find_signals()
        diagnostic.telemetry(report["telemetry"], available, SIGNALS)
        if any(name in available for name in RESOURCES):
            resources = {}
            report["dynamic_resources"] = resources
            diagnostic.telemetry(resources, available, RESOURCES, period_ms=1000)
            samples = resources.get("samples", [])
            if len(samples) >= 2 and {"liteRes.idleUs", "liteRes.clockUs"} <= available.keys():
                first, last = samples[0]["values"], samples[-1]["values"]
                idle = (last["liteRes.idleUs"] - first["liteRes.idleUs"]) & 0xFFFFFFFF
                elapsed = (last["liteRes.clockUs"] - first["liteRes.clockUs"]) & 0xFFFFFFFF
                resources["estimated_non_idle_pct"] = (
                    100 * (1 - idle / elapsed) if 0 < elapsed and idle <= elapsed else None
                )
        if (report["echo"]["received"] and report["identity"]["firmware"]
                and report["telemetry"]["status"] == "passed"
                and report["telemetry"].get("log_block_deleted")
                and report["dynamic_resources"].get("status") != "failed"
                and report["dynamic_resources"].get("log_block_deleted", True)
                and not report["link_errors"]):
            report["status"] = "passed"
    except Exception as error:
        report["error"] = str(error)
    finally:
        if opened:
            try:
                link.close()
                report["link_closed"] = True
            except Exception as error:
                report.update(status="failed", close_error=str(error), link_closed=False)
        Path(destination).write_text(json.dumps(report, ensure_ascii=False, indent=2) + "\n")

    return 0 if report["status"] == "passed" else 1


if __name__ == "__main__":
    # This subprocess is reachable only through the gated test runner.
    if len(sys.argv) != 4 or sys.argv[1] != "--authorized-without-propellers":
        sys.exit("Ejecuta test_firmware.py con la autorización física explícita")
    signal.signal(signal.SIGTERM, interrupted)
    sys.exit(main(*sys.argv[2:]))
