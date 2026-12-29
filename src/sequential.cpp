
#include <algorithm>
#include <string>
#include <iostream>
#include <vector>
#include <chrono>
#include <iomanip>
#include <limits>
using namespace std;
using namespace chrono;
// Maximum supported matrix dimension
const int MAX_SIZE = 1000;
// Function to input matrix dimensions
void inputDimensions(int &rows, int &cols, string name) {
    while (true) {
        cout << "Enter rows of Matrix " << name << " (1-1000): ";
        cin >> rows;
        cout << "Enter columns of Matrix " << name << " (1-1000): ";
        cin >> cols;
        if (cin.fail()) {
            cin.clear();
            cin.ignore(numeric_limits<streamsize>::max(), '\n');
            cout << "\nInvalid input. Enter integers only.\n\n";
            continue;
        }
        if (rows >= 1 && rows <= MAX_SIZE &&
            cols >= 1 && cols <= MAX_SIZE) {
            break;
        }
        cout << "\nDimensions must be between 1 and 1000.\n\n";
    }
}
// Function to input matrix elements
void inputMatrix(vector<vector<double>> &matrix, string name) {
    int rows = matrix.size();
    int cols = matrix[0].size();
    cout << "\nEnter elements of Matrix " << name << ":\n";
    for (int i = 0; i < rows; i++) {
        for (int j = 0; j < cols; j++) {
            while (true) {
                cout << name << "[" << i << "][" << j << "]: ";
                if (cin >> matrix[i][j]) {
                    break;
                }
                cin.clear();
                cin.ignore(numeric_limits<streamsize>::max(), '\n');
                cout << "Invalid value. Please enter a number.\n";
            }
        }
    }
}
// Sequential matrix multiplication
void sequentialMultiply(
    const vector<vector<double>> &A,
    const vector<vector<double>> &B,
    vector<vector<double>> &C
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

// Function to display a matrix
void displayMatrix(
    const vector<vector<double>> &matrix,
    string name
) {

    int rows = matrix.size();
    int cols = matrix[0].size();

    const int DISPLAY_LIMIT = 20;

    cout << "\n" << name << ":\n";

    for (int i = 0; i < min(rows, DISPLAY_LIMIT); i++) {

        for (int j = 0; j < min(cols, DISPLAY_LIMIT); j++) {

            cout << setw(10) << fixed << setprecision(2)
                 << matrix[i][j] << " ";

        }

        if (cols > DISPLAY_LIMIT) {
            cout << "...";
        }

        cout << endl;
    }

    if (rows > DISPLAY_LIMIT) {
        cout << "... (remaining rows omitted)\n";
    }
}

int main() {

    int rowsA, colsA;
    int rowsB, colsB;

    cout << "========================================\n";
    cout << "   SEQUENTIAL MATRIX MULTIPLICATION\n";
    cout << "   Parallel and Distributed Computing\n";
    cout << "========================================\n\n";

    // Input dimensions
    inputDimensions(rowsA, colsA, "A");
    inputDimensions(rowsB, colsB, "B");

    // Check matrix compatibility
    if (colsA != rowsB) {

        cout << "\nError: Matrix multiplication is not possible.\n";

        cout << "Columns of A must equal rows of B.\n";

        cout << "Matrix A: " << rowsA << " x " << colsA << endl;
        cout << "Matrix B: " << rowsB << " x " << colsB << endl;

        return 1;
    }

    // Initialize matrices
    vector<vector<double>> A(
        rowsA, vector<double>(colsA, 0.0)
    );

    vector<vector<double>> B(
        rowsB, vector<double>(colsB, 0.0)
    );

    vector<vector<double>> C(
        rowsA, vector<double>(colsB, 0.0)
    );

    // Input matrix elements
    inputMatrix(A, "A");
    inputMatrix(B, "B");

    // Display input matrices
    displayMatrix(A, "Matrix A");
    displayMatrix(B, "Matrix B");

    // Start execution timer
    auto start = high_resolution_clock::now();

    // Perform sequential multiplication
    sequentialMultiply(A, B, C);

    // Stop execution timer
    auto stop = high_resolution_clock::now();

    // Calculate execution time
    duration<double, milli> duration = stop - start;

double executionTime = duration.count();
    // Display result
    displayMatrix(C, "Result Matrix C");

    // Display performance information
    cout << "\n========================================\n";
    cout << "          PERFORMANCE REPORT\n";
    cout << "========================================\n";

    cout << "Execution Mode    : Sequential\n";

    cout << "Matrix A Size     : "
         << rowsA << " x " << colsA << endl;

    cout << "Matrix B Size     : "
         << rowsB << " x " << colsB << endl;

    cout << "Result Matrix Size: "
         << rowsA << " x " << colsB << endl;

    cout << fixed << setprecision(3);

    cout << "Execution Time    : "
         << executionTime << " milliseconds\n";

    cout << "========================================\n";

    return 0;
}
