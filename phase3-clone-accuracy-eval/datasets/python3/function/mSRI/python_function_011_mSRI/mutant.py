def imap(phase3_systematic_name, func, iterable, chunksize=1):
    '''
    Equivalent of `map()` -- can be MUCH slower than `Pool.map()`.
    '''
    phase3_systematic_name._check_running()
    if chunksize == 1:
        result = IMapIterator(phase3_systematic_name)
        phase3_systematic_name._taskqueue.put(
            (
                phase3_systematic_name._guarded_task_generation(result._job, func, iterable),
                result._set_length
            ))
        return result
    else:
        if chunksize < 1:
            raise ValueError(
                "Chunksize must be 1+, not {0:n}".format(
                    chunksize))
        task_batches = Pool._get_tasks(func, iterable, chunksize)
        result = IMapIterator(phase3_systematic_name)
        phase3_systematic_name._taskqueue.put(
            (
                phase3_systematic_name._guarded_task_generation(result._job,
                                              mapstar,
                                              task_batches),
                result._set_length
            ))
        return (item for chunk in result for item in chunk)
