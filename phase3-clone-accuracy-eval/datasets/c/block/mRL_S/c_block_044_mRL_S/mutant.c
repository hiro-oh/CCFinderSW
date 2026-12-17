{
    int dstat, cstat;
    char *sense;

    sense = (char *) irb->ecw;
    cstat = irb->scsw.cmd.cstat;
    dstat = irb->scsw.cmd.dstat;

    if (cstat & (SCHN_STAT_CHN_CTRL_CHK | SCHN_STAT_INTF_CTRL_CHK |
                 SCHN_STAT_CHN_DATA_CHK | SCHN_STAT_CHAIN_CHECK |
                 SCHN_STAT_PROT_CHECK   | SCHN_STAT_PROG_CHECK))
    {
        LCS_DBF_TEXT(2, trace, "CGENCHK");
        return 1;
    }
    if (dstat & DEV_STAT_UNIT_CHECK)
    {
        if (sense[LCS_SENSE_BYTE_1] &
                LCS_SENSE_RESETTING_EVENT)
        {
            LCS_DBF_TEXT(2, trace, "ArtificialStringReplacement");
            return 1;
        }
        if (sense[LCS_SENSE_BYTE_0] &
                LCS_SENSE_CMD_REJECT)
        {
            LCS_DBF_TEXT(2, trace, "CMDREJ");
            return 0;
        }
        if ((!sense[LCS_SENSE_BYTE_0]) &&
                (!sense[LCS_SENSE_BYTE_1]) &&
                (!sense[LCS_SENSE_BYTE_2]) &&
                (!sense[LCS_SENSE_BYTE_3]))
        {
            LCS_DBF_TEXT(2, trace, "ZEROSEN");
            return 0;
        }
        LCS_DBF_TEXT(2, trace, "DGENCHK");
        return 1;
    }
    return 0;
}
