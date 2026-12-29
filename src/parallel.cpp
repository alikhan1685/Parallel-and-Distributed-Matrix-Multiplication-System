
#include <iostream>
#include <vector>
#include <chrono>
#include <random>
#include <fstream>
#include <iomanip>
#include <omp.h>
#include <algorithm>
#include <string>
#include <cmath>

using namespace std;

const int REPEAT_COUNT = 3;

// Generate a random matrix
vector<vector<double>> generateMatrix(int rows, int cols) {
    static mt19937 generator(42);
    uniform_real_distribution<double> distribution(1.0, 10.0);

    vector<vector<double>> matrix(rows, vector<double>(cols));

    for (int i = 0; i < rows; i++) {
        for (int j = 0; j < cols; j++) {
            matrix[i][j] = distribution(generator);
        }
    }

    return matrix;
}

// Sequential matrix multiplication
vector<vector<double>> sequentialMultiply(
    const vector<vector<double>>& A,
    const vector<vector<double>>& B
) {
    int rowsA = A.size();
    int colsA = A[0].size();
    int colsB = B[0].size();

    vector<vector<double>> C(rowsA, vector<double>(colsB, 0.0));

    for (int i = 0; i < rowsA; i++) {
        for (int k = 0; k < colsA; k++) {
            for (int j = 0; j < colsB; j++) {
                C[i][j] += A[i][k] * B[k][j];
            }
        }
    }

    return C;
}

// OpenMP parallel matrix multiplication
vector<vector<double>> parallelMultiply(
    const vector<vector<double>>& A,
    const vector<vector<double>>& B
) {
    int rowsA = A.size();
    int colsA = A[0].size();
    int colsB = B[0].size();

    vector<vector<double>> C(rowsA, vector<double>(colsB, 0.0));

    #pragma omp parallel for schedule(static)
    for (int i = 0; i < rowsA; i++) {
        for (int k = 0; k < colsA; k++) {
            for (int j = 0; j < colsB; j++) {
                C[i][j] += A[i][k] * B[k][j];
            }
        }
    }

    return C;
}

// Verify sequential and parallel results
bool verifyResults(
    const vector<vector<double>>& A,
    const vector<vector<double>>& B
) {
    auto sequentialResult = sequentialMultiply(A, B);
    auto parallelResult = parallelMultiply(A, B);

    for (int i = 0; i < sequentialResult.size(); i++) {
        for (int j = 0; j < sequentialResult[i].size(); j++) {
            if (abs(sequentialResult[i][j] - parallelResult[i][j]) > 1e-9) {
                return false;
            }
        }
    }

    return true;
}

// Measure parallel execution time
double runBenchmark(
    const vector<vector<double>>& A,
    const vector<vector<double>>& B
) {
    double totalTime = 0.0;

    // Warm-up run
    parallelMultiply(A, B);

    for (int run = 0; run < REPEAT_COUNT; run++) {
        auto start = chrono::high_resolution_clock::now();

        parallelMultiply(A, B);

        auto end = chrono::high_resolution_clock::now();

        chrono::duration<double, milli> duration = end - start;
        totalTime += duration.count();
    }

    return totalTime / REPEAT_COUNT;
}

int main() {
    int threads;

    cout << "========================================\n";
    cout << " PARALLEL MATRIX MULTIPLICATION (OPENMP)\n";
    cout << "========================================\n";

    cout << "Maximum available threads: "
         << omp_get_max_threads() << endl;

    cout << "Enter number of threads: ";
    cin >> threads;

    if (cin.fail() || threads < 1 || threads > omp_get_max_threads()) {
        cout << "Invalid thread count!\n";
        return 1;
    }

    omp_set_dynamic(0);
    omp_set_num_threads(threads);

    // Correctness test
    vector<vector<double>> A = {
        {1, 2},
        {3, 4}
    };

    vector<vector<double>> B = {
        {5, 6},
        {7, 8}
    };

    cout << "\nRunning correctness test...\n";

    if (verifyResults(A, B)) {
        cout << "PASS: Parallel result matches sequential result.\n";
    } else {
        cout << "FAIL: Results do not match!\n";
        return 1;
    }

    // Benchmark different matrix sizes
    vector<int> sizes = {100, 500, 1000};

    ofstream file("results/openmp_benchmark.csv");

    if (!file.is_open()) {
        cout << "Error: Could not open benchmark CSV file.\n";
        return 1;
    }

    file << "Matrix_Size,Execution_Mode,Threads,Execution_Time_ms\n";

    cout << "\n========================================\n";
    cout << "       PARALLEL BENCHMARK RESULTS\n";
    cout << "========================================\n";

    cout << left << setw(18) << "Matrix Size"
         << setw(20) << "Execution Mode"
         << setw(12) << "Threads"
         << "Execution Time (ms)\n";

    cout << string(70, '-') << endl;

    for (int size : sizes) {
        auto matrixA = generateMatrix(size, size);
        auto matrixB = generateMatrix(size, size);

        double executionTime = runBenchmark(matrixA, matrixB);

        cout << left << setw(18) << (to_string(size) + " x " + to_string(size))
             << setw(20) << "OpenMP"
             << setw(12) << threads
             << fixed << setprecision(3) << executionTime << " ms\n";

        file << size << ",OpenMP," << threads << ","
             << fixed << setprecision(3) << executionTime << "\n";
    }

    file.close();

    cout << "\n========================================\n";
    cout << "BENCHMARK COMPLETED SUCCESSFULLY\n";
    cout << "Results saved in:\n";
    cout << "results/openmp_benchmark.csv\n";
    cout << "========================================\n";

    return 0;
}
