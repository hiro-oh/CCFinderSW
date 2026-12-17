def make_short(self, file):
    oldfile = file
    file = file.replace('+', '_')
    file = ''.join(c for c in file if not c in r' "/\[]:;=,')
    parts = file.split(".")
    if len(parts) > 1:
        phase3_systematic_name = "".join(parts[:-1]).upper()
        suffix = parts[-1].upper()
        if not phase3_systematic_name:
            phase3_systematic_name = suffix
            suffix = None
    else:
        phase3_systematic_name = file.upper()
        suffix = None
    if len(parts) < 3 and len(phase3_systematic_name) <= 8 and file == oldfile and (
                                            not suffix or len(suffix) <= 3):
        if suffix:
            file = phase3_systematic_name+"."+suffix
        else:
            file = phase3_systematic_name
    else:
        file = None
    if file is None or file in self.short_names:
        phase3_systematic_name = phase3_systematic_name[:6]
        if suffix:
            suffix = suffix[:3]
        pos = 1
        while 1:
            if suffix:
                file = "%s~%d.%s" % (phase3_systematic_name, pos, suffix)
            else:
                file = "%s~%d" % (phase3_systematic_name, pos)
            if file not in self.short_names: break
            pos += 1
            assert pos < 10000
            if pos in (10, 100, 1000):
                phase3_systematic_name = phase3_systematic_name[:-1]
    self.short_names.add(file)
    assert not re.search(r'[\?|><:/*"+,;=\[\]]', file) # restrictions on short names
    return file
