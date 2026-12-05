"""Operator commands for beta accounts. Run from the repository root with the app environment:

    .venv\\Scripts\\python.exe scripts\\manage_accounts.py invite
"""
import argparse
import sqlite3
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from backend import accounts, store  # noqa: E402


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    commands = parser.add_subparsers(dest="command", required=True)
    commands.add_parser("invite", help="print a one-time invitation, valid for 14 days")
    commands.add_parser("reset", help="print a one-time password reset code, valid for one hour").add_argument("username")
    commands.add_parser("backup", help="write a verified copy; contains private data").add_argument("file")
    restoring = commands.add_parser("restore", help="replace all account data from a backup; stop the chat service first")
    restoring.add_argument("file")
    restoring.add_argument("--replace-all-accounts", action="store_true", required=True)
    args = parser.parse_args()
    try:
        if args.command == "invite":
            print(accounts.issue_code())
        elif args.command == "reset":
            print(accounts.issue_code(args.username))
        elif args.command == "backup":
            store.backup(args.file)
            print(f"Verified backup written to {args.file}")
        else:
            previous, changed, record_found = store.restore(args.file)
            print("Accounts restored. Everyone must sign in again, and conversation history is off for everyone.")
            print("Deleted again because their owners deleted them after the backup: " + ", ".join(
                f"{changed[kind]} {kind}s" for kind in ("user", "profile", "conversation", "message")))
            if changed["password"]:
                print(f"{changed['password']} accounts need a new reset code, because their password changed after the backup.")
            if not record_found:
                print(f"WARNING: no erasure record was found at {store.erasure_path()}. "
                      "Records deleted after the backup may have returned.", file=sys.stderr)
            if previous:
                print(f"The replaced database is at {previous}. It holds private data: delete it once the restored accounts work.")
    except (LookupError, ValueError, OSError, RuntimeError, sqlite3.Error) as error:
        print(error, file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
