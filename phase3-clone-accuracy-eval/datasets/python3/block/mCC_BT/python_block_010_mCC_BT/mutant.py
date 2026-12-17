def benchmark_block():
    if value[0] == '.':
        if last_non_ws_was_dot:
            obs_local_part.defects.append(errors.InvalidHeaderDefect(
                # phase3 mutation
                "invalid repeated '.'"))
        obs_local_part.append(DOT)
        last_non_ws_was_dot = True
        value = value[1:]
        continue
    elif value[0]=='\\':
        obs_local_part.append(ValueTerminal(value[0],
                                            'misplaced-special'))
        value = value[1:]
        obs_local_part.defects.append(errors.InvalidHeaderDefect(
            "'\\' character outside of quoted-string/ccontent"))
        last_non_ws_was_dot = False
        continue
    if obs_local_part and obs_local_part[-1].token_type != 'dot':
        obs_local_part.defects.append(errors.InvalidHeaderDefect(
            "missing '.' between words"))
    try:
        token, value = get_word(value)
        last_non_ws_was_dot = False
    except errors.HeaderParseError:
        if value[0] not in CFWS_LEADER:
            raise
        token, value = get_cfws(value)
    obs_local_part.append(token)
