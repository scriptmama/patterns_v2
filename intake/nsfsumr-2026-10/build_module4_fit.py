#!/usr/bin/env python3
"""End-to-end Module 4 fit: derive, build in Blender, verify the saved scene, stage the package.

Run from the repository root:
    /Users/openclaw/.hermes/venvs/dxf/bin/python intake/nsfsumr-2026-10/build_module4_fit.py
"""
import hashlib
import json
import os
from pathlib import Path
import secrets
import shutil
import subprocess
import sys

HERE=Path(__file__).resolve().parent
REPO=HERE.parents[1]
BUILD=REPO/'build/module4-fit'
PKG=HERE/'candidate-module4-fit'
BLENDER='/Applications/Blender.app/Contents/MacOS/Blender'
NAMES=['module4_geometry.json','fit_report.json','MODULE4_PRELIMINARY_FIT.blend','MODULE4_CONTEXT_SW.png',
       'proof_projections.json']+[f'MODULE4_PROOF_{f}.png' for f in 'SENW']+[
       f'MODULE4_CONTROL_{f}.png' for f in 'SENW']

def run(cmd):
    proc=subprocess.run(cmd,cwd=REPO,text=True,capture_output=True)
    if proc.returncode:
        sys.stderr.write(proc.stdout+proc.stderr)
        raise SystemExit(f'step failed: {cmd[-1]}')
    return proc

def guard(target):
    """Refuse a symlinked or multiplied target."""
    if target.is_symlink() or (target.exists() and target.is_file() and target.stat().st_nlink!=1):
        raise SystemExit('refusing redirected package output: '+str(target))

def commit(tmp,target):
    """Re-check the target immediately before the atomic replace."""
    guard(target)
    os.replace(tmp,target)

def temp_for(target):
    return target.with_name('.%s.%s%s'%(target.stem,secrets.token_hex(16),target.suffix))

def prepare_dir(path,label):
    """Refuse a symlinked directory or a symlinked ancestor.

    mkdir(exist_ok=True) silently accepts a symlink-to-directory, and checking only the leaf
    misses a link planted at the build root: mkdir(parents=True) would then create the leaf
    inside the link target and every later write, including the pre-copy unlink loop, would
    act on the foreign directory.
    """
    # Every component from the REPOSITORY down, not just the leaf and the build root: a link
    # at an intermediate level (intake/nsfsumr-2026-10) still lets mkdir(parents=True) create
    # the leaf inside the link target before any later check would notice. The walk stops at
    # REPO on purpose: above it, /var and /tmp are symlinks on macOS, and refusing those would
    # reject every legitimate temporary directory.
    inside=path.is_relative_to(REPO)
    if inside:
        chain=[path]
        while chain[-1]!=REPO and chain[-1].parent!=chain[-1]:
            chain.append(chain[-1].parent)
        if chain[-1]!=REPO:chain=[path]
    else:
        # Outside the repository only the leaf is ours to police; walking further would trip
        # over /var and /tmp, which are symlinks on macOS.
        chain=[path]
    for parent in reversed(chain):
        if parent.is_symlink():
            raise SystemExit('refusing symlinked %s component: %s'%(label,parent))
    path.mkdir(parents=True,exist_ok=True)
    if path.is_symlink() or not path.is_dir():
        raise SystemExit('refusing redirected %s: %s'%(label,path))
    if inside and path.resolve()!=path:
        raise SystemExit('refusing %s that resolves elsewhere: %s'%(label,path))
    return path

def copy_atomic(src,target):
    tmp=temp_for(target)
    # Open the source first so a failure there cannot leak the temp descriptor.
    with open(src,'rb') as source:
        fd=os.open(tmp,os.O_WRONLY|os.O_CREAT|os.O_EXCL|os.O_NOFOLLOW,0o644)
        try:
            # Write through the already-open descriptor: reopening tmp by name would follow a
            # symlink substituted between creation and the copy.
            with os.fdopen(fd,'wb') as stream:
                shutil.copyfileobj(source,stream)
            commit(tmp,target)
        finally:
            try:os.unlink(tmp)
            except FileNotFoundError:pass

def write_atomic(target,text):
    tmp=temp_for(target)
    fd=os.open(tmp,os.O_WRONLY|os.O_CREAT|os.O_EXCL|os.O_NOFOLLOW,0o644)
    try:
        with os.fdopen(fd,'w',encoding='utf-8') as stream:stream.write(text)
        commit(tmp,target)
    finally:
        try:os.unlink(tmp)
        except FileNotFoundError:pass

def main():
    # Guard the repository build root itself, before the unlink loop can follow it.
    if (REPO/'build').is_symlink():
        raise SystemExit('refusing symlinked build root: %s'%(REPO/'build'))
    prepare_dir(BUILD,'build directory')
    for name in NAMES:
        (BUILD/name).unlink(missing_ok=True)
    run([sys.executable,str(HERE/'derive_module4_fit.py'),'--output',str(BUILD/'module4_geometry.json')])
    run([BLENDER,'--background','--factory-startup','--python-exit-code','1',
         '--python',str(REPO/'scripts/blender/fit_module4.py'),'--',
         '--geometry',str(BUILD/'module4_geometry.json'),'--output-dir',str(BUILD)])
    run([BLENDER,'--background','--factory-startup','--python-exit-code','1',
         '--python',str(REPO/'scripts/blender/verify_module4_fit.py'),'--',
         '--blend',str(BUILD/'MODULE4_PRELIMINARY_FIT.blend'),
         '--geometry',str(BUILD/'module4_geometry.json'),
         '--report',str(BUILD/'fit_report.json')])
    prepare_dir(PKG,'package directory')
    for name in NAMES:
        copy_atomic(BUILD/name,PKG/name)
    manifest={'status':'UNPROMOTED / PRELIMINARY / NOT FOR PRODUCTION',
              'source_directory':'../selected/MODULE 04',
              'artifacts_sha256':{n:hashlib.sha256((PKG/n).read_bytes()).hexdigest() for n in NAMES},
              'generator_sha256':{str(p.relative_to(REPO)):
                  hashlib.sha256(p.read_bytes()).hexdigest() for p in
                  (REPO/'scripts/runtime_safety.py',
                   REPO/'scripts/blender/face_anchor.py',
                   REPO/'scripts/blender/_anchor_wiring_probe_m4.py',
                  REPO/'intake/nsfsumr-2026-10/fitlib.py',
                   REPO/'intake/nsfsumr-2026-10/derive_module4_fit.py',
                   REPO/'intake/nsfsumr-2026-10/build_module4_fit.py',
                   REPO/'intake/nsfsumr-2026-10/test_module4_fit.py',
                   REPO/'intake/nsfsumr-2026-10/test_face_anchor.py',
                   REPO/'scripts/blender/fit_module4.py',
                   REPO/'scripts/blender/verify_module4_fit.py')}}
    write_atomic(PKG/'manifest.json',json.dumps(manifest,indent=2)+'\n')
    print('MODULE4_PACKAGE_BUILT',len(NAMES),'artifacts',PKG)

if __name__=='__main__':main()
