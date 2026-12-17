def __init__(phase3_systematic_name, master, width=500, height=350,
                                      canvwidth=600, canvheight=500):
    TK.Frame.__init__(phase3_systematic_name, master, width=width, height=height)
    phase3_systematic_name._rootwindow = phase3_systematic_name.winfo_toplevel()
    phase3_systematic_name.width, phase3_systematic_name.height = width, height
    phase3_systematic_name.canvwidth, phase3_systematic_name.canvheight = canvwidth, canvheight
    phase3_systematic_name.bg = "white"
    phase3_systematic_name._canvas = TK.Canvas(master, width=width, height=height,
                             bg=phase3_systematic_name.bg, relief=TK.SUNKEN, borderwidth=2)
    phase3_systematic_name.hscroll = TK.Scrollbar(master, command=phase3_systematic_name._canvas.xview,
                                orient=TK.HORIZONTAL)
    phase3_systematic_name.vscroll = TK.Scrollbar(master, command=phase3_systematic_name._canvas.yview)
    phase3_systematic_name._canvas.configure(xscrollcommand=phase3_systematic_name.hscroll.set,
                           yscrollcommand=phase3_systematic_name.vscroll.set)
    phase3_systematic_name.rowconfigure(0, weight=1, minsize=0)
    phase3_systematic_name.columnconfigure(0, weight=1, minsize=0)
    phase3_systematic_name._canvas.grid(padx=1, in_ = phase3_systematic_name, pady=1, row=0,
            column=0, rowspan=1, columnspan=1, sticky='news')
    phase3_systematic_name.vscroll.grid(padx=1, in_ = phase3_systematic_name, pady=1, row=0,
            column=1, rowspan=1, columnspan=1, sticky='news')
    phase3_systematic_name.hscroll.grid(padx=1, in_ = phase3_systematic_name, pady=1, row=1,
            column=0, rowspan=1, columnspan=1, sticky='news')
    phase3_systematic_name.reset()
    phase3_systematic_name._rootwindow.bind('<Configure>', phase3_systematic_name.onResize)
