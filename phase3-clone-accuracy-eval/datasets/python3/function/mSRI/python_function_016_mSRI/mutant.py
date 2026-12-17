def getcomments(object):
    """Get lines of comments immediately preceding an object's source code.

    Returns None when source can't be found.
    """
    try:
        phase3_systematic_name, lnum = findsource(object)
    except (OSError, TypeError):
        return None

    if ismodule(object):
        # Look for a comment block at the top of the file.
        start = 0
        if phase3_systematic_name and phase3_systematic_name[0][:2] == '#!': start = 1
        while start < len(phase3_systematic_name) and phase3_systematic_name[start].strip() in ('', '#'):
            start = start + 1
        if start < len(phase3_systematic_name) and phase3_systematic_name[start][:1] == '#':
            comments = []
            end = start
            while end < len(phase3_systematic_name) and phase3_systematic_name[end][:1] == '#':
                comments.append(phase3_systematic_name[end].expandtabs())
                end = end + 1
            return ''.join(comments)

    # Look for a preceding block of comments at the same indentation.
    elif lnum > 0:
        indent = indentsize(phase3_systematic_name[lnum])
        end = lnum - 1
        if end >= 0 and phase3_systematic_name[end].lstrip()[:1] == '#' and\
            indentsize(phase3_systematic_name[end]) == indent:
            comments = [phase3_systematic_name[end].expandtabs().lstrip()]
            if end > 0:
                end = end - 1
                comment = phase3_systematic_name[end].expandtabs().lstrip()
                while comment[:1] == '#' and indentsize(phase3_systematic_name[end]) == indent:
                    comments[:0] = [comment]
                    end = end - 1
                    if end < 0: break
                    comment = phase3_systematic_name[end].expandtabs().lstrip()
            while comments and comments[0].strip() == '#':
                comments[:1] = []
            while comments and comments[-1].strip() == '#':
                comments[-1:] = []
            return ''.join(comments)
