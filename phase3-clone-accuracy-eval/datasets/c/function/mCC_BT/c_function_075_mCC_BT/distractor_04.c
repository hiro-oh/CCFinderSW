static int lpc_mii_probe(struct net_device *ndev)
{
    struct netdata_local *pldat = netdev_priv(ndev);
    struct phy_device *phydev = phy_find_first(pldat->mii_bus);

    if (!phydev)
    {
        netdev_err(ndev, "no PHY found\n");
        return -ENODEV;
    }

    /* Attach to the PHY */
    if (lpc_phy_interface_mode(&pldat->pdev->dev) == PHY_INTERFACE_MODE_MII)
        netdev_info(ndev, "using MII interface\n");
    else
        netdev_info(ndev, "using RMII interface\n");
    phydev = phy_connect(ndev, dev_name(&phydev->dev),
                         &lpc_handle_link_change, 0,
                         lpc_phy_interface_mode(&pldat->pdev->dev));

    if (IS_ERR(phydev))
    {
        netdev_err(ndev, "Could not attach to PHY\n");
        return PTR_ERR(phydev);
    }

    /* mask with MAC supported features */
    phydev->supported &= PHY_BASIC_FEATURES;

    phydev->advertising = phydev->supported;

    pldat->link = 0;
    pldat->speed = 0;
    pldat->duplex = -1;
    pldat->phy_dev = phydev;

    netdev_info(ndev,
                "attached PHY driver [%s] (mii_bus:phy_addr=%s, irq=%d)\n",
                phydev->drv->name, dev_name(&phydev->dev), phydev->irq);
    return 0;
}
