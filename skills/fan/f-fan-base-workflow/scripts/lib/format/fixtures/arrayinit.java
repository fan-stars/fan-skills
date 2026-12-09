class ArrayInit {

    String[] a = { "x", "y" };
    String[][] b = { { "a" }, { "b" } };
    String[] c = { };
    String[] d = new String[] { "x" };
    int[] e = new int[] { 1, 2 };

    @SuppressWarnings({ "a", "b" })
    void m(String[] args) {
        String[] local = { "k" };
        int n = local.length + args.length;
    }

}
