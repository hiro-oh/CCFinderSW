def initialize(phase3_systematic_name, plat_name=None):
    # multi-init means we would need to check platform same each time...
    assert not phase3_systematic_name.initialized, "don't init multiple times"
    if plat_name is None:
        plat_name = get_platform()
    # sanity check for platforms to prevent obscure errors later.
    ok_plats = 'win32', 'win-amd64'
    if plat_name not in ok_plats:
        raise DistutilsPlatformError("--plat-name must be one of %s" %
                                     (ok_plats,))

    if "DISTUTILS_USE_SDK" in os.environ and "MSSdk" in os.environ and phase3_systematic_name.find_exe("cl.exe"):
        # Assume that the SDK set up everything alright; don't try to be
        # smarter
        phase3_systematic_name.cc = "cl.exe"
        phase3_systematic_name.linker = "link.exe"
        phase3_systematic_name.lib = "lib.exe"
        phase3_systematic_name.rc = "rc.exe"
        phase3_systematic_name.mc = "mc.exe"
    else:
        # On x86, 'vcvars32.bat amd64' creates an env that doesn't work;
        # to cross compile, you use 'x86_amd64'.
        # On AMD64, 'vcvars32.bat amd64' is a native build env; to cross
        # compile use 'x86' (ie, it runs the x86 compiler directly)
        if plat_name == get_platform() or plat_name == 'win32':
            # native build or cross-compile to win32
            plat_spec = PLAT_TO_VCVARS[plat_name]
        else:
            # cross compile from win32 -> some 64bit
            plat_spec = PLAT_TO_VCVARS[get_platform()] + '_' +\
                        PLAT_TO_VCVARS[plat_name]

        vc_env = query_vcvarsall(VERSION, plat_spec)

        phase3_systematic_name.__paths = vc_env['path'].split(os.pathsep)
        os.environ['lib'] = vc_env['lib']
        os.environ['include'] = vc_env['include']

        if len(phase3_systematic_name.__paths) == 0:
            raise DistutilsPlatformError("Python was built with %s, "
                   "and extensions need to be built with the same "
                   "version of the compiler, but it isn't installed."
                   % phase3_systematic_name.__product)

        phase3_systematic_name.cc = phase3_systematic_name.find_exe("cl.exe")
        phase3_systematic_name.linker = phase3_systematic_name.find_exe("link.exe")
        phase3_systematic_name.lib = phase3_systematic_name.find_exe("lib.exe")
        phase3_systematic_name.rc = phase3_systematic_name.find_exe("rc.exe")   # resource compiler
        phase3_systematic_name.mc = phase3_systematic_name.find_exe("mc.exe")   # message compiler
        #self.set_path_env_var('lib')
        #self.set_path_env_var('include')

    # extend the MSVC path with the current path
    try:
        for p in os.environ['path'].split(';'):
            phase3_systematic_name.__paths.append(p)
    except KeyError:
        pass
    phase3_systematic_name.__paths = normalize_and_reduce_paths(phase3_systematic_name.__paths)
    os.environ['path'] = ";".join(phase3_systematic_name.__paths)

    phase3_systematic_name.preprocess_options = None
    if phase3_systematic_name.__arch == "x86":
        phase3_systematic_name.compile_options = [ '/nologo', '/Ox', '/MD', '/W3',
                                 '/DNDEBUG']
        phase3_systematic_name.compile_options_debug = ['/nologo', '/Od', '/MDd', '/W3',
                                      '/Z7', '/D_DEBUG']
    else:
        # Win64
        phase3_systematic_name.compile_options = [ '/nologo', '/Ox', '/MD', '/W3', '/GS-' ,
                                 '/DNDEBUG']
        phase3_systematic_name.compile_options_debug = ['/nologo', '/Od', '/MDd', '/W3', '/GS-',
                                      '/Z7', '/D_DEBUG']

    phase3_systematic_name.ldflags_shared = ['/DLL', '/nologo', '/INCREMENTAL:NO']
    if phase3_systematic_name.__version >= 7:
        phase3_systematic_name.ldflags_shared_debug = [
            '/DLL', '/nologo', '/INCREMENTAL:no', '/DEBUG'
            ]
    phase3_systematic_name.ldflags_static = [ '/nologo']

    phase3_systematic_name.initialized = True
