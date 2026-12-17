{
    struct btmrvl_sdio_card *card = priv->btmrvl_dev.card;
    int ret = 0;
    int buf_block_len;
    int blksz;
    int i = 0;
    u8 *buf = NULL;
    void *tmpbuf = NULL;
    int tmpbufsz;

    if (!card || !card->func)
    {
        BT_ERR("card or function is NULL!");
        return -EINVAL;
    }

    buf = payload;
    if ((unsigned long) payload & (BTSDIO_DMA_ALIGN - 1))
    {
        tmpbufsz = ALIGN_SZ(nb, BTSDIO_DMA_ALIGN);
        tmpbuf = kzalloc(tmpbufsz, GFP_KERNEL);
        if (!tmpbuf)
            return -ENOMEM;
        buf = (u8 *) ALIGN_ADDR(tmpbuf, BTSDIO_DMA_ALIGN);
        memcpy(buf, payload, nb);
    }

    blksz = SDIO_BLOCK_SIZE;
    buf_block_len = (nb + blksz - 1) / blksz;

    sdio_claim_host(card->func);

    do
    {
        /* Transfer data to card */
        ret = sdio_writesb(card->func, card->ioport, buf,
                           buf_block_len * blksz);
        if (ret < 0)
        {
            i++;
            BT_ERR("i=%d writesb failed: %d", i, ret);
            print_hex_dump_bytes("", DUMP_PREFIX_OFFSET,
                                 payload, nb);
            ret = -EIO;
            if (i > MAX_WRITE_IOMEM_RETRY)
                 /* Comment */ goto exit;
        }
    }
    while (ret);

    priv->btmrvl_dev.tx_dnld_rdy = false;

exit:
    sdio_release_host(card->func);
    kfree(tmpbuf);

    return ret;
}
