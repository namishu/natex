"""Exercise the candidate installer's real file operations in a private tree."""
from contextlib import redirect_stdout
from io import StringIO
from pathlib import Path
from runpy import run_path
from unittest.mock import patch


def check_rollback(work, env, cli, package):
    publish = run_path(str(package))["publish"]
    for operation in ("replace", "unlink", "verify"):
        case = work / f"rollback-{operation}"
        root, stage = case / "installed", case / "stage"
        root.mkdir(parents=True)
        stage.mkdir()
        original = {"existing": b"original", "old": b"old", "last": b"last"}
        for name, data in original.items():
            (root / name).write_bytes(data)
        for name in ("existing", "new"):
            (stage / name).write_bytes(b"candidate")

        files = ["existing", "new"]
        obsolete = ["old", "last"]
        if operation == "replace":
            # Missing staged file after both an overwrite and a new file.
            files.append("missing")
        unlink = Path.unlink

        def fail_last(path, *args, **kwargs):
            if operation == "unlink" and path == root / "last":
                assert not (root / "old").exists()
                raise PermissionError("blocked deletion")
            return unlink(path, *args, **kwargs)

        def verify():
            assert (root / "new").is_file() and not (root / "old").exists()
            raise ValueError("verification failed")

        with patch.object(Path, "unlink", fail_last), redirect_stdout(StringIO()):
            try:
                publish(root, stage, case, files, obsolete, verify)
            except ValueError as error:
                assert operation == "verify" and str(error) == "verification failed"
            except FileNotFoundError as error:
                assert operation == "replace" and Path(error.filename) == stage / "missing"
            except PermissionError as error:
                assert operation == "unlink" and str(error) == "blocked deletion"
            else:
                raise AssertionError(f"{operation} failure ignored")
        assert not list(stage.iterdir()), "Expected both staged files to have moved"
        assert {p.name: p.read_bytes() for p in root.iterdir()} == original, operation
