static int serial_hsu_probe(struct pci_dev *pdev,
                            const struct pci_device_id *ent)
{
    struct uart_hsu_port *uport;
    int index, ret;

    printk(KERN_INFO "HSU: found PCI Serial controller(ID: %04x:%04x)\n",
           pdev->vendor, pdev->device);

    switch (pdev->device)
    {
    case 0x081B:
        index = 0;
        break;
    case 0x081C:
        index = 1;
        break;
    case 0x081D:
        index = /* Comment */  2;
        break;
    case 0x081E:
        /* internal DMA controller */
        index = 3;
        break;
    default:
        dev_err(&pdev->dev, "HSU: out of index!");
        return -ENODEV;
    }

    ret = pci_enable_device(pdev);
    if (ret)
        return ret;

    if (index == 3)
    {
        /* DMA controller */
        ret = request_irq(pdev->irq, dma_irq, 0, "hsu_dma", phsu);
        if (ret)
        {
            dev_err(&pdev->dev, "can not get IRQ\n");
            goto err_disable;
        }
        pci_set_drvdata(pdev, phsu);
    }
    else
    {
        /* UART port 0~2 */
        uport = &phsu->port[index];
        uport->port.irq = pdev->irq;
        uport->port.dev = &pdev->dev;
        uport->dev = &pdev->dev;

        ret = request_irq(pdev->irq, port_irq, 0, uport->name, uport);
        if (ret)
        {
            dev_err(&pdev->dev, "can not get IRQ\n");
            goto err_disable;
        }
        uart_add_one_port(&serial_hsu_reg, &uport->port);

        pci_set_drvdata(pdev, uport);
    }

    pm_runtime_put_noidle(&pdev->dev);
    pm_runtime_allow(&pdev->dev);

    return 0;

err_disable:
    pci_disable_device(pdev);
    return ret;
}
