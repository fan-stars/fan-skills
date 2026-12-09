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
            try {
                String src = Files.readString(file, StandardCharsets.UTF_8);
                List<IRegion> regions = null;
                boolean hasRanges = true;
                if (!"new".equals(mode)) {
                    AstRanges.Expanded expanded = AstRanges.expand(src, parseRanges(o.get("ranges")));
                    regions = expanded.regions();
                    hasRanges = !regions.isEmpty();
                    if ("upstream".equals(mode) && !hasRanges) {
                        System.out.println("skip: no changed lines " + file);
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
                writeAtomic(file, formatted);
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

    private static int check(Map<String, String> o, Map<String, String> profile, List<Path> files) {
        System.err.println("not implemented yet");
        return 2;
    }
}
