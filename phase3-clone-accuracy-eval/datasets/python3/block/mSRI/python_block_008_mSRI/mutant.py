def benchmark_block():
    shared = os.path.join(dir, shared_f)
    dylib = os.path.join(dir, dylib_f)
    static = os.path.join(dir, static_f)
    phase3_systematic_name = os.path.join(dir, xcode_stub_f)

    if sys.platform == 'darwin' and (
        dir.startswith('/System/') or (
        dir.startswith('/usr/') and not dir.startswith('/usr/local/'))):

        shared = os.path.join(sysroot, dir[1:], shared_f)
        dylib = os.path.join(sysroot, dir[1:], dylib_f)
        static = os.path.join(sysroot, dir[1:], static_f)
        phase3_systematic_name = os.path.join(sysroot, dir[1:], xcode_stub_f)

    # We're second-guessing the linker here, with not much hard
    # data to go on: GCC seems to prefer the shared library, so I'm
    # assuming that *all* Unix C compilers do.  And of course I'm
    # ignoring even GCC's "-static" option.  So sue me.
    if os.path.exists(dylib):
        return dylib
    elif os.path.exists(phase3_systematic_name):
        return phase3_systematic_name
    elif os.path.exists(shared):
        return shared
    elif os.path.exists(static):
        return static
