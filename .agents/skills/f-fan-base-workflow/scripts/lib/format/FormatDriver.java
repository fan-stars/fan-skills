import java.io.IOException;
import java.nio.charset.StandardCharsets;
import java.nio.file.*;
import java.nio.file.attribute.PosixFilePermission;
import java.util.*;
import javax.xml.parsers.DocumentBuilderFactory;
import org.eclipse.jdt.core.ToolFactory;
import org.eclipse.jdt.core.formatter.CodeFormatter;
import org.eclipse.jdt.core.formatter.DefaultCodeFormatterConstants;
import org.eclipse.jface.text.Document;
import org.eclipse.jface.text.IRegion;
import org.eclipse.jface.text.Region;
import org.eclipse.text.edits.TextEdit;
import org.w3c.dom.*;

public final class FormatDriver {

    private static final Set<String> REQUIRED = Set.of(
            "lineSplit", "tabulation.char", "tabulation.size", "indentation.size",
            "alignment_for_parameters_in_method_declaration");

    public static void main(String[] args) {
        try {
            System.exit(run(args));
        } catch (Throwable t) {
            System.err.println("error: " + t.getClass().getSimpleName() + ": " + t.getMessage());
            System.exit(2);
        }
    }

    private static int run(String[] args) throws Exception {
        Map<String, String> opts = parse(args);
        if (opts.containsKey("dump-defaults")) {
            dumpDefaults();
            return 0;
        }
        Map<String, String> profile = loadProfile(Paths.get(require(opts, "profile")));
        String mode = require(opts, "mode");
        List<Path> files = files(opts);
        if (files.isEmpty()) { System.out.println("skip: no files"); return 0; }
        return switch (mode) {
            case "new", "modified", "upstream" -> format(opts, profile, mode, files);
            case "check" -> check(opts, profile, files);
            default -> { System.err.println("bad mode: " + mode); yield 2; }
        };
    }

    private static void dumpDefaults() {
        Map<String, String> d = DefaultCodeFormatterConstants.getEclipseDefaultSettings();
        d.entrySet().stream()
                .filter(e -> e.getKey().startsWith("org.eclipse.jdt.core.formatter."))
                .sorted(Map.Entry.comparingByKey())
                .forEach(e -> System.out.println(
                        e.getKey().substring("org.eclipse.jdt.core.formatter.".length()) + "=" + e.getValue()));
    }

    private static Map<String, String> loadProfile(Path xml) throws Exception {
        if (!Files.isRegularFile(xml)) throw new IOException("profile not found: " + xml);
        DocumentBuilderFactory f = DocumentBuilderFactory.newInstance();
        f.setFeature("http://apache.org/xml/features/disallow-doctype-decl", true);
        org.w3c.dom.Document doc = f.newDocumentBuilder().parse(xml.toFile());
        Map<String, String> out = new LinkedHashMap<>();
        NodeList list = doc.getElementsByTagName("setting");
        for (int i = 0; i < list.getLength(); i++) {
            Element e = (Element) list.item(i);
            String id = e.getAttribute("id");
            String value = e.getAttribute("value");
            if (id.isEmpty() || value.isEmpty()) throw new IOException("bad setting at index " + i);
            if (!id.startsWith("org.eclipse.jdt.core.formatter.")) continue;
            String key = id.substring("org.eclipse.jdt.core.formatter.".length());
            if (key.equals("comment.join_lines_in_comments")) {
                throw new IOException("invalid key: " + id + " (use join_lines_in_comments)");
            }
            out.put(key, value);
        }
        for (String k : REQUIRED) {
            if (!out.containsKey(k)) throw new IOException("missing required key: " + k);
        }
        return out;
    }

    private static Map<String, String> parse(String[] args) {
        Map<String, String> m = new LinkedHashMap<>();
        for (int i = 0; i < args.length; i++) {
            String a = args[i];
            if (a.startsWith("--")) {
                String key = a.substring(2);
                if (key.equals("dry-run") || key.equals("stdout") || key.equals("dump-defaults")) {
                    m.put(key, "1");
                } else {
                    m.put(key, args[++i]);
                }
            } else {
                m.computeIfAbsent("files", k -> "");
                m.put("files", m.get("files").isEmpty() ? a : m.get("files") + "\n" + a);
            }
        }
        return m;
    }

    private static String require(Map<String, String> o, String k) {
        String v = o.get(k);
        if (v == null || v.isEmpty()) throw new IllegalArgumentException("missing --" + k);
        return v;
    }

    private static List<Path> files(Map<String, String> o) {
        String raw = o.getOrDefault("files", "");
        if (raw.isEmpty()) return List.of();
        return Arrays.stream(raw.split("\n")).map(Paths::get).toList();
    }

    private static int format(Map<String, String> o, Map<String, String> profile,
                              String mode, List<Path> files) throws Exception {
        int status = 0;
        for (Path file : files) {
            if (Files.isSymbolicLink(file)) {
                System.out.println("skip: symlink " + file);
                continue;
            }
            try {
                String src = Files.readString(file, StandardCharsets.UTF_8);
                List<IRegion> regions = null;
                boolean hasRanges = true;
                if (!"new".equals(mode)) {
                    AstRanges.Expanded expanded = AstRanges.expand(src, parseRanges(o.get("ranges")));
                    regions = expanded.regions();
                    hasRanges = !regions.isEmpty();
                    if ("upstream".equals(mode) && !hasRanges) {
                        String reason = expanded.skipped() > 0 ? "skip: not a statement " : "skip: no changed lines ";
                        System.out.println(reason + file);
                        continue;
                    }
                }
                String formatted = hasRanges ? formatSource(profile, src, regions) : src;
                if (!"upstream".equals(mode)) {
                    formatted = ImpSorts.sort(formatted, removeUnused(mode));
                }
                if ("new".equals(mode) && !formatted.isEmpty() && !formatted.endsWith("\n")) {
                    formatted = formatted + "\n";
                }
                if (formatted.equals(src)) {
                    System.out.println(file + "\t" + mode + "\tno-change");
                    continue;
                }
                if (o.containsKey("dry-run")) {
                    System.out.println(file + "\t" + mode + "\tchanged");
                    continue;
                }
                if (o.containsKey("stdout")) {
                    System.out.print(formatted);
                    continue;
                }
                try {
                    writeAtomic(file, formatted);
                } catch (Exception e) {
                    status = 2;
                    if (System.getenv("FAN_FMT_DEBUG") != null) e.printStackTrace();
                    String detail = e.getClass().getSimpleName();
                    if (e.getMessage() != null && !e.getMessage().isEmpty()) detail += ": " + e.getMessage();
                    System.err.println(file + "\treason=write\t" + detail);
                    continue;
                }
                System.out.println(file + "\t" + mode + "\tchanged");
            } catch (Exception e) {
                status = 2;
                if (System.getenv("FAN_FMT_DEBUG") != null) e.printStackTrace();
                System.err.println(file + "\treason=parse\t" + e.getMessage());
            }
        }
        return status;
    }

    private static boolean removeUnused(String mode) {
        return "new".equals(mode);
    }

    private static String formatSource(Map<String, String> profile, String src,
                                       List<IRegion> regions) throws Exception {
        Map<String, String> options = new HashMap<>();
        profile.forEach((k, v) -> options.put("org.eclipse.jdt.core.formatter." + k, v));
        CodeFormatter formatter = ToolFactory.createCodeFormatter(options, ToolFactory.M_FORMAT_EXISTING);
        TextEdit edit = regions == null
                ? formatter.format(CodeFormatter.K_COMPILATION_UNIT, src, 0, src.length(), 0, "\n")
                : formatter.format(CodeFormatter.K_COMPILATION_UNIT, src,
                        regions.toArray(new IRegion[0]), 0, "\n");
        if (edit == null) throw new IllegalStateException("no edit");
        if (regions != null) {
            int dropped = EditFilter.keepOnly(edit, regions);
            if (dropped > 0) System.err.println("warn: dropped out-of-range edit x" + dropped);
        }
        Document doc = new Document(src);
        edit.apply(doc);
        return doc.get();
    }

    private static void writeAtomic(Path file, String content) throws IOException {
        Path abs = file.toAbsolutePath();
        Set<PosixFilePermission> perms = null;
        try { perms = Files.getPosixFilePermissions(abs); } catch (UnsupportedOperationException ignored) { }
        Path tmp = Files.createTempFile(abs.getParent(), ".fmt", ".tmp");
        Files.writeString(tmp, content, StandardCharsets.UTF_8);
        if (perms != null) Files.setPosixFilePermissions(tmp, perms);
        Files.move(tmp, abs, StandardCopyOption.REPLACE_EXISTING, StandardCopyOption.ATOMIC_MOVE);
    }

    private static boolean within(int line, List<int[]> ranges) {
        for (int[] r : ranges) if (line >= r[0] && line <= r[1]) return true;
        return false;
    }

    private static List<int[]> parseRanges(String raw) {
        List<int[]> out = new ArrayList<>();
        if (raw == null || raw.isBlank()) return out;
        for (String part : raw.split(",")) {
            String[] p = part.split(":");
            out.add(new int[]{Integer.parseInt(p[0]), Integer.parseInt(p[1])});
        }
        return out;
    }

    record Problem(String rule, String line, String message) { }

    private static int check(Map<String, String> o, Map<String, String> profile,
                             List<Path> files) throws Exception {
        String tier = require(o, "tier");
        Path oldDir = o.containsKey("old-dir") ? Paths.get(o.get("old-dir")) : null;
        Path root = Paths.get("").toAbsolutePath().normalize();
        int violations = 0;
        for (Path file : files) {
            String display = root.relativize(file.toAbsolutePath().normalize()).toString();
            String src = Files.readString(file, StandardCharsets.UTF_8);
            Path old = oldDir == null ? null : oldDir.resolve(display);
            List<Problem> problems = new ArrayList<>();
            if (src.contains("\r\n")) problems.add(new Problem("crlf", "", "CRLF line ending"));
            if (src.contains("\t")) problems.add(new Problem("tab", "", "tab character"));
            if (!src.endsWith("\n") && "a".equals(tier))
                problems.add(new Problem("eof-newline", "", "missing final newline"));
            String[] lines = src.split("\n", -1);
            List<int[]> changed = parseRanges(o.get("ranges"));
            for (int i = 0; i < lines.length; i++) {
                if (!"a".equals(tier) && !within(i + 1, changed)) continue;
                if (lines[i].endsWith(" "))
                    problems.add(new Problem("trailing-space", String.valueOf(i + 1), "trailing space"));
                if (i > 0 && lines[i].isEmpty() && lines[i - 1].isEmpty())
                    problems.add(new Problem("blank-lines", String.valueOf(i + 1), "consecutive blank lines"));
            }
            if (!"c".equals(tier)) {
                String sorted = ImpSorts.sort(src, "a".equals(tier));
                if (!sorted.equals(src)) problems.add(new Problem("import-sort", "", "imports not grouped/sorted"));
                if (hasDuplicateImports(src)) problems.add(new Problem("import-duplicate", "", "duplicate import"));
                if ("a".equals(tier) && hasWildcardImport(src))
                    problems.add(new Problem("import-wildcard", "", "wildcard import"));
                if ("b".equals(tier) && old != null && Files.exists(old)
                        && !newWildcards(old, src).isEmpty())
                    problems.add(new Problem("import-wildcard", "", "new wildcard import"));
            }
            if ("c".equals(tier) && old != null && Files.exists(old)) {
                List<String> before = imports(Files.readString(old, StandardCharsets.UTF_8));
                List<String> after = imports(src);
                if (hasRemovedImport(before, after))
                    problems.add(new Problem("import-removed", "", "existing import removed"));
                else if (!isSubsequence(before, after))
                    problems.add(new Problem("import-reordered", "", "existing imports reordered"));
                if (!newWildcards(old, src).isEmpty())
                    problems.add(new Problem("import-wildcard", "", "new wildcard import"));
            }
            for (Problem p : problems) {
                System.out.println(display + ":" + p.line() + ":" + p.rule() + ": " + p.message());
            }
            violations += problems.size();
        }
        return violations == 0 ? 0 : 1;
    }

    /** 本次新增的通配 import（`--old-dir` 的 HEAD 版本为准）。 */
    private static List<String> newWildcards(Path old, String src) throws IOException {
        List<String> before = imports(Files.readString(old, StandardCharsets.UTF_8));
        List<String> out = new ArrayList<>();
        for (String item : imports(src)) {
            if (item.endsWith(".*;") && !before.contains(item)) out.add(item);
        }
        return out;
    }

    private static boolean hasDuplicateImports(String src) {
        Set<String> seen = new HashSet<>();
        for (String i : imports(src)) if (!seen.add(i)) return true;
        return false;
    }

    private static boolean hasWildcardImport(String src) {
        for (String i : imports(src)) if (i.endsWith(".*;")) return true;
        return false;
    }

    private static List<String> imports(String src) {
        List<String> out = new ArrayList<>();
        for (String line : src.split("\n")) {
            if (line.startsWith("import ")) out.add(line.trim());
        }
        return out;
    }

    /** 旧 import 是否有一条在新文件里找不到对应项（多重集比较，重复 import 也计入）。 */
    private static boolean hasRemovedImport(List<String> before, List<String> after) {
        Map<String, Integer> remaining = new HashMap<>();
        for (String item : after) remaining.merge(item, 1, Integer::sum);
        for (String item : before) {
            Integer count = remaining.get(item);
            if (count == null || count == 0) return true;
            remaining.put(item, count - 1);
        }
        return false;
    }

    private static boolean isSubsequence(List<String> before, List<String> after) {
        int i = 0;
        for (String a : after) {
            if (i < before.size() && before.get(i).equals(a)) i++;
        }
        return i == before.size();
    }
}
