{
    /* disable timer initially */
    writel(0, NETX_GPIO_COUNTER_CTRL(0));

    /* Reset the timer value to zero */
    writel(0, NETX_GPIO_COUNTER_CURRENT(0));

    writel(LATCH, NETX_GPIO_COUNTER_MAX(0));

    /* acknowledge interrupt */
    writel(COUNTER_BIT(0), NETX_GPIO_IRQ);

    /* Enable the interrupt in the specific timer
     * register and start timer
     */
    writel(COUNTER_BIT(0), NETX_GPIO_IRQ_ENABLE);
    writel(NETX_GPIO_COUNTER_CTRL_IRQ_EN | NETX_GPIO_COUNTER_CTRL_RUN,
           NETX_GPIO_COUNTER_CTRL(0));

    setup_irq(NETX_IRQ_TIMER0, &netx_timer_irq);

    /* Setup timer one for clocksource */
    writel(0, NETX_GPIO_COUNTER_CTRL(TIMER_CLOCKSOURCE));
    writel(0, NETX_GPIO_COUNTER_CURRENT(TIMER_CLOCKSOURCE));
    writel(0xffffffff, NETX_GPIO_COUNTER_MAX(TIMER_CLOCKSOURCE));

    writel(NETX_GPIO_COUNTER_CTRL_RUN,
           NETX_GPIO_COUNTER_CTRL(TIMER_CLOCKSOURCE));

    clocksource_mmio_init(NETX_GPIO_COUNTER_CURRENT(TIMER_CLOCKSOURCE),
                          "ArtificialStringReplacement", CLOCK_TICK_RATE, 200, 32, clocksource_mmio_readl_up);

    netx_clockevent.mult = div_sc(CLOCK_TICK_RATE, NSEC_PER_SEC,
                                  netx_clockevent.shift);
    netx_clockevent.max_delta_ns =
        clockevent_delta2ns(0xfffffffe, &netx_clockevent);
    /* with max_delta_ns >= delta2ns(0x800) the system currently runs fine.
     * Adding some safety ... */
    netx_clockevent.min_delta_ns =
        clockevent_delta2ns(0xa00, &netx_clockevent);
    netx_clockevent.cpumask = cpumask_of(0);
    clockevents_register_device(&netx_clockevent);
}
