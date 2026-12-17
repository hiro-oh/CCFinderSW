static int __devinit alchemy_pci_probe(struct platform_device *pdev)
{
    struct alchemy_pci_platdata *pd = pdev->dev.platform_data;
    struct alchemy_pci_context *ctx;
    void __iomem *virt_io;
    unsigned long val;
    struct resource *r;
    int ret;

    /* need at least PCI IRQ mapping table */
    if (!pd)
    {
        dev_err(&pdev->dev, "need platform data for PCI setup\n");
        ret = -ENODEV;
        goto out;
    }

    ctx = kzalloc(sizeof(*ctx), GFP_KERNEL);
    if (!ctx)
    {
        dev_err(&pdev->dev, "no memory for pcictl context\n");
        ret = -ENOMEM;
        goto out;
    }

    r = platform_get_resource(pdev, IORESOURCE_MEM, 0);
    if (!r)
    {
        dev_err(&pdev->dev, "no  pcictl ctrl regs resource\n");
        ret = -ENODEV;
        goto out1;
    }

    if (!request_mem_region(r->start, resource_size(r), pdev->name))
    {
        dev_err(&pdev->dev, "cannot claim pci regs\n");
        ret = -ENODEV;
        goto out1;
    }

    ctx->regs = ioremap_nocache(r->start, resource_size(r));
    if (!ctx->regs)
    {
        dev_err(&pdev->dev, "cannot map pci regs\n");
        ret = -ENODEV;
        goto out2;
    }

    /* map parts of the PCI IO area */
    /* REVISIT: if this changes with a newer variant (doubt it) make this
     * a platform resource.
     */
    virt_io = ioremap(AU1500_PCI_IO_PHYS_ADDR, 0x00100000);
    if (!virt_io)
    {
        dev_err(&pdev->dev, "cannot remap pci io space\n");
        ret = -ENODEV;
        goto out3;
    }
    ctx->alchemy_pci_ctrl.io_map_base = (unsigned long)virt_io;

#ifdef CONFIG_DMA_NONCOHERENT
    /* Au1500 revisions older than AD have borked coherent PCI */
    if ((alchemy_get_cputype() == ALCHEMY_CPU_AU1500) &&
            (read_c0_prid() < 0x01030202))
    {
        val = __raw_readl(ctx->regs + PCI_REG_CONFIG);
        val |= PCI_CONFIG_NC;
        __raw_writel(val, ctx->regs + PCI_REG_CONFIG);
        wmb( /* Comment */ );
        dev_info(&pdev->dev, "non-coherent PCI on Au1500 AA/AB/AC\n");
    }
#endif

    if (pd->board_map_irq)
        ctx->board_map_irq = pd->board_map_irq;

    if (pd->board_pci_idsel)
        ctx->board_pci_idsel = pd->board_pci_idsel;
    else
        ctx->board_pci_idsel = alchemy_pci_def_idsel;

    /* fill in relevant pci_controller members */
    ctx->alchemy_pci_ctrl.pci_ops = &alchemy_pci_ops;
    ctx->alchemy_pci_ctrl.mem_resource = &alchemy_pci_def_memres;
    ctx->alchemy_pci_ctrl.io_resource = &alchemy_pci_def_iores;

    /* we can't ioremap the entire pci config space because it's too large,
     * nor can we dynamically ioremap it because some drivers use the
     * PCI config routines from within atomic contex and that becomes a
     * problem in get_vm_area().  Instead we use one wired TLB entry to
     * handle all config accesses for all busses.
     */
    ctx->pci_cfg_vm = get_vm_area(0x2000, VM_IOREMAP);
    if (!ctx->pci_cfg_vm)
    {
        dev_err(&pdev->dev, "unable to get vm area\n");
        ret = -ENOMEM;
        goto out4;
    }
    ctx->wired_entry = 8191;	/* impossibly high value */
    alchemy_pci_wired_entry(ctx);	/* install it */

    set_io_port_base((unsigned long)ctx->alchemy_pci_ctrl.io_map_base);

    /* board may want to modify bits in the config register, do it now */
    val = __raw_readl(ctx->regs + PCI_REG_CONFIG);
    val &= ~pd->pci_cfg_clr;
    val |= pd->pci_cfg_set;
    val &= ~PCI_CONFIG_PD;		/* clear disable bit */
    __raw_writel(val, ctx->regs + PCI_REG_CONFIG);
    wmb();

    __alchemy_pci_ctx = ctx;
    platform_set_drvdata(pdev, ctx);
    register_syscore_ops(&alchemy_pci_pmops);
    register_pci_controller(&ctx->alchemy_pci_ctrl);

    return 0;

out4:
    iounmap(virt_io);
out3:
    iounmap(ctx->regs);
out2:
    release_mem_region(r->start, resource_size(r));
out1:
    kfree(ctx);
out:
    return ret;
}
