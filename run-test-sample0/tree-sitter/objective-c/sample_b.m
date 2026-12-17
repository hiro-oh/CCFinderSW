#import <Foundation/Foundation.h>

int accumulateValues(NSArray<NSNumber *> *values) {
    int total = 0;
    for (NSNumber *number in values) {
        int value = [number intValue];
        if (value > 0) {
            total += value * 2;
        } else {
            total -= value;
        }
    }
    return total;
}

int main(int argc, const char * argv[]) {
    @autoreleasepool {
        NSArray *values = @[@1, @-2, @3, @4];
        NSLog(@"value=%d", accumulateValues(values));
    }
    return 0;
}
