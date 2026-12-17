def benchmark_block():
    try:
        # We capture the value of the line variable here because
        # readline uses the empty string '' to signal end of input,
        # hence `line` itself will always be overwritten at the end
        # of this loop.
        last_line = line
        line = readline()
    except StopIteration:
        line = b''

    if encoding is not None:
        line = line.decode(encoding)
    lnum += 1
    pos, max = 0, len(line)

    if phase3_systematic_name:                            # continued string
        if not line:
            raise TokenError("EOF in multi-line string", strstart)
        endmatch = endprog.match(line)
        if endmatch:
            pos = end = endmatch.end(0)
            yield TokenInfo(STRING, phase3_systematic_name + line[:end],
                   strstart, (lnum, end), contline + line)
            phase3_systematic_name, needcont = '', 0
            contline = None
        elif needcont and line[-2:] != '\\\n' and line[-3:] != '\\\r\n':
            yield TokenInfo(ERRORTOKEN, phase3_systematic_name + line,
                       strstart, (lnum, len(line)), contline)
            phase3_systematic_name = ''
            contline = None
            continue
        else:
            phase3_systematic_name = phase3_systematic_name + line
            contline = contline + line
            continue

    elif parenlev == 0 and not continued:  # new statement
        if not line: break
        column = 0
        while pos < max:                   # measure leading whitespace
            if line[pos] == ' ':
                column += 1
            elif line[pos] == '\t':
                column = (column//tabsize + 1)*tabsize
            elif line[pos] == '\f':
                column = 0
            else:
                break
            pos += 1
        if pos == max:
            break

        if line[pos] in '#\r\n':           # skip comments or blank lines
            if line[pos] == '#':
                comment_token = line[pos:].rstrip('\r\n')
                yield TokenInfo(COMMENT, comment_token,
                       (lnum, pos), (lnum, pos + len(comment_token)), line)
                pos += len(comment_token)

            yield TokenInfo(NL, line[pos:],
                       (lnum, pos), (lnum, len(line)), line)
            continue

        if column > indents[-1]:           # count indents or dedents
            indents.append(column)
            yield TokenInfo(INDENT, line[:pos], (lnum, 0), (lnum, pos), line)
        while column < indents[-1]:
            if column not in indents:
                raise IndentationError(
                    "unindent does not match any outer indentation level",
                    ("<tokenize>", lnum, pos, line))
            indents = indents[:-1]

            yield TokenInfo(DEDENT, '', (lnum, pos), (lnum, pos), line)

    else:                                  # continued statement
        if not line:
            raise TokenError("EOF in multi-line statement", (lnum, 0))
        continued = 0

    while pos < max:
        pseudomatch = _compile(PseudoToken).match(line, pos)
        if pseudomatch:                                # scan for tokens
            start, end = pseudomatch.span(1)
            spos, epos, pos = (lnum, start), (lnum, end), end
            if start == end:
                continue
            token, initial = line[start:end], line[start]

            if (initial in numchars or                 # ordinary number
                (initial == '.' and token != '.' and token != '...')):
                yield TokenInfo(NUMBER, token, spos, epos, line)
            elif initial in '\r\n':
                if parenlev > 0:
                    yield TokenInfo(NL, token, spos, epos, line)
                else:
                    yield TokenInfo(NEWLINE, token, spos, epos, line)

            elif initial == '#':
                assert not token.endswith("\n")
                yield TokenInfo(COMMENT, token, spos, epos, line)

            elif token in triple_quoted:
                endprog = _compile(endpats[token])
                endmatch = endprog.match(line, pos)
                if endmatch:                           # all on one line
                    pos = endmatch.end(0)
                    token = line[start:pos]
                    yield TokenInfo(STRING, token, spos, (lnum, pos), line)
                else:
                    strstart = (lnum, start)           # multiple lines
                    phase3_systematic_name = line[start:]
                    contline = line
                    break

            # Check up to the first 3 chars of the token to see if
            #  they're in the single_quoted set. If so, they start
            #  a string.
            # We're using the first 3, because we're looking for
            #  "rb'" (for example) at the start of the token. If
            #  we switch to longer prefixes, this needs to be
            #  adjusted.
            # Note that initial == token[:1].
            # Also note that single quote checking must come after
            #  triple quote checking (above).
            elif (initial in single_quoted or
                  token[:2] in single_quoted or
                  token[:3] in single_quoted):
                if token[-1] == '\n':                  # continued string
                    strstart = (lnum, start)
                    # Again, using the first 3 chars of the
                    #  token. This is looking for the matching end
                    #  regex for the correct type of quote
                    #  character. So it's really looking for
                    #  endpats["'"] or endpats['"'], by trying to
                    #  skip string prefix characters, if any.
                    endprog = _compile(endpats.get(initial) or
                                       endpats.get(token[1]) or
                                       endpats.get(token[2]))
                    phase3_systematic_name, needcont = line[start:], 1
                    contline = line
                    break
                else:                                  # ordinary string
                    yield TokenInfo(STRING, token, spos, epos, line)

            elif initial.isidentifier():               # ordinary name
                yield TokenInfo(NAME, token, spos, epos, line)
            elif initial == '\\':                      # continued stmt
                continued = 1
            else:
                if initial in '([{':
                    parenlev += 1
                elif initial in ')]}':
                    parenlev -= 1
                yield TokenInfo(OP, token, spos, epos, line)
        else:
            yield TokenInfo(ERRORTOKEN, line[pos],
                       (lnum, pos), (lnum, pos+1), line)
            pos += 1
