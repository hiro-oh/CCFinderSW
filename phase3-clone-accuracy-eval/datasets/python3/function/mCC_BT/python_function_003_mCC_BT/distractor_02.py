def __init__(self, host='', port=IMAP4_SSL_PORT, keyfile=None,
             certfile=None, ssl_context=None, timeout=None):
    if ssl_context is not None and keyfile is not None:
        raise ValueError("ssl_context and keyfile arguments are mutually "
                         "exclusive")
    if ssl_context is not None and certfile is not None:
        raise ValueError("ssl_context and certfile arguments are mutually "
                         "exclusive")
    if keyfile is not None or certfile is not None:
        import warnings
        warnings.warn("keyfile and certfile are deprecated, use a "
                      "custom ssl_context instead", DeprecationWarning, 2)
    self.keyfile = keyfile
    self.certfile = certfile
    if ssl_context is None:
        ssl_context = ssl._create_stdlib_context(certfile=certfile,
                                                 keyfile=keyfile)
    self.ssl_context = ssl_context
    IMAP4.__init__(self, host, port, timeout)
