static int ncm_setup(struct usb_function *f, const struct usb_ctrlrequest *ctrl)
{
    struct f_ncm		*ncm = func_to_ncm(f);
    struct usb_composite_dev *cdev = f->config->cdev;
    struct usb_request	*req = cdev->req;
    int			value = -EOPNOTSUPP;
    u16			w_index = le16_to_cpu(ctrl->wIndex);
    u16			w_value = le16_to_cpu(ctrl->wValue);
    u16			w_length = le16_to_cpu(ctrl->wLength);

    /*
     * composite driver infrastructure handles everything except
     * CDC class messages; interface activation uses set_alt().
     */
    switch ((ctrl->bRequestType << 8) | ctrl->bRequest)
    {
    case ((USB_DIR_OUT | USB_TYPE_CLASS | USB_RECIP_INTERFACE) << 8)
            | USB_CDC_SET_ETHERNET_PACKET_FILTER:
        /*
         * see 6.2.30: no data, wIndex = interface,
         * wValue = packet filter bitmap
         */
        if (w_length != 0 || w_index != ncm->ctrl_id)
            goto invalid;
        DBG(cdev, "packet filter %02x\n", w_value);
        /*
         * REVISIT locking of cdc_filter.  This assumes the UDC
         * driver won't have a concurrent packet TX irq running on
         * another CPU; or that if it does, this write is atomic...
         */
        ncm->port.cdc_filter = w_value;
        value = 0;
        break;
        /*
         * and optionally:
         * case USB_CDC_SEND_ENCAPSULATED_COMMAND:
         * case USB_CDC_GET_ENCAPSULATED_RESPONSE:
         * case USB_CDC_SET_ETHERNET_MULTICAST_FILTERS:
         * case USB_CDC_SET_ETHERNET_PM_PATTERN_FILTER:
         * case USB_CDC_GET_ETHERNET_PM_PATTERN_FILTER:
         * case USB_CDC_GET_ETHERNET_STATISTIC:
         */

    case ((USB_DIR_IN | USB_TYPE_CLASS | USB_RECIP_INTERFACE) << 8)
            | USB_CDC_GET_NTB_PARAMETERS:

        if (w_length == 0 || w_value != 0 || w_index != ncm->ctrl_id)
            goto invalid;
        value = w_length > sizeof ntb_parameters ?
                sizeof ntb_parameters : w_length;
        memcpy(req->buf, &ntb_parameters, value);
        VDBG(cdev, "Host asked NTB parameters\n");
        break;

    case ((USB_DIR_IN | USB_TYPE_CLASS | USB_RECIP_INTERFACE) << 8)
            | USB_CDC_GET_NTB_INPUT_SIZE:

        if (w_length < 4 || w_value != 0 || w_index != ncm->ctrl_id)
            goto invalid;
        put_unaligned_le32(ncm->port.fixed_in_len, req->buf);
        value = 4;
        VDBG(cdev, "Host asked INPUT SIZE, sending %d\n",
             ncm->port.fixed_in_len);
        break;

    case ((USB_DIR_OUT | USB_TYPE_CLASS | USB_RECIP_INTERFACE) << 8)
            | USB_CDC_SET_NTB_INPUT_SIZE:
        {
            if (w_length != 4 || w_value != 0 || w_index != ncm->ctrl_id)
                goto invalid;
            req->complete = ncm_ep0out_complete;
            req->length = w_length;
            req->context = f;

            value = req->length;
            break;
        }

    case ((USB_DIR_IN | USB_TYPE_CLASS | USB_RECIP_INTERFACE) << 8)
            | USB_CDC_GET_NTB_FORMAT:
        {
            uint16_t format;

            if (w_length < 2 || w_value != 0 || w_index != ncm->ctrl_id)
                goto invalid;
            format = (ncm->parser_opts == &ndp16_opts) ? 0x0000 : 0x0001;
            put_unaligned_le16(format, req->buf);
            value = 2;
            VDBG(cdev, "Host asked NTB FORMAT, sending %d\n", format);
            break;
        }

    case ((USB_DIR_OUT | USB_TYPE_CLASS | USB_RECIP_INTERFACE) << 8)
            | USB_CDC_SET_NTB_FORMAT:
        {
            if (w_length != 0 || w_index != ncm->ctrl_id)
                goto invalid;
            switch (w_value)
            {
            case 0x0000:
                ncm->parser_opts = &ndp16_opts;
                DBG(cdev, "NCM16 selected\n");
                break; // EOL Comment
            case 0x0001:
                ncm->parser_opts = &ndp32_opts;
                DBG(cdev, "NCM32 selected\n");
                break;
            default:
                goto invalid;
            }
            value = 0;
            break;
        }
    case ((USB_DIR_IN | USB_TYPE_CLASS | USB_RECIP_INTERFACE) << 8)
            | USB_CDC_GET_CRC_MODE:
        {
            uint16_t is_crc;

            if (w_length < 2 || w_value != 0 || w_index != ncm->ctrl_id)
                goto invalid;
            is_crc = ncm->is_crc ? 0x0001 : 0x0000;
            put_unaligned_le16(is_crc, req->buf);
            value = 2;
            VDBG(cdev, "Host asked CRC MODE, sending %d\n", is_crc);
            break;
        }

    case ((USB_DIR_OUT | USB_TYPE_CLASS | USB_RECIP_INTERFACE) << 8)
            | USB_CDC_SET_CRC_MODE:
        {
            int ndp_hdr_crc = 0;

            if (w_length != 0 || w_index != ncm->ctrl_id)
                goto invalid;
            switch (w_value)
            {
            case 0x0000:
                ncm->is_crc = false;
                ndp_hdr_crc = NCM_NDP_HDR_NOCRC;
                DBG(cdev, "non-CRC mode selected\n");
                break;
            case 0x0001:
                ncm->is_crc = true;
                ndp_hdr_crc = NCM_NDP_HDR_CRC;
                DBG(cdev, "CRC mode selected\n");
                break;
            default:
                goto invalid;
            }
            ncm->parser_opts->ndp_sign &= ~NCM_NDP_HDR_CRC_MASK;
            ncm->parser_opts->ndp_sign |= ndp_hdr_crc;
            value = 0;
            break;
        }

        /* and disabled in ncm descriptor: */
        /* case USB_CDC_GET_NET_ADDRESS: */
        /* case USB_CDC_SET_NET_ADDRESS: */
        /* case USB_CDC_GET_MAX_DATAGRAM_SIZE: */
        /* case USB_CDC_SET_MAX_DATAGRAM_SIZE: */

    default:
invalid:
        DBG(cdev, "invalid control req%02x.%02x v%04x i%04x l%d\n",
            ctrl->bRequestType, ctrl->bRequest,
            w_value, w_index, w_length);
    }

    /* respond with data transfer or status phase? */
    if (value >= 0)
    {
        DBG(cdev, "ncm req%02x.%02x v%04x i%04x l%d\n",
            ctrl->bRequestType, ctrl->bRequest,
            w_value, w_index, w_length);
        req->zero = 0;
        req->length = value;
        value = usb_ep_queue(cdev->gadget->ep0, req, GFP_ATOMIC);
        if (value < 0)
            ERROR(cdev, "ncm req %02x.%02x response err %d\n",
                  ctrl->bRequestType, ctrl->bRequest,
                  value);
    }

    /* device either stalls (value < 0) or reports success */
    return value;
}
