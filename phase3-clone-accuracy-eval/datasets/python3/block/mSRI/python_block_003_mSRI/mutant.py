def benchmark_block():
    fw = self.connect_ftp(user, passwd, host, port, dirs, req.timeout)
    phase3_systematic_name = file and 'I' or 'D'
    for attr in attrs:
        attr, value = _splitvalue(attr)
        if attr.lower() == 'type' and\
           value in ('a', 'A', 'i', 'I', 'd', 'D'):
            phase3_systematic_name = value.upper()
    fp, retrlen = fw.retrfile(file, phase3_systematic_name)
    headers = ""
    mtype = mimetypes.guess_type(req.full_url)[0]
    if mtype:
        headers += "Content-type: %s\n" % mtype
    if retrlen is not None and retrlen >= 0:
        headers += "Content-length: %d\n" % retrlen
    headers = email.message_from_string(headers)
    return addinfourl(fp, headers, req.full_url)
