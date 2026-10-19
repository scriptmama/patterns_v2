import importlib.util
import os
import runpy
import sys
from pathlib import Path

repo = Path(__file__).resolve().parents[2]
real = repo / 'scripts' / 'blender' / 'face_anchor.py'
spec = importlib.util.spec_from_file_location('face_anchor_real', real)
module = importlib.util.module_from_spec(spec)
spec.loader.exec_module(module)


def denied(*args, **kwargs):
    # Raises rather than calling os._exit: the test pins the traceback line
    # 'AssertionError: SENTINEL', so a verifier that wraps this call in try/except cannot pass.
    # It dies on an unbound name instead, and that traceback lacks the sentinel exception.
    # os._exit would close the swallow case too, but then no test could distinguish a call that
    # ran from one whose result was discarded, which is the property under test.
    print('SENTINEL_GUARD_CALLED')
    # Shape check only: it rejects a placeholder call whose signature is wrong, but a caller
    # with the right arity and zeroed counts would still pass. The values are not verified
    # here; that is what the anchor tests and the healthy-path run cover.
    windows, windows_expected, frames, frames_expected = args[0], args[1], args[2], args[3]
    print('SENTINEL_ARGS windows_faces=%d expected_faces=%d frames=%d args=%d'
          % (len(windows), len(windows_expected), len(frames), len(args)))
    if len(args) != 11 or len(windows) != 4 or len(frames) != 4 or not isinstance(windows['S'], int):
        print('SENTINEL_ARGS_MALFORMED')
        sys.stdout.flush()
        os._exit(98)
    sys.stdout.flush()
    # A plain raise, not os._exit: the test pins the traceback line 'AssertionError: SENTINEL',
    # so a verifier that wraps this call in try/except cannot pass. It would die later on an
    # unbound name instead, and that traceback does not contain the sentinel exception.
    raise AssertionError('SENTINEL')


module.require_anchor = denied
# The verifier does `from face_anchor import ...`; the cached module wins over sys.path.
sys.modules['face_anchor'] = module

argv = sys.argv[sys.argv.index('--') + 1:]
sys.argv = ['verify', '--'] + argv
runpy.run_path(str(repo / 'scripts' / 'blender' / 'verify_module4_fit.py'), run_name='__main__')
