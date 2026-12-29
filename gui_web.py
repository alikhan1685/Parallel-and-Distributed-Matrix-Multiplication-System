import csv
from pathlib import Path
import math
import re
import subprocess
from flask import Flask, jsonify, render_template, request

BASE_DIR = Path(__file__).resolve().parent
PROJECT_DIR = BASE_DIR
BIN_DIR = PROJECT_DIR / "bin"
EXECUTABLES = {
    "Sequential": BIN_DIR / "gui_sequential.exe",
    "OpenMP": BIN_DIR / "gui_parallel.exe",
    "MPI": BIN_DIR / "gui_distributed.exe",
}

app = Flask(__name__)

def run_backend(mode, rows_a, cols_a, rows_b, cols_b, matrix_a, matrix_b, threads, processes):
    exe = EXECUTABLES[mode]
    if not exe.exists():
        raise FileNotFoundError(f"Backend executable not found: {exe}")

    dims = f"{rows_a} {cols_a} {rows_b} {cols_b}"
    if mode == "OpenMP":
        if not 1 <= threads <= 256:
            raise ValueError("OpenMP threads must be between 1 and 256.")
        first_line = f"{dims} {threads}"
        command = [str(exe)]
    elif mode == "MPI":
        if not 1 <= processes <= 256:
            raise ValueError("MPI processes must be between 1 and 256.")
        first_line = dims
        command = ["mpiexec", "-n", str(processes), str(exe)]
    else:
        first_line = dims
        command = [str(exe)]

    payload = first_line + "\n" + " ".join(map(str, matrix_a)) + "\n" + " ".join(map(str, matrix_b)) + "\n"
    completed = subprocess.run(
        command, input=payload, capture_output=True, text=True,
        cwd=str(PROJECT_DIR), timeout=180
    )
    if completed.returncode != 0:
        raise RuntimeError(completed.stderr.strip() or completed.stdout.strip() or f"{mode} failed.")

    match = re.search(r"TIME\s+([0-9.eE+-]+)", completed.stdout)
    if not match or "RESULT" not in completed.stdout:
        raise RuntimeError(f"Unexpected {mode} backend output: {completed.stdout[:500]}")

    elapsed = float(match.group(1))
    values = [float(x) for x in completed.stdout.split("RESULT", 1)[1].split()]
    if len(values) != rows_a * cols_b:
        raise RuntimeError(f"{mode} returned {len(values)} result values; expected {rows_a * cols_b}.")
    result = [values[i * cols_b:(i + 1) * cols_b] for i in range(rows_a)]
    return {"mode": mode, "time_ms": elapsed, "result": result}

def parse_payload(data):
    try:
        ra, ca, rb, cb = [int(data[k]) for k in ("rowsA", "colsA", "rowsB", "colsB")]
        threads = int(data.get("threads", 4))
        processes = int(data.get("processes", 4))
    except (KeyError, TypeError, ValueError):
        raise ValueError("Enter valid whole-number matrix dimensions and worker counts.")

    if any(n < 1 or n > 1000 for n in (ra, ca, rb, cb)):
        raise ValueError("Each matrix dimension must be between 1 and 1000.")
    if ca != rb:
        raise ValueError("Columns of Matrix A must equal rows of Matrix B.")

    def flatten(key, expected, label):
        raw = data.get(key, [])
        if not isinstance(raw, list) or len(raw) != expected:
            raise ValueError(f"{label} must contain exactly {expected} values.")
        try:
            vals = [float(v) for v in raw]
        except (ValueError, TypeError):
            raise ValueError(f"{label} must contain numeric values.")
        if not all(math.isfinite(v) for v in vals):
            raise ValueError(f"{label} values must be finite.")
        return vals

    a = flatten("matrixA", ra * ca, "Matrix A")
    b = flatten("matrixB", rb * cb, "Matrix B")
    return ra, ca, rb, cb, a, b, threads, processes

@app.get("/")
def index():
    return render_template("index.html")

@app.post("/api/run")
def api_run():
    try:
        data = request.get_json(force=True)
        ra, ca, rb, cb, a, b, threads, processes = parse_payload(data)
        mode = data.get("mode")
        if mode not in EXECUTABLES:
            raise ValueError("Select Sequential, OpenMP or MPI.")
        result = run_backend(mode, ra, ca, rb, cb, a, b, threads, processes)
        return jsonify({"ok": True, **result})
    except Exception as exc:
        return jsonify({"ok": False, "error": str(exc)}), 400

@app.post("/api/compare")
def api_compare():
    try:
        data = request.get_json(force=True)
        ra, ca, rb, cb, a, b, threads, processes = parse_payload(data)
        results = [
            run_backend(mode, ra, ca, rb, cb, a, b, threads, processes)
            for mode in ("Sequential", "OpenMP", "MPI")
        ]
        fastest = min(results, key=lambda item: item["time_ms"])
        return jsonify({"ok": True, "results": results, "fastest": fastest["mode"]})
    except Exception as exc:
        return jsonify({"ok": False, "error": str(exc)}), 400
@app.get("/api/benchmark-chart")
def benchmark_chart():
    try:
        results_dir = PROJECT_DIR / "results"

        files = {
            "Sequential": ["sequential_benchmark.csv"],
            "OpenMP": ["openmp_benchmark.csv"],
            "MPI": ["mpi_benchmark.csv", "distributed_benchmark.csv"]
        }

        chart_data = {}

        for mode, filenames in files.items():
            file_path = next(
                (results_dir / name for name in filenames
                 if (results_dir / name).exists()),
                None
            )

            if file_path is None:
                raise FileNotFoundError(
                    f"Benchmark CSV for {mode} was not found in {results_dir}"
                )

            with open(file_path, "r", newline="", encoding="utf-8-sig") as file:
                reader = csv.DictReader(file)

                for row in reader:
                    normalized = {
                        key.lower().replace("_", "").replace(" ", ""): value
                        for key, value in row.items()
                        if key is not None
                    }

                    size_value = normalized.get("matrixsize")
                    if size_value is None:
                        size_value = normalized.get("matrix_size")

                    time_value = normalized.get("executiontimems")
                    if time_value is None:
                        time_value = normalized.get("executiontime")
                    if time_value is None:
                        time_value = normalized.get("timems")

                    if size_value is None or time_value is None:
                        raise ValueError(
                            f"Unexpected CSV columns in {file_path.name}"
                        )

                    size = int(float(size_value))
                    elapsed = float(time_value)

                    chart_data.setdefault(size, {})[mode] = elapsed

        sizes = sorted(chart_data)

        for size in sizes:
            for mode in files:
                if mode not in chart_data[size]:
                    raise ValueError(
                        f"{mode} benchmark is missing for matrix size {size}"
                    )

        return jsonify({
            "ok": True,
            "sizes": sizes,
            "results": [
                {
                    "size": size,
                    "sequential": chart_data[size]["Sequential"],
                    "openmp": chart_data[size]["OpenMP"],
                    "mpi": chart_data[size]["MPI"]
                }
                for size in sizes
            ]
        })

    except Exception as exc:
        return jsonify({"ok": False, "error": str(exc)}), 400
if __name__ == "__main__":
    app.run(host="127.0.0.1", port=5000, debug=False)
