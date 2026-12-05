#!/usr/bin/env python3
"""Ejecuta y registra las pruebas de software de Crazyflie Lite."""

import argparse
import json
import math
import os
from pathlib import Path
import re
import signal
import subprocess
import sys
import tempfile
import time

ROOT = Path(__file__).resolve().parent
CACHE = ROOT / ".cache" / "crazyflie-lite"


def result(status, **details):
    return {"status": status, **details}


def run(command, log, timeout):
    started = time.monotonic()
    with log.open("wb") as stream:
        try:
            process = subprocess.Popen(
                command, cwd=ROOT, stdout=stream, stderr=subprocess.STDOUT,
                start_new_session=True, env={**os.environ, "LC_ALL": "C"},
            )
        except OSError as error:
            return {"error": str(error), "log": str(log)}
        timed_out = False
        try:
            process.wait(timeout=timeout)
        except (subprocess.TimeoutExpired, KeyboardInterrupt) as error:
            timed_out = isinstance(error, subprocess.TimeoutExpired)
            try:
                os.killpg(process.pid, signal.SIGTERM)
                process.wait(timeout=3)
            except (ProcessLookupError, subprocess.TimeoutExpired):
                pass
            finally:
                # A child can outlive the group leader.
                try:
                    os.killpg(process.pid, signal.SIGKILL)
                except ProcessLookupError:
                    pass
                process.wait()
            if not timed_out:
                raise
    return {
        "exit_code": process.returncode,
        "duration_seconds": round(time.monotonic() - started, 3),
        "timed_out": timed_out,
        "log": str(log),
    }


def python_suite(directory, timeout, pattern, name):
    log = directory / f"{name}.log"
    execution = run(
        [sys.executable, "-B", "-m", "unittest", "discover", "-s", "tests_lite", "-p", pattern, "-v"],
        log, timeout,
    )
    summary = re.search(r"^Ran (\d+) tests?", log.read_text(errors="replace"), re.MULTILINE)
    count = int(summary[1]) if summary else 0
    passed = execution.get("exit_code") == 0 and not execution["timed_out"] and count > 0
    return result("passed" if passed else "failed", tests_run=count, **execution)


def c_host_suite(directory, config, timeout, name):
    log = directory / f"c-{name}.log"
    command = [
        "env", f"PIXI_CACHE_DIR={CACHE / 'pixi-cache'}",
        str(CACHE / "pixi"), "run", "--locked", "bash", "tests_lite/c/build_and_run",
        str(directory), str(config), name,
    ]
    execution = run(command, log, timeout)
    cases = [
        {"name": name, "status": "passed" if verdict == "PASS" else "failed"}
        for verdict, name in re.findall(
            r"^(PASS|FAIL) (\w+)", log.read_text(errors="replace"), re.MULTILINE,
        )
    ]
    failures = sum(case["status"] == "failed" for case in cases)
    passed = cases and failures == 0 and execution.get("exit_code") == 0 and not execution["timed_out"]
    return result(
        "passed" if passed else "failed", tests_run=len(cases), tests_failed=failures,
        cases=cases, **execution,
    )


def arm_mode1_suite(directory, build, timeout, profile):
    log = directory / "arm-mode1.log"
    command = [
        str(ROOT / ".pixi/envs/default/bin/arm-none-eabi-nm"),
        "-S", "--defined-only", str(build / "cf2.elf"),
    ]
    execution = run(command, log, timeout)
    if execution.get("exit_code") != 0 or execution["timed_out"]:
        return result("failed", **execution)
    symbols = {
        name: int(size, 16)
        for size, name in re.findall(
            r"^[0-9a-f]+ ([0-9a-f]+) \w (\w+)$", log.read_text(), re.MULTILINE,
        )
    }
    map_path = build / "cf2.map"
    if not map_path.is_file():
        return result("failed", reason="No hay MAP de cf2", **execution)
    mapped = set(re.findall(
        r"^\s*0x[0-9a-f]+\s+(\w+)\s*$", map_path.read_text(), re.MULTILINE,
    ))
    contract = {
        "liteMode1Init", "liteMode1Begin", "liteMode1Align", "liteMode1Receive",
        "liteMode1Arm", "liteMode1Read", "liteMode1SelfTest",
    }
    diagnostics = {"estimatorKalmanCopiedDiagnostic", "liteMode1DiagnosticWord", "liteObservation"}
    original = {"controllerPid", "estimatorKalman", "supervisorAreMotorsAllowedToRun", "motorsStop"}
    if profile in ("lite", "lite-resources", "lite-bench"):
        passed = contract <= mapped and (contract | diagnostics) <= symbols.keys()
    else:
        passed = not (contract | diagnostics) & (symbols.keys() | mapped)
    resources_linked = "__logs_liteRes" in symbols
    passed = passed and original <= symbols.keys() and resources_linked == (profile in ("lite-resources", "lite-bench"))
    if resources_linked:
        handles = {"stabilizerGetTaskHandle", "estimatorKalmanGetTaskHandle"}
        passed = passed and handles <= mapped and handles <= symbols.keys()
        passed = passed and "xTaskGetHandle" not in symbols
    if profile == "lite-bench":
        config = set((build / ".config").read_text().splitlines())
        forbidden = {
            "motorMapDefaultBrushed", "motorSetEnable", "motorPowerSet", "motorsWriteRatio",
            "motorsEnablePWM", "motorsEnablePassthough", "motorsESCSetHi",
            "motorsDshotSetup", "esc4wayInit", "esc4wayProcess", "healthRunTests",
        }
        passed = passed and {"CONFIG_LITE_BENCH=y", "CONFIG_MOTORS_REQUIRE_ARMING=y"} <= config
        passed = passed and {"motorsInit", "motorsTest", "supervisorRequestArming"} <= mapped
        passed = passed and not forbidden.intersection(symbols)
        drivers = build / "src/drivers/src"
        passed = passed and (drivers / "motors_bench.o").is_file() and not (drivers / "motors.o").exists()
    return result(
        "passed" if passed else "failed", tests_run=1, map=str(map_path),
        contract_text_bytes=sum(symbols.get(name, 0) for name in contract),
        **execution,
    )


def official_suites(directory, timeout, include_host=False, profile='original'):
    log = directory / "official.log"
    command = [str(ROOT / "tools/build/lite-baseline"), "cf2", "--tests"]
    if profile != "original":
        command.extend(("--profile", profile))
    execution = run(command, log, timeout)
    text = log.read_text(errors="replace")
    output = re.search(r"^Resultados en (.+)$", text, re.MULTILINE)
    artifacts = Path(output[1]) if output else None
    if artifacts and artifacts.parent != CACHE:
        artifacts = None

    metrics = {}
    binary = re.search(r"Tamaño del binario: (\d+) bytes", text)
    elapsed = re.search(r"Tiempo de compilación: (\d+\.\d+) s", text)
    checksums = {}
    for digest, path in re.findall(r"^([a-f0-9]{64})\s+(/.*)$", text, re.MULTILINE):
        file_name = Path(path).name
        if file_name in (".config", "cf2.bin"):
            checksums[file_name] = digest
    if binary:
        metrics["binary_bytes"] = int(binary[1])
    if elapsed:
        metrics["build_seconds"] = float(elapsed[1])
    for region, used, capacity in re.findall(r"^(Flash|RAM|CCM)\s*\|\s*(\d+)/(\d+)", text, re.MULTILINE):
        metrics[region.lower()] = {"used_bytes": int(used), "capacity_bytes": int(capacity)}
    metrics["sha256"] = checksums

    build_ok = (
        bool(binary and elapsed) and checksums.keys() == {".config", "cf2.bin"}
        and all(region in metrics for region in ("flash", "ram", "ccm"))
    )
    suites = {"build_cf2": result("passed" if build_ok else "failed", metrics=metrics)}
    if artifacts and build_ok:
        suites["arm_mode1"] = arm_mode1_suite(directory, artifacts / "build", timeout, profile)
    else:
        suites["arm_mode1"] = result("not_run", reason="No hay compilación ARM para inspeccionar")
    statuses = re.search(r"^unit=(\d+) python=(\d+)$", text, re.MULTILINE)
    for index, (key, name, summary) in enumerate((
        ("official_c", "unit.log", r"^Passed: (\d+) tests"),
        ("official_python", "test-python.log", r"^=+\s*(\d+) passed\b"),
    ), start=1):
        phase_log = artifacts / name if artifacts else None
        if not phase_log or not phase_log.is_file():
            suites[key] = result("not_run", reason="El flujo de compilación no inició esta suite")
            continue
        matched = re.search(summary, phase_log.read_text(errors="replace"), re.MULTILINE)
        phase_ok = bool(matched) and (not statuses or int(statuses[index]) == 0)
        suites[key] = result(
            "passed" if phase_ok else "failed",
            tests_passed=int(matched[1]) if matched else None,
            log=str(phase_log),
        )
    orchestration_ok = execution.get("exit_code") == 0 and not execution.get("timed_out")
    suites["official_runner"] = result(
        "passed" if orchestration_ok else "failed", **execution
    )
    if execution.get("timed_out") and artifacts:
        link = ROOT / "build"
        if link.is_symlink() and link.readlink() == artifacts / "build":
            link.unlink()
    if include_host:
        config = artifacts / "build/include/generated" if artifacts else None
        host_suites = ("safety", "localization", "mode1", "mode1_contract")
        if profile == "lite-bench":
            host_suites += ("bench",)
        if profile in ("lite-resources", "lite-bench"):
            host_suites += ("resources",)
        for host_suite in host_suites:
            key = f"c_{host_suite}"
            if config and (config / "autoconf.h").is_file() and build_ok:
                suites[key] = c_host_suite(directory, config, timeout, host_suite)
            else:
                suites[key] = result(
                    "not_run", reason="No hay configuración cf2 generada para compilar el banco C",
                )
    return suites


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--suite", choices=("all", "simulated", "official", "physical"), default="all")
    parser.add_argument(
        "--profile", choices=("original", "sin-loco", "xyz", "pid", "ekf", "decks", "sin-hlc", "pid-ekf", "pid-ekf-decks", "lite", "lite-resources", "lite-bench"),
        help="perfil de firmware (Lite por defecto; original para --suite official)",
    )
    parser.add_argument("--json", type=Path, help="ruta del informe JSON")
    parser.add_argument("--timeout", type=float, default=600, help="segundos por subproceso")
    parser.add_argument("--radio-uri", help="URI exacta del Crazyflie autorizado")
    parser.add_argument("--confirm-no-propellers", action="store_true",
                        help="autoriza diagnóstico físico y confirma hélices retiradas")
    args = parser.parse_args()
    if args.suite == "physical":
        if (not args.confirm_no_propellers or not args.radio_uri or not re.fullmatch(
                r"radio://[0-9]+/(?:[0-9]{1,2}|1[01][0-9]|12[0-5])/(?:250K|1M|2M)/[0-9A-Fa-f]{10}",
                args.radio_uri) or args.profile):
            parser.error("physical requiere URI radio completa, confirmación sin hélices y ningún perfil")
    elif args.radio_uri or args.confirm_no_propellers:
        parser.error("las opciones físicas requieren --suite physical")
    if not math.isfinite(args.timeout) or args.timeout <= 0:
        parser.error("--timeout requiere un número finito positivo")

    if args.suite == "simulated" and args.profile not in (None, "original"):
        parser.error("--profile requiere una suite con compilación")
    profile = args.profile or {"all": "lite", "official": "original"}.get(args.suite)

    CACHE.mkdir(parents=True, exist_ok=True)
    directory = Path(tempfile.mkdtemp(prefix="test-run.", dir=CACHE))
    suites = {
        name: result("not_run", reason="Suite no seleccionada") for name in (
            "simulated", "python_position", "python_mode1", "physical_protocol", "build_cf2", "arm_mode1", "official_c", "official_python",
            "official_runner", "c_safety", "c_localization", "c_mode1", "c_mode1_contract", "c_bench", "c_resources",
        )
    }
    suites["hardware"] = result("not_run", reason="Diagnóstico físico sin seleccionar")
    try:
        if args.suite in ("all", "simulated"):
            suites["simulated"] = python_suite(directory, args.timeout, "test_contract.py", "simulated")
            suites["python_position"] = python_suite(
                directory, args.timeout, "test_external_position.py", "python-position",
            )
            suites["python_mode1"] = python_suite(
                directory, args.timeout, "test_mode1_client.py", "python-mode1",
            )
            suites["physical_protocol"] = python_suite(
                directory, args.timeout, "test_physical_diagnostics.py", "physical-protocol",
            )
        if args.suite in ("all", "official"):
            suites.update(official_suites(
                directory, args.timeout, include_host=args.suite == "all", profile=profile,
            ))
        if args.suite == "physical":
            measurement = directory / "physical.json"
            execution = run([
                str(ROOT / ".pixi/envs/default/bin/python"), "-B",
                str(ROOT / "tools/diagnostics/physical.py"), "--authorized-without-propellers",
                args.radio_uri, str(measurement),
            ], directory / "physical.log", min(args.timeout, 60))
            details = json.loads(measurement.read_text()) if measurement.is_file() else {}
            status = "passed" if execution.get("exit_code") == 0 and details.get("status") == "passed" else "failed"
            suites["hardware"] = result(status, measurements=details, **execution)
    except KeyboardInterrupt:
        interrupted = True
    else:
        interrupted = False

    required = {
        "physical": ("hardware",),
        "simulated": ("simulated", "python_position", "python_mode1", "physical_protocol"),
        "official": ("build_cf2", "arm_mode1", "official_c", "official_python", "official_runner"),
    }
    selected = (*required["simulated"], *required["official"], "c_safety", "c_localization", "c_mode1", "c_mode1_contract") if args.suite == "all" else required[args.suite]
    if args.suite == "all" and profile == "lite-bench":
        selected += ("c_bench",)
    if args.suite == "all" and profile in ("lite-resources", "lite-bench"):
        selected += ("c_resources",)
    passed = not interrupted and all(suites[name]["status"] == "passed" for name in selected)
    report = {
        "schema_version": 1, "selection": args.suite, "profile": profile, "passed": passed,
        "interrupted": interrupted, "timeout_seconds": args.timeout, "suites": suites,
    }
    destination = args.json if args.json else directory / "report.json"
    try:
        destination.parent.mkdir(parents=True, exist_ok=True)
        destination.write_text(json.dumps(report, ensure_ascii=False, indent=2) + "\n")
    except OSError as error:
        print(f"No se pudo escribir el informe JSON: {error}", file=sys.stderr)
        return 2

    labels = {"passed": "APROBADA", "failed": "FALLIDA", "not_run": "NO EJECUTADA"}
    for name, suite in suites.items():
        count = suite.get("tests_run", suite.get("tests_passed"))
        notes = [
            f"{count} pruebas" if count is not None else None,
            f"{suite['tests_failed']} fallidas" if suite.get("tests_failed") else None,
            "tiempo de espera agotado" if suite.get("timed_out") else None,
            suite.get("reason"),
            suite.get("error"),
            suite.get("log") if suite["status"] == "failed" else None,
        ]
        detail = " · ".join(note for note in notes if note)
        print(f"{labels[suite['status']]:12} {name}" + (f" · {detail}" if detail else ""))
    print(f"Informe JSON en {destination}")
    if interrupted:
        return 130
    return 0 if passed else 1


if __name__ == "__main__":
    sys.exit(main())
