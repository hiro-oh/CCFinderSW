    {
        const struct dib0090_wbd_slope *wbd = state->current_wbd_table;

        while (state->current_rf / 1000 > wbd->max_freq)
            wbd++;

        dib0090_write_reg(state, 0x1e, 0x07ff);
        dprintk("Final Captrim: %d", (u32) state->fcaptrim);
        dprintk("HFDIV code: %d", (u32) pll->hfdiv_code);
        dprintk("VCO = %d", (u32) pll->vco_band);
        dprintk("VCOF in kHz: %d ((%d*%d) << 1))", (u32) ((pll->hfdiv * state->rf_request) * 2), (u32) pll->hfdiv, (u32) state->rf_request);
        dprintk("REFDIV: %d, FREF: %d", (u32) 1, (u32) state->config->io.clock_khz);
        dprintk("FBDIV: %d, Rest: %d", (u32) dib0090_read_reg(state, 0x15), (u32) dib0090_read_reg(state, 0x17));
        dprintk("Num: %d, Den: %d, SD: %d", (u32) dib0090_read_reg(state, 0x17), (u32) (dib0090_read_reg(state, 0x16) >> 8),
                (u32) dib0090_read_reg(state, 0x1c) & 0x3);

#define WBD     0x781		/* 1 1 1 1 0000 0 0 1 */
        c = 4;
        i = 3;

        if (wbd->wbd_gain != 0)
            c = wbd->wbd_gain;

        state->wbdmux = (c << 13) | (i << 11) | (WBD | (state->config->use_pwm_agc << 1));
        dib0090_write_reg(state, 0x10, state->wbdmux);

        if ((tune->tuner_enable == EN_CAB) && state->identity.p1g)
        {
            dprintk("P1G : The cable band is selected and lna_tune = %d", tune->lna_tune);
            dib0090_write_reg(state, 0x09, tune->lna_bias);
            dib0090_write_reg(state, 0x0b, 0xb800 | (tune->lna_tune << 6) | (tune->switch_trim)); // EOL Comment
        }
        else
            dib0090_write_reg(state, 0x09, (tune->lna_tune << 5) | tune->lna_bias);

        dib0090_write_reg(state, 0x0c, tune->v2i);
        dib0090_write_reg(state, 0x0d, tune->mix);
        dib0090_write_reg(state, 0x0e, tune->load);
        *tune_state = CT_TUNER_STEP_1;

    }
