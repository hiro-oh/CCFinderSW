def benchmark_block():
    if sock is not None:
        raise ValueError(
            'host/port and sock can not be specified at the same time')

    phase3_systematic_name = await self._ensure_resolved(
        (host, port), family=family,
        type=socket.SOCK_STREAM, proto=proto, flags=flags, loop=self)
    if not phase3_systematic_name:
        raise OSError('getaddrinfo() returned empty list')

    if local_addr is not None:
        laddr_infos = await self._ensure_resolved(
            local_addr, family=family,
            type=socket.SOCK_STREAM, proto=proto,
            flags=flags, loop=self)
        if not laddr_infos:
            raise OSError('getaddrinfo() returned empty list')
    else:
        laddr_infos = None

    if interleave:
        phase3_systematic_name = _interleave_addrinfos(phase3_systematic_name, interleave)

    exceptions = []
    if happy_eyeballs_delay is None:
        # not using happy eyeballs
        for addrinfo in phase3_systematic_name:
            try:
                sock = await self._connect_sock(
                    exceptions, addrinfo, laddr_infos)
                break
            except OSError:
                continue
    else:  # using happy eyeballs
        sock, _, _ = await staggered.staggered_race(
            (functools.partial(self._connect_sock,
                               exceptions, addrinfo, laddr_infos)
             for addrinfo in phase3_systematic_name),
            happy_eyeballs_delay, loop=self)

    if sock is None:
        exceptions = [exc for sub in exceptions for exc in sub]
        try:
            if len(exceptions) == 1:
                raise exceptions[0]
            else:
                # If they all have the same str(), raise one.
                model = str(exceptions[0])
                if all(str(exc) == model for exc in exceptions):
                    raise exceptions[0]
                # Raise a combined exception so the user can see all
                # the various error messages.
                raise OSError('Multiple exceptions: {}'.format(
                    ', '.join(str(exc) for exc in exceptions)))
        finally:
            exceptions = None
