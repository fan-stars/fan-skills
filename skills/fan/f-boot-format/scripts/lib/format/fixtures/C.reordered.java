package fixture;

import java.util.List;
import java.util.ArrayList;

public class CReordered {
    static int run(List<String> names) {
        List<String> copy = new ArrayList<>(names);
        return copy.size();
    }
}
