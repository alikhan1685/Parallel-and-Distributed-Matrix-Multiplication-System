
#include <iostream>
#include <vector>
#include <chrono>
#include <iomanip>
#include <cmath>
#include <omp.h>

using namespace std;
using namespace chrono;

int main() {
    int rowsA, colsA, rowsB, colsB, threads;

    // Read dimensions and thread count
    if (!(cin >> rowsA >> colsA >> rowsB >> colsB >> threads)) {
        cerr << "Invalid input.";
        return 1;
    }

    // Validate dimensions and threads
    if (rowsA < 1 || colsA < 1 ||
        rowsB < 1 || colsB < 1 ||
        rowsA > 1000 || colsA > 1000 ||
        rowsB > 1000 || colsB > 1000 ||
        colsA != rowsB ||
        threads < 1 || threads > omp_get_max_threads()) {
        cerr << "Invalid dimensions or thread count.";
        return 1;
    }

    omp_set_dynamic(0);
    omp_set_num_threads(threads);

    // Initialize matrices
    vector<vector<double>> A(rowsA, vector<double>(colsA));
    vector<vector<double>> B(rowsB, vector<double>(colsB));
    vector<vector<double>> C(rowsA, vector<double>(colsB, 0.0));

    // Read Matrix A
    for (int i = 0; i < rowsA; i++) {
        for (int j = 0; j < colsA; j++) {
            if (!(cin >> A[i][j]) || !isfinite(A[i][j])) {
                cerr << "Invalid Matrix A value.";
                return 1;
            }
        }
    }

    // Read Matrix B
    for (int i = 0; i < rowsB; i++) {
        for (int j = 0; j < colsB; j++) {
            if (!(cin >> B[i][j]) || !isfinite(B[i][j])) {
                cerr << "Invalid Matrix B value.";
                return 1;
            }
        }
    }

    // Start timer
    auto start = high_resolution_clock::now();

    // OpenMP matrix multiplication
    #pragma omp parallel for schedule(static)
    for (int i = 0; i < rowsA; i++) {
        for (int k = 0; k < colsA; k++) {
            for (int j = 0; j < colsB; j++) {
                C[i][j] += A[i][k] * B[k][j];
            }
        }
    }

    // Stop timer
    auto stop = high_resolution_clock::now();

    duration<double, milli> elapsed = stop - start;

    // Output result
    cout << fixed << setprecision(6);
    cout << "TIME " << elapsed.count() << "\n";

    cout << "THREADS " << threads << "\n";
    cout << "RESULT\n";

    for (int i = 0; i < rowsA; i++) {
        for (int j = 0; j < colsB; j++) {
            cout << C[i][j] << " ";
        }
        cout << "\n";
    }

    return 0;
}
