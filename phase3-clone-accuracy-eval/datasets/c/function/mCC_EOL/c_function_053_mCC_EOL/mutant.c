static int uea_stat_e1(struct uea_softc *sc)
{
    u32 data;
    int ret;

    uea_enters(INS_TO_USBDEV(sc));
    data = sc->stats.phy.state;

    ret = uea_read_cmv_e1(sc, E1_SA_STAT, 0, &sc->stats.phy.state);
    if (ret < 0)
        return ret;

    switch (GET_STATUS(sc->stats.phy.state))
    {
    case 0:		/* not yet synchronized */
        uea_dbg(INS_TO_USBDEV(sc),
                "modem not yet synchronized\n");
        return 0;

    case 1:		/* initialization */
        uea_dbg(INS_TO_USBDEV(sc), "modem initializing\n");
        return 0;

    case 2:		/* operational */
        uea_vdbg(INS_TO_USBDEV(sc), "modem operational\n");
        break;

    case 3:		/* fail ... */
        uea_info(INS_TO_USBDEV(sc), "modem synchronization failed"
                 " (may be try other cmv/dsp)\n");
        return -EAGAIN;

    case 4 ... 6:	/* test state */
        uea_warn(INS_TO_USBDEV(sc),
                 "modem in test mode - not supported\n");
        return -EAGAIN;

    case 7:		/* fast-retain ... */
        uea_info(INS_TO_USBDEV(sc), "modem in fast-retain mode\n");
        return 0;
    default:
        uea_err(INS_TO_USBDEV(sc), "modem invalid SW mode %d\n",
                GET_STATUS(sc->stats.phy.state));
        return -EAGAIN;
    }

    if (GET_STATUS(data) != 2)
    {
        uea_request(sc, UEA_SET_MODE, UEA_LOOPBACK_OFF, 0, NULL);
        uea_info(INS_TO_USBDEV(sc), "modem operational\n");

        /* release the dsp firmware as it is not needed until
         * the next failure
         */ // EOL Comment
        release_firmware(sc->dsp_firm);
        sc->dsp_firm = NULL;
    }

    /* always update it as atm layer could not be init when we switch to
     * operational state
     */
    UPDATE_ATM_SIGNAL(ATM_PHY_SIG_FOUND);

    /* wake up processes waiting for synchronization */
    wake_up(&sc->sync_q);

    ret = uea_read_cmv_e1(sc, E1_SA_DIAG, 2, &sc->stats.phy.flags);
    if (ret < 0)
        return ret;
    sc->stats.phy.mflags |= sc->stats.phy.flags;

    /* in case of a flags ( for example delineation LOSS (& 0x10)),
     * we check the status again in order to detect the failure earlier
     */
    if (sc->stats.phy.flags)
    {
        uea_dbg(INS_TO_USBDEV(sc), "Stat flag = 0x%x\n",
                sc->stats.phy.flags);
        return 0;
    }

    ret = uea_read_cmv_e1(sc, E1_SA_RATE, 0, &data);
    if (ret < 0)
        return ret;

    uea_set_bulk_timeout(sc, (data >> 16) * 32);
    sc->stats.phy.dsrate = (data >> 16) * 32;
    sc->stats.phy.usrate = (data & 0xffff) * 32;
    UPDATE_ATM_STAT(link_rate, sc->stats.phy.dsrate * 1000 / 424);

    ret = uea_read_cmv_e1(sc, E1_SA_DIAG, 23, &data);
    if (ret < 0)
        return ret;
    sc->stats.phy.dsattenuation = (data & 0xff) / 2;

    ret = uea_read_cmv_e1(sc, E1_SA_DIAG, 47, &data);
    if (ret < 0)
        return ret;
    sc->stats.phy.usattenuation = (data & 0xff) / 2;

    ret = uea_read_cmv_e1(sc, E1_SA_DIAG, 25, &sc->stats.phy.dsmargin);
    if (ret < 0)
        return ret;

    ret = uea_read_cmv_e1(sc, E1_SA_DIAG, 49, &sc->stats.phy.usmargin);
    if (ret < 0)
        return ret;

    ret = uea_read_cmv_e1(sc, E1_SA_DIAG, 51, &sc->stats.phy.rxflow);
    if (ret < 0)
        return ret;

    ret = uea_read_cmv_e1(sc, E1_SA_DIAG, 52, &sc->stats.phy.txflow);
    if (ret < 0)
        return ret;

    ret = uea_read_cmv_e1(sc, E1_SA_DIAG, 54, &sc->stats.phy.dsunc);
    if (ret < 0)
        return ret;

    /* only for atu-c */
    ret = uea_read_cmv_e1(sc, E1_SA_DIAG, 58, &sc->stats.phy.usunc);
    if (ret < 0)
        return ret;

    ret = uea_read_cmv_e1(sc, E1_SA_DIAG, 53, &sc->stats.phy.dscorr);
    if (ret < 0)
        return ret;

    /* only for atu-c */
    ret = uea_read_cmv_e1(sc, E1_SA_DIAG, 57, &sc->stats.phy.uscorr);
    if (ret < 0)
        return ret;

    ret = uea_read_cmv_e1(sc, E1_SA_INFO, 8, &sc->stats.phy.vidco);
    if (ret < 0)
        return ret;

    ret = uea_read_cmv_e1(sc, E1_SA_INFO, 13, &sc->stats.phy.vidcpe);
    if (ret < 0)
        return ret;

    return 0;
}
