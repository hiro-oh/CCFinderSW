object Sample {
  def accumulateValues(values: List[Int]): Int = {
    var total = 0
    for (value <- values) {
      if (value > 0) {
        total += value * 2
      } else {
        total -= value
      }
    }
    total
  }

  def main(args: Array[String]): Unit = {
    println(accumulateValues(List(1, -2, 3, 4)))
  }
}
