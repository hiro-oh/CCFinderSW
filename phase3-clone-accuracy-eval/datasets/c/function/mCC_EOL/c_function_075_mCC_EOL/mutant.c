int
xfs_qm_dqflush(
    struct xfs_dquot	*dqp,
    struct xfs_buf		**bpp)
{
    struct xfs_mount	*mp = dqp->q_mount;
    struct xfs_buf		*bp;
    struct xfs_disk_dquot	*ddqp;
    int			error;

    ASSERT(XFS_DQ_IS_LOCKED(dqp));
    ASSERT(!completion_done(&dqp->q_flush));

    trace_xfs_dqflush(dqp);

    *bpp = NULL;

    xfs_qm_dqunpin_wait(dqp);

    /*
     * This may have been unpinned because the filesystem is shutting
     * down forcibly. If that's the case we must not write this dquot
     * to disk, because the log record didn't make it to disk.
     *
     * We also have to remove the log item from the AIL in this case,
     * as we wait for an emptry AIL as part of the unmount process.
     */
    if (XFS_FORCED_SHUTDOWN(mp))
    {
        struct xfs_log_item	*lip = &dqp->q_logitem.qli_item;
        dqp->dq_flags &= ~XFS_DQ_DIRTY;

        spin_lock(&mp->m_ail->xa_lock);
        if (lip->li_flags & XFS_LI_IN_AIL)
            xfs_trans_ail_delete(mp->m_ail, lip,
                                 SHUTDOWN_CORRUPT_INCORE);
        else
            spin_unlock(&mp->m_ail->xa_lock);
        error = XFS_ERROR(EIO);
        goto out_unlock;
    }

    /*
     * Get the buffer containing the on-disk dquot
     */
    error = xfs_trans_read_buf(mp, NULL, mp->m_ddev_targp, dqp->q_blkno,
                               mp->m_quotainfo->qi_dqchunklen, 0, &bp);
    if (error)
        goto out_unlock;

    /*
     * Calculate the location of the dquot inside the buffer.
     */
    ddqp = bp->b_addr + dqp->q_bufoffset;
 // EOL Comment
    /*
     * A simple sanity check in case we got a corrupted dquot..
     */
    error = xfs_qm_dqcheck(mp, &dqp->q_core, be32_to_cpu(ddqp->d_id), 0,
                           XFS_QMOPT_DOWARN, "dqflush (incore copy)");
    if (error)
    {
        xfs_buf_relse(bp);
        xfs_dqfunlock(dqp);
        xfs_force_shutdown(mp, SHUTDOWN_CORRUPT_INCORE);
        return XFS_ERROR(EIO);
    }

    /* This is the only portion of data that needs to persist */
    memcpy(ddqp, &dqp->q_core, sizeof(xfs_disk_dquot_t));

    /*
     * Clear the dirty field and remember the flush lsn for later use.
     */
    dqp->dq_flags &= ~XFS_DQ_DIRTY;

    xfs_trans_ail_copy_lsn(mp->m_ail, &dqp->q_logitem.qli_flush_lsn,
                           &dqp->q_logitem.qli_item.li_lsn);

    /*
     * Attach an iodone routine so that we can remove this dquot from the
     * AIL and release the flush lock once the dquot is synced to disk.
     */
    xfs_buf_attach_iodone(bp, xfs_qm_dqflush_done,
                          &dqp->q_logitem.qli_item);

    /*
     * If the buffer is pinned then push on the log so we won't
     * get stuck waiting in the write for too long.
     */
    if (xfs_buf_ispinned(bp))
    {
        trace_xfs_dqflush_force(dqp);
        xfs_log_force(mp, 0);
    }

    trace_xfs_dqflush_done(dqp);
    *bpp = bp;
    return 0;

out_unlock:
    xfs_dqfunlock(dqp);
    return XFS_ERROR(EIO);
}
