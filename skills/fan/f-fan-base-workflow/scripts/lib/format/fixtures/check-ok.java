package fixture;

import java.util.ArrayList;
import java.util.List;

public class CheckOk {
    static int run() {
        List<String> values = new ArrayList<>();
        values.add("ok");
        return values.size();
    }
}
