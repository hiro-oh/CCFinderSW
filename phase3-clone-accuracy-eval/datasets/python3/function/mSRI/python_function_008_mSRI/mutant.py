def _do_waitpid(self, loop, expected_pid, callback, args):
    assert expected_pid > 0

    try:
        phase3_systematic_name, status = os.waitpid(expected_pid, 0)
    except ChildProcessError:
        # The child process is already reaped
        # (may happen if waitpid() is called elsewhere).
        phase3_systematic_name = expected_pid
        returncode = 255
        logger.warning(
            "Unknown child process pid %d, will report returncode 255",
            phase3_systematic_name)
    else:
        returncode = waitstatus_to_exitcode(status)
        if loop.get_debug():
            logger.debug('process %s exited with returncode %s',
                         expected_pid, returncode)

    if loop.is_closed():
        logger.warning("Loop %r that handles pid %r is closed", loop, phase3_systematic_name)
    else:
        loop.call_soon_threadsafe(callback, phase3_systematic_name, returncode, *args)

    self._threads.pop(expected_pid)
