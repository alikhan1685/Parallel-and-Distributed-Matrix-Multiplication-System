
import csv
import os
import matplotlib.pyplot as plt

RESULTS_DIR = "results"

FILES = {
    "Sequential": "sequential_benchmark.csv",
    "OpenMP": "openmp_benchmark.csv",
    "MPI": "mpi_benchmark.csv"
}

results = {}

# Read all benchmark CSV files
for mode, filename in FILES.items():
    filepath = os.path.join(RESULTS_DIR, filename)

    with open(filepath, "r", newline="") as file:
        reader = csv.DictReader(file)

        for row in reader:
            size = int(row["Matrix_Size"])
            time = float(row["Execution_Time_ms"])

            results.setdefault(size, {})[mode] = time

# Generate comparison CSV
output_file = os.path.join(
    RESULTS_DIR,
    "performance_comparison.csv"
)

with open(output_file, "w", newline="") as file:
    writer = csv.writer(file)

    writer.writerow([
        "Matrix_Size",
        "Sequential_ms",
        "OpenMP_ms",
        "MPI_ms",
        "OpenMP_Speedup",
        "MPI_Speedup",
        "Fastest_Mode"
    ])

    print("\n========== PERFORMANCE COMPARISON ==========\n")

    for size in sorted(results):
        data = results[size]

        sequential = data["Sequential"]
        openmp = data["OpenMP"]
        mpi = data["MPI"]

        openmp_speedup = sequential / openmp
        mpi_speedup = sequential / mpi

        times = {
            "Sequential": sequential,
            "OpenMP": openmp,
            "MPI": mpi
        }

        fastest = min(times, key=times.get)

        writer.writerow([
            size,
            sequential,
            openmp,
            mpi,
            round(openmp_speedup, 2),
            round(mpi_speedup, 2),
            fastest
        ])

        print(f"Matrix Size: {size} x {size}")
        print(f"Sequential: {sequential:.3f} ms")
        print(f"OpenMP:     {openmp:.3f} ms")
        print(f"MPI:        {mpi:.3f} ms")
        print(f"OpenMP Speedup: {openmp_speedup:.2f}x")
        print(f"MPI Speedup:    {mpi_speedup:.2f}x")
        print(f"Fastest Mode:   {fastest}")
        print("--------------------------------------------")

print(f"\nComparison saved to: {output_file}")

# Generate performance chart
sizes = sorted(results)

sequential_times = [results[s]["Sequential"] for s in sizes]
openmp_times = [results[s]["OpenMP"] for s in sizes]
mpi_times = [results[s]["MPI"] for s in sizes]

x = range(len(sizes))
width = 0.25

plt.figure(figsize=(10, 6))

plt.bar(
    [i - width for i in x],
    sequential_times,
    width,
    label="Sequential"
)

plt.bar(
    list(x),
    openmp_times,
    width,
    label="OpenMP"
)

plt.bar(
    [i + width for i in x],
    mpi_times,
    width,
    label="MPI"
)

plt.xlabel("Matrix Size")
plt.ylabel("Execution Time (ms)")
plt.title("Sequential vs OpenMP vs MPI Performance")
plt.xticks(list(x), [f"{s} x {s}" for s in sizes])
plt.legend()
plt.grid(axis="y", alpha=0.3)
plt.tight_layout()

chart_file = os.path.join(
    RESULTS_DIR,
    "performance_comparison.png"
)

plt.savefig(chart_file, dpi=300)
plt.show()

print(f"Chart saved to: {chart_file}")
