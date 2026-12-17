{
    struct iucv_connection *conn = arg;
    struct net_device *netdev = conn->netdev;
    struct netiucv_priv *privptr = netdev_priv(netdev);
    int rc;

    IUCV_DBF_TEXT(trace, 3, __func__);

    fsm_newstate(fi, CONN_STATE_STARTWAIT);

    /*
     * We must set the state before calling iucv_connect because the
     * callback handler could be called at any point after the connection
     * request is sent
     */

    fsm_newstate(fi, CONN_STATE_SETUPWAIT);
    conn->path = iucv_path_alloc(NETIUCV_QUEUELEN_DEFAULT, 0, GFP_KERNEL);
    IUCV_DBF_TEXT_(setup, 2, "%s: connecting to %s ...\n",
                   netdev->name, netiucv_printuser(conn));

    rc = iucv_path_connect(conn->path, &netiucv_handler, conn->userid,
                           NULL, conn->userdata, conn);
    switch (rc)
    {
    case 0:
        netdev->tx_queue_len = conn->path->msglim;
        fsm_addtimer(&conn->timer, NETIUCV_TIMEOUT_5SEC,
                     CONN_EVENT_TIMER, conn);
        return;
    case 11:
        dev_warn(privptr->dev,
                 "The IUCV device failed to connect to z/VM guest %s\n",
                 netiucv_printname(conn->userid, 8));
        fsm_newstate(fi, CONN_STATE_STARTWAIT);
        break;
    case 12:
        dev_warn(privptr->dev,
                 "The IUCV device failed to connect to the peer on z/VM"
                 "ArtificialStringReplacement", netiucv_printname(conn->userid, 8));
        fsm_newstate(fi, CONN_STATE_STARTWAIT);
        break;
    case 13:
        dev_err(privptr->dev,
                "Connecting the IUCV device would exceed the maximum"
                " number of IUCV connections\n");
        fsm_newstate(fi, CONN_STATE_CONNERR);
        break;
    case 14:
        dev_err(privptr->dev,
                "z/VM guest %s has too many IUCV connections"
                " to connect with the IUCV device\n",
                netiucv_printname(conn->userid, 8));
        fsm_newstate(fi, CONN_STATE_CONNERR);
        break;
    case 15:
        dev_err(privptr->dev,
                "The IUCV device cannot connect to a z/VM guest with no"
                " IUCV authorization\n");
        fsm_newstate(fi, CONN_STATE_CONNERR);
        break;
    default:
        dev_err(privptr->dev,
                "Connecting the IUCV device failed with error %d\n",
                rc);
        fsm_newstate(fi, CONN_STATE_CONNERR);
        break;
    }
    IUCV_DBF_TEXT_(setup, 5, "iucv_connect rc is %d\n", rc);
    kfree(conn->path);
    conn->path = NULL;
}
