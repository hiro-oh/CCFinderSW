import java.nio.file.Files;
import java.nio.file.Path;
import java.util.List;

import treesitter.CaptureCategories;
import treesitter.Range;
import treesitter.TreeSitterCommentRemover;
import treesitter.TreeSitterExtractor;
import treesitter.TreeSitterRanges;

public class TreeSitterProbe {
    private static void printRanges(String label, List<Range> ranges, String source) {
        System.out.println(label + "=" + ranges.size());
        for (Range range : ranges) {
            int end = Math.min(range.endByte, source.length());
            String text = source.substring(range.startByte, end)
                    .replace("\\", "\\\\")
                    .replace("\r", "\\r")
                    .replace("\n", "\\n");
            System.out.println("  [" + range.startByte + "," + range.endByte + ") `" + text + "`");
        }
    }

    public static void main(String[] args) throws Exception {
        if (args.length != 4) {
            throw new IllegalArgumentException(
                    "usage: TreeSitterProbe <grammar> <query> <capture-categories> <source>");
        }

        Path grammar = Path.of(args[0]);
        Path query = Path.of(args[1]);
        Path categoriesFile = Path.of(args[2]);
        Path sourceFile = Path.of(args[3]);
        String source = Files.readString(sourceFile);

        CaptureCategories categories = CaptureCategories.load(categoriesFile);
        TreeSitterExtractor extractor =
                new TreeSitterExtractor("", query, grammar, categories);
        TreeSitterRanges ranges = extractor.extract(sourceFile.toString(), "UTF-8");

        printRanges("comments", ranges.commentRanges, source);
        printRanges("strings", ranges.stringRanges, source);
        printRanges("reserved", ranges.reservedRanges, source);
        System.out.println("removed-source-begin");
        System.out.print(TreeSitterCommentRemover.removeComments(
                sourceFile.toString(), "UTF-8", ranges.commentRanges));
        if (!source.endsWith("\n")) {
            System.out.println();
        }
        System.out.println("removed-source-end");
    }
}
