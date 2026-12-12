import os
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

SCRIPT = Path(__file__).resolve().parents[1] / "tools" / "db_origin.py"
sys.path.insert(0, str(SCRIPT.parent))
from db_origin import inspect_files
sys.path.pop(0)


class SummaryTests(unittest.TestCase):
    def test_split_takes_priority_over_an_unavailable_main(self):
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder)
            roaming, local = root / "Roaming", root / "Local"
            roaming.mkdir()
            local.mkdir()
            wal, shm = roaming / "sample.db-wal", local / "sample.db-shm"
            wal.touch()
            shm.touch()
            lines, code = inspect_files({"main": root, "wal": wal, "shm": shm}, roaming, local)
            self.assertEqual(code, 1)
            self.assertEqual(lines, ["main: unavailable", "wal: native-roaming", "shm: other",
                                     "physical directories: split"])

    def test_unavailable_sidecar_is_not_an_absent_sidecar(self):
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder)
            database = root / "sample.db"
            database.touch()
            lines, code = inspect_files({"main": database, "wal": root}, root, root)
            self.assertEqual(code, 2)
            self.assertEqual(lines, ["main: native-roaming", "wal: unavailable",
                                     "physical directories: inconclusive"])


@unittest.skipUnless(os.name == "nt", "Windows file-origin diagnostic")
class OriginTests(unittest.TestCase):
    def setUp(self):
        temporary = tempfile.TemporaryDirectory()
        self.addCleanup(temporary.cleanup)
        self.base = Path(temporary.name)
        self.roaming = self.base / "Roaming"
        self.local = self.base / "Local"
        self.primary = self.roaming / "orca" / "sample.db"
        self.primary.parent.mkdir(parents=True)
        self.cache = self.local / "Packages" / "sample" / "LocalCache" / "Roaming" / "orca"
        self.cache.mkdir(parents=True)
        self.env = dict(os.environ, APPDATA=str(self.roaming), LOCALAPPDATA=str(self.local))

    def probe(self, path):
        result = subprocess.run([sys.executable, str(SCRIPT), str(path)], env=self.env,
                                capture_output=True, text=True)
        self.assertEqual(result.stderr, "")
        self.assertNotIn(str(self.base), result.stdout)
        return result

    def test_ordinary_file_without_journals(self):
        self.primary.write_bytes(b"arbitrary fixture")
        result = self.probe(self.primary)
        self.assertEqual(result.returncode, 0)
        self.assertIn("main: native-roaming", result.stdout)
        self.assertIn("wal: missing", result.stdout)
        self.assertEqual(self.primary.read_bytes(), b"arbitrary fixture")
        self.assertEqual(list(self.primary.parent.iterdir()), [self.primary])

    def test_absent_main_does_not_create_a_database(self):
        result = self.probe(self.primary)
        self.assertEqual(result.returncode, 2)
        self.assertIn("main: missing", result.stdout)
        self.assertEqual(list(self.primary.parent.iterdir()), [])

    def test_package_cache_reports_its_own_location(self):
        primary = self.cache / "sample.db"
        primary.touch()
        Path(str(primary) + "-wal").touch()
        result = self.probe(primary)
        self.assertEqual(result.returncode, 0)
        self.assertIn("main: package-cache", result.stdout)
        self.assertIn("wal: package-cache", result.stdout)

    def test_sidecar_from_different_directory_is_flagged(self):
        self.primary.touch()
        journal = self.cache / "journal"
        journal.touch()
        try:
            Path(str(self.primary) + "-wal").symlink_to(journal)
        except OSError as error:
            if error.winerror == 1314:
                self.skipTest("creating a file symlink requires Windows Developer Mode or privilege")
            raise
        result = self.probe(self.primary)
        self.assertEqual(result.returncode, 1)
        self.assertIn("wal: package-cache", result.stdout)
        self.assertIn("split", result.stdout)

    def test_directory_named_as_database_is_not_a_file(self):
        self.primary.mkdir()
        result = self.probe(self.primary)
        self.assertEqual(result.returncode, 2)
        self.assertIn("main: unavailable", result.stdout)

    def test_two_observed_parent_directories_are_split_even_in_one_location_class(self):
        second = self.roaming / "other"
        second.mkdir()
        self.primary.touch()
        journal = second / "sample.db-wal"
        journal.touch()
        lines, code = inspect_files({"main": self.primary, "wal": journal}, self.roaming, self.local)
        self.assertEqual(code, 1)
        self.assertIn("physical directories: split", lines)


if __name__ == "__main__":
    unittest.main()
