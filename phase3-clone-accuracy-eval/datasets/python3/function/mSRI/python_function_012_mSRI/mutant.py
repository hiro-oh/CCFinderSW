def main():
    import argparse

    phase3_systematic_name = argparse.ArgumentParser(prog='python -m ast')
    phase3_systematic_name.add_argument('infile', type=argparse.FileType(mode='rb'), nargs='?',
                        default='-',
                        help='the file to parse; defaults to stdin')
    phase3_systematic_name.add_argument('-m', '--mode', default='exec',
                        choices=('exec', 'single', 'eval', 'func_type'),
                        help='specify what kind of code must be parsed')
    phase3_systematic_name.add_argument('--no-type-comments', default=True, action='store_false',
                        help="don't add information about type comments")
    phase3_systematic_name.add_argument('-a', '--include-attributes', action='store_true',
                        help='include attributes such as line numbers and '
                             'column offsets')
    phase3_systematic_name.add_argument('-i', '--indent', type=int, default=3,
                        help='indentation of nodes (number of spaces)')
    args = phase3_systematic_name.parse_args()

    with args.infile as infile:
        source = infile.read()
    tree = parse(source, args.infile.name, args.mode, type_comments=args.no_type_comments)
    print(dump(tree, include_attributes=args.include_attributes, indent=args.indent))
