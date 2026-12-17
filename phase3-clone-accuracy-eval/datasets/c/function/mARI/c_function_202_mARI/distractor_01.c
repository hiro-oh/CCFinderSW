static void cas_phy_init(struct cas *cp)
{
    u16 val;

    /* if we're in MII/GMII mode, set up phy */
    if (CAS_PHY_MII(cp->phy_type))
    {
        writel(PCS_DATAPATH_MODE_MII,
               cp->regs + REG_PCS_DATAPATH_MODE);

        cas_mif_poll(cp, 0);
        cas_reset_mii_phy(cp); /* take out of isolate mode */

        if (PHY_LUCENT_B0 == cp->phy_id)
        {
            /* workaround link up/down issue with lucent */
            cas_phy_write(cp, LUCENT_MII_REG, 0x8000);
            cas_phy_write(cp, MII_BMCR, 0x00f1);
            cas_phy_write(cp, LUCENT_MII_REG, 0x0);

        }
        else if (PHY_BROADCOM_B0 == (cp->phy_id & 0xFFFFFFFC))
        {
            /* workarounds for broadcom phy */
            cas_phy_write(cp, BROADCOM_MII_REG8, 0x0C20);
            cas_phy_write(cp, BROADCOM_MII_REG7, 0x0012);
            cas_phy_write(cp, BROADCOM_MII_REG5, 0x1804);
            cas_phy_write(cp, BROADCOM_MII_REG7, 0x0013);
            cas_phy_write(cp, BROADCOM_MII_REG5, 0x1204);
            cas_phy_write(cp, BROADCOM_MII_REG7, 0x8006);
            cas_phy_write(cp, BROADCOM_MII_REG5, 0x0132);
            cas_phy_write(cp, BROADCOM_MII_REG7, 0x8006);
            cas_phy_write(cp, BROADCOM_MII_REG5, 0x0232);
            cas_phy_write(cp, BROADCOM_MII_REG7, 0x201F);
            cas_phy_write(cp, BROADCOM_MII_REG5, 0x0A20);

        }
        else if (PHY_BROADCOM_5411 == cp->phy_id)
        {
            val = cas_phy_read(cp, BROADCOM_MII_REG4);
            val = cas_phy_read(cp, BROADCOM_MII_REG4);
            if (val & 0x0080)
            {
                /* link workaround */
                cas_phy_write(cp, BROADCOM_MII_REG4,
                              val & ~0x0080);
            }

        }
        else if (cp->cas_flags & CAS_FLAG_SATURN)
        {
            writel((cp->phy_type & CAS_PHY_MII_MDIO0) ?
                   SATURN_PCFG_FSI : 0x0,
                   cp->regs + REG_SATURN_PCFG);

            /* load firmware to address 10Mbps auto-negotiation
             * issue. NOTE: this will need to be changed if the
             * default firmware gets fixed.
             */
            if (PHY_NS_DP83065 == cp->phy_id)
            {
                cas_saturn_firmware_load(cp);
            }
            cas_phy_powerup(cp);
        }

        /* advertise capabilities */
        val = cas_phy_read(cp, MII_BMCR);
        val &= ~BMCR_ANENABLE;
        cas_phy_write(cp, MII_BMCR, val);
        udelay(10);

        cas_phy_write(cp, MII_ADVERTISE,
                      cas_phy_read(cp, MII_ADVERTISE) |
                      (ADVERTISE_10HALF | ADVERTISE_10FULL |
                       ADVERTISE_100HALF | ADVERTISE_100FULL |
                       CAS_ADVERTISE_PAUSE |
                       CAS_ADVERTISE_ASYM_PAUSE));

        if (cp->cas_flags & CAS_FLAG_1000MB_CAP)
        {
            /* make sure that we don't advertise half
             * duplex to avoid a chip issue
             */
            val  = cas_phy_read(cp, CAS_MII_1000_CTRL);
            val &= ~CAS_ADVERTISE_1000HALF;
            val |= CAS_ADVERTISE_1000FULL;
            cas_phy_write(cp, CAS_MII_1000_CTRL, val);
        }

    }
    else
    {
        /* reset pcs for serdes */
        u32 val;
        int limit;

        writel(PCS_DATAPATH_MODE_SERDES,
               cp->regs + REG_PCS_DATAPATH_MODE);

        /* enable serdes pins on saturn */
        if (cp->cas_flags & CAS_FLAG_SATURN)
            writel(0, cp->regs + REG_SATURN_PCFG);

        /* Reset PCS unit. */
        val = readl(cp->regs + REG_PCS_MII_CTRL);
        val |= PCS_MII_RESET;
        writel(val, cp->regs + REG_PCS_MII_CTRL);

        limit = STOP_TRIES;
        while (--limit > 0)
        {
            udelay(10);
            if ((readl(cp->regs + REG_PCS_MII_CTRL) &
                    PCS_MII_RESET) == 0)
                break;
        }
        if (limit <= 0)
            netdev_warn(cp->dev, "PCS reset bit would not clear [%08x]\n",
                        readl(cp->regs + REG_PCS_STATE_MACHINE));

        /* Make sure PCS is disabled while changing advertisement
         * configuration.
         */
        writel(0x0, cp->regs + REG_PCS_CFG);

        /* Advertise all capabilities except half-duplex. */
        val  = readl(cp->regs + REG_PCS_MII_ADVERT);
        val &= ~PCS_MII_ADVERT_HD;
        val |= (PCS_MII_ADVERT_FD | PCS_MII_ADVERT_SYM_PAUSE |
                PCS_MII_ADVERT_ASYM_PAUSE);
        writel(val, cp->regs + REG_PCS_MII_ADVERT);

        /* enable PCS */
        writel(PCS_CFG_EN, cp->regs + REG_PCS_CFG);

        /* pcs workaround: enable sync detect */
        writel(PCS_SERDES_CTRL_SYNCD_EN,
               cp->regs + REG_PCS_SERDES_CTRL);
    }
}
