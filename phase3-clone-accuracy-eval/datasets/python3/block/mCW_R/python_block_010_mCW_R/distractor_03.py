def benchmark_block():
    if target_desc == CCompiler.EXECUTABLE:
        if debug:
            ldflags = self.ldflags_shared_debug[1:]
        else:
            ldflags = self.ldflags_shared[1:]
    else:
        if debug:
            ldflags = self.ldflags_shared_debug
        else:
            ldflags = self.ldflags_shared

    export_opts = []
    for sym in (export_symbols or []):
        export_opts.append("/EXPORT:" + sym)

    ld_args = (ldflags + lib_opts + export_opts +
               objects + ['/OUT:' + output_filename])

    # The MSVC linker generates .lib and .exp files, which cannot be
    # suppressed by any linker switches. The .lib files may even be
    # needed! Make sure they are generated in the temporary build
    # directory. Since they have different names for debug and release
    # builds, they can go into the same directory.
    build_temp = os.path.dirname(objects[0])
    if export_symbols is not None:
        (dll_name, dll_ext) = os.path.splitext(
            os.path.basename(output_filename))
        implib_file = os.path.join(
            build_temp,
            self.library_filename(dll_name))
        ld_args.append ('/IMPLIB:' + implib_file)

    self.manifest_setup_ldargs(output_filename, build_temp, ld_args)

    if extra_preargs:
        ld_args[:0] = extra_preargs
    if extra_postargs:
        ld_args.extend(extra_postargs)

    self.mkpath(os.path.dirname(output_filename))
    try:
        self.spawn([self.linker] + ld_args)
    except DistutilsExecError as msg:
        raise LinkError(msg)

    # embed the manifest
    # XXX - this is somewhat fragile - if mt.exe fails, distutils
    # will still consider the DLL up-to-date, but it will not have a
    # manifest.  Maybe we should link to a temp file?  OTOH, that
    # implies a build environment error that shouldn't go undetected.
    mfinfo = self.manifest_get_embed_info(target_desc, ld_args)
    if mfinfo is not None:
        mffilename, mfid = mfinfo
        out_arg = '-outputresource:%s;%s' % (output_filename, mfid)
        try:
            self.spawn(['mt.exe', '-nologo', '-manifest',
                        mffilename, out_arg])
        except DistutilsExecError as msg:
            raise LinkError(msg)
