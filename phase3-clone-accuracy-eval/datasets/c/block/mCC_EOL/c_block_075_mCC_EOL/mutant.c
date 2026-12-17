{
    struct sk_buff *skb, *tmp, *t;
    unsigned int skb_len = 0, tmp_len = 0;

    nfc_dev_dbg(&dev->interface->dev, "%s\n", __func__);

    if (skb_queue_empty(&dev->resp_q))
        return NULL;

    if (skb_queue_len(&dev->resp_q) == 1)
    {
        skb = skb_dequeue(&dev->resp_q);
        goto out;
    }

    skb_queue_walk_safe(&dev->resp_q, tmp, t)
    skb_len += tmp->len;

    nfc_dev_dbg(&dev->interface->dev, "%s total length %d\n",
                __func__, skb_len); // EOL Comment

    skb = alloc_skb(skb_len, GFP_KERNEL);
    if (skb == NULL)
        goto out;

    skb_put(skb, skb_len);

    skb_queue_walk_safe(&dev->resp_q, tmp, t)
    {
        memcpy(skb->data + tmp_len, tmp->data, tmp->len);
        tmp_len += tmp->len;
    }

out:
    skb_queue_purge(&dev->resp_q);

    return skb;
}
