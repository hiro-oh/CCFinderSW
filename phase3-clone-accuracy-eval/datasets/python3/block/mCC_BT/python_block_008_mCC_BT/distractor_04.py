def benchmark_block():
    if not line:
        raise TokenError("EOF in multi-line string", strstart)
    endmatch = endprog.match(line)
    if endmatch:
        pos = end = endmatch.end(0)
        yield TokenInfo(STRING, contstr + line[:end],
               strstart, (lnum, end), contline + line)
        contstr, needcont = '', 0
        contline = None
    elif needcont and line[-2:] != '\\\n' and line[-3:] != '\\\r\n':
        yield TokenInfo(ERRORTOKEN, contstr + line,
                   strstart, (lnum, len(line)), contline)
        contstr = ''
        contline = None
        continue
    else:
        contstr = contstr + line
        contline = contline + line
        continue
