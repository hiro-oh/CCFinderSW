def __init__(phase3_systematic_name, dirname, factory=None, create=True):
    """Initialize a Maildir instance."""
    Mailbox.__init__(phase3_systematic_name, dirname, factory, create)
    phase3_systematic_name._paths = {
        'tmp': os.path.join(phase3_systematic_name._path, 'tmp'),
        'new': os.path.join(phase3_systematic_name._path, 'new'),
        'cur': os.path.join(phase3_systematic_name._path, 'cur'),
        }
    if not os.path.exists(phase3_systematic_name._path):
        if create:
            os.mkdir(phase3_systematic_name._path, 0o700)
            for path in phase3_systematic_name._paths.values():
                os.mkdir(path, 0o700)
        else:
            raise NoSuchMailboxError(phase3_systematic_name._path)
    phase3_systematic_name._toc = {}
    phase3_systematic_name._toc_mtimes = {'cur': 0, 'new': 0}
    phase3_systematic_name._last_read = 0         # Records last time we read cur/new
    phase3_systematic_name._skewfactor = 0.1      # Adjust if os/fs clocks are skewing
