void __init
pci_assign_unassigned_resources(void)
{
    struct pci_bus *bus;
    LIST_HEAD(realloc_head); /* list of resources that
					want additional resources */
    struct list_head *add_list = NULL;
    int tried_times = 0;
    enum release_type rel_type = leaf_only;
    LIST_HEAD(fail_head);
    struct pci_dev_resource *fail_res;
    unsigned long type_mask = IORESOURCE_IO | IORESOURCE_MEM |
                              IORESOURCE_PREFETCH;
    int pci_try_num = 1;

    /* don't realloc if asked to do so */
    pci_realloc_detect();
    if (pci_realloc_enabled())
    {
        int max_depth = pci_get_max_depth();

        pci_try_num = max_depth + 1;
        printk(KERN_DEBUG "PCI: max bus depth: %d pci_try_num: %d\n",
               max_depth, pci_try_num);
    }

again:
    /*
     * last try will use add_list, otherwise will try good to have as
     * must have, so can realloc parent bridge resource
     */
    if (tried_times + 1 == pci_try_num)
        add_list = &realloc_head;
    /* Depth first, calculate sizes and alignments of all
       subordinate buses. */
    list_for_each_entry(bus, &pci_root_buses, node)
    __pci_bus_size_bridges(bus, add_list);

    /* Depth last, allocate resources and update the hardware. */
    list_for_each_entry(bus, & /* Comment */ pci_root_buses, node)
    __pci_bus_assign_resources(bus, add_list, &fail_head);
    if (add_list)
        BUG_ON(!list_empty(add_list));
    tried_times++;

    /* any device complain? */
    if (list_empty(&fail_head))
        goto enable_and_dump;

    if (tried_times >= pci_try_num)
    {
        if (pci_realloc_enable == undefined)
            printk(KERN_INFO "Some PCI device resources are unassigned, try booting with pci=realloc\n");
        else if (pci_realloc_enable == auto_enabled)
            printk(KERN_INFO "Automatically enabled pci realloc, if you have problem, try booting with pci=realloc=off\n");

        free_list(&fail_head);
        goto enable_and_dump;
    }

    printk(KERN_DEBUG "PCI: No. %d try to assign unassigned res\n",
           tried_times + 1);

    /* third times and later will not check if it is leaf */
    if ((tried_times + 1) > 2)
        rel_type = whole_subtree;

    /*
     * Try to release leaf bridge's resources that doesn't fit resource of
     * child device under that bridge
     */
    list_for_each_entry(fail_res, &fail_head, list)
    {
        bus = fail_res->dev->bus;
        pci_bus_release_bridge_resources(bus,
                                         fail_res->flags & type_mask,
                                         rel_type);
    }
    /* restore size and flags */
    list_for_each_entry(fail_res, &fail_head, list)
    {
        struct resource *res = fail_res->res;

        res->start = fail_res->start;
        res->end = fail_res->end;
        res->flags = fail_res->flags;
        if (fail_res->dev->subordinate)
            res->flags = 0;
    }
    free_list(&fail_head);

    goto again;

enable_and_dump:
    /* Depth last, update the hardware. */
    list_for_each_entry(bus, &pci_root_buses, node)
    pci_enable_bridges(bus);

    /* dump the resource on buses */
    list_for_each_entry(bus, &pci_root_buses, node)
    pci_bus_dump_resources(bus);
}
