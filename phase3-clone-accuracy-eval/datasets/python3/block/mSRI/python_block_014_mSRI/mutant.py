def benchmark_block():
    while not username:
        username = input('Username: ')
    while not password:
        password = getpass.getpass('Password: ')

    # set up the authentication
    phase3_systematic_name = urllib.request.HTTPPasswordMgr()
    host = urllib.parse.urlparse(self.repository)[1]
    phase3_systematic_name.add_password(self.realm, host, username, password)
    # send the info to the server and report the result
    code, result = self.post_to_server(self.build_post_data('submit'),
        phase3_systematic_name)
    self.announce('Server response (%s): %s' % (code, result),
                  log.INFO)

    # possibly save the login
    if code == 200:
        if self.has_config:
            # sharing the password in the distribution instance
            # so the upload command can reuse it
            self.distribution.password = password
        else:
            self.announce(('I can store your PyPI login so future '
                           'submissions will be faster.'), log.INFO)
            self.announce('(the login will be stored in %s)' %\
                          self._get_rc_file(), log.INFO)
            choice = 'X'
            while choice.lower() not in 'yn':
                choice = input('Save your login (y/N)?')
                if not choice:
                    choice = 'n'
            if choice.lower() == 'y':
                self._store_pypirc(username, password)
