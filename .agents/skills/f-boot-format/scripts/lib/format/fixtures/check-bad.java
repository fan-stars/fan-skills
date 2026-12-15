package fixture;

import java.util.Map;
import java.util.List;

public class CheckBad {
    static int run(List<String> values, Map<String, Integer> counts) {
        return values.size() + counts.size();
    }
}
