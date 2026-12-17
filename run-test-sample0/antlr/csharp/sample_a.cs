using System;
using System.Collections.Generic;

public class Accumulator {
    public int Collect(List<int> values) {
        int total = 0;
        foreach (int value in values) {
            if (value > 0) {
                total += value * 2;
            } else {
                total -= value;
            }
        }
        return total;
    }

    public static void Main() {
        var accumulator = new Accumulator();
        Console.WriteLine(accumulator.Collect(new List<int> { 1, -2, 3, 4 }));
    }
}
