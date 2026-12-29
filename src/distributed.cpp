
#include <iostream>
#include <vector>
#include <random>
#include <chrono>
#include <fstream>
#include <iomanip>
#include <string>
#include <cmath>
#include <mpi.h>

using namespace std;

const int REPEAT_COUNT = 3;

// Generate a random matrix
vector<double> generateMatrix(int rows, int cols) {
    static mt19937 generator(42);
    uniform_real_distribution<double> distribution(1.0, 10.0);

    vector<double> matrix(rows * cols);

    for (int i = 0; i < rows * cols; i++) {
        matrix[i] = distribution(generator);
    }

    return matrix;
}

// Sequential multiplication for correctness verification
vector<double> sequentialMultiply(
    const vector<double>& A,
    const vector<double>& B,
    int n
) {
    vector<double> C(n * n, 0.0);

    for (int i = 0; i < n; i++) {
        for (int k = 0; k < n; k++) {
            for (int j = 0; j < n; j++) {
                C[i * n + j] += A[i * n + k] * B[k * n + j];
            }
        }
    }

    return C;
}

// MPI distributed matrix multiplication
void mpiMultiply(
    const vector<double>& A,
    const vector<double>& B,
    vector<double>& C,
    int n,
    int rank,
    int size
) {
    vector<int> sendCounts(size);
    vector<int> displacements(size);

    int baseRows = n / size;
    int remainingRows = n % size;

    int offset = 0;

    for (int i = 0; i < size; i++) {
        int rows = baseRows + (i < remainingRows ? 1 : 0);

        sendCounts[i] = rows * n;
        displacements[i] = offset;

        offset += sendCounts[i];
    }

    int localRows = baseRows + (rank < remainingRows ? 1 : 0);

    vector<double> localA(localRows * n);
    vector<double> localC(localRows * n, 0.0);
    vector<double> matrixB(n * n);

    // Distribute rows of matrix A
    MPI_Scatterv(
        rank == 0 ? A.data() : nullptr,
        sendCounts.data(),
        displacements.data(),
        MPI_DOUBLE,
        localA.data(),
        localRows * n,
        MPI_DOUBLE,
        0,
        MPI_COMM_WORLD
    );

    // Distribute matrix B to all processes
    if (rank == 0) {
        matrixB = B;
    }

    MPI_Bcast(
        matrixB.data(),
        n * n,
        MPI_DOUBLE,
        0,
        MPI_COMM_WORLD
    );

    // Each process calculates its assigned rows
    for (int i = 0; i < localRows; i++) {
        for (int k = 0; k < n; k++) {
            for (int j = 0; j < n; j++) {
                localC[i * n + j] +=
                    localA[i * n + k] * matrixB[k * n + j];
            }
        }
    }

    // Collect calculated rows into matrix C
    MPI_Gatherv(
        localC.data(),
        localRows * n,
        MPI_DOUBLE,
        rank == 0 ? C.data() : nullptr,
        sendCounts.data(),
        displacements.data(),
        MPI_DOUBLE,
        0,
        MPI_COMM_WORLD
    );
}

// Verify MPI result against sequential result
bool verifyResults(
    const vector<double>& A,
    const vector<double>& B,
    const vector<double>& C,
    int n
) {
    vector<double> expected = sequentialMultiply(A, B, n);

    for (int i = 0; i < n * n; i++) {
        if (abs(expected[i] - C[i]) > 1e-9) {
            return false;
        }
    }

    return true;
}

// Benchmark distributed multiplication
double runBenchmark(
    const vector<double>& A,
    const vector<double>& B,
    vector<double>& C,
    int n,
    int rank,
    int size
) {
    double totalTime = 0.0;

    for (int run = 0; run < REPEAT_COUNT; run++) {
        MPI_Barrier(MPI_COMM_WORLD);

        double start = MPI_Wtime();

        mpiMultiply(A, B, C, n, rank, size);

        double end = MPI_Wtime();

        double localTime = end - start;
        double maximumTime = 0.0;

        MPI_Reduce(
            &localTime,
            &maximumTime,
            1,
            MPI_DOUBLE,
            MPI_MAX,
            0,
            MPI_COMM_WORLD
        );

        if (rank == 0) {
            totalTime += maximumTime * 1000.0;
        }
    }

    if (rank == 0) {
        return totalTime / REPEAT_COUNT;
    }

    return 0.0;
}

int main(int argc, char** argv) {
    MPI_Init(&argc, &argv);

    int rank, size;

    MPI_Comm_rank(MPI_COMM_WORLD, &rank);
    MPI_Comm_size(MPI_COMM_WORLD, &size);

    if (rank == 0) {
        cout << "========================================\n";
        cout << " DISTRIBUTED MATRIX MULTIPLICATION (MPI)\n";
        cout << "========================================\n";
        cout << "Number of MPI processes: " << size << endl;
    }

    // Correctness test using 2x2 matrices
    int testSize = 2;

    vector<double> testA;
    vector<double> testB;
    vector<double> testC(testSize * testSize, 0.0);

    if (rank == 0) {
        testA = {1, 2, 3, 4};
        testB = {5, 6, 7, 8};
    }

    mpiMultiply(testA, testB, testC, testSize, rank, size);

    if (rank == 0) {
        cout << "\nRunning correctness test...\n";

        if (verifyResults(testA, testB, testC, testSize)) {
            cout << "PASS: MPI result matches sequential result.\n";
            cout << "Result matrix:\n";
            cout << testC[0] << " " << testC[1] << endl;
            cout << testC[2] << " " << testC[3] << endl;
        } else {
            cout << "FAIL: Results do not match!\n";
            MPI_Abort(MPI_COMM_WORLD, 1);
        }
    }

    // Benchmark different matrix sizes
    vector<int> sizes = {100, 500, 1000};

    ofstream file;

    if (rank == 0) {
        file.open("results/mpi_benchmark.csv");

        if (!file.is_open()) {
            cerr << "Error: Could not open benchmark CSV file.\n";
            MPI_Abort(MPI_COMM_WORLD, 1);
        }

        file << "Matrix_Size,Execution_Mode,Processes,Execution_Time_ms\n";

        cout << "\n========================================\n";
        cout << "       MPI BENCHMARK RESULTS\n";
        cout << "========================================\n";

        cout << left << setw(18) << "Matrix Size"
             << setw(20) << "Execution Mode"
             << setw(12) << "Processes"
             << "Execution Time (ms)\n";

        cout << string(70, '-') << endl;
    }

    for (int n : sizes) {
        vector<double> A;
        vector<double> B;
        vector<double> C(n * n, 0.0);

        if (rank == 0) {
            A = generateMatrix(n, n);
            B = generateMatrix(n, n);
        }

        double executionTime =
            runBenchmark(A, B, C, n, rank, size);

        if (rank == 0) {
            if (!verifyResults(A, B, C, n)) {
                cerr << "FAIL: Incorrect result for size " << n << endl;
                MPI_Abort(MPI_COMM_WORLD, 1);
            }

            cout << left << setw(18)
                 << (to_string(n) + " x " + to_string(n))
                 << setw(20) << "MPI"
                 << setw(12) << size
                 << fixed << setprecision(3)
                 << executionTime << " ms\n";

            file << n << ",MPI," << size << ","
                 << fixed << setprecision(3)
                 << executionTime << "\n";
        }
    }

    if (rank == 0) {
        file.close();

        cout << "\n========================================\n";
        cout << "BENCHMARK COMPLETED SUCCESSFULLY\n";
        cout << "Results saved in:\n";
        cout << "results/mpi_benchmark.csv\n";
        cout << "========================================\n";
    }

    MPI_Finalize();

    return 0;
}
