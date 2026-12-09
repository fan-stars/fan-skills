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
                              String mode, List<Path> files) {
        System.err.println("not implemented yet");
        return 2;
    }

    private static int check(Map<String, String> o, Map<String, String> profile, List<Path> files) {
        System.err.println("not implemented yet");
        return 2;
    }
}
