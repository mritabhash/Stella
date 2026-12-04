"""Run in a disposable Git repository. No Stella user data or GPU model is used."""
from concurrent.futures import ThreadPoolExecutor
import json
from pathlib import Path
import sqlite3
import subprocess
import sys
import tempfile
import time
import unittest

SCRIPT = Path(__file__).with_name("coordinate.py")


class CoordinationTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root = self.temp.name
        subprocess.run(["git","init","-q",self.root],check=True)
        subprocess.run(["git","-c","user.name=Fixture","-c","user.email=fixture@localhost",
                        "commit","--allow-empty","-qm","fixture"],cwd=self.root,check=True)

    def run_cli(self,*args):
        return subprocess.run([sys.executable,str(SCRIPT),*args],cwd=self.root,
                              capture_output=True,text=True,timeout=15)

    def test_claim_contention(self):
        with ThreadPoolExecutor(2) as pool:
            results=list(pool.map(lambda agent:self.run_cli("claim","T","--agent",agent),["astra","claude"]))
        self.assertEqual(sorted(r.returncode for r in results),[0,1])
        winner=json.loads(self.run_cli("status").stdout)[0]["owner"]
        self.assertEqual(self.run_cli("release","T","--agent",winner,"--note","tests passed; review next").returncode,0)
        self.assertEqual(json.loads(self.run_cli("history").stdout)[0]["action"],"release")

    def test_gpu_contention_and_recovery(self):
        for task,agent in [("A","astra"),("B","luna")]:
            self.assertEqual(self.run_cli("claim",task,"--agent",agent).returncode,0)
        base=["gpu","A","--agent","astra","--note","fixture","--",sys.executable,"-c"]
        child=subprocess.Popen([sys.executable,str(SCRIPT),*base,"import time;time.sleep(2)"],cwd=self.root)
        try:
            for _ in range(20):
                if any(r["resource"]=="gpu:0" for r in json.loads(self.run_cli("status").stdout)):
                    break
                time.sleep(.03)
            denied=self.run_cli("gpu","B","--agent","luna","--note","fixture","--",sys.executable,"-V")
            self.assertNotEqual(denied.returncode,0)
            self.assertEqual(child.wait(timeout=7),0)
        finally:
            child.wait(timeout=7)
        self.assertEqual(self.run_cli("gpu","B","--agent","luna","--note","test","--",sys.executable,"-V").returncode,0)
        with sqlite3.connect(Path(self.root)/".git"/"stella-coordination.sqlite") as db:
            db.execute("INSERT INTO claims VALUES('gpu:0','A','astra','','',0,0,0,'fixture','stale-token')")
        db.close()
        recover=["recover","--agent","luna","--note","verified fixture process gone"]
        self.assertNotEqual(self.run_cli(*recover).returncode,0)
        self.assertEqual(self.run_cli(*recover,"--confirm","stale-token").returncode,0)


if __name__=="__main__":
    unittest.main()
