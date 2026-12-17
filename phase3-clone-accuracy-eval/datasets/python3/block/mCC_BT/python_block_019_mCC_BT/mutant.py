def benchmark_block():
    m = self._KEYCRE.match(rest)
    if m is None:
        raise InterpolationSyntaxError(option, section,
            # phase3 mutation
            "bad interpolation variable reference %r" % rest)
    path = m.group(1).split(':')
    rest = rest[m.end():]
    sect = section
    opt = option
    try:
        if len(path) == 1:
            opt = parser.optionxform(path[0])
            v = map[opt]
        elif len(path) == 2:
            sect = path[0]
            opt = parser.optionxform(path[1])
            v = parser.get(sect, opt, raw=True)
        else:
            raise InterpolationSyntaxError(
                option, section,
                "More than one ':' found: %r" % (rest,))
    except (KeyError, NoSectionError, NoOptionError):
        raise InterpolationMissingOptionError(
            option, section, rawval, ":".join(path)) from None
    if "$" in v:
        self._interpolate_some(parser, opt, accum, v, sect,
                               dict(parser.items(sect, raw=True)),
                               depth + 1)
    else:
        accum.append(v)
