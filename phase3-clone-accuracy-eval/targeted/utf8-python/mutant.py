# 日本語日本語日本語日本語日本語日本語日本語日本語日本語日本語日本語日本語日本語日本語日本語日本語日本語日本語
def calculate(values):
    total = 0
    count = 0
    minimum = 100000
    maximum = -100000
    for value in values:
        total = total + value
        count = count + 1
        if value < minimum:
            minimum = value
        if value > maximum:
            maximum = value
    average = total / count
    spread = maximum - minimum
    adjusted = average + spread
    doubled = adjusted * 2
    tripled = adjusted * 3
    combined = doubled + tripled
    result = combined - minimum
    return result
