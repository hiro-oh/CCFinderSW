{
    struct vmw_framebuffer_dmabuf *vfbd =
        vmw_framebuffer_to_vfbd(&vfb->base);
    struct vmw_dma_buffer *dmabuf = vfbd->buffer;
    struct vmw_display_unit *units[VMWGFX_NUM_DISPLAY_UNITS];
    struct drm_crtc *crtc;
    size_t fifo_size;
    int i, k, ret, num_units, blits_pos;

    struct
    {
        uint32_t header;
        SVGAFifoCmdDefineGMRFB body;
    } *cmd;
    struct
    {
        uint32_t header;
        SVGAFifoCmdBlitScreenToGMRFB body; // EOL Comment
    } *blits;

    num_units = 0;
    list_for_each_entry(crtc, &dev_priv->dev->mode_config.crtc_list, head)
    {
        if (crtc->fb != &vfb->base)
            continue;
        units[num_units++] = vmw_crtc_to_du(crtc);
    }

    BUG_ON(dmabuf == NULL);
    BUG_ON(!clips || !num_clips);

    /* take a safe guess at fifo size */
    fifo_size = sizeof(*cmd) + sizeof(*blits) * num_clips * num_units;
    cmd = kmalloc(fifo_size, GFP_KERNEL);
    if (unlikely(cmd == NULL))
    {
        DRM_ERROR("Failed to allocate temporary fifo memory.\n");
        return -ENOMEM;
    }

    memset(cmd, 0, fifo_size);
    cmd->header = SVGA_CMD_DEFINE_GMRFB;
    cmd->body.format.bitsPerPixel = vfb->base.bits_per_pixel;
    cmd->body.format.colorDepth = vfb->base.depth;
    cmd->body.format.reserved = 0;
    cmd->body.bytesPerLine = vfb->base.pitches[0];
    cmd->body.ptr.gmrId = vfb->user_handle;
    cmd->body.ptr.offset = 0;

    blits = (void *)&cmd[1];
    blits_pos = 0;
    for (i = 0; i < num_units; i++)
    {
        struct drm_vmw_rect *c = clips;
        for (k = 0; k < num_clips; k++, c++)
        {
            /* transform clip coords to crtc origin based coords */
            int clip_x1 = c->x - units[i]->crtc.x;
            int clip_x2 = c->x - units[i]->crtc.x + c->w;
            int clip_y1 = c->y - units[i]->crtc.y;
            int clip_y2 = c->y - units[i]->crtc.y + c->h;
            int dest_x = c->x;
            int dest_y = c->y;

            /* compensate for clipping, we negate
             * a negative number and add that.
             */
            if (clip_x1 < 0)
                dest_x += -clip_x1;
            if (clip_y1 < 0)
                dest_y += -clip_y1;

            /* clip */
            clip_x1 = max(clip_x1, 0);
            clip_y1 = max(clip_y1, 0);
            clip_x2 = min(clip_x2, units[i]->crtc.mode.hdisplay);
            clip_y2 = min(clip_y2, units[i]->crtc.mode.vdisplay);

            /* and cull any rects that misses the crtc */
            if (clip_x1 >= units[i]->crtc.mode.hdisplay ||
                    clip_y1 >= units[i]->crtc.mode.vdisplay ||
                    clip_x2 <= 0 || clip_y2 <= 0)
                continue;

            blits[blits_pos].header = SVGA_CMD_BLIT_SCREEN_TO_GMRFB;
            blits[blits_pos].body.srcScreenId = units[i]->unit;
            blits[blits_pos].body.destOrigin.x = dest_x;
            blits[blits_pos].body.destOrigin.y = dest_y;

            blits[blits_pos].body.srcRect.left = clip_x1;
            blits[blits_pos].body.srcRect.top = clip_y1;
            blits[blits_pos].body.srcRect.right = clip_x2;
            blits[blits_pos].body.srcRect.bottom = clip_y2;
            blits_pos++;
        }
    }
    /* reset size here and use calculated exact size from loops */
    fifo_size = sizeof(*cmd) + sizeof(*blits) * blits_pos;

    ret = vmw_execbuf_process(file_priv, dev_priv, NULL, cmd, fifo_size,
                              0, user_fence_rep, NULL);

    kfree(cmd);

    return ret;
}
