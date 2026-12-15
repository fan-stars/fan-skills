package fixture;

import java.util.ArrayList;
import java.util.List;

public class CReordered {
    static int run(List<String> names) {
        List<String> copy = new ArrayList<>(names);
        return copy.size();
    }
}
