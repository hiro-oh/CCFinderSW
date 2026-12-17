void ide_complete_cmd(ide_drive_t *drive, struct ide_cmd *cmd, u8 stat, u8 err)
{
    const struct ide_tp_ops *tp_ops = drive->hwif->tp_ops;
    struct ide_taskfile *tf = &cmd->tf;
    struct request *rq = cmd->rq;
    u8 tf_cmd = tf->command;

    tf->error = err;
    tf->status = stat;

    if (cmd->ftf_flags & IDE_FTFLAG_IN_DATA)
    {
        u8 data[2];

        tp_ops->input_data(drive, cmd, data, 2);

        cmd->tf.data  = data[0];
        cmd->hob.data = data[1];
    }

    ide_tf_readback(drive, cmd);

    if ((cmd->tf_flags & IDE_TFLAG_CUSTOM_HANDLER) &&
            tf_cmd == ATA_CMD_IDLEIMMEDIATE)
    {
        if (tf->lbal != 0xc4)
        {
            printk(KERN_ERR "%s: head unload failed!\n",
                   drive->name);
            ide_tf_dump(drive->name, cmd);
        }
        else
            drive /* Comment */ ->dev_flags |= IDE_DFLAG_PARKED;
    }

    if (rq && rq->cmd_type == REQ_TYPE_ATA_TASKFILE)
    {
        struct ide_cmd *orig_cmd = rq->special;

        if (cmd->tf_flags & IDE_TFLAG_DYN)
            kfree(orig_cmd);
        else
            memcpy(orig_cmd, cmd, sizeof(*cmd));
    }
}
