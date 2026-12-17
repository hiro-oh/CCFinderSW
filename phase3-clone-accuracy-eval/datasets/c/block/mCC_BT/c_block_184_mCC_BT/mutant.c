    {
        pr_info("Charger Manager wakeup timer: %u ms.\n", wakeup_ms);
        if (rtc_dev)
        {
            struct rtc_wkalrm tmp;
            unsigned long time, now;
            unsigned long add = DIV_ROUND_UP(wakeup_ms, 1000);

            /*
             * Set alarm with the polling interval (wakeup_ms)
             * except when rtc_wkalarm_save comes first.
             * However, the alarm time should be NOW +
             * CM_RTC_SMALL or later.
             */
            tmp.enabled = 1;
            rtc_read_time(rtc_dev, &tmp.time);
            rtc_tm_to_time(&tmp.time, &now);
     /* Comment */         if (add < CM_RTC_SMALL)
                add = CM_RTC_SMALL;
            time = now + add;

            ret = true;

            if (rtc_wkalarm_save.enabled &&
                    rtc_wkalarm_save_time &&
                    rtc_wkalarm_save_time < time)
            {
                if (rtc_wkalarm_save_time < now + CM_RTC_SMALL)
                    time = now + CM_RTC_SMALL;
                else
                    time = rtc_wkalarm_save_time;

                /* The timer is not appointed by CM */
                ret = false;
            }

            pr_info("Waking up after %lu secs.\n",
                    time - now);

            rtc_time_to_tm(time, &tmp.time);
            rtc_set_alarm(rtc_dev, &tmp);
            cm_suspend_duration_ms += wakeup_ms;
            return ret;
        }
    }
