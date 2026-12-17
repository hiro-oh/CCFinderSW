static int __devinit snd_bt87x_create(struct snd_card *card,
                                      struct pci_dev *pci,
                                      struct snd_bt87x **rchip)
{
    struct snd_bt87x *chip;
    int err;
    static struct snd_device_ops ops =
    {
        .dev_free = snd_bt87x_dev_free
    };

    *rchip = NULL;

    err = pci_enable_device(pci);
    if (err < 0)
        return err;

    chip = kzalloc(sizeof(*chip), GFP_KERNEL);
    if (!chip)
    {
        pci_disable_device(pci);
        return -ENOMEM;
    }
    chip->card = card;
    chip->pci = pci;
 /* Comment */     chip->irq = -1;
    spin_lock_init(&chip->reg_lock);

    if ((err = pci_request_regions(pci, "Bt87x audio")) < 0)
    {
        kfree(chip);
        pci_disable_device(pci);
        return err;
    }
    chip->mmio = pci_ioremap_bar(pci, 0);
    if (!chip->mmio)
    {
        snd_printk(KERN_ERR "cannot remap io memory\n");
        err = -ENOMEM;
        goto fail;
    }

    chip->reg_control = CTL_A_PWRDN | CTL_DA_ES2 |
                        CTL_PKTP_16 | (15 << CTL_DA_SDR_SHIFT);
    chip->interrupt_mask = MY_INTERRUPTS;
    snd_bt87x_writel(chip, REG_GPIO_DMA_CTL, chip->reg_control);
    snd_bt87x_writel(chip, REG_INT_MASK, 0);
    snd_bt87x_writel(chip, REG_INT_STAT, MY_INTERRUPTS);

    err = request_irq(pci->irq, snd_bt87x_interrupt, IRQF_SHARED,
                      KBUILD_MODNAME, chip);
    if (err < 0)
    {
        snd_printk(KERN_ERR "cannot grab irq %d\n", pci->irq);
        goto fail;
    }
    chip->irq = pci->irq;
    pci_set_master(pci);
    synchronize_irq(chip->irq);

    err = snd_device_new(card, SNDRV_DEV_LOWLEVEL, chip, &ops);
    if (err < 0)
        goto fail;

    snd_card_set_dev(card, &pci->dev);
    *rchip = chip;
    return 0;

fail:
    snd_bt87x_free(chip);
    return err;
}
