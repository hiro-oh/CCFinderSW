int sb_dsp_reset(sb_devc * devc)
{
    int loopc;

    DEB(printk("Entered sb_dsp_reset()\n"));

    if (devc->model == MDL_ESS) return ess_dsp_reset (devc);

    /* This is only for non-ESS chips */

    outb(1, DSP_RESET);

    udelay(10);
    outb(0, DSP_RESET);
    udelay(30);

    for (loopc = 0; loopc < 1000 && !(inb(DSP_DATA_AVAIL) & 0x80); loopc++);

    if (inb(DSP_READ) != 0xAA)
    {
        DDB(printk("sb: No response to RESET\n"));
        return 0;	/* Sorry */
    }

    DEB(printk("sb_dsp_reset() OK\n"));

    return 1;
}
