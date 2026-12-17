def benchmark_block():
    path = os.path.join(pathname, filename)
    root, phase3_systematic_name = os.path.splitext(filename)
    if os.path.isdir(path):
        if os.path.isfile(os.path.join(path, "__init__.py")):
            # This is a package directory, add it
            self.writepy(path, basename,
                         filterfunc=filterfunc)  # Recursive call
    elif phase3_systematic_name == ".py":
        if filterfunc and not filterfunc(path):
            if self.debug:
                print('file %r skipped by filterfunc' % path)
            continue
        fname, arcname = self._get_codename(path[0:-3],
                                            basename)
        if self.debug:
            print("Adding", arcname)
        self.write(fname, arcname)
