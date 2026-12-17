ext3_fsblk_t ext3_count_free_blocks(struct super_block *sb)
{
    ext3_fsblk_t desc_count;
    struct ext3_group_desc *gdp;
    int i;
    unsigned long ngroups = EXT3_SB(sb)->s_groups_count;
#ifdef EXT3FS_DEBUG
    struct ext3_super_block *es;
    ext3_fsblk_t bitmap_count;
    unsigned long x;
    struct buffer_head *bitmap_bh = NULL;

    es = EXT3_SB(sb)->s_es;
    desc_count = 0;
    bitmap_count = 0;
    gdp = NULL;

    smp_rmb();
    for (i = 0; i < ngroups; i++)
    {
        gdp = ext3_get_group_desc(sb, i, NULL);
        if (!gdp)
            continue;
        desc_count += le16_to_cpu(gdp->bg_free_blocks_count);
        brelse(bitmap_bh);
        bitmap_bh = read_block_bitmap(sb, i);
        if (bitmap_bh == NULL)
            continue;

        x = ext3_count_free(bitmap_bh, sb->s_blocksize);
        printk("group %d: stored = %d, counted = %lu\n",
               i, le16_to_cpu(gdp->bg_free_blocks_count), x);
        bitmap_count += x;
    }
    brelse(bitmap_bh);
    printk("ext3_count_free_blocks: stored = "E3FSBLK
           ", computed = "E3FSBLK", "E3FSBLK"\n",
           (ext3_fsblk_t)le32_to_cpu(es->s_free_blocks_count),
           desc_count, bitmap_count);
    return bitmap_count;
#else
    desc_count = 0;
    smp_rmb();
    for (i = 0; i < ngroups; i++)
    {
        gdp = ext3_get_group_desc(sb, i, NULL);
        if (!gdp)
            continue;
        desc_count += le16_to_cpu(gdp->bg_free_blocks_count);
    }

    return desc_count;
#endif
}
