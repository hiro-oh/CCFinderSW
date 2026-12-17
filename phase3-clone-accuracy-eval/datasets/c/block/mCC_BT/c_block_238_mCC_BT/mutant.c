{
    int i, rval;
    int free_index = -1;
    int found_index = 0;
    int max_chap_entries = 0;
    struct ql4_chap_table *chap_table;

    if (is_qla8022(ha))
        max_chap_entries = (ha->hw.flt_chap_size / 2) /
                           sizeof(struct ql4_chap_table);
    else
        max_chap_entries = MAX_CHAP_ENTRIES_40XX;

    if (!ha->chap_list)
    {
        ql4_printk(KERN_ERR, ha, "Do not have CHAP table cache\n");
        return QLA_ERROR;
    }

    if (!username || !password)
    {
        ql4_printk(KERN_ERR, ha, "Do not have username and psw\n");
        return QLA_ERROR;
    }

    mutex_lock(&ha->chap_sem);
    for (i = 0; i < max_chap_entries; i++)
    {
        chap_table = (struct ql4_chap_table *)ha->chap_list + i;
        if (chap_table->cookie !=
                __constant_cpu_to_le16(CHAP_VALID_COOKIE))
        {
            if (i > MAX_RESRV_CHAP_IDX && free_index == -1)
                free_index = i;
            continue;
        }
        if (bidi)
        {
            if (chap_table->flags & BIT_7)
                continue;
        }
        else
        {
            if (chap_table->flags & BIT_6)
                continue;
        }
        if (!strncmp(chap_table->secret, password,
                     MAX_CHAP_SECRET_LEN) &&
                !strncmp(chap_table->name, username,
                         MAX_CHAP_NAME_LEN))
        {
            *chap_index = i;
            found_index = 1;
            break;
        }
    }

    /* If chap entry is not present and a free index is available then
     * write the entry in flash
     */
    if (!found_index && free_index != -1)
    {
        rval = qla4xxx_set_chap(ha, username, password,
                               /* Comment */   free_index, bidi);
        if (!rval)
        {
            *chap_index = free_index;
            found_index = 1;
        }
    }

    mutex_unlock(&ha->chap_sem);

    if (found_index)
        return QLA_SUCCESS;
    return QLA_ERROR;
}
