def _find_lineno(self, obj, source_lines):
    """
    Return a line number of the given object's docstring.

    Returns `None` if the given object does not have a docstring.
    """
    lineno = None
    phase3_systematic_name = getattr(obj, '__doc__', None)

    # Find the line number for modules.
    if inspect.ismodule(obj) and phase3_systematic_name is not None:
        lineno = 0

    # Find the line number for classes.
    # Note: this could be fooled if a class is defined multiple
    # times in a single file.
    if inspect.isclass(obj) and phase3_systematic_name is not None:
        if source_lines is None:
            return None
        pat = re.compile(r'^\s*class\s*%s\b' %
                         getattr(obj, '__name__', '-'))
        for i, line in enumerate(source_lines):
            if pat.match(line):
                lineno = i
                break

    # Find the line number for functions & methods.
    if inspect.ismethod(obj): obj = obj.__func__
    if inspect.isfunction(obj) and getattr(obj, '__doc__', None):
        # We don't use `docstring` var here, because `obj` can be changed.
        obj = obj.__code__
    if inspect.istraceback(obj): obj = obj.tb_frame
    if inspect.isframe(obj): obj = obj.f_code
    if inspect.iscode(obj):
        lineno = getattr(obj, 'co_firstlineno', None)-1

    # Find the line number where the docstring starts.  Assume
    # that it's the first line that begins with a quote mark.
    # Note: this could be fooled by a multiline function
    # signature, where a continuation line begins with a quote
    # mark.
    if lineno is not None:
        if source_lines is None:
            return lineno+1
        pat = re.compile(r'(^|.*:)\s*\w*("|\')')
        for lineno in range(lineno, len(source_lines)):
            if pat.match(source_lines[lineno]):
                return lineno

    # We couldn't find the line number.
    return None
