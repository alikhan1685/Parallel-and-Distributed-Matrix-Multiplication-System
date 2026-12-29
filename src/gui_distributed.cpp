
#include <iostream>
#include <vector>
#include <chrono>
#include <iomanip>
#include <cmath>
#include <mpi.h>

using namespace std;
using namespace chrono;

int main(int argc, char** argv) {
    MPI_Init(&argc, &argv);

    int rank, size;
    MPI_Comm_rank(MPI_COMM_WORLD, &rank);
    MPI_Comm_size(MPI_COMM_WORLD, &size);

    int rowsA = 0, colsA = 0, rowsB = 0, colsB = 0;
    int valid = 1;

    vector<double> A, B, C;

    if (rank == 0) {
        if (!(cin >> rowsA >> colsA >> rowsB >> colsB)) {
            valid = 0;
        }

        if (valid && (rowsA < 1 || colsA < 1 ||
                      rowsB < 1 || colsB < 1 ||
                      rowsA > 1000 || colsA > 1000 ||
                      rowsB > 1000 || colsB > 1000 ||
                      colsA != rowsB)) {
            valid = 0;
        }

        if (valid) {
            A.resize(rowsA * colsA);
            B.resize(rowsB * colsB);
            C.assign(rowsA * colsB, 0.0);

            for (double& value : A) {
                if (!(cin >> value) || !isfinite(value)) {
                    valid = 0;
                    break;
                }
            }

            for (double& value : B) {
                if (!valid) break;

                if (!(cin >> value) || !isfinite(value)) {
                    valid = 0;
                    break;
                }
            }
        }
    }

    MPI_Bcast(&valid, 1, MPI_INT, 0, MPI_COMM_WORLD);

    if (!valid) {
        if (rank == 0) {
            cerr << "Invalid matrix input or dimensions." << endl;
        }

        MPI_Finalize();
        return 1;
    }

    int dimensions[4];

    if (rank == 0) {
        dimensions[0] = rowsA;
        dimensions[1] = colsA;
        dimensions[2] = rowsB;
        dimensions[3] = colsB;
    }

    MPI_Bcast(dimensions, 4, MPI_INT, 0, MPI_COMM_WORLD);

    rowsA = dimensions[0];
    colsA = dimensions[1];
    rowsB = dimensions[2];
    colsB = dimensions[3];

    int n = rowsA;
    int m = colsA;
    int p = colsB;

    if (rank != 0) {
        B.resize(rowsB * colsB);
    }

    MPI_Bcast(B.data(), rowsB * colsB,
              MPI_DOUBLE, 0, MPI_COMM_WORLD);

    int baseRows = n / size;
    int remainingRows = n % size;

    vector<int> sendCounts(size);
    vector<int> sendDisplacements(size);
    vector<int> receiveCounts(size);
    vector<int> receiveDisplacements(size);

    int inputOffset = 0;
    int outputOffset = 0;

    for (int i = 0; i < size; i++) {
        int assignedRows =
            baseRows + (i < remainingRows ? 1 : 0);

        sendCounts[i] = assignedRows * m;
        sendDisplacements[i] = inputOffset;
        inputOffset += sendCounts[i];

        receiveCounts[i] = assignedRows * p;
        receiveDisplacements[i] = outputOffset;
        outputOffset += receiveCounts[i];
    }

    int localRows =
        baseRows + (rank < remainingRows ? 1 : 0);

    vector<double> localA(localRows * m);
    vector<double> localC(localRows * p, 0.0);

    MPI_Scatterv(
        rank == 0 ? A.data() : nullptr,
        sendCounts.data(),
        sendDisplacements.data(),
        MPI_DOUBLE,
        localA.data(),
        localRows * m,
        MPI_DOUBLE,
        0,
        MPI_COMM_WORLD
    );

    MPI_Barrier(MPI_COMM_WORLD);

    double start = MPI_Wtime();

    for (int i = 0; i < localRows; i++) {
        for (int k = 0; k < m; k++) {
            for (int j = 0; j < p; j++) {
                localC[i * p + j] +=
                    localA[i * m + k] * B[k * p + j];
            }
        }
    }

    MPI_Gatherv(
        localC.data(),
        localRows * p,
        MPI_DOUBLE,
        rank == 0 ? C.data() : nullptr,
        receiveCounts.data(),
        receiveDisplacements.data(),
        MPI_DOUBLE,
        0,
        MPI_COMM_WORLD
    );

    double localTime = MPI_Wtime() - start;
    double executionTime = 0.0;

    MPI_Reduce(
        &localTime,
        &executionTime,
        1,
        MPI_DOUBLE,
        MPI_MAX,
        0,
        MPI_COMM_WORLD
    );

    if (rank == 0) {
        cout << fixed << setprecision(6);

        cout << "TIME " << executionTime * 1000.0 << endl;
        cout << "PROCESSES " << size << endl;
        cout << "RESULT" << endl;

        for (int i = 0; i < n; i++) {
            for (int j = 0; j < p; j++) {
                cout << C[i * p + j] << " ";
            }
            cout << endl;
        }
    }

    MPI_Finalize();
    return 0;
}
