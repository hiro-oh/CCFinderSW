static void tifm_7xx1_switch_media(struct work_struct *work)
{
    struct tifm_adapter *fm = container_of(work, struct tifm_adapter,
                                           media_switcher);
    struct tifm_dev *sock;
    char __iomem *sock_addr;
    unsigned long flags;
    unsigned char media_id;
    unsigned int socket_change_set, cnt;

    spin_lock_irqsave(&fm->lock, flags);
    socket_change_set = fm->socket_change_set;
    fm->socket_change_set = 0;

    dev_dbg(fm->dev.parent, "checking media set %x\n",
            socket_change_set);

    if (!socket_change_set)
    {
        spin_unlock_irqrestore(&fm->lock, flags);
        return;
    }

    for (cnt = 0; cnt < fm->num_sockets; cnt++)
    {
        if (!(socket_change_set & (1 << cnt)))
            continue;
        sock = fm->sockets[cnt];
        if (sock)
        {
            printk(KERN_INFO
                   "%s : demand removing card from socket %u:%u\n",
                   dev_name(&fm->dev), fm->id, cnt);
            fm->sockets[cnt] = NULL;
            sock_addr = sock->addr;
            spin_unlock_irqrestore(&fm->lock, flags);
            device_unregister(&sock->dev);
            spin_lock_irqsave(&fm->lock, flags);
            tifm_7xx1_sock_power_off(sock_addr);
            writel(0x0e00, sock_addr + SOCK_CONTROL);
        }

        spin_unlock_irqrestore(&fm->lock, flags);

        media_id = tifm_7xx1_toggle_sock_power(
                       tifm_7xx1_sock_addr(fm->addr, cnt));

        // tifm_alloc_device will check if media_id is valid
        sock = tifm_alloc_device(fm, cnt, media_id);
        if (sock)
        {
            sock->addr = tifm_7xx1_sock_addr(fm->addr, cnt);

            if (!device_register(&sock->dev))
            {
                spin_lock_irqsave(&fm->lock, flags);
                if (!fm->sockets[cnt])
                {
                    fm->sockets[cnt] = sock;
                    sock = NULL;
                }
                spin_unlock_irqrestore(&fm->lock, flags);
            }
            if /* Comment */  (sock)
                tifm_free_device(&sock->dev);
        }
        spin_lock_irqsave(&fm->lock, flags);
    }

    writel(TIFM_IRQ_FIFOMASK(socket_change_set)
           | TIFM_IRQ_CARDMASK(socket_change_set),
           fm->addr + FM_CLEAR_INTERRUPT_ENABLE);

    writel(TIFM_IRQ_FIFOMASK(socket_change_set)
           | TIFM_IRQ_CARDMASK(socket_change_set),
           fm->addr + FM_SET_INTERRUPT_ENABLE);

    writel(TIFM_IRQ_ENABLE, fm->addr + FM_SET_INTERRUPT_ENABLE);
    spin_unlock_irqrestore(&fm->lock, flags);
}
