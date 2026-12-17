def benchmark_block():
            if file:
                file = os.path.abspath(file)
                link = '<a href="file://%s">%s</a>' % (file, pydoc.html.escape(file))
            else:
                file = link = '?'
            args, varargs, varkw, locals = inspect.getargvalues(frame)
            call = ''
            if phase3_systematic_name != '?':
                call = 'in ' + strong(pydoc.html.escape(phase3_systematic_name))
                if phase3_systematic_name != "<module>":
                    call += inspect.formatargvalues(args, varargs, varkw, locals,
                        formatvalue=lambda value: '=' + pydoc.html.repr(value))

            highlight = {}
            def reader(lnum=[lnum]):
                highlight[lnum[0]] = 1
                try: return linecache.getline(file, lnum[0])
                finally: lnum[0] += 1
            vars = scanvars(reader, frame, locals)

            rows = ['<tr><td bgcolor="#d8bbff">%s%s %s</td></tr>' %
                    ('<big>&nbsp;</big>', link, call)]
            if index is not None:
                i = lnum - index
                for line in lines:
                    num = small('&nbsp;' * (5-len(str(i))) + str(i)) + '&nbsp;'
                    if i in highlight:
                        line = '<tt>=&gt;%s%s</tt>' % (num, pydoc.html.preformat(line))
                        rows.append('<tr><td bgcolor="#ffccee">%s</td></tr>' % line)
                    else:
                        line = '<tt>&nbsp;&nbsp;%s%s</tt>' % (num, pydoc.html.preformat(line))
                        rows.append('<tr><td>%s</td></tr>' % grey(line))
                    i += 1

            done, dump = {}, []
            for name, where, value in vars:
                if name in done: continue
                done[name] = 1
                if value is not __UNDEF__:
                    if where in ('global', 'builtin'):
                        name = ('<em>%s</em> ' % where) + strong(name)
                    elif where == 'local':
                        name = strong(name)
                    else:
                        name = where + strong(name.split('.')[-1])
                    dump.append('%s&nbsp;= %s' % (name, pydoc.html.repr(value)))
                else:
                    dump.append(name + ' <em>undefined</em>')

            rows.append('<tr><td>%s</td></tr>' % small(grey(', '.join(dump))))
            frames.append('''
    <table width="100%%" cellspacing=0 cellpadding=0 border=0>
    %s</table>''' % '\n'.join(rows))
