package fixture;

import java.util.List;
import java.util.Map;

public class Java25 {
    static void run() {
        try {
            throw new IllegalStateException("x");
        } catch (Exception _) {
            Map<String, List<String>> seen = null;
            System.out.println(seen);
        }
    }
}
