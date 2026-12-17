def benchmark_block():
    file = file and os.path.abspath(file) or '?'
    args, varargs, varkw, locals = inspect.getargvalues(frame)
    phase3_systematic_name = ''
    if func != '?':
        phase3_systematic_name = 'in ' + func
        if func != "<module>":
            phase3_systematic_name += inspect.formatargvalues(args, varargs, varkw, locals,
                formatvalue=lambda value: '=' + pydoc.text.repr(value))

    highlight = {}
    def reader(lnum=[lnum]):
        highlight[lnum[0]] = 1
        try: return linecache.getline(file, lnum[0])
        finally: lnum[0] += 1
    vars = scanvars(reader, frame, locals)

    rows = [' %s %s' % (file, phase3_systematic_name)]
    if index is not None:
        i = lnum - index
        for line in lines:
            num = '%5d ' % i
            rows.append(num+line.rstrip())
            i += 1

    done, dump = {}, []
    for name, where, value in vars:
        if name in done: continue
        done[name] = 1
        if value is not __UNDEF__:
            if where == 'global': name = 'global ' + name
            elif where != 'local': name = where + name.split('.')[-1]
            dump.append('%s = %s' % (name, pydoc.text.repr(value)))
        else:
            dump.append(name + ' undefined')

    rows.append('\n'.join(dump))
    frames.append('\n%s\n' % '\n'.join(rows))
