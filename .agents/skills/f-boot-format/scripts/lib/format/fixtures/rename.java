package fixture;

import java.util.Map;
import java.util.List;

class RenameOld {
    static int run(List<String> values, Map<String, Integer> counts) {
        int total=values.size( ) ;
        return  total + counts.size();
    }
}
