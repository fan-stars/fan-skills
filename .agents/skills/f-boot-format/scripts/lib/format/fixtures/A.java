package fixture;

import java.util.Map;
import java.util.ArrayList;
import java.util.List;
import java.util.HashMap;

public class A {
    public static void main(String[] args) {
        List<String> names = new ArrayList<>();
        Map<String, Integer> counts = new HashMap<>();
        for (String name : names) {
              counts.put( name,counts.getOrDefault(name,0)+1 );
        }
        System.out.println(counts);
    }
}
