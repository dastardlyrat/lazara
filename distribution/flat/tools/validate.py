#!/usr/bin/env python3
"""Qualify LFD-01 with isolated CPP equivalence and boundary mutations."""
import hashlib
import itertools
import json
from pathlib import Path
import re
import shutil
import subprocess
import tempfile

from flatten import ROOT, ENTRY, STOCK, PREFIX, BoundaryError, expand, verify_inputs

LOCK = json.loads((ROOT/'source-lock.json').read_text())
REFERENCE = ROOT.parents[1]
FLAT = ROOT/'OCCULT_lazara.fx'
CPP = shutil.which('cpp')
CHECKS = []

def check(name, ok, detail=''):
    CHECKS.append({'name':name,'passed':bool(ok),'detail':detail})

def digest(data):
    return hashlib.sha256(data).hexdigest()

def command(args):
    return subprocess.run(args,check=True,capture_output=True,timeout=30).stdout

def preprocess(path, include_dir, macros, dump_macros=False):
    flags = ['-dM'] if dump_macros else ['-P']
    return command([CPP,'-x','c','-undef','-nostdinc','-Werror',*flags,
                    *['-D'+x for x in macros],'-I',str(include_dir),str(path)])

def rejection(name, callback):
    try:
        callback()
    except BoundaryError as error:
        check(name,True,str(error))
    else:
        check(name,False,'Expected fail-closed rejection')

def profile_matrix():
    for version,fxc,reversed_depth,mirrored,logarithmic in itertools.product(
            (50000,60000),(False,True),(0,1),(0,1),(0,1)):
        macros = [f'__RESHADE__={version}','BUFFER_WIDTH=1920','BUFFER_HEIGHT=1080',
                  'BUFFER_RCP_WIDTH=(1.0/1920)','BUFFER_RCP_HEIGHT=(1.0/1080)',
                  f'RESHADE_DEPTH_INPUT_IS_REVERSED={reversed_depth}',
                  f'RESHADE_DEPTH_INPUT_IS_MIRRORED={mirrored}',
                  f'RESHADE_DEPTH_INPUT_IS_LOGARITHMIC={logarithmic}',
                  f'RESHADE_DEPTH_INPUT_IS_UPSIDE_DOWN={mirrored}',
                  f'RESHADE_DEPTH_INPUT_X_PIXEL_OFFSET={2 if mirrored else 0}']
        if fxc:
            macros.append('__RESHADE_FXC__=1')
        yield macros
    # Exercise exposed API settings and non-default resolution separately.
    yield ['__RESHADE__=60000','BUFFER_WIDTH=3840','BUFFER_HEIGHT=2160',
           'BUFFER_RCP_WIDTH=(1.0/3840)','BUFFER_RCP_HEIGHT=(1.0/2160)',
           'OCCULT_RM_SDF_MAX_STEPS=32','OCCULT_RM_SSR_DEFAULT_STEPS=8',
           'OCCULT_RM_SDF_AO_STEPS=2','OCCULT_RM_SDF_SHADOW_STEPS=3',
           'OCCULT_RM_SDF_EPS_DEFAULT=0.001','OCCULT_RM_RESOLVE_MIN_WEIGHT=0.001']

def changed(sources, rel, new):
    copy = dict(sources)
    copy[rel] = new
    return copy

def main():
    if CPP is None:
        raise RuntimeError('CPP unavailable; cannot claim qualification')
    sources = verify_inputs(REFERENCE,LOCK['files'])
    check('pinned_source_identity',True,f'{len(sources)} Git blobs verified by SHA-1 and SHA-256')
    data,receipt = expand(sources,LOCK['commit'])
    check('deterministic_rebuild',data==FLAT.read_bytes()==expand(sources,LOCK['commit'])[0],digest(data))
    active_includes = re.findall(rb'^\s*#\s*include\s+"([^"]+)"',data,re.M)
    check('stock_only_include',active_includes==[b'ReShade.fxh'],repr(active_includes))
    check('header_closure',receipt['unique_custom_headers']==len(sources)-2,
          f"{receipt['unique_custom_headers']} custom headers; {receipt['custom_include_occurrences']} original include sites expanded")
    # The effect body follows its third include unchanged, byte for byte.
    body = sources[ENTRY].split('\n',3)[3].encode()
    check('original_effect_body_byte_identity',data.endswith(body),digest(body))
    check('one_technique',len(re.findall(rb'^\s*technique\s+OCCULT_lazara\b',data,re.M))==1)

    baseline = REFERENCE/ENTRY
    stock = REFERENCE/STOCK
    with tempfile.TemporaryDirectory(prefix='lfd-check-') as loc:
        isolate = Path(loc)
        candidate = isolate/'OCCULT_lazara.fx'
        candidate.write_bytes(data)
        shutil.copyfile(stock,isolate/'ReShade.fxh')
        check('isolated_install_layout',sorted(x.name for x in isolate.iterdir())==
              ['OCCULT_lazara.fx','ReShade.fxh'],'No rm directory or custom headers')
        for i,macros in enumerate(profile_matrix(),1):
            reference_pp = preprocess(baseline,stock.parent,macros)
            flat_pp = preprocess(candidate,isolate,macros)
            check(f'profile_{i:02d}_exact_preprocessed_bytes',reference_pp==flat_pp,
                  {'macros':macros,'bytes':len(flat_pp),'sha256':digest(flat_pp)})
            reference_macros = preprocess(baseline,stock.parent,macros,True)
            flat_macros = preprocess(candidate,isolate,macros,True)
            check(f'profile_{i:02d}_exact_macro_state',reference_macros==flat_macros,
                  digest(flat_macros))
        profile = next(profile_matrix())
        reference_pp = preprocess(baseline,stock.parent,profile)
        mutation = data.replace(b'> = 1.45;', b'> = 1.46;',1)
        candidate.write_bytes(mutation)
        check('mutation_changed_default_detected',mutation!=data and preprocess(candidate,isolate,profile)!=reference_pp)
        candidate.write_bytes(data+b'\ntechnique OCCULT_lazara { }\n')
        check('mutation_duplicate_technique_detected',preprocess(candidate,isolate,profile)!=reference_pp)
        candidate.write_bytes(data)
        (isolate/'ReShade.fxh').unlink()
        try:
            preprocess(candidate,isolate,profile)
        except subprocess.CalledProcessError as error:
            check('missing_stock_header_fail_closed',error.returncode!=0)
        else:
            check('missing_stock_header_fail_closed',False)

    header = PREFIX+'OCCULT_Box_All.fxh'
    original = sources[ENTRY]
    for name,bad in [
        ('unknown_header','#include "../header/DOES_NOT_EXIST.fxh"'),
        ('traversal','#include "../header/../../ReShade.fxh"'),
        ('absolute_path','#include "/etc/passwd"'),
        ('macro_include','#include SOME_HEADER'),
        ('angle_include','#include <ReShade.fxh>'),
        ('line_directive','#line 1'),
        ('extra_stock_include','#include "ReShade.fxh"'),
        ('location_sensitive','int x = __LINE__;'),
    ]:
        rejection('mutation_'+name,lambda b=bad: expand(
            changed(sources,ENTRY,original+b+'\n'),LOCK['commit']))
    rejection('mutation_missing_header',lambda:expand(
        {k:v for k,v in sources.items() if k!=header},LOCK['commit']))
    rejection('mutation_include_cycle',lambda:expand(
        changed(sources,header,sources[header]+'#include "OCCULT_Box_All.fxh"\n'),LOCK['commit']))
    with tempfile.TemporaryDirectory(prefix='lfd-pin-') as loc:
        copy = Path(loc)/'reference'
        shutil.copytree(REFERENCE/'reshade-shaders',copy/'reshade-shaders')
        target = copy/ENTRY
        target.write_bytes(target.read_bytes()+b'\n// Unauthorized change\n')
        rejection('mutation_pinned_source_tamper',lambda:verify_inputs(copy,LOCK['files']))

    # The upstream model checks retain their original scope: modular baseline,
    # not a GPU run. Exact preprocess parity transfers the source evidence only.
    upstream = json.loads(command(['python3',str(REFERENCE/'tools/test_lazara_correction.py')]))
    check('upstream_correction_model_checks',upstream['result']=='PASS',upstream)

    result = {'result':'PASS_STATIC' if all(c['passed'] for c in CHECKS) else 'FAIL',
              'passed':sum(c['passed'] for c in CHECKS),
              'failed':sum(not c['passed'] for c in CHECKS),
              'preprocessor':command([CPP,'--version']).decode().splitlines()[0],
              'runtime_compile':'NOT_RUN','visual_equivalence':'NOT_RUN',
              'boundary':'Exact GNU CPP output/macro comparison; not the ReShade FX compiler or GPU.',
              'checks':CHECKS}
    report = ROOT/'evidence/VALIDATION.json'
    report.write_text(json.dumps(result,indent=2)+'\n')
    print(json.dumps({k:v for k,v in result.items() if k!='checks'},indent=2))
    for c in CHECKS:
        if not c['passed']:
            print('FAIL:',c)
    return 0 if result['result']=='PASS_STATIC' else 1

if __name__=='__main__':
    raise SystemExit(main())
