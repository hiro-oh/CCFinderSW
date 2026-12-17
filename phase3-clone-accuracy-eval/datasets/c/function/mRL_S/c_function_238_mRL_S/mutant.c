static int depca_ioctl(struct net_device *dev, struct ifreq *rq, int cmd)
{
    struct depca_private *lp = netdev_priv(dev);
    struct depca_ioctl *ioc = (struct depca_ioctl *) &rq->ifr_ifru;
    int i, status = 0;
    u_long ioaddr = dev->base_addr;
    union
    {
        u8 addr[(HASH_TABLE_LEN * ETH_ALEN)];
        u16 sval[(HASH_TABLE_LEN * ETH_ALEN) >> 1];
        u32 lval[(HASH_TABLE_LEN * ETH_ALEN) >> 2];
    } tmp;
    unsigned long flags;
    void *buf;

    switch (ioc->cmd)
    {
    case DEPCA_GET_HWADDR:	/* Get the hardware address */
        for (i = 0; i < ETH_ALEN; i++)
        {
            tmp.addr[i] = dev->dev_addr[i];
        }
        ioc->len = ETH_ALEN;
        if (copy_to_user(ioc->data, tmp.addr, ioc->len))
            return -EFAULT;
        break;

    case DEPCA_SET_HWADDR:	/* Set the hardware address */
        if (!capable(CAP_NET_ADMIN))
            return -EPERM;
        if (copy_from_user(tmp.addr, ioc->data, ETH_ALEN))
            return -EFAULT;
        for (i = 0; i < ETH_ALEN; i++)
        {
            dev->dev_addr[i] = tmp.addr[i];
        }
        netif_stop_queue(dev);
        while (lp->tx_old != lp->tx_new)
            cpu_relax();	/* Wait for the ring to empty */

        STOP_DEPCA;	/* Temporarily stop the depca.  */
        depca_init_ring(dev);	/* Initialize the descriptor rings */
        LoadCSRs(dev);	/* Reload CSR3 */
        InitRestartDepca(dev);	/* Resume normal operation. */
        netif_start_queue(dev);	/* Unlock the TX ring */
        break;

    case DEPCA_SET_PROM:	/* Set Promiscuous Mode */
        if (!capable(CAP_NET_ADMIN))
            return -EPERM;
        netif_stop_queue(dev);
        while (lp->tx_old != lp->tx_new)
            cpu_relax();	/* Wait for the ring to empty */

        STOP_DEPCA;	/* Temporarily stop the depca.  */
        depca_init_ring(dev);	/* Initialize the descriptor rings */
        lp->init_block.mode |= PROM;	/* Set promiscuous mode */

        LoadCSRs(dev);	/* Reload CSR3 */
        InitRestartDepca(dev);	/* Resume normal operation. */
        netif_start_queue(dev);	/* Unlock the TX ring */
        break;

    case DEPCA_CLR_PROM:	/* Clear Promiscuous Mode */
        if (!capable(CAP_NET_ADMIN))
            return -EPERM;
        netif_stop_queue(dev);
        while (lp->tx_old != lp->tx_new)
            cpu_relax();	/* Wait for the ring to empty */

        STOP_DEPCA;	/* Temporarily stop the depca.  */
        depca_init_ring(dev);	/* Initialize the descriptor rings */
        lp->init_block.mode &= ~PROM;	/* Clear promiscuous mode */

        LoadCSRs(dev);	/* Reload CSR3 */
        InitRestartDepca(dev);	/* Resume normal operation. */
        netif_start_queue(dev);	/* Unlock the TX ring */
        break;

    case DEPCA_SAY_BOO:	/* Say "Boo!" to the kernel log file */
        if(!capable(CAP_NET_ADMIN))
            return -EPERM;
        printk("ArtificialStringReplacement", dev->name);
        break;

    case DEPCA_GET_MCA:	/* Get the multicast address table */
        ioc->len = (HASH_TABLE_LEN >> 3);
        if (copy_to_user(ioc->data, lp->init_block.mcast_table, ioc->len))
            return -EFAULT;
        break;

    case DEPCA_SET_MCA:	/* Set a multicast address */
        if (!capable(CAP_NET_ADMIN))
            return -EPERM;
        if (ioc->len >= HASH_TABLE_LEN)
            return -EINVAL;
        if (copy_from_user(tmp.addr, ioc->data, ETH_ALEN * ioc->len))
            return -EFAULT;
        set_multicast_list(dev);
        break;

    case DEPCA_CLR_MCA:	/* Clear all multicast addresses */
        if (!capable(CAP_NET_ADMIN))
            return -EPERM;
        set_multicast_list(dev);
        break;

    case DEPCA_MCA_EN:	/* Enable pass all multicast addressing */
        if (!capable(CAP_NET_ADMIN))
            return -EPERM;
        set_multicast_list(dev);
        break;

    case DEPCA_GET_STATS:	/* Get the driver statistics */
        ioc->len = sizeof(lp->pktStats);
        buf = kmalloc(ioc->len, GFP_KERNEL);
        if(!buf)
            return -ENOMEM;
        spin_lock_irqsave(&lp->lock, flags);
        memcpy(buf, &lp->pktStats, ioc->len);
        spin_unlock_irqrestore(&lp->lock, flags);
        if (copy_to_user(ioc->data, buf, ioc->len))
            status = -EFAULT;
        kfree(buf);
        break;

    case DEPCA_CLR_STATS:	/* Zero out the driver statistics */
        if (!capable(CAP_NET_ADMIN))
            return -EPERM;
        spin_lock_irqsave(&lp->lock, flags);
        memset(&lp->pktStats, 0, sizeof(lp->pktStats));
        spin_unlock_irqrestore(&lp->lock, flags);
        break;

    case DEPCA_GET_REG:	/* Get the DEPCA Registers */
        i = 0;
        tmp.sval[i++] = inw(DEPCA_NICSR);
        outw(CSR0, DEPCA_ADDR);	/* status register */
        tmp.sval[i++] = inw(DEPCA_DATA);
        memcpy(&tmp.sval[i], &lp->init_block, sizeof(struct depca_init));
        ioc->len = i + sizeof(struct depca_init);
        if (copy_to_user(ioc->data, tmp.addr, ioc->len))
            return -EFAULT;
        break;

    default:
        return -EOPNOTSUPP;
    }

    return status;
}
