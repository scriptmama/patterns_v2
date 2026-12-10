"""Hash-pinned reads and LF-only writes shared by every adapter."""
import hashlib
import json
import os
import secrets
import sys
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[1]

# One definition of the protected trees: reuse the generators' fail-closed guard.
sys.path.insert(0, str(REPO_ROOT / 'scripts'))
from runtime_safety import validate_output_dir  # noqa: E402


class SourceChanged(RuntimeError):
    """A frozen source file no longer matches its pinned hash."""


def sha256_bytes(data):
    return hashlib.sha256(data).hexdigest()


def sha256_file(path):
    return sha256_bytes(Path(path).read_bytes())


def canonical_json_bytes(data):
    """Committed form of a JSON file. Files outside the -text trees are checked
    out with CRLF on Windows (core.autocrlf); JSON never contains a raw CR, so
    folding CRLF to LF recovers the committed bytes on every checkout."""
    return data.replace(b'\r\n', b'\n')


def read_pinned_json(relpath, expected_sha256):
    """Load a repository JSON file only if its committed bytes match the pinned hash."""
    path = REPO_ROOT / relpath
    data = canonical_json_bytes(path.read_bytes())
    actual = sha256_bytes(data)
    if actual != expected_sha256:
        raise SourceChanged(f'{relpath}: sha256 {actual} != pinned {expected_sha256}')
    return json.loads(data.decode('utf-8'))


def dumps(obj):
    """Deterministic JSON text: stable key order as built, LF endings, trailing newline."""
    return json.dumps(obj, indent=2, ensure_ascii=False) + '\n'


# Also refused for patternlib output, on top of the shared guard. The shared
# scripts/runtime_safety.py is hash-pinned by the module-fit manifests, and the
# exploration generators legitimately write under explorations/, so the extra
# trees are enforced here rather than there.
EXTRA_PROTECTED = ('patternlib', 'intake', 'explorations')


def prepare_output_dir(output_dir):
    """Validate (refusing protected trees and links into them), then create."""
    out = validate_output_dir(output_dir, REPO_ROOT)
    for name in EXTRA_PROTECTED:
        protected = (REPO_ROOT / name).resolve(strict=False)
        if out == protected or protected in out.parents:
            raise SystemExit(f'refusing to write inside protected source directory {name}/: {out}')
    out.mkdir(parents=True, exist_ok=True)
    return out


def write_bytes_atomic(directory, name, data):
    """Create a fresh temporary file in the validated directory, then rename over the target."""
    directory = Path(directory)
    temp = directory / f'.{name}.{secrets.token_hex(8)}.tmp'
    flags = os.O_WRONLY | os.O_CREAT | os.O_EXCL | getattr(os, 'O_BINARY', 0) | getattr(os, 'O_NOFOLLOW', 0)
    fd = os.open(temp, flags, 0o644)
    try:
        with os.fdopen(fd, 'wb') as stream:
            stream.write(data)
        os.replace(temp, directory / name)
    finally:
        try:
            os.unlink(temp)
        except FileNotFoundError:
            pass
    return directory / name


def write_text(directory, name, text):
    return write_bytes_atomic(directory, name, text.encode('utf-8'))
