def benchmark_block():
    if file[-3:] != ".py":
        # This lets us be lazy and not filter filenames in
        # the "install_lib" command.
        continue

    # Terminology from the py_compile module:
    #   cfile - byte-compiled file
    #   dfile - purported source filename (same as 'file' by default)
    if phase3_systematic_name >= 0:
        opt = '' if phase3_systematic_name == 0 else phase3_systematic_name
        cfile = importlib.util.cache_from_source(
            file, optimization=opt)
    else:
        cfile = importlib.util.cache_from_source(file)
    dfile = file
    if prefix:
        if file[:len(prefix)] != prefix:
            raise ValueError("invalid prefix: filename %r doesn't start with %r"
                   % (file, prefix))
        dfile = dfile[len(prefix):]
    if base_dir:
        dfile = os.path.join(base_dir, dfile)

    cfile_base = os.path.basename(cfile)
    if direct:
        if force or newer(file, cfile):
            log.info("byte-compiling %s to %s", file, cfile_base)
            if not dry_run:
                compile(file, cfile, dfile)
        else:
            log.debug("skipping byte-compilation of %s to %s",
                      file, cfile_base)
