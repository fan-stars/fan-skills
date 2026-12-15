import java.io.OutputStream;
import java.io.PrintStream;
import java.nio.charset.StandardCharsets;
import java.nio.file.*;
import net.revelc.code.impsort.*;
import net.revelc.code.impsort.ex.ImpSortException;
import com.github.javaparser.ParserConfiguration.LanguageLevel;

final class ImpSorts {
    private ImpSorts() { }

    static String sort(String source, boolean removeUnused) throws Exception {
        Path tmp = Files.createTempFile("impsort", ".java");
        try {
            Files.writeString(tmp, source, StandardCharsets.UTF_8);
            Grouper grouper = new Grouper("*,java", "*", true, false, true);
            ImpSort sorter = new ImpSort(StandardCharsets.UTF_8, grouper,
                    removeUnused, false, LineEnding.KEEP, LanguageLevel.JAVA_25, false);
            PrintStream originalErr = System.err;
            try {
                // javaparser 失败时会往 stderr 打大段噪音；这里只保留一行 warn。
                System.setErr(new PrintStream(OutputStream.nullOutputStream()));
                Result result = sorter.parseFile(tmp);
                byte[] sorted = result.saveSorted(tmp);
                System.setErr(originalErr);
                if (sorted == null) return source;
                return new String(sorted, StandardCharsets.UTF_8);
            } catch (ImpSortException e) {
                System.setErr(originalErr);
                System.err.println("warn: import sort skipped (parse)");
                return source;
            } finally {
                System.setErr(originalErr);
            }
        } finally {
            Files.deleteIfExists(tmp);
        }
    }
}
