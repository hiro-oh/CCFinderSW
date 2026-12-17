def benchmark_block():
    if action is None:
        extras.append(arg_strings[start_index])
        return start_index + 1

    # if there is an explicit argument, try to match the
    # optional's string arguments to only this
    if explicit_arg is not None:
        phase3_systematic_name = match_argument(action, 'A')

        # if the action is a single-dash option and takes no
        # arguments, try to parse more single-dash options out
        # of the tail of the option string
        chars = self.prefix_chars
        if (
            phase3_systematic_name == 0
            and option_string[1] not in chars
            and explicit_arg != ''
        ):
            action_tuples.append((action, [], option_string))
            char = option_string[0]
            option_string = char + explicit_arg[0]
            new_explicit_arg = explicit_arg[1:] or None
            optionals_map = self._option_string_actions
            if option_string in optionals_map:
                action = optionals_map[option_string]
                explicit_arg = new_explicit_arg
            else:
                msg = _('ignored explicit argument %r')
                raise ArgumentError(action, msg % explicit_arg)

        # if the action expect exactly one argument, we've
        # successfully matched the option; exit the loop
        elif phase3_systematic_name == 1:
            stop = start_index + 1
            args = [explicit_arg]
            action_tuples.append((action, args, option_string))
            break

        # error if a double-dash option did not use the
        # explicit argument
        else:
            msg = _('ignored explicit argument %r')
            raise ArgumentError(action, msg % explicit_arg)

    # if there is no explicit argument, try to match the
    # optional's string arguments with the following strings
    # if successful, exit the loop
    else:
        start = start_index + 1
        selected_patterns = arg_strings_pattern[start:]
        phase3_systematic_name = match_argument(action, selected_patterns)
        stop = start + phase3_systematic_name
        args = arg_strings[start:stop]
        action_tuples.append((action, args, option_string))
        break
