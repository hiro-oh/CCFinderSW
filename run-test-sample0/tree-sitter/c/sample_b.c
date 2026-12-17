#include <stdio.h>

int accumulate_values(int limit) {
    int total = 0;
    for (int i = 0; i < limit; i++) {
        if (i % 2 == 0) {
            total += i * 2;
        } else {
            total += i + 3;
        }
    }
    return total;
}

void print_report(int limit) {
    int value = accumulate_values(limit);
    printf("value=%d\n", value);
}

int main(void) {
    print_report(12);
    print_report(18);
    return 0;
}
