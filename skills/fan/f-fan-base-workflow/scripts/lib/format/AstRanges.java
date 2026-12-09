import java.util.*;
import org.eclipse.jdt.core.compiler.IProblem;
import org.eclipse.jdt.core.dom.*;
import org.eclipse.jface.text.IRegion;
import org.eclipse.jface.text.Region;

final class AstRanges {
    private AstRanges() { }

    private static final int MAX_REGION = 4000;

    /** 扩展结果：有效区间、因「不在语句内」与「区间过大」被跳过的 hunk 数。 */
    record Expanded(List<IRegion> regions, int notStatement, int tooLarge) { }

    /** 四个 mode 的统一解析门：错误级 problem 直接失败。 */
    static void parseOrThrow(String src) {
        parse(src);
    }

    static Expanded expand(String src, List<int[]> lines) {
        CompilationUnit cu = parse(src);
        if (lines.isEmpty()) return new Expanded(List.of(), 0, 0);
        int[] starts = lineStarts(src);
        List<IRegion> out = new ArrayList<>();
        int notStatement = 0;
        int tooLarge = 0;
        for (int[] lr : lines) {
            if (lr[0] < 1 || lr[0] > starts.length || lr[1] < lr[0]) { notStatement++; continue; }
            int start = starts[lr[0] - 1];
            // 行尾换行不纳入区间，否则最小覆盖节点恒为 Block
            int end = lr[1] < starts.length ? starts[lr[1]] - 1 : src.length();
            ASTNode target = statementFor(cu, start, end);
            if (target == null) {
                System.err.println("warn: not on statement " + lr[0] + ":" + lr[1]);
                notStatement++;
                continue;
            }
            out.add(new Region(target.getStartPosition(), target.getLength()));
        }
        List<IRegion> kept = new ArrayList<>();
        for (IRegion r : merge(out)) {
            if (r.getLength() > MAX_REGION) {
                System.err.println("warn: range too large " + r.getOffset() + ":" + r.getLength());
                tooLarge++;
                continue;
            }
            kept.add(r);
        }
        return new Expanded(kept, notStatement, tooLarge);
    }

    private static CompilationUnit parse(String src) {
        ASTParser parser = ASTParser.newParser(AST.getJLSLatest());
        parser.setSource(src.toCharArray());
        parser.setKind(ASTParser.K_COMPILATION_UNIT);
        CompilationUnit cu = (CompilationUnit) parser.createAST(null);
        for (IProblem problem : cu.getProblems()) {
            if (problem.isError()) throw new IllegalStateException("ast parse error: " + problem.getMessage());
        }
        return cu;
    }

    /** 先取完全落在区间内的最深节点；取不到再取包含区间的最小节点，向上找 Statement（排除 Block）。 */
    private static ASTNode statementFor(CompilationUnit cu, int start, int end) {
        ASTNode node = deepestInside(cu, start, end);
        if (node == null) node = smallestContaining(cu, start, end);
        for (ASTNode cur = node; cur != null; cur = cur.getParent()) {
            if (cur instanceof Statement && !(cur instanceof Block)) return cur;
            if (cur instanceof MethodDeclaration || cur instanceof Initializer
                    || cur instanceof TypeDeclaration) return null;
        }
        return null;
    }

    private static ASTNode deepestInside(CompilationUnit cu, int start, int end) {
        final ASTNode[] best = {null};
        final int[] bestDepth = {-1};
        cu.accept(new ASTVisitor() {
            private int depth;

            @Override public void preVisit(ASTNode node) {
                depth++;
                int s = node.getStartPosition();
                if (start <= s && s + node.getLength() <= end && depth > bestDepth[0]) {
                    bestDepth[0] = depth;
                    best[0] = node;
                }
            }

            @Override public void postVisit(ASTNode node) { depth--; }
        });
        return best[0];
    }

    private static ASTNode smallestContaining(CompilationUnit cu, int start, int end) {
        final ASTNode[] best = {null};
        cu.accept(new ASTVisitor() {
            @Override public void preVisit(ASTNode node) {
                int s = node.getStartPosition();
                if (s <= start && end <= s + node.getLength()
                        && (best[0] == null || node.getLength() < best[0].getLength())) {
                    best[0] = node;
                }
            }
        });
        return best[0];
    }

    private static List<IRegion> merge(List<IRegion> in) {
        in.sort(Comparator.comparingInt(IRegion::getOffset));
        List<IRegion> out = new ArrayList<>();
        for (IRegion r : in) {
            if (!out.isEmpty()) {
                IRegion last = out.get(out.size() - 1);
                if (r.getOffset() <= last.getOffset() + last.getLength()) {
                    int end = Math.max(last.getOffset() + last.getLength(), r.getOffset() + r.getLength());
                    out.set(out.size() - 1, new Region(last.getOffset(), end - last.getOffset()));
                    continue;
                }
            }
            out.add(r);
        }
        return out;
    }

    private static int[] lineStarts(String src) {
        List<Integer> starts = new ArrayList<>();
        starts.add(0);
        for (int i = 0; i < src.length(); i++) if (src.charAt(i) == '\n') starts.add(i + 1);
        return starts.stream().mapToInt(Integer::intValue).toArray();
    }
}
