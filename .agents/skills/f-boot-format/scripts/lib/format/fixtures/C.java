package fixture;

import java.util.Map;
import java.util.List;

public class C {
    static int run(List<String> names, Map<String, Integer> counts) {
        int total = 0;
        for (String name : names) {
            counts.put(name, counts.getOrDefault(name, 0) + 1);
        }
        total += Math.addExact(
                counts.getOrDefault( "a",0 ),
                counts.getOrDefault( "b",0 ) );
        System.out.println( total );
        return total;
    }
}
