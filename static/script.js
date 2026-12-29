const $ = (id) => document.getElementById(id);
const rowsA = $("rowsA");
const colsA = $("colsA");
const rowsB = $("rowsB");
const colsB = $("colsB");

const SVG_NS = "http://www.w3.org/2000/svg";

const CHART_COLORS = {
    sequential: "#3987ff",
    openmp: "#26b9df",
    mpi: "#8b70ed"
};

// MATRIX GENERATION

function randomValue() {
    return Math.floor(Math.random() * 9) + 1;
}

function validDimension(value) {
    const n = Number(value);
    return Number.isInteger(n) && n >= 1 && n <= 12 ? n : null;
}

function createMatrix(containerId, rows, cols, prefix) {
    const container = $(containerId);
    container.innerHTML = "";
    container.style.gridTemplateColumns =
        `repeat(${cols}, minmax(38px, 1fr))`;

    for (let i = 0; i < rows; i++) {
        for (let j = 0; j < cols; j++) {
            const input = document.createElement("input");
            input.type = "number";
            input.step = "any";
            input.value = randomValue();
            input.dataset.matrix = prefix;
            input.dataset.row = i;
            input.dataset.col = j;
            container.appendChild(input);
        }
    }
}

function generateMatrices() {
    const ra = validDimension(rowsA.value);
    const ca = validDimension(colsA.value);
    const cb = validDimension(colsB.value);

    if (!ra || !ca || !cb) {
        setStatus("Dimensions must be between 1 and 12.", "error");
        return;
    }

    rowsB.value = ca;

    createMatrix("matrixA", ra, ca, "A");
    createMatrix("matrixB", ca, cb, "B");

    $("sizeA").textContent = `${ra} × ${ca}`;
    $("sizeB").textContent = `${ca} × ${cb}`;

    $("resultMatrix").innerHTML =
        '<div class="empty-state">Your result matrix will appear here after execution.</div>';

    $("resultTime").textContent = "TIME: -- ms";
    $("fastest").textContent = "FASTEST: --";

    setStatus("New matrices generated.", "success");
}

// MATRIX INPUT

function readMatrix(containerId) {
    const inputs = [...$(containerId).querySelectorAll("input")];

    return inputs.map(input => {
        const value = Number(input.value);

        if (input.value.trim() === "" || !Number.isFinite(value)) {
            throw new Error("Enter a valid number in every matrix cell.");
        }

        return value;
    });
}

function getPayload() {
    const ra = validDimension(rowsA.value);
    const ca = validDimension(colsA.value);
    const rb = validDimension(rowsB.value);
    const cb = validDimension(colsB.value);

    if (!ra || !ca || !rb || !cb) {
        throw new Error("Invalid matrix dimensions.");
    }

    if (ca !== rb) {
        throw new Error("Columns A must equal Rows B.");
    }

    const threads = Number($("threads").value);
    const processes = Number($("processes").value);

    if (!Number.isInteger(threads) || threads < 1 || threads > 256) {
        throw new Error("OpenMP threads must be between 1 and 256.");
    }

    if (!Number.isInteger(processes) || processes < 1 || processes > 256) {
        throw new Error("MPI processes must be between 1 and 256.");
    }

    return {
        rowsA: ra,
        colsA: ca,
        rowsB: rb,
        colsB: cb,
        matrixA: readMatrix("matrixA"),
        matrixB: readMatrix("matrixB"),
        threads,
        processes
    };
}

// STATUS

function setStatus(message, type = "") {
    const status = $("status");
    status.textContent = message;
    status.className = `status-message ${type}`;
}

function selectedMode() {
    return document.querySelector(
        'input[name="mode"]:checked'
    ).value;
}

// DISPLAY RESULT

function displayResult(matrix) {
    const table = document.createElement("table");
    table.className = "result-table";

    matrix.forEach(row => {
        const tr = document.createElement("tr");

        row.forEach(value => {
            const td = document.createElement("td");
            td.textContent = Number(value).toFixed(2);
            tr.appendChild(td);
        });

        table.appendChild(tr);
    });

    $("resultMatrix").innerHTML = "";
    $("resultMatrix").appendChild(table);
}

// BACKEND REQUEST

async function sendRequest(endpoint, payload) {
    const response = await fetch(endpoint, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify(payload)
    });

    const data = await response.json();

    if (!response.ok || !data.ok) {
        throw new Error(data.error || "Backend execution failed.");
    }

    return data;
}

function setButtonsDisabled(disabled) {
    $("runBtn").disabled = disabled;
    $("compareBtn").disabled = disabled;
    $("generateBtn").disabled = disabled;
}

// RUN SELECTED MODE

async function runSelectedMode() {
    setButtonsDisabled(true);
    setStatus("Executing selected mode...");

    try {
        const payload = getPayload();
        payload.mode = selectedMode();

        const data = await sendRequest("/api/run", payload);

        displayResult(data.result);
        $("resultTime").textContent =
            `TIME: ${data.time_ms.toFixed(4)} ms`;

        setStatus(`${data.mode} execution completed successfully.`, "success");

    } catch (error) {
        setStatus(error.message, "error");

    } finally {
        setButtonsDisabled(false);
    }
}

// COMPARE ALL MODES

async function compareAllModes() {
    setButtonsDisabled(true);
    setStatus("Running all three execution modes...");

    try {
        const payload = getPayload();
        const data = await sendRequest("/api/compare", payload);

        $("fastest").textContent = `FASTEST: ${data.fastest}`;

        const sequential = data.results.find(
            item => item.mode === "Sequential"
        );

        if (sequential) {
            displayResult(sequential.result);
            $("resultTime").textContent =
                `SEQUENTIAL: ${sequential.time_ms.toFixed(4)} ms`;
        }

        setStatus("All execution modes completed successfully.", "success");

    } catch (error) {
        setStatus(error.message, "error");

    } finally {
        setButtonsDisabled(false);
    }
}

// SVG HELPER

function createSvgElement(tag, attributes = {}, content = "") {
    const element = document.createElementNS(SVG_NS, tag);

    Object.entries(attributes).forEach(([key, value]) => {
        element.setAttribute(key, value);
    });

    if (content !== "") {
        element.textContent = content;
    }

    return element;
}

// RENDER BENCHMARK CHART

function renderBenchmarkChart(results) {
    const container = $("benchmarkChart");

    if (!container) {
        console.error("benchmarkChart element not found.");
        return;
    }

    if (!Array.isArray(results) || results.length === 0) {
        container.textContent = "No benchmark data available.";
        return;
    }

    container.innerHTML = "";

    const width = 960;
    const height = 410;
    const margin = { top: 35, right: 30, bottom: 75, left: 90 };

    const plotWidth = width - margin.left - margin.right;
    const plotHeight = 285;
    const bottom = margin.top + plotHeight;

    const allValues = results.flatMap(item => [
        Number(item.sequential),
        Number(item.openmp),
        Number(item.mpi)
    ]);

    if (allValues.some(value => !Number.isFinite(value) || value < 0)) {
        container.textContent = "Invalid benchmark values.";
        return;
    }

    const maximum = Math.max(...allValues, 1);
    const maxY = Math.ceil(maximum * 1.1 / 100) * 100 || 100;

    const svg = createSvgElement("svg", {
        viewBox: `0 0 ${width} ${height}`,
        class: "benchmark-svg"
    });

    // GRID

    for (let i = 0; i <= 4; i++) {
        const value = maxY * i / 4;
        const y = bottom - value / maxY * plotHeight;

        svg.appendChild(createSvgElement("line", {
            x1: margin.left,
            y1: y,
            x2: width - margin.right,
            y2: y,
            stroke: "#293852",
            "stroke-dasharray": "4 5"
        }));

        svg.appendChild(createSvgElement("text", {
            x: margin.left - 12,
            y: y + 4,
            fill: "#a9b7ce",
            "font-size": 12,
            "text-anchor": "end"
        }, value.toFixed(0)));
    }

    // Y AXIS TITLE

    svg.appendChild(createSvgElement("text", {
        x: 22,
        y: margin.top + plotHeight / 2,
        fill: "#dce7f8",
        "font-size": 13,
        "text-anchor": "middle",
        transform: `rotate(-90 22 ${margin.top + plotHeight / 2})`
    }, "Execution Time (ms)"));

    // X AXIS

    svg.appendChild(createSvgElement("line", {
        x1: margin.left,
        y1: bottom,
        x2: width - margin.right,
        y2: bottom,
        stroke: "#52627c"
    }));

    const modes = [
        { key: "sequential", color: CHART_COLORS.sequential, label: "Sequential" },
        { key: "openmp", color: CHART_COLORS.openmp, label: "OpenMP" },
        { key: "mpi", color: CHART_COLORS.mpi, label: "MPI" }
    ];

    const groupWidth = plotWidth / results.length;
    const barWidth = 42;
    const barGap = 10;
    const totalBarWidth = 3 * barWidth + 2 * barGap;

    // BARS

    results.forEach((item, index) => {
        const center = margin.left + groupWidth * index + groupWidth / 2;
        const startX = center - totalBarWidth / 2;

        modes.forEach((mode, modeIndex) => {
            const value = Number(item[mode.key]);
            const barHeight = value / maxY * plotHeight;

            const x = startX + modeIndex * (barWidth + barGap);
            const y = bottom - barHeight;

            const bar = createSvgElement("rect", {
                x,
                y,
                width: barWidth,
                height: Math.max(barHeight, 1),
                rx: 4,
                fill: mode.color
            });

            bar.appendChild(createSvgElement(
                "title",
                {},
                `${mode.label}: ${value.toFixed(3)} ms`
            ));

            svg.appendChild(bar);

            svg.appendChild(createSvgElement("text", {
                x: x + barWidth / 2,
                y: Math.max(y - 9, 15),
                fill: "#ffffff",
                "font-size": 11,
                "text-anchor": "middle"
            }, value.toFixed(3)));
        });

        svg.appendChild(createSvgElement("text", {
            x: center,
            y: bottom + 27,
            fill: "#dce7f8",
            "font-size": 13,
            "text-anchor": "middle"
        }, `${item.size} × ${item.size}`));
    });

    // X AXIS TITLE

    svg.appendChild(createSvgElement("text", {
        x: margin.left + plotWidth / 2,
        y: height - 12,
        fill: "#dce7f8",
        "font-size": 13,
        "text-anchor": "middle"
    }, "Matrix Size"));

    container.appendChild(svg);

    console.log("Benchmark chart rendered successfully.");
}

// LOAD BENCHMARK DATA

async function loadBenchmarkChart() {
    const container = $("benchmarkChart");
    const refreshButton = $("refreshBenchmark");

    if (!container) {
        console.error("benchmarkChart is missing from HTML.");
        return;
    }

    if (refreshButton) refreshButton.disabled = true;

    container.textContent = "Loading benchmark data...";

    try {
        const response = await fetch("/api/benchmark-chart", {
            cache: "no-store"
        });

        if (!response.ok) {
            throw new Error(`HTTP error: ${response.status}`);
        }

        const data = await response.json();

        console.log("Benchmark data:", data);

        if (!data.ok) {
            throw new Error(data.error || "Benchmark data unavailable.");
        }

        renderBenchmarkChart(data.results);

    } catch (error) {
        console.error("Chart error:", error);
        container.textContent = `Chart loading failed: ${error.message}`;

    } finally {
        if (refreshButton) refreshButton.disabled = false;
    }
}

// EVENT LISTENERS

rowsA.addEventListener("change", generateMatrices);
colsA.addEventListener("change", generateMatrices);
colsB.addEventListener("change", generateMatrices);

$("generateBtn").addEventListener("click", generateMatrices);
$("runBtn").addEventListener("click", runSelectedMode);
$("compareBtn").addEventListener("click", compareAllModes);
$("refreshBenchmark").addEventListener("click", loadBenchmarkChart);

// INITIALIZE

generateMatrices();
loadBenchmarkChart();