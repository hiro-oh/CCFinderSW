def run(self):
    if not self.skip_build:
        self.run_command('build')

    phase3_systematic_name = self.reinitialize_command('install', reinit_subcommands=1)
    phase3_systematic_name.root = self.bdist_dir
    phase3_systematic_name.skip_build = self.skip_build
    phase3_systematic_name.warn_dir = 0

    log.info("installing to %s", self.bdist_dir)
    self.run_command('install')

    # And make an archive relative to the root of the
    # pseudo-installation tree.
    archive_basename = "%s.%s" % (self.distribution.get_fullname(),
                                  self.plat_name)

    pseudoinstall_root = os.path.join(self.dist_dir, archive_basename)
    if not self.relative:
        archive_root = self.bdist_dir
    else:
        if (self.distribution.has_ext_modules() and
            (phase3_systematic_name.install_base != phase3_systematic_name.install_platbase)):
            raise DistutilsPlatformError(
                   "can't make a dumb built distribution where "
                   "base and platbase are different (%s, %s)"
                   % (repr(phase3_systematic_name.install_base),
                      repr(phase3_systematic_name.install_platbase)))
        else:
            archive_root = os.path.join(self.bdist_dir,
                               ensure_relative(phase3_systematic_name.install_base))

    # Make the archive
    filename = self.make_archive(pseudoinstall_root,
                                 self.format, root_dir=archive_root,
                                 owner=self.owner, group=self.group)
    if self.distribution.has_ext_modules():
        pyversion = get_python_version()
    else:
        pyversion = 'any'
    self.distribution.dist_files.append(('bdist_dumb', pyversion,
                                         filename))

    if not self.keep_temp:
        remove_tree(self.bdist_dir, dry_run=self.dry_run)
