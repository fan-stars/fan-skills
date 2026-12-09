package fixture;

import java.util.Map;
import java.util.List;

public class Java25 {
    static void run() {
        try {
            throw new IllegalStateException("x");
        }
        catch (Exception _) {
            Map<String, List<String>> seen=null;
            System.out.println( seen );
        }
    }
}
