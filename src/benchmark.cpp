
#include <iostream>
#include <vector>
#include <chrono>
#include <random>
#include <fstream>
#include <iomanip>

using namespace std;
using namespace chrono;

// Sequential matrix multiplication
void sequentialMultiply(
    const vector<vector<double>>& A,
    const vector<vector<double>>& B,
    vector<vector<double>>& C
) {

    int rowsA = A.size();
    int colsA = A[0].size();
    int colsB = B[0].size();

    for (int i = 0; i < rowsA; i++) {

        for (int k = 0; k < colsA; k++) {

            for (int j = 0; j < colsB; j++) {

                C[i][j] += A[i][k] * B[k][j];

            }
        }
    }
}

// Generate random matrix elements
void generateMatrix(vector<vector<double>>& matrix) {

    static mt19937 generator(42);
    static uniform_real_distribution<double> distribution(1.0, 10.0);

    for (auto& row : matrix) {

        for (auto& element : row) {

            element = distribution(generator);

        }
    }
}

// Run benchmark for a specific matrix size
double runBenchmark(int size) {

    vector<vector<double>> A(
        size, vector<double>(size, 0.0)
    );

    vector<vector<double>> B(
        size, vector<double>(size, 0.0)
    );

    vector<vector<double>> C(
        size, vector<double>(size, 0.0)
    );

    // Generate matrices outside the timer
    generateMatrix(A);
    generateMatrix(B);

    // Start timer
    auto start = high_resolution_clock::now();

    // Sequential multiplication
    sequentialMultiply(A, B, C);

    // Stop timer
    auto stop = high_resolution_clock::now();

    duration<double, milli> duration = stop - start;

    return duration.count();
}

int main() {

    cout << "========================================\n";
    cout << " PARALLEL AND DISTRIBUTED COMPUTING\n";
    cout << "       MATRIX MULTIPLICATION\n";
    cout << "========================================\n\n";

    cout << "SEQUENTIAL PERFORMANCE BENCHMARK\n\n";

    // Matrix sizes
    vector<int> sizes = {100, 500, 1000};

    // CSV output file
    ofstream file("results/sequential_benchmark.csv");

    if (!file.is_open()) {

        cerr << "Error: Unable to create benchmark CSV file.\n";
        return 1;
    }

    file << "Matrix_Size,Execution_Mode,Execution_Time_ms\n";

    cout << left << setw(18) << "Matrix Size"
         << setw(20) << "Execution Mode"
         << "Execution Time (ms)\n";

    cout << "----------------------------------------------------\n";

    for (int size : sizes) {

        double executionTime = runBenchmark(size);

        cout << left << setw(18) << (to_string(size) + " x " + to_string(size))
             << setw(20) << "Sequential"
             << fixed << setprecision(3)
             << executionTime << " ms\n";

        file << size << ",Sequential,"
             << fixed << setprecision(3)
             << executionTime << "\n";
    }

    file.close();

    cout << "\n========================================\n";
    cout << "BENCHMARK COMPLETED SUCCESSFULLY\n";
    cout << "Results saved in:\n";
    cout << "results/sequential_benchmark.csv\n";
    cout << "========================================\n";

    return 0;
}
