"""Local task claims and cooperative GPU reservations shared by all Git worktrees."""
import argparse
import json
import os
from pathlib import Path
import sqlite3
import subprocess
import sys
import time
import uuid


def git(*args):
    return subprocess.check_output(["git", *args], text=True).strip()


def connect():
    common = Path(git("rev-parse", "--path-format=absolute", "--git-common-dir"))
    db = sqlite3.connect(common / "stella-coordination.sqlite", timeout=10, isolation_level=None)
    db.row_factory = sqlite3.Row
    db.execute("""CREATE TABLE IF NOT EXISTS claims (
        resource TEXT PRIMARY KEY, task TEXT, owner TEXT, workspace TEXT, branch TEXT,
        acquired INTEGER, heartbeat INTEGER, pid INTEGER, note TEXT, token TEXT)""")
    db.execute("""CREATE TABLE IF NOT EXISTS log (
        stamp INTEGER, resource TEXT, action TEXT, owner TEXT, detail TEXT)""")
    return db


def event(db, resource, action, owner, detail):
    db.execute("INSERT INTO log VALUES(?,?,?,?,?)", (int(time.time()), resource, action, owner, detail))


def execute(args):
    db = connect()
    try:
        if args.action in ("status", "history"):
            sql = "SELECT resource,task,owner,workspace,branch,acquired,heartbeat,pid,note FROM claims ORDER BY resource" if args.action=="status" else "SELECT * FROM log ORDER BY rowid DESC LIMIT 100"
            print(json.dumps([dict(r) for r in db.execute(sql)], ensure_ascii=True, indent=2))
            return
        workspace = str(Path(git("rev-parse","--show-toplevel")).resolve())
        branch = git("rev-parse","--abbrev-ref","HEAD")
        resource = "gpu:0" if args.action=="recover" else "task:"+args.task
        now = int(time.time())
        db.execute("BEGIN IMMEDIATE")
        claim = db.execute("SELECT * FROM claims WHERE resource=?", (resource,)).fetchone()
        if args.action=="claim":
            if claim:
                raise ValueError(f"{resource} already belongs to {claim['owner']} in {claim['workspace']}")
            db.execute("INSERT INTO claims VALUES(?,?,?,?,?,?,?,?,?,?)",
                       (resource,args.task,args.agent,workspace,branch,now,now,None,args.note,None))
        elif args.action=="recover":
            resource = "gpu:0"
            gpu=db.execute("SELECT * FROM claims WHERE resource=?", (resource,)).fetchone()
            if not gpu or now-gpu["heartbeat"]<120:
                raise ValueError("No stale GPU reservation. Last heartbeat must be at least two minutes old.")
            if args.confirm != gpu["token"]:
                raise ValueError("Inspect the recorded supervisor PID, its children and nvidia-smi. After confirming the workload has stopped, repeat with --confirm "+gpu["token"])
            db.execute("DELETE FROM claims WHERE resource=?", (resource,))
        else:
            if not claim or (claim["owner"],claim["workspace"]) != (args.agent, workspace):
                raise ValueError("Claim the task from its owning worktree first.")
            if args.action=="release":
                if db.execute("SELECT 1 FROM claims WHERE resource='gpu:0' AND task=?", (args.task,)).fetchone():
                    raise ValueError("A GPU workload still holds this task.")
                db.execute("DELETE FROM claims WHERE resource=?", (resource,))
            elif args.action=="checkpoint":
                db.execute("UPDATE claims SET heartbeat=?,note=?,branch=? WHERE resource=?", (now,args.note,branch,resource))
            elif args.action=="gpu":
                if not args.command:
                    raise ValueError("Provide a foreground workload command.")
                resource="gpu:0"
                token=uuid.uuid4().hex
                db.execute("INSERT INTO claims VALUES(?,?,?,?,?,?,?,?,?,?)",
                           (resource,args.task,args.agent,workspace,branch,now,now,os.getpid(),args.note,token))
        event(db,resource,args.action,args.agent,args.note)
        db.commit()
        if args.action=="gpu":
            command=args.command[1:] if args.command[0]=="--" else args.command
            if not command:
                raise ValueError("Missing foreground workload.")
            child=None
            try:
                child=subprocess.Popen(command)
                db.execute("UPDATE claims SET note=? WHERE token=?", (f"{args.note}; child PID {child.pid}",token))
                while True:
                    try:
                        code=child.wait(timeout=10)
                        break
                    except subprocess.TimeoutExpired:
                        db.execute("UPDATE claims SET heartbeat=? WHERE token=?", (int(time.time()),token))
            finally:
                if child is None or child.poll() is not None:
                    db.execute("BEGIN IMMEDIATE")
                    db.execute("DELETE FROM claims WHERE token=?", (token,))
                    event(db,resource,"released",args.agent,"foreground process ended or could not start")
                    db.commit()
            return code
    finally:
        db.close()


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    sub=parser.add_subparsers(dest="action",required=True)
    for name in ("status","history","claim","release","checkpoint","gpu","recover"):
        cmd=sub.add_parser(name)
        if name in ("status","history"):
            continue
        if name!="recover":
            cmd.add_argument("task")
        cmd.add_argument("--agent",choices=("astra","claude","luna"),required=True)
        cmd.add_argument("--note",required=name!="claim",default="")
        if name=="gpu":
            cmd.add_argument("command",nargs="+")
        if name=="recover":
            cmd.add_argument("--confirm")
    try:
        return execute(parser.parse_args())
    except (ValueError,sqlite3.Error,OSError,subprocess.CalledProcessError) as error:
        print(error,file=sys.stderr)
        return 1


if __name__=="__main__":
    sys.exit(main())
