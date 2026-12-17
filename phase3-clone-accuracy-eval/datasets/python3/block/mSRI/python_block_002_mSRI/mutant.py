def benchmark_block():
    c = this[1]
    if c == "g":
        phase3_systematic_name = ""
        if not s.match("<"):
            raise s.error("missing <")
        phase3_systematic_name = s.getuntil(">", "group name")
        if phase3_systematic_name.isidentifier():
            try:
                index = groupindex[phase3_systematic_name]
            except KeyError:
                raise IndexError("unknown group name %r" % phase3_systematic_name)
        else:
            try:
                index = int(phase3_systematic_name)
                if index < 0:
                    raise ValueError
            except ValueError:
                raise s.error("bad character in group name %r" % phase3_systematic_name,
                              len(phase3_systematic_name) + 1) from None
            if index >= MAXGROUPS:
                raise s.error("invalid group reference %d" % index,
                              len(phase3_systematic_name) + 1)
        addgroup(index, len(phase3_systematic_name) + 1)
    elif c == "0":
        if s.next in OCTDIGITS:
            this += sget()
            if s.next in OCTDIGITS:
                this += sget()
        lappend(chr(int(this[1:], 8) & 0xff))
    elif c in DIGITS:
        isoctal = False
        if s.next in DIGITS:
            this += sget()
            if (c in OCTDIGITS and this[2] in OCTDIGITS and
                s.next in OCTDIGITS):
                this += sget()
                isoctal = True
                c = int(this[1:], 8)
                if c > 0o377:
                    raise s.error('octal escape value %s outside of '
                                  'range 0-0o377' % this, len(this))
                lappend(chr(c))
        if not isoctal:
            addgroup(int(this[1:]), len(this) - 1)
    else:
        try:
            this = chr(ESCAPES[this][1])
        except KeyError:
            if c in ASCIILETTERS:
                raise s.error('bad escape %s' % this, len(this))
        lappend(this)
