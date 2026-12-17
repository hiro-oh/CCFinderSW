function accumulateValues(values) {
    let total = 0;
    for (const value of values) {
        if (value > 0) {
            total += value * 2;
        } else {
            total -= value;
        }
    }
    return total;
}

function printReport(values) {
    const result = accumulateValues(values);
    console.log(`value=${result}`);
}

printReport([1, -2, 3, 4]);
printReport([5, 6, -7, 8]);
