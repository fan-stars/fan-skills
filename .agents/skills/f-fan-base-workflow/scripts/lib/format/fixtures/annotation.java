package fixture;

public class AnnotationOnly {
    @Deprecated(since = "1")
    static void run() {
        System.out.println("ok");
    }
}
