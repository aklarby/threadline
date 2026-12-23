import argparse
import contextlib
import json
import os
import sqlite3
import sys
import tempfile
from pathlib import Path
from . import VERSION, demo, export, server
from .database import DEFAULT, Source, stamp



def cli():
    p = argparse.ArgumentParser(prog="threadline", description="Read and export local macOS Messages conversations.")
    p.add_argument("--version", action="version", version="Threadline "+VERSION)
    cmds = p.add_subparsers(dest="cmd")
    opts = argparse.ArgumentParser(add_help=False)
    opts.add_argument("--db", type=Path, default=DEFAULT, help="Path to a local chat.db")
    opts.add_argument("--contacts", help="Optional local Contacts .vcf or JSON name map")
    opts.add_argument("--attachments", help="Override the Attachments directory")
    opts.add_argument("--demo", action="store_true", help="Use fictional data only")
    view = cmds.add_parser("view", parents=[opts], help="Open the local viewer")
    view.add_argument("--no-browser", action="store_true")
    chats = cmds.add_parser("chats", parents=[opts], help="List chat IDs and participants")
    chats.add_argument("--json", action="store_true")
    cmds.add_parser("demo", help="Open a fictional archive without reading Messages")
    exp = cmds.add_parser("export", parents=[opts], help="Write a new transcript or ZIP")
    scope = exp.add_mutually_exclusive_group(required=True)
    scope.add_argument("--chat", type=int, help="ID from threadline chats")
    scope.add_argument("--all", action="store_true", help="Create a ZIP with one folder per chat")
    exp.add_argument("--format", choices=export.FORMATS, default="html")
    exp.add_argument("--start", help="First day, YYYY-MM-DD")
    exp.add_argument("--end", help="Last day, YYYY-MM-DD, inclusive")
    exp.add_argument("--media",action="store_true",help="Include available files in a ZIP")
    exp.add_argument("-o","--output", required=True, type=Path, help="New file, never overwritten")
    args = p.parse_args(sys.argv[1:] or ["view"])
    os.umask(0o077)
    with contextlib.ExitStack() as stack:
        if args.cmd == "demo" or args.demo:
            path = Path(stack.enter_context(tempfile.TemporaryDirectory()))/"fictional.db"
            demo.make(path)
            source = Source(path, demo=True)
        else:
            source = Source(args.db,args.contacts,args.attachments)
        if args.cmd in ("view","demo"):
            server.serve(source, not getattr(args, "no_browser", False))
            return
        with source.open() as reader:
            rows = reader.chats()
            if args.cmd == "chats":
                if args.json:
                    print(json.dumps(rows,ensure_ascii=False))
                else:
                    for r in rows:
                        # Do not interpret control sequences from chat names on the terminal.
                        title = "".join(c if c.isprintable() else " " for c in r["title"])
                        print(f'{r["id"]:>6}  {stamp(r["last"])[:10]}  {r["count"]:>8,}  {title}')
                return
            if not args.all:
                rows = [r for r in rows if r["id"]==args.chat]
            if not rows:
                p.error("No matching conversations. Try threadline chats.")
            low, high = export.bounds(args.start, args.end)
            dest = args.output.expanduser()
            if (args.media or args.all) and dest.suffix.lower() != ".zip":
                p.error("Use a .zip filename with --media or --all.")
            export.write_file(reader, rows, args.format, dest, low, high, args.media, args.all)
            print(f"Saved {dest}")


def main():
    if sys.argv[1:] == ["--desktop"]:
        from .desktop import run
        return run()
    try:
        cli()
    except sqlite3.OperationalError as e:
        sys.exit(f"{server.ACCESS}\n{e}")
    except (sqlite3.DatabaseError,OSError,ValueError) as e:
        sys.exit(str(e))


if __name__ == "__main__":
    main()
