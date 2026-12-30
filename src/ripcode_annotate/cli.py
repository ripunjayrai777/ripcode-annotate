import argparse
from .export import export, FORMATS


def main():
    parser = argparse.ArgumentParser(prog="ripannotate")
    sub = parser.add_subparsers(dest="command", required=True)
    g = sub.add_parser("gui", help="open the annotation window")
    g.add_argument("folder", nargs="?")
    e = sub.add_parser("export", help="export saved annotations")
    e.add_argument("folder")
    e.add_argument("format", choices=FORMATS)
    e.add_argument("out")
    args = parser.parse_args()
    try:
        if args.command == "gui":
            from .gui import run
            run(args.folder)
        else:
            print("Exported to", export(args.folder, args.format, args.out))
    except (ValueError, OSError) as err:
        parser.exit(1, f"Error: {err}\n")
