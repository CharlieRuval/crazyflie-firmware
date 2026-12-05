"""Authorized stationary Lite Bench read-only diagnostic windows."""

import argparse
import json
from pathlib import Path
import re
import signal
import time

from tools.diagnostics.physical import Diagnostics, FORMATS, RESOURCES, SIGNALS, interrupted

EXTRA = ("stabilizer.rtStab", "stabilizer.intToOut", "kalman.varPY", "kalman.varPZ")


def require(condition, reason):
    if not condition:
        raise RuntimeError(reason)


def verify_state(diagnostic):
    flags = diagnostic.read_supervisor()
    require(flags is not None, "Sin respuesta del supervisor")
    require(flags & 0xFF == 0, f"Estado inesperado del supervisor: {flags:#06x}")
    return flags


STACK_METRICS = ("liteRes.stabStack", "liteRes.ekfStack")
UINT32_MAX = (1 << 32) - 1
TICK_MASK = (1 << 24) - 1


def stack_margin(value):
    return None if value == UINT32_MAX else value


def summarize_resources(stream):
    samples = stream["samples"]
    require(len(samples) >= 2, "Muestras insuficientes para cotejar continuidad")
    tick_intervals = [
        (second["firmware_tick_ms"] - first["firmware_tick_ms"]) & TICK_MASK
        for first, second in zip(samples, samples[1:])
    ]
    require(all(500 <= interval <= 1500 for interval in tick_intervals),
            "Salto de reloj o pérdida de una muestra de recursos")
    first = samples[0]["values"]
    last = samples[-1]["values"]
    elapsed = (last["liteRes.clockUs"] - first["liteRes.clockUs"]) & UINT32_MAX
    idle = (last["liteRes.idleUs"] - first["liteRes.idleUs"]) & UINT32_MAX
    require(0 < elapsed and idle <= elapsed, "Contadores de tiempo incompatibles")
    stream["estimated_non_idle_pct"] = 100 * (1 - idle / elapsed)
    stream["tick_intervals_ms"] = tick_intervals
    stream["stack_margins_bytes"] = {
        name: [stack_margin(sample["values"][name]) for sample in samples]
        for name in STACK_METRICS
    }


def capture(diagnostic, available, report, duration, *, resources_only=False):
    streams = [("resources", RESOURCES, 1000)]
    if not resources_only:
        streams = [("telemetry", SIGNALS, 100), *streams, ("timing", EXTRA, 100)]
    for key, names, period in streams:
        stream = report[key] = {}
        diagnostic.telemetry(stream, available, names, duration=duration, period_ms=period)
        require(stream.get("status") == "passed" and stream.get("log_block_deleted"),
                f"Telemetría o limpieza incompleta en {key}")
        if key == "telemetry":
            observations = [sample["values"].get("liteDiag.observation") for sample in stream["samples"]]
            require(all(value is not None and value & 7 == 3 for value in observations),
                    "Diagnóstico Lite sin predicción, fuera de límites o con permiso de motores")
        if key == "resources":
            summarize_resources(stream)
        report["supervisor_after_" + key] = verify_state(diagnostic)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--radio-uri", required=True)
    parser.add_argument("--json", type=Path, required=True)
    parser.add_argument("--confirm-isolated", action="store_true", required=True)
    parser.add_argument("--extended", action="store_true", help="añade 60 s de recursos tras pasar las ventanas cortas")
    args = parser.parse_args()
    if not re.fullmatch(r"radio://[0-9]+/(?:[0-9]{1,2}|1[01][0-9]|12[0-5])/(?:250K|1M|2M)/[0-9A-Fa-f]{10}", args.radio_uri):
        parser.error("Se requiere una URI de radio completa")

    from cflib.crtp.crtpstack import CRTPPacket
    from cflib.crtp.radiodriver import RadioDriver

    report = {"status": "failed", "started_unix": time.time(),
              "conditions": {"stationary": True, "propellers_removed": True, "motors_isolated": True},
              "link_errors": [], "windows": [],
              "unavailable": ["queue_occupancy", "buffer_occupancy", "active_task_inventory",
                              "stack_usage_other_tasks", "ekf_convergence_ground_truth"]}
    link = RadioDriver()
    opened = False
    try:
        link.connect(args.radio_uri, None, report["link_errors"].append)
        opened = True
        diagnostic = Diagnostics(link, CRTPPacket)
        report["identity"] = diagnostic.identify()
        require(report["identity"]["device"] == "Crazyflie 2.1", "Identidad CF21 no confirmada")
        report["supervisor"] = verify_state(diagnostic)
        report["selftest_passed"] = diagnostic.read_byte_parameter("system.selftestPassed", 0)
        require(report["selftest_passed"] == 1, "Autopruebas sin confirmar")
        report["estimator_id"] = diagnostic.read_estimator()
        require(report["estimator_id"] == 2, "EKF no confirmado")
        # Discover all requested signals in one traversal of the published TOC.
        wanted = set(SIGNALS + RESOURCES + EXTRA)
        available = {}
        for name, index, kind in diagnostic.toc_entries(5):
            if name in wanted and kind in FORMATS:
                available[name] = (index, kind)
                if available.keys() >= wanted:
                    break
        report["missing_signals"] = sorted(wanted - available.keys())
        require(set(SIGNALS + RESOURCES) <= available.keys(), "Faltan señales de Lite Bench")
        durations = (5, 15, 60) if args.extended else (5, 15)
        for duration in durations:
            window = {"duration_s": duration}
            report["windows"].append(window)
            window["echo"] = diagnostic.measure_echo()
            require(window["echo"]["received"] == window["echo"]["sent"], "Pérdida observada de eco")
            capture(diagnostic, available, window, duration, resources_only=duration == 60)
            require(diagnostic.read_byte_parameter("system.selftestPassed", 0) == 1,
                    "Autopruebas sin confirmar al cerrar la ventana")
            require(not report["link_errors"], "Error de enlace")
        report["status"] = "passed"
    except Exception as error:
        report["error"] = str(error)
    finally:
        try:
            if opened:
                link.close()
                report["link_closed"] = True
        except Exception as error:
            report.update(status="failed", close_error=str(error), link_closed=False)
        args.json.write_text(json.dumps(report, ensure_ascii=False, indent=2) + "\n")
        print(f'{report["status"]} {args.json}', report.get("error", ""))
    return 0 if report["status"] == "passed" else 1


if __name__ == "__main__":
    signal.signal(signal.SIGTERM, interrupted)
    raise SystemExit(main())
