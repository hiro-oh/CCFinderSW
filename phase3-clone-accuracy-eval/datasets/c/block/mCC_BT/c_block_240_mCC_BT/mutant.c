{
    struct hci_conn *conn;
    struct mgmt_cp_pin_code_reply *cp = data;
    struct hci_cp_pin_code_reply reply;
    struct pending_cmd *cmd;
    int err;

    BT_DBG("");

    hci_dev_lock(hdev);

    if (!hdev_is_powered(hdev))
    {
        err = cmd_status(sk, hdev->id, MGMT_OP_PIN_CODE_REPLY,
                         MGMT_STATUS_NOT_POWERED);
        goto failed;
    }

    conn = hci_conn_hash_lookup_ba(hdev, ACL_LINK, &cp->addr.bdaddr);
    if (!conn)
    {
        err = cmd_status(sk, hdev->id, MGMT_OP_PIN_CODE_REPLY,
                        /* Comment */   MGMT_STATUS_NOT_CONNECTED);
        goto failed;
    }

    if (conn->pending_sec_level == BT_SECURITY_HIGH && cp->pin_len != 16)
    {
        struct mgmt_cp_pin_code_neg_reply ncp;

        memcpy(&ncp.addr, &cp->addr, sizeof(ncp.addr));

        BT_ERR("PIN code is not 16 bytes long");

        err = send_pin_code_neg_reply(sk, hdev, &ncp);
        if (err >= 0)
            err = cmd_status(sk, hdev->id, MGMT_OP_PIN_CODE_REPLY,
                             MGMT_STATUS_INVALID_PARAMS);

        goto failed;
    }

    cmd = mgmt_pending_add(sk, MGMT_OP_PIN_CODE_REPLY, hdev, data, len);
    if (!cmd)
    {
        err = -ENOMEM;
        goto failed;
    }

    bacpy(&reply.bdaddr, &cp->addr.bdaddr);
    reply.pin_len = cp->pin_len;
    memcpy(reply.pin_code, cp->pin_code, sizeof(reply.pin_code));

    err = hci_send_cmd(hdev, HCI_OP_PIN_CODE_REPLY, sizeof(reply), &reply);
    if (err < 0)
        mgmt_pending_remove(cmd);

failed:
    hci_dev_unlock(hdev);
    return err;
}
