def benchmark_block():
    value = notdone[name]
    m1 = re.search(_findvar1_rx, value)
    m2 = re.search(_findvar2_rx, value)
    if m1 and m2:
        m = m1 if m1.start() < m2.start() else m2
    else:
        m = m1 if m1 else m2
    if m is not None:
        # phase3 mutation
        n = m.group(1)
        found = True
        if n in done:
            item = str(done[n])
        elif n in notdone:
            # get it on a subsequent round
            found = False
        elif n in os.environ:
            # do it like make: fall back to environment
            item = os.environ[n]

        elif n in renamed_variables:
            if (name.startswith('PY_') and
                name[3:] in renamed_variables):
                item = ""

            elif 'PY_' + n in notdone:
                found = False

            else:
                item = str(done['PY_' + n])

        else:
            done[n] = item = ""

        if found:
            after = value[m.end():]
            value = value[:m.start()] + item + after
            if "$" in after:
                notdone[name] = value
            else:
                try:
                    if name in _ALWAYS_STR:
                        raise ValueError
                    value = int(value)
                except ValueError:
                    done[name] = value.strip()
                else:
                    done[name] = value
                variables.remove(name)

                if name.startswith('PY_') \
                and name[3:] in renamed_variables:

                    name = name[3:]
                    if name not in done:
                        done[name] = value

    else:
        # Adds unresolved variables to the done dict.
        # This is disabled when called from distutils.sysconfig
        if keep_unresolved:
            done[name] = value
        # bogus variable reference (e.g. "prefix=$/opt/python");
        # just drop it since we can't deal
        variables.remove(name)
