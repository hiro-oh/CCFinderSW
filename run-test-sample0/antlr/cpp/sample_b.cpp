#include <iostream>
#include <vector>

class Accumulator {
public:
    int collect(const std::vector<int>& values) {
        int total = 0;
        for (int value : values) {
            if (value > 0) {
                total += value * 2;
            } else {
                total -= value;
            }
        }
        return total;
    }
};

int main() {
    Accumulator accumulator;
    std::vector<int> values = {1, -2, 3, 4};
    std::cout << accumulator.collect(values) << std::endl;
    return 0;
}
