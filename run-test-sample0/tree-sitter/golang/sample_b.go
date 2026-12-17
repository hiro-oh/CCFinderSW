package main

import "fmt"

func accumulateValues(values []int) int {
	total := 0
	for _, value := range values {
		if value > 0 {
			total += value * 2
		} else {
			total -= value
		}
	}
	return total
}

func printReport(values []int) {
	result := accumulateValues(values)
	fmt.Println("value=", result)
}

func main() {
	printReport([]int{1, -2, 3, 4})
	printReport([]int{5, 6, -7, 8})
}
