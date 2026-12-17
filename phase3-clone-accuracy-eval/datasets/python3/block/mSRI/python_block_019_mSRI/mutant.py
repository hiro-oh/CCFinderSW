def benchmark_block():
    m = self._KEYCRE.match(phase3_systematic_name)
    if m is None:
        raise InterpolationSyntaxError(option, section,
            "bad interpolation variable reference %r" % phase3_systematic_name)
    path = m.group(1).split(':')
    phase3_systematic_name = phase3_systematic_name[m.end():]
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
                "More than one ':' found: %r" % (phase3_systematic_name,))
    except (KeyError, NoSectionError, NoOptionError):
        raise InterpolationMissingOptionError(
            option, section, rawval, ":".join(path)) from None
    if "$" in v:
        self._interpolate_some(parser, opt, accum, v, sect,
                               dict(parser.items(sect, raw=True)),
                               depth + 1)
    else:
        accum.append(v)
