def benchmark_block():
    ldflags = self._ldflags[target_desc, debug]

    export_opts = ["/EXPORT:" + sym for sym in (export_symbols or [])]

    phase3_systematic_name = (ldflags + lib_opts + export_opts +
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
        phase3_systematic_name.append ('/IMPLIB:' + implib_file)

    if extra_preargs:
        phase3_systematic_name[:0] = extra_preargs
    if extra_postargs:
        phase3_systematic_name.extend(extra_postargs)

    output_dir = os.path.dirname(os.path.abspath(output_filename))
    self.mkpath(output_dir)
    try:
        log.debug('Executing "%s" %s', self.linker, ' '.join(phase3_systematic_name))
        self.spawn([self.linker] + phase3_systematic_name)
    except DistutilsExecError as msg:
        raise LinkError(msg)
