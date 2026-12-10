import java.util.List;
import org.eclipse.jface.text.IRegion;
import org.eclipse.text.edits.MultiTextEdit;
import org.eclipse.text.edits.TextEdit;

final class EditFilter {
    private EditFilter() { }

    static int keepOnly(TextEdit root, List<IRegion> allowed) {
        if (!(root instanceof MultiTextEdit)) {
            System.err.println("warn: edit root is not MultiTextEdit");
            return -1;
        }
        int dropped = 0;
        // getChildren() 返回数组快照，边遍历边 removeChild 安全
        for (TextEdit child : root.getChildren()) {
            if (child instanceof MultiTextEdit) {
                dropped += keepOnly(child, allowed);
                continue;
            }
            if (!contained(child.getOffset(), child.getLength(), allowed)) {
                root.removeChild(child);
                dropped++;
            }
        }
        return dropped;
    }

    private static boolean contained(int offset, int length, List<IRegion> allowed) {
        int end = offset + length;
        for (IRegion r : allowed) {
            int rEnd = r.getOffset() + r.getLength();
            if (r.getOffset() <= offset && end <= rEnd) return true;
        }
        return false;
    }
}
