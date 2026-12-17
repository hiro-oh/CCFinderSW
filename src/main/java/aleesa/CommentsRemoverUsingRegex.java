package aleesa;

import common.FileAndString;
import common.JudgeCharset;

import java.io.IOException;
import java.util.regex.Matcher;
import java.util.regex.Pattern;

public class CommentsRemoverUsingRegex {

    private static final boolean DEBUG_MATCH_LOG = Boolean.parseBoolean(System.getProperty("ccfindersw.removal.debug", "false"));

    public static void main(String[] args) {
        new CommentsRemoverUsingRegex().runInstance(args);
    }

    private void runInstance(String[] args) {
        String target = "C:\\Users\\y-semura\\Desktop\\Test.java";
        String output = "C:\\Users\\y-semura\\Desktop\\TestSkipped.java";
        String comRegex = "/\\*[\\s\\S]*?\\*/|//((?![\\r\\n])[\\s\\S])*";
        String strRegex = "\\\"((?!\\\")[\\s\\S])*?\\\"";

        String source = "";
        try {
            source = JudgeCharset.readAll(target, "UTF-8");
        } catch (IOException e) {
            System.out.println(e);
        }
        String str = getCommentRemover(source, "UTF-8", comRegex, strRegex);
        FileAndString.writeAll(output, str);
    }

    //通常
    public static String getCommentRemover(String path, String charset, String COM, String STR) {
        String source = "";
        try {
            source = JudgeCharset.readAll(path, charset);
        } catch (IOException e) {
            System.out.println(e);
        }
        String removed = STR.equals("") ? removeComment(source, COM)
            : removeCommentAvoidString(source, COM, STR);
        logRemovalSummary(path, source, removed);
        return removed;
    }

    private static String removeComment(String source, String COM) {
        StringBuffer sb = new StringBuffer();
        Matcher m = Pattern.compile(COM).matcher(source);
        logFirstMatches("skipRegex", m, source);
        while (m.find()) {
            m.appendReplacement(sb, "");
            sb.append(m.group().replaceAll("\\S", " "));
        }
        m.appendTail(sb);
        return sb.toString();
    }

    private static String removeCommentAvoidString(String source, String COM, String STR) {
        String groupName = "str";
        STR = "(?<" + groupName + ">" + STR + ")";
        StringBuffer sb = new StringBuffer();
        Matcher m = Pattern.compile(COM + "|" + STR).matcher(source);
        logFirstMatches("skipRegex", Pattern.compile(COM).matcher(source), source);
        while (m.find()) {
            m.appendReplacement(sb, "");
            sb.append(m.group(groupName) == null
                    ? m.group().replaceAll("\\S", " ")
                    : m.group());
        }
        m.appendTail(sb);
        return sb.toString();
    }

    //recursive
    public static String getCommentRemoverRecursive(String path, String charset, String COM, String STR) {
        String source = "";
        try {
            source = JudgeCharset.readAll(path, charset);
        } catch (IOException e) {
            System.out.println(e);
        }
        String removed = STR.equals("") ? removeCommentRecursive(source, COM)
            : removeCommentAvoidStringRecursive(source, COM, STR);
        logRemovalSummary(path, source, removed);
        return removed;
    }

    private static String removeCommentRecursive(String source, String COM) {
        String beforeStr = "";
        Pattern p = Pattern.compile(COM);
        logFirstMatches("skipRegex", p.matcher(source), source);
        while (!beforeStr.equals(source)) {
            StringBuffer sb = new StringBuffer();
            beforeStr = source;
            Matcher m = p.matcher(source);
            while (m.find()) {
                m.appendReplacement(sb, "");
                sb.append(m.group().replaceAll("\\S", " "));
            }
            m.appendTail(sb);
            source = sb.toString();
        }
        return source;
    }

    private static String removeCommentAvoidStringRecursive(String source, String COM, String STR) {
        String beforeStr = "";
        String groupName = "str";
        STR = "(?<" + groupName + ">" + STR + ")";
        Pattern p = Pattern.compile(COM + "|" + STR);
        logFirstMatches("skipRegex", Pattern.compile(COM).matcher(source), source);
        while (!beforeStr.equals(source)) {
            StringBuffer sb = new StringBuffer();
            beforeStr = source;
            Matcher m = p.matcher(source);
            while (m.find()) {
                m.appendReplacement(sb, "");
                sb.append(m.group(groupName) == null
                        ? m.group().replaceAll("\\S", " ")
                        : m.group());
            }
            m.appendTail(sb);
            source = sb.toString();
        }
        return source;
    }

    private static void logFirstMatches(String label, Matcher matcher, String source) {
        if (!DEBUG_MATCH_LOG) {
            return;
        }
        int count = 0;
        while (matcher.find() && count < 3) {
            count++;
            String matched = matcher.group();
            System.out.println("[match] label=" + label + " index=" + count
                    + " start=" + matcher.start() + " end=" + matcher.end()
                    + " text=" + preview(matched));
        }
        if (count == 0) {
            System.out.println("[match] label=" + label + " none sourceLen=" + source.length());
        }
    }

    private static String preview(String text) {
        if (text == null) {
            return "null";
        }
        String normalized = text.replace("\r", "\\r").replace("\n", "\\n");
        if (normalized.length() <= 60) {
            return '"' + normalized + '"';
        }
        return '"' + normalized.substring(0, 30) + "..." + normalized.substring(normalized.length() - 30) + '"';
    }

    private static void logRemovalSummary(String path, String source, String removed) {
        if (!DEBUG_MATCH_LOG) {
            return;
        }
        System.out.println("[removedSource] path=" + path + " inputBytes=" + source.length()
                + " removedBytes=" + removed.length());
    }
}
