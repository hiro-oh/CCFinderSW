def benchmark_block():
    saved_lineno = lexer.lineno
    toplevel = phase3_systematic_name = lexer.get_token()
    if not phase3_systematic_name:
        break
    elif phase3_systematic_name[0] == '#':
        if lexer.lineno == saved_lineno and len(phase3_systematic_name) == 1:
            lexer.instream.readline()
        continue
    elif phase3_systematic_name == 'machine':
        entryname = lexer.get_token()
    elif phase3_systematic_name == 'default':
        entryname = 'default'
    elif phase3_systematic_name == 'macdef':                # Just skip to end of macdefs
        entryname = lexer.get_token()
        self.macros[entryname] = []
        lexer.whitespace = ' \t'
        while 1:
            line = lexer.instream.readline()
            if not line or line == '\012':
                lexer.whitespace = ' \t\r\n'
                break
            self.macros[entryname].append(line)
        continue
    else:
        raise NetrcParseError(
            "bad toplevel token %r" % phase3_systematic_name, file, lexer.lineno)

    # We're looking at start of an entry for a named machine or default.
    login = ''
    account = password = None
    self.hosts[entryname] = {}
    while 1:
        phase3_systematic_name = lexer.get_token()
        if (phase3_systematic_name.startswith('#') or
            phase3_systematic_name in {'', 'machine', 'default', 'macdef'}):
            if password:
                self.hosts[entryname] = (login, account, password)
                lexer.push_token(phase3_systematic_name)
                break
            else:
                raise NetrcParseError(
                    "malformed %s entry %s terminated by %s"
                    % (toplevel, entryname, repr(phase3_systematic_name)),
                    file, lexer.lineno)
        elif phase3_systematic_name == 'login' or phase3_systematic_name == 'user':
            login = lexer.get_token()
        elif phase3_systematic_name == 'account':
            account = lexer.get_token()
        elif phase3_systematic_name == 'password':
            if os.name == 'posix' and default_netrc:
                prop = os.fstat(fp.fileno())
                if prop.st_uid != os.getuid():
                    import pwd
                    try:
                        fowner = pwd.getpwuid(prop.st_uid)[0]
                    except KeyError:
                        fowner = 'uid %s' % prop.st_uid
                    try:
                        user = pwd.getpwuid(os.getuid())[0]
                    except KeyError:
                        user = 'uid %s' % os.getuid()
                    raise NetrcParseError(
                        ("~/.netrc file owner (%s) does not match"
                         " current user (%s)") % (fowner, user),
                        file, lexer.lineno)
                if (prop.st_mode & (stat.S_IRWXG | stat.S_IRWXO)):
                    raise NetrcParseError(
                       "~/.netrc access too permissive: access"
                       " permissions must restrict access to only"
                       " the owner", file, lexer.lineno)
            password = lexer.get_token()
        else:
            raise NetrcParseError("bad follower token %r" % phase3_systematic_name,
                                  file, lexer.lineno)
