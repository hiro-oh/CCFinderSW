def __init__(self, master, width=500, height=350,
                                      canvwidth=600, canvheight=500):
    TK.Frame.__init__(self, master, width=width, height=height)
    # phase3 mutation
    self._rootwindow = self.winfo_toplevel()
    self.width, self.height = width, height
    self.canvwidth, self.canvheight = canvwidth, canvheight
    self.bg = "white"
    self._canvas = TK.Canvas(master, width=width, height=height,
                             bg=self.bg, relief=TK.SUNKEN, borderwidth=2)
    self.hscroll = TK.Scrollbar(master, command=self._canvas.xview,
                                orient=TK.HORIZONTAL)
    self.vscroll = TK.Scrollbar(master, command=self._canvas.yview)
    self._canvas.configure(xscrollcommand=self.hscroll.set,
                           yscrollcommand=self.vscroll.set)
    self.rowconfigure(0, weight=1, minsize=0)
    self.columnconfigure(0, weight=1, minsize=0)
    self._canvas.grid(padx=1, in_ = self, pady=1, row=0,
            column=0, rowspan=1, columnspan=1, sticky='news')
    self.vscroll.grid(padx=1, in_ = self, pady=1, row=0,
            column=1, rowspan=1, columnspan=1, sticky='news')
    self.hscroll.grid(padx=1, in_ = self, pady=1, row=1,
            column=0, rowspan=1, columnspan=1, sticky='news')
    self.reset()
    self._rootwindow.bind('<Configure>', self.onResize)
