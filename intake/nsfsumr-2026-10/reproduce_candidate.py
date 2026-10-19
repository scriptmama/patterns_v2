"""Rebuild the unpromoted Module 1 candidate from pinned inputs and check every byte.

Writes only under an explicitly disposable build/ directory. Does not modify the
frozen accepted inputs, delivered references or checked-in candidate package.
"""
import argparse
import hashlib
import json
import os
from pathlib import Path
import subprocess
import sys
from PIL import Image

HERE=Path(__file__).resolve().parent
REPO=HERE.parents[1]
PACKAGE=HERE/'candidate-module1'
sys.path.insert(0,str(REPO/'scripts'))
from runtime_safety import require_assertions_enabled, validate_output_dir
from derive_module1 import selected_path, verify_accepted_inputs, refuse_redirected_output
require_assertions_enabled()


def sha(path):return hashlib.sha256(path.read_bytes()).hexdigest()


def compare_render_fields(reference, produced):
    """Compare both complete facades, excluding only platform-dependent labels.

    unfold_module1.py renders two annotated sheets, each with a 65 px side pad,
    130 px top label band and 100 px bottom caption band. Their facade bands
    contain every panel, opening, roof wedge, seam line and joint pixel.
    """
    with Image.open(reference) as ref, Image.open(produced) as actual:
        if ref.size!=actual.size or ref.mode!=actual.mode or ref.mode!='RGB':
            raise RuntimeError('Candidate render dimensions or mode differ')
        width,height=ref.size
        if width<7000 or height<1000 or (height-14)%2:
            raise RuntimeError('Candidate render sheet structure differs')
        half=(height-14)//2
        for offset in (0,half+14):
            area=(65,offset+130,width-65,offset+half-100)
            if ref.crop(area).tobytes()!=actual.crop(area).tobytes():
                raise RuntimeError('Candidate facade pixels differ')


def safe_package_path(relative):
    name=Path(relative)
    path=(PACKAGE/name).resolve()
    if name.name!=relative or path.parent!=PACKAGE.resolve() or path.is_symlink():
        raise ValueError('artifact path escapes candidate package')
    return path


def main():
    ap=argparse.ArgumentParser()
    ap.add_argument('--output-dir',required=True,help='Disposable build/ subdirectory')
    args=ap.parse_args()
    target=validate_output_dir(args.output_dir,REPO,planned=('derived','unfolded'))
    build=(REPO/'build').resolve()
    if target==build or build not in target.parents or Path(args.output_dir).is_symlink():
        raise RuntimeError('Candidate reproduction writes only inside disposable build/ subdirectories')
    refuse_redirected_output(target)
    build.mkdir(exist_ok=True)
    if target.exists():
        raise RuntimeError('Reproduction requires a fresh unused output directory')
    parent_stat=os.stat(target.parent,follow_symlinks=False)
    parent_fd=os.open(target.parent,os.O_RDONLY|os.O_DIRECTORY|os.O_NOFOLLOW)
    if (os.fstat(parent_fd).st_dev,os.fstat(parent_fd).st_ino)!=(parent_stat.st_dev,parent_stat.st_ino):
        raise RuntimeError('Reproduction output parent changed')
    manifest=json.loads(safe_package_path('manifest.json').read_text())
    if manifest['status']!='UNPROMOTED / PRELIMINARY / NOT FOR PRODUCTION':
        raise RuntimeError('Candidate lost its unpromoted warning')
    if sha(HERE/'derive_module1.py')!=manifest['generator_sha256']:
        raise RuntimeError('Derivation generator hash differs from candidate manifest')
    unfold=REPO/'scripts/perimeter/unfold_module1.py'
    if sha(unfold)!=manifest['unfold_generator_sha256']:
        raise RuntimeError('Unfolding generator hash differs from candidate manifest')
    selected=json.loads((HERE/'manifest.json').read_text())['selected_files']
    expected={e['selected']:e['sha256'] for e in selected if e['module']==1}
    recorded={e['selected']:e['sha256'] for e in manifest['selected_module1_dxf']}
    if expected!=recorded or len(recorded)!=4:raise RuntimeError('Selected CAD inventory differs')
    for e in manifest['selected_module1_dxf']:
        path=selected_path(e)
        if sha(path)!=e['sha256'] or path.stat().st_size!=e['bytes']:
            raise RuntimeError(f'Selected CAD hash/size differs: {e["selected"]}')
    before=verify_accepted_inputs()
    derived=target/'derived';unfolded=target/'unfolded'
    os.mkdir(target.name,mode=0o700,dir_fd=parent_fd)
    target_fd=os.open(target.name,os.O_RDONLY|os.O_DIRECTORY|os.O_NOFOLLOW,dir_fd=parent_fd)
    try:
        os.mkdir('derived',mode=0o700,dir_fd=target_fd)
        os.mkdir('unfolded',mode=0o700,dir_fd=target_fd)
        derived_fd=os.open('derived',os.O_RDONLY|os.O_DIRECTORY|os.O_NOFOLLOW,dir_fd=target_fd)
        unfolded_fd=os.open('unfolded',os.O_RDONLY|os.O_DIRECTORY|os.O_NOFOLLOW,dir_fd=target_fd)
        try:
            env=dict(os.environ,SUMR_OUTPUT_DIR_FD=str(derived_fd))
            subprocess.run([sys.executable,str(HERE/'derive_module1.py'),'--output-dir',str(derived)],
                           cwd=REPO,env=env,pass_fds=(derived_fd,),check=True,capture_output=True,text=True)
            env['SUMR_OUTPUT_DIR_FD']=str(unfolded_fd)
            subprocess.run([sys.executable,str(unfold),'--model',str(derived/'model_pieces.json'),
                            '--raw',str(derived/'raw_pieces.json'),
                            '--south',str(REPO/'reference/studies/study-04/study_pieces.json'),
                            '--output-dir',str(unfolded)],cwd=REPO,env=env,pass_fds=(unfolded_fd,),
                           check=True,capture_output=True,text=True)
            for name,fd in (('derived',derived_fd),('unfolded',unfolded_fd)):
                actual=os.stat(name,dir_fd=target_fd,follow_symlinks=False)
                if (actual.st_dev,actual.st_ino)!=(os.fstat(fd).st_dev,os.fstat(fd).st_ino):
                    raise RuntimeError(f'Reproduction {name} directory changed')
            actual=os.stat(target.name,dir_fd=parent_fd,follow_symlinks=False)
            if (actual.st_dev,actual.st_ino)!=(os.fstat(target_fd).st_dev,os.fstat(target_fd).st_ino):
                raise RuntimeError('Reproduction target directory changed')
        finally:
            os.close(derived_fd)
            os.close(unfolded_fd)
    finally:
        os.close(target_fd)
        os.close(parent_fd)
    origins={'raw_pieces.json':derived/'raw_pieces.json',
             'model_pieces.json':derived/'model_pieces.json',
             'validation.json':derived/'validation.json',
             'perimeter_pieces.json':unfolded/'perimeter_pieces.json',
             'perimeter_verification.json':unfolded/'verification.json',
             'MODULE1_unfolded_comparison.png':unfolded/'MODULE1_unfolded_comparison.png',
             'MODULE1_unfolded.svg':unfolded/'MODULE1_unfolded.svg'}
    if set(origins)!=set(manifest['artifacts']):raise RuntimeError('Incomplete artifact inventory')
    for name,actual in origins.items():
        candidate=safe_package_path(name)
        if sha(candidate)!=manifest['artifacts'][name]:
            raise RuntimeError(f'Packaged artifact hash differs: {name}')
        if name.endswith('.png'):
            compare_render_fields(candidate,actual)
        elif sha(actual)!=sha(candidate):
            raise RuntimeError(f'Candidate did not reproduce exactly: {name}')
    if verify_accepted_inputs()!=before:raise RuntimeError('Accepted sources changed during reproduction')
    print('CANDIDATE_REPRODUCED 6 byte-identical artifacts + matching facade pixels; accepted inputs unchanged')

if __name__=='__main__':main()
