import static common.TokenName.DARK;
import static common.TokenName.IDENTIFIER;
import static common.TokenName.NUMBER;
import static common.TokenName.REAPER;
import static common.TokenName.SHADOW;
import static common.TokenName.STRING;
import static common.TokenName.getNewHash;

import java.nio.file.Files;
import java.nio.file.Path;

import clonedetector.classlist.Token;

public class NormalizedPrepProbe {
    public static void main(String[] args) throws Exception {
        if (args.length != 1) {
            throw new IllegalArgumentException(
                    "usage: NormalizedPrepProbe <ccfxprep>");
        }

        for (String line : Files.readAllLines(Path.of(args[0]))) {
            if (line.isEmpty()) {
                continue;
            }

            String raw = line.split("\t", 3)[2];
            int type = tokenType(raw);
            Token token = new Token(raw, 0, 0, 0, 0, type);
            int normalizedHash = getNewHash(true, token);

            if (type == IDENTIFIER && normalizedHash == SHADOW.hashCode()) {
                System.out.print(SHADOW);
            } else if (type == STRING && normalizedHash == DARK.hashCode()) {
                System.out.print(DARK);
            } else if (type == NUMBER && normalizedHash == REAPER.hashCode()) {
                System.out.print(REAPER);
            } else {
                System.out.print(raw);
            }
            System.out.print(' ');
        }
        System.out.println();
    }

    private static int tokenType(String raw) {
        if (raw.startsWith("id|")) {
            return IDENTIFIER;
        }
        if (raw.startsWith("l_string|")) {
            return STRING;
        }
        if (raw.startsWith("l_")) {
            return NUMBER;
        }
        return 0;
    }
}
