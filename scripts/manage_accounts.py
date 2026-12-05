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
            store.restore(args.file)
            print("Accounts restored. Everyone must sign in again.")
    except (LookupError, ValueError, OSError, RuntimeError, sqlite3.Error) as error:
        print(error, file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
