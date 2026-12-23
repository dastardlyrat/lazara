#!/usr/bin/env python3
"""LFD-01: exact, pinned literal expansion; never evaluate FX macros."""
from pathlib import Path, PurePosixPath
import argparse
import hashlib
import json
import os
import re
import tempfile

ROOT = Path(__file__).resolve().parents[1]
ENTRY = 'reshade-shaders/Shaders/rm/effects/OCCULT_lazara.fx'
STOCK = 'reshade-shaders/Shaders/ReShade.fxh'
PREFIX = 'reshade-shaders/Shaders/rm/header/'
INCLUDE = re.compile(r'^\s*#\s*include\s+"([^"\n]+)"\s*$')
DIRECTIVE = re.compile(r'^\s*#\s*(\w+)')
FORBIDDEN = re.compile(r'\b(?:__FILE__|__LINE__|__COUNTER__|__INCLUDE_LEVEL__|__BASE_FILE__)\b')

class BoundaryError(ValueError):
    """Fail closed on any input outside the supported source contract."""

def sha256(data):
    return hashlib.sha256(data).hexdigest()

def verify_inputs(reference, pins):
    """Verify each locked input; refuse symlinks and mismatched content."""
    result = {}
    for rel, pin in pins.items():
        if rel not in {ENTRY, STOCK} and not (
            str(PurePosixPath(rel).parent) + '/' == PREFIX and rel.endswith('.fxh')
        ):
            raise BoundaryError(f'Out-of-scope pin: {rel}')
        p = reference / rel
        if p.resolve() != reference.resolve() / rel or not p.is_file():
            raise BoundaryError(f'Untrusted or missing input: {rel}')
        data = p.read_bytes()
        git_id = hashlib.sha1(b'blob ' + str(len(data)).encode() + b'\0' + data).hexdigest()
        if (len(data), sha256(data), git_id) != (pin['size'], pin['sha256'], pin['git_blob_sha1']):
            raise BoundaryError(f'Identity mismatch: {rel}')
        if b'\r' in data or not data.endswith(b'\n'):
            raise BoundaryError(f'Unsupported source lines: {rel}')
        result[rel] = data.decode('utf-8', errors='strict')
    if not {ENTRY, STOCK} <= result.keys():
        raise BoundaryError('Required pinned input absent')
    return result

def expand(sources, commit):
    """Expand all literal custom include occurrences, preserving guards."""
    occurrences = []
    unique = set()
    stock_count = 0

    def visit(rel, stack):
        nonlocal stock_count
        if rel in stack:
            raise BoundaryError(f'Include cycle: {rel}')
        if rel not in sources:
            raise BoundaryError(f'Unresolved include: {rel}')
        if len(stack) > 64 or len(occurrences) > 4096:
            raise BoundaryError('Expansion budget exceeded')
        source = sources[rel]
        if FORBIDDEN.search(source) or '\\\n' in source:
            raise BoundaryError(f'Location-sensitive or continued source: {rel}')
        if rel != ENTRY:
            # Retain all guard bodies even for repeated includes. The FX
            # preprocessor, not this instrument, decides which are active.
            unique.add(rel)
        output = []
        in_comment = False
        for number, line in enumerate(source.splitlines(keepends=True), 1):
            # Track block comments so their contents cannot become directives.
            clean = ''
            i = 0
            quote = None
            while i < len(line):
                if in_comment:
                    end = line.find('*/', i)
                    if end == -1:
                        break
                    in_comment = False
                    i = end + 2
                    clean += ' '
                    continue
                ch = line[i]
                if quote:
                    clean += ch
                    if ch == '\\' and i + 1 < len(line):
                        clean += line[i+1]
                        i += 2
                        continue
                    if ch == quote:
                        quote = None
                    i += 1
                    continue
                if line.startswith('//', i):
                    break
                if line.startswith('/*', i):
                    in_comment = True
                    i += 2
                    clean += ' '
                    continue
                if ch in ('"', "'"):
                    quote = ch
                clean += ch
                i += 1
            directive = DIRECTIVE.match(clean)
            if not directive:
                output.append(line)
                continue
            kind = directive.group(1)
            if kind in {'line','include_next','import','pragma','undef'}:
                raise BoundaryError(f'Unsupported directive {kind}: {rel}:{number}')
            if kind != 'include':
                output.append(line)
                continue
            # Admit only the precise original one-line literal syntax.
            match = INCLUDE.fullmatch(line.rstrip('\n'))
            if match is None:
                raise BoundaryError(f'Unsupported include: {rel}:{number}')
            name = match.group(1)
            if name == 'ReShade.fxh' and rel == ENTRY:
                stock_count += 1
                output.append(line)
                continue
            # The source tree admits one parent crossing, from entry to header.
            if rel == ENTRY and name.startswith('../header/'):
                leaf = name.removeprefix('../header/')
            elif rel.startswith(PREFIX):
                leaf = name
            else:
                raise BoundaryError(f'Unexpected include route: {rel}:{number}')
            if not re.fullmatch(r'[A-Za-z0-9_]+\.fxh', leaf):
                raise BoundaryError(f'Forbidden include path: {name}')
            target = PREFIX + leaf
            occurrences.append({'caller':rel,'line':number,'target':target})
            output.append(f'// LFD BEGIN {target} (source include {rel}:{number})\n')
            output.extend(visit(target, (*stack, rel)))
            output.append(f'// LFD END {target}\n')
        if in_comment:
            raise BoundaryError(f'Unterminated block comment: {rel}')
        return output

    banner = ('// OCCULT Lazara flat distribution driver LFD-01 (PUBLIC DISTRIBUTION)\n'
              '// Canonical source: https://github.com/dastardlyrat/lazara\n'
              f'// Pinned upstream commit: {commit}\n'
              '// Generated by tools/flatten.py. Custom includes expanded in place.\n'
              '// Original header guards and effect code retained. Do not edit this derivative.\n'
              '// No project-wide license has been assigned upstream; license status is unchanged.\n'
              '// Install this OR the modular edition, never both. Requires ReShade.fxh.\n\n')
    body = ''.join(visit(ENTRY, ()))
    if stock_count != 1:
        raise BoundaryError('Require exactly one standard ReShade include')
    expected = set(sources) - {ENTRY,STOCK}
    if unique != expected:
        raise BoundaryError(f'Header closure mismatch: {sorted(expected ^ unique)}')
    data = (banner + body).encode('utf-8')
    return data, {'source_commit':commit,'unique_custom_headers':len(unique),
                  'custom_include_occurrences':len(occurrences),
                  'remaining_external_includes':['ReShade.fxh'],
                  'sha256':sha256(data),'size_bytes':len(data),
                  'source_map':occurrences}

def atomic_write(path, data):
    """Replace only the requested candidate path after successful expansion."""
    path.parent.mkdir(parents=True,exist_ok=True)
    with tempfile.NamedTemporaryFile(dir=path.parent,delete=False) as temp:
        tmp = Path(temp.name)
        try:
            temp.write(data)
            temp.close()
            os.replace(tmp,path)
        finally:
            tmp.unlink(missing_ok=True)

def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--reference',type=Path,default=ROOT.parents[1])
    parser.add_argument('--output',type=Path,default=ROOT/'OCCULT_lazara.fx')
    parser.add_argument('--receipt',type=Path,default=ROOT/'evidence/BUILD.json')
    args = parser.parse_args()
    lock = json.loads((ROOT/'source-lock.json').read_text(encoding='utf-8'))
    sources = verify_inputs(args.reference,lock['files'])
    data,receipt = expand(sources,lock['commit'])
    atomic_write(args.output,data)
    atomic_write(args.receipt,(json.dumps(receipt,indent=2)+'\n').encode())
    print(f"PASS: {receipt['unique_custom_headers']} unique custom headers, {receipt['custom_include_occurrences']} inclusions, {len(data)} bytes")
    return 0

if __name__ == '__main__':
    raise SystemExit(main())
