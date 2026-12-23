"""Source counts must not block on named pipes or count symlink targets twice."""
import os
from pathlib import Path
from tempfile import TemporaryDirectory
import shutil
import subprocess
import sys
import unittest
class Loc(unittest.TestCase):
    @unittest.skipUnless(hasattr(os,"mkfifo"),"POSIX named pipe required")
    def test_special_file_and_symlink_are_skipped(self):
        with TemporaryDirectory() as tmp:
            root=Path(tmp)
            (root/"scripts").mkdir()
            script=root/"scripts"/"check_loc.py"
            shutil.copyfile(Path(__file__).with_name("check_loc.py"),script)
            (root/"example.be").write_text("one\n\ntwo\n")
            (root/"alias.be").symlink_to("example.be")
            os.mkfifo(root/"wait.be")
            res=subprocess.run([sys.executable,str(script)],capture_output=True,text=True,timeout=2)
            self.assertEqual(res.returncode,0,res.stderr)
            self.assertIn("Total Berry (.be) lines: 2",res.stdout)
