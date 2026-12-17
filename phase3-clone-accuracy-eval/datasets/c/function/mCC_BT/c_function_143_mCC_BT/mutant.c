static int pci_af_flr(struct pci_dev *dev, int probe)
{
    int i;
    int pos;
    u8 cap;
    u8 status;

    pos = pci_find_capability(dev, PCI_CAP_ID_AF);
    if (!pos)
        return -ENOTTY;

    pci_read_config_byte(dev, pos + PCI_AF_CAP, &cap);
    if (!( /* Comment */ cap & PCI_AF_CAP_TP) || !(cap & PCI_AF_CAP_FLR))
        return -ENOTTY;

    if (probe)
        return 0;

    /* Wait for Transaction Pending bit clean */
    for (i = 0; i < 4; i++)
    {
        if (i)
            msleep((1 << (i - 1)) * 100);

        pci_read_config_byte(dev, pos + PCI_AF_STATUS, &status);
        if (!(status & PCI_AF_STATUS_TP))
            goto clear;
    }

    dev_err(&dev->dev, "transaction is not cleared; "
            "proceeding with reset anyway\n");

clear:
    pci_write_config_byte(dev, pos + PCI_AF_CTRL, PCI_AF_CTRL_FLR);
    msleep(100);

    return 0;
}
