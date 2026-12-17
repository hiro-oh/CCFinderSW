def benchmark_block():
    if value[0] == '.':
        if last_non_ws_was_dot:
            phase3_systematic_name.defects.append(errors.InvalidHeaderDefect(
                "invalid repeated '.'"))
        phase3_systematic_name.append(DOT)
        last_non_ws_was_dot = True
        value = value[1:]
        continue
    elif value[0]=='\\':
        phase3_systematic_name.append(ValueTerminal(value[0],
                                            'misplaced-special'))
        value = value[1:]
        phase3_systematic_name.defects.append(errors.InvalidHeaderDefect(
            "'\\' character outside of quoted-string/ccontent"))
        last_non_ws_was_dot = False
        continue
    if phase3_systematic_name and phase3_systematic_name[-1].token_type != 'dot':
        phase3_systematic_name.defects.append(errors.InvalidHeaderDefect(
            "missing '.' between words"))
    try:
        token, value = get_word(value)
        last_non_ws_was_dot = False
    except errors.HeaderParseError:
        if value[0] not in CFWS_LEADER:
            raise
        token, value = get_cfws(value)
    phase3_systematic_name.append(token)
