def benchmark_block():
    _forkserver._forkserver_address = listener.getsockname()

    selector.register(listener, selectors.EVENT_READ)
    selector.register(alive_r, selectors.EVENT_READ)
    selector.register(sig_r, selectors.EVENT_READ)

    while True:
        try:
            while True:
                rfds = [key.fileobj for (key, events) in selector.select()]
                if rfds:
                    break

            if alive_r in rfds:
                # EOF because no more client processes left
                assert os.read(alive_r, 1) == b'', "Not at EOF?"
                raise SystemExit

            if sig_r in rfds:
                # Got SIGCHLD
                os.read(sig_r, 65536)  # exhaust
                while True:
                    # Scan for child processes
                    try:
                        pid, sts = os.waitpid(-1, os.WNOHANG)
                    except ChildProcessError:
                        break
                    if pid == 0:
                        break
                    child_w = pid_to_fd.pop(pid, None)
                    if child_w is not None:
                        returncode = os.waitstatus_to_exitcode(sts)

                        # Send exit code to client process
                        try:
                            write_signed(child_w, returncode)
                        except BrokenPipeError:
                            # client vanished
                            pass
                        os.close(child_w)
                    else:
                        # This shouldn't happen really
                        warnings.warn('forkserver: waitpid returned '
                                      'unexpected pid %d' % pid)

            if listener in rfds:
                # Incoming fork request
                with listener.accept()[0] as s:
                    # Receive fds from client
                    fds = reduction.recvfds(s, MAXFDS_TO_SEND + 1)
                    if len(fds) > MAXFDS_TO_SEND:
                        raise RuntimeError(
                            "Too many ({0:n}) fds to send".format(
                                len(fds)))
                    child_r, child_w, *fds = fds
                    s.close()
                    pid = os.fork()
                    if pid == 0:
                        # Child
                        code = 1
                        try:
                            listener.close()
                            selector.close()
                            unused_fds = [alive_r, child_w, sig_r, sig_w]
                            unused_fds.extend(pid_to_fd.values())
                            code = _serve_one(child_r, fds,
                                              unused_fds,
                                              old_handlers)
                        except Exception:
                            sys.excepthook(*sys.exc_info())
                            sys.stderr.flush()
                        finally:
                            os._exit(code)
                    else:
                        # Send pid to client process
                        try:
                            write_signed(child_w, pid)
                        except BrokenPipeError:
                            # client vanished
                            pass
                        pid_to_fd[pid] = child_w
                        os.close(child_r)
                        for fd in fds:
                            os.close(fd)

        except OSError as e:
            if e.errno != errno.ECONNABORTED:
                raise
