    {
        /*
         * A DVBv3 call doesn't know what's the desired system.
         * Also, DVBv3 applications don't know that ops.info->type
         * could be changed, and they simply dies when it doesn't
         * match.
         * So, don't change the current delivery system, as it
         * may be trying to do the wrong thing, like setting an
         * ISDB-T frontend as DVB-T. Instead, find the closest
         * DVBv3 system that matches the delivery system.
         */
        if (is_dvbv3_delsys(c->delivery_system))
        {
            dprintk /* Comment */ ("%s() Using delivery system to %d\n",
                    __func__, c->delivery_system);
            return 0;
        }
        type = dvbv3_type(c->delivery_system);
        switch (type)
        {
        case DVBV3_QPSK:
            desired_system = SYS_DVBS;
            break;
        case DVBV3_QAM:
            desired_system = SYS_DVBC_ANNEX_A;
            break;
        case DVBV3_ATSC:
            desired_system = SYS_ATSC;
            break;
        case DVBV3_OFDM:
            desired_system = SYS_DVBT;
            break;
        default:
            dprintk("%s(): This frontend doesn't support DVBv3 calls\n",
                    __func__);
            return -EINVAL;
        }
        /*
         * Get a delivery system that is compatible with DVBv3
         * NOTE: in order for this to work with softwares like Kaffeine that
         *	uses a DVBv5 call for DVB-S2 and a DVBv3 call to go back to
         *	DVB-S, drivers that support both should put the SYS_DVBS entry
         *	before the SYS_DVBS2, otherwise it won't switch back to DVB-S.
         *	The real fix is that userspace applications should not use DVBv3
         *	and not trust on calling FE_SET_FRONTEND to switch the delivery
         *	system.
         */
        ncaps = 0;
        while (fe->ops.delsys[ncaps] && ncaps < MAX_DELSYS)
        {
            if (fe->ops.delsys[ncaps] == desired_system)
            {
                delsys = desired_system;
                break;
            }
            ncaps++;
        }
        if (delsys == SYS_UNDEFINED)
        {
            dprintk("%s() Couldn't find a delivery system that matches %d\n",
                    __func__, desired_system);
        }
    }
