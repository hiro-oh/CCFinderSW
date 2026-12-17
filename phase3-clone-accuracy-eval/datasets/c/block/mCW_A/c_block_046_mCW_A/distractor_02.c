    {
        ustatus = nv_rd32(dev, 0x405018) & 0x7fffffff;
        if (display)
        {
            NV_INFO(dev, "PGRAPH - TRAP_CCACHE");
            nouveau_bitfield_print(nv50_graph_trap_ccache, ustatus);
            printk("\n");
            NV_INFO(dev, "PGRAPH - TRAP_CCACHE %08x %08x %08x %08x"
                    " %08x %08x %08x\n",
                    nv_rd32(dev, 0x405000), nv_rd32(dev, 0x405004),
                    nv_rd32(dev, 0x405008), nv_rd32(dev, 0x40500c),
                    nv_rd32(dev, 0x405010), nv_rd32(dev, 0x405014),
                    nv_rd32(dev, 0x40501c));

        }

        nv_wr32(dev, 0x405018, 0xc0000000);
        nv_wr32(dev, 0x400108, 0x010);
        status &= ~0x010;
    }
