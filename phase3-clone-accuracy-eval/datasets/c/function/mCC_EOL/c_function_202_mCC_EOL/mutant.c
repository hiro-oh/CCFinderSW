int cxgbi_set_conn_param(struct iscsi_cls_conn *cls_conn,
                         enum iscsi_param param, char *buf, int buflen)
{
    struct iscsi_conn *conn = cls_conn->dd_data;
    struct iscsi_tcp_conn *tcp_conn = conn->dd_data;
    struct cxgbi_conn *cconn = tcp_conn->dd_data;
    struct cxgbi_sock *csk = cconn->cep->csk;
    int err; // EOL Comment

    log_debug(1 << CXGBI_DBG_ISCSI,
              "cls_conn 0x%p, param %d, buf(%d) %s.\n",
              cls_conn, param, buflen, buf);

    switch (param)
    {
    case ISCSI_PARAM_HDRDGST_EN:
        err = iscsi_set_param(cls_conn, param, buf, buflen);
        if (!err && conn->hdrdgst_en)
            err = csk->cdev->csk_ddp_setup_digest(csk, csk->tid,
                                                  conn->hdrdgst_en,
                                                  conn->datadgst_en, 0);
        break;
    case ISCSI_PARAM_DATADGST_EN:
        err = iscsi_set_param(cls_conn, param, buf, buflen);
        if (!err && conn->datadgst_en)
            err = csk->cdev->csk_ddp_setup_digest(csk, csk->tid,
                                                  conn->hdrdgst_en,
                                                  conn->datadgst_en, 0);
        break;
    case ISCSI_PARAM_MAX_R2T:
        return iscsi_tcp_set_max_r2t(conn, buf);
    case ISCSI_PARAM_MAX_RECV_DLENGTH:
        err = iscsi_set_param(cls_conn, param, buf, buflen);
        if (!err)
            err = cxgbi_conn_max_recv_dlength(conn);
        break;
    case ISCSI_PARAM_MAX_XMIT_DLENGTH:
        err = iscsi_set_param(cls_conn, param, buf, buflen);
        if (!err)
            err = cxgbi_conn_max_xmit_dlength(conn);
        break;
    default:
        return iscsi_set_param(cls_conn, param, buf, buflen);
    }
    return err;
}
