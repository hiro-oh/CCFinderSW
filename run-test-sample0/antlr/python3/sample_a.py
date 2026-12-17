def accumulate_values(values):
    total = 0
    for value in values:
        if value > 0:
            total += value * 2
        else:
            total -= value
    return total


def print_report(values):
    result = accumulate_values(values)
    print(f"value={result}")


print_report([1, -2, 3, 4])
print_report([5, 6, -7, 8])
