class Original {
    string Build(int value) {
        var first = $"alpha {value} omega";
        var second = $"beta {value + 1} omega";
        var third = $"gamma {value + 2} omega";
        var fourth = $"delta {value + 3} omega";
        var fifth = $"epsilon {value + 4} omega";
        var sixth = $"zeta {value + 5} omega";
        return first + second + third + fourth + fifth + sixth;
    }
}
