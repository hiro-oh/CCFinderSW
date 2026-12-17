class Mutant {
    string Build(int number) {
        var one = $"changed {number} text";
        var two = $"changed {number + 10} text";
        var three = $"changed {number + 20} text";
        var four = $"changed {number + 30} text";
        var five = $"changed {number + 40} text";
        var six = $"changed {number + 50} text";
        return one + two + three + four + five + six;
    }
}
