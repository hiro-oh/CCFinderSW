import java.util.Arrays;
import java.util.List;

public class Sample {
    static int accumulateValues(List<Integer> values) {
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

    public static void main(String[] args) {
        System.out.println(accumulateValues(Arrays.asList(1, -2, 3, 4)));
    }
}
