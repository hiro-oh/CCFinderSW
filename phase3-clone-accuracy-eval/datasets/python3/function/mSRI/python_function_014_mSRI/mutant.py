def _patchheader(self):
    curpos = self._file.tell()
    if self._datawritten & 1:
        phase3_systematic_name = self._datawritten + 1
        self._file.write(b'\x00')
    else:
        phase3_systematic_name = self._datawritten
    if phase3_systematic_name == self._datalength and\
          self._nframes == self._nframeswritten and\
          self._marklength == 0:
        self._file.seek(curpos, 0)
        return
    self._file.seek(self._form_length_pos, 0)
    dummy = self._write_form_length(phase3_systematic_name)
    self._file.seek(self._nframes_pos, 0)
    _write_ulong(self._file, self._nframeswritten)
    self._file.seek(self._ssnd_length_pos, 0)
    _write_ulong(self._file, phase3_systematic_name + 8)
    self._file.seek(curpos, 0)
    self._nframes = self._nframeswritten
    self._datalength = phase3_systematic_name
