"""Trusted polyglot driver. This file must run ONLY in the restricted Docker image.

Fixed commands, no repository-provided shell command interpolation. Missing offline
dependencies are failures, never skipped passes. Build-only checks count zero tests.
"""
import json
import os
from pathlib import Path
import re
import shutil
import signal
import subprocess
import sys
import time
import xml.etree.ElementTree as ET

WORK = Path('/workspace')
BUILD = Path('/build')
STARTED = time.monotonic()
DEADLINE = 150


def profiles(paths):
    suffixes = {Path(p).suffix.lower() for p in paths}
    result = []
    if '.py' in suffixes: result.append('python')
    if suffixes & {'.js', '.mjs', '.cjs', '.jsx', '.ts', '.tsx'}: result.append('typescript' if suffixes & {'.ts', '.tsx'} else 'javascript')
    if suffixes & {'.java', '.kt', '.kts'}: result.append('kotlin' if suffixes & {'.kt', '.kts'} else 'java')
    if suffixes & {'.c', '.cpp', '.cc', '.cxx'}: result.append('c-cpp')
    if '.rs' in suffixes: result.append('rust')
    if '.go' in suffixes: result.append('go')
    if '.r' in suffixes: result.append('r')
    if '.dart' in suffixes: result.append('flutter' if any(Path(p).name == 'pubspec.yaml' for p in paths) else 'dart')
    if suffixes & {'.html', '.css'}: result.append('html-css')
    return result


def empty_counts():
    return {'tests': 0, 'failures': 0, 'errors': 0, 'skipped': 0}


def execute(command, cwd=WORK, env=None):
    log = BUILD / 'command-output.log'
    effective = {**os.environ, 'HOME': str(BUILD / 'home'), 'TMPDIR': str(BUILD / 'tmp'), 'NODE_PATH': '/usr/local/lib/node_modules',
                 'GOCACHE': str(BUILD / 'go-cache'), 'GOPATH': str(BUILD / 'go-path'), 'GOPROXY': 'off',
                 'CARGO_NET_OFFLINE': 'true', 'CARGO_HOME': str(BUILD / 'cargo-home'), **(env or {})}
    Path(effective['HOME']).mkdir(exist_ok=True)
    Path(effective['TMPDIR']).mkdir(exist_ok=True)
    timed_out = truncated = False
    try:
        with log.open('wb') as stream:
            process = subprocess.Popen(command, cwd=cwd, env=effective, stdout=stream, stderr=subprocess.STDOUT,
                                       stdin=subprocess.DEVNULL, start_new_session=True)
            while process.poll() is None:
                timed_out = time.monotonic() - STARTED > DEADLINE
                truncated = log.stat().st_size > 300_000
                if timed_out or truncated:
                    os.killpg(process.pid, signal.SIGKILL)
                    break
                time.sleep(.05)
            process.wait()
        return {'command': command, 'exit_code': process.returncode,
                'stdout': log.read_bytes()[:300_000].decode('utf-8', errors='replace'), 'timed_out': timed_out, 'output_truncated': truncated}
    except OSError as error:
        return {'command': command, 'exit_code': 127, 'stdout': type(error).__name__ + ': required tool or path unavailable.', 'timed_out': False, 'output_truncated': False}


def parse_junit(directory):
    counts = empty_counts()
    for file in directory.rglob('*.xml'):
        if file.stat().st_size > 1_000_000: continue
        try:
            raw = file.read_text()
            if '<!DOCTYPE' in raw: continue
            root = ET.fromstring(raw)
            for suite in root.iter('testsuite'):
                for key in counts: counts[key] += int(suite.attrib.get(key, 0))
        except (ValueError, ET.ParseError): pass
    return counts


def run_profile(profile, files):
    records, counts = [], empty_counts()
    def run(command, **kwargs):
        result = execute(command, **kwargs); records.append(result); return result
    def selected(*suffixes): return [str(p) for p in files if p.suffix.lower() in suffixes]
    target = BUILD / profile; target.mkdir(exist_ok=True)
    if profile == 'python':
        result = run([sys.executable, '/opt/omnis/entrypoint.py'])
        try:
            report = json.loads(result['stdout'])
            counts = report['counts']; result['exit_code'] = report['exit_code']
            result['stdout'] = report['stdout']; result['timed_out'] |= report['timed_out']; result['output_truncated'] |= report['output_truncated']
            result['build_passed'] = report['build']['passed']
        except (ValueError, KeyError): result['exit_code'] = 1
    elif profile in {'javascript', 'typescript'}:
        sources = selected('.js', '.mjs', '.cjs', '.jsx', '.ts', '.tsx')
        test_root = WORK
        if profile == 'typescript':
            result = run(['tsc', '--outDir', str(target), '--rootDir', str(WORK), '--target', 'ES2022', '--module', 'NodeNext', '--moduleResolution', 'NodeNext', '--esModuleInterop', '--skipLibCheck', '--types', 'node', '--typeRoots', '/usr/local/lib/node_modules/@types', '--allowJs', *sources])
            test_root = target
            if result['exit_code']: return records, counts
            for package in [p for p in files if p.name == 'package.json']:
                destination = target / package.relative_to(WORK)
                destination.parent.mkdir(parents=True, exist_ok=True)
                shutil.copyfile(package, destination)
        else:
            for source in sources:
                if source.endswith('.jsx'):
                    records.append({'command': ['node', '--check', source], 'exit_code': 1, 'stdout': 'JSX requires an offline framework/bundler profile; no JSX pass claimed.'}); continue
                run(['node', '--check', source])
        tests = [str(p) for p in test_root.rglob('*') if p.is_file() and p.suffix in {'.js', '.mjs', '.cjs'} and (re.search(r'(?:^test[_.-]|[._-](?:test|spec)\.)', p.name) or 'test' in p.parts or 'tests' in p.parts)]
        if tests:
            result = run(['node', '--test', '--test-reporter=tap', *tests])
            for label, key in [('tests','tests'), ('fail','failures'), ('skipped','skipped')]:
                match = re.search(r'^# ' + label + r' (\d+)', result['stdout'], re.M)
                if match: counts[key] = int(match.group(1))
    elif profile in {'java', 'kotlin'}:
        junit = '/usr/share/java/junit-platform-console-standalone.jar'
        java, kotlin = selected('.java'), selected('.kt', '.kts')
        if java: run(['javac', '-J-Xmx256m', '-cp', junit, '-d', str(target), *java])
        if kotlin: run(['kotlinc', '-J-Xmx384m', *kotlin, '-cp', junit + ':' + str(target), '-d', str(target)])
        if all(r['exit_code'] == 0 for r in records):
            result = run(['java', '-Xmx384m', '-jar', junit, 'execute', '--class-path', str(target) + ':/usr/share/java/kotlin-stdlib.jar', '--scan-class-path', '--disable-banner', '--reports-dir', str(target / 'reports')])
            counts = parse_junit(target / 'reports')
    elif profile == 'c-cpp':
        sources = [p for p in files if p.suffix.lower() in {'.c', '.cpp', '.cc', '.cxx'}]
        tests = [p for p in sources if re.search(r'(?:^test[_.-]|[._-]test\.)', p.name) or 'tests' in p.parts or 'test' in p.parts]
        libraries = [p for p in sources if p not in tests]
        for i, test in enumerate(tests):
            compiler = 'gcc' if test.suffix == '.c' and all(p.suffix == '.c' for p in libraries) else 'g++'
            result = run([compiler, '-I', str(WORK), *map(str, libraries), str(test), '-o', str(target / ('test-' + str(i)))])
            if not result['exit_code']:
                outcome = run([str(target / ('test-' + str(i)))])
                counts['tests'] += 1; counts['failures'] += int(outcome['exit_code'] != 0)
        if not tests:
            for i, source in enumerate(sources): run(['gcc' if source.suffix == '.c' else 'g++', '-I', str(WORK), '-c', str(source), '-o', str(target / (str(i) + '.o'))])
    elif profile == 'rust':
        project = target / 'project'; shutil.copytree(WORK, project, dirs_exist_ok=True)
        manifests = list(project.rglob('Cargo.toml'))
        roots = manifests or [p for p in files if p.suffix == '.rs' and p.name in {'lib.rs', 'main.rs'}] or [p for p in files if p.suffix == '.rs'][:1]
        for i, root in enumerate(roots[:4]):
            if root.name == 'Cargo.toml': result = run(['cargo', 'test', '--offline', '--manifest-path', str(root), '--target-dir', str(target)])
            else:
                compiled = run(['rustc', '--test', str(root), '-o', str(target / ('test-' + str(i)))])
                if compiled['exit_code']: continue
                result = run([str(target / ('test-' + str(i))), '--format', 'pretty'])
            for match in re.finditer(r'test result: (?:ok|FAILED)\. (\d+) passed; (\d+) failed; (\d+) ignored', result['stdout']):
                passed, failed, skipped = map(int, match.groups()); counts['tests'] += passed + failed + skipped; counts['failures'] += failed; counts['skipped'] += skipped
    elif profile == 'go':
        result = run(['go', 'test', '-json', './...'], env={'GO111MODULE': 'off'} if not any(p.name == 'go.mod' for p in files) else {})
        for line in result['stdout'].splitlines():
            try: event = json.loads(line)
            except ValueError: continue
            if event.get('Test') and event.get('Action') in {'pass', 'fail', 'skip'}:
                counts['tests'] += 1; counts['failures'] += int(event['Action'] == 'fail'); counts['skipped'] += int(event['Action'] == 'skip')
    elif profile == 'r':
        for path in [p for p in files if p.suffix.lower() == '.r']:
            run(['Rscript', '--vanilla', '-e', 'parse(file=commandArgs(TRUE)[1])', str(path)])
            if re.search(r'(?:^test[_.-]|[._-]test\.)', path.name, re.I) or 'tests' in path.parts:
                result = run(['Rscript', '--vanilla', str(path)])
                counts['tests'] += 1; counts['failures'] += int(result['exit_code'] != 0)
    elif profile in {'flutter', 'dart'}:
        project = target / 'project'; shutil.copytree(WORK, project, dirs_exist_ok=True)
        cache = target / 'pub-cache'; shutil.copytree('/opt/pub-cache', cache, dirs_exist_ok=True)
        env = {'PUB_CACHE': str(cache), 'FLUTTER_ALREADY_LOCKED': 'true', 'FLUTTER_SUPPRESS_ANALYTICS': 'true'}
        manifests = list(project.rglob('pubspec.yaml'))
        if not manifests:
            run(['dart', 'analyze', str(project)], cwd=project, env=env)
        for manifest in manifests[:4]:
            cwd = manifest.parent
            tool = 'flutter' if re.search(r'\bsdk:\s*flutter\b', manifest.read_text()) else 'dart'
            resolved = run([tool, 'pub', 'get', '--offline'], cwd=cwd, env=env)
            if resolved['exit_code']: continue
            run([tool, 'analyze', '--no-pub'] if tool == 'flutter' else [tool, 'analyze'], cwd=cwd, env=env)
            if (cwd / 'test').exists():
                result = run([tool, 'test', '--machine', '--no-pub'] if tool == 'flutter' else [tool, 'test', '--reporter=json'], cwd=cwd, env=env)
                for line in result['stdout'].splitlines():
                    try: event = json.loads(line)
                    except ValueError: continue
                    if event.get('type') == 'testDone':
                        counts['tests'] += 1; counts['skipped'] += int(bool(event.get('skipped'))); counts['failures'] += int(event.get('result') in {'failure', 'error'})
    elif profile == 'html-css':
        run(['node', '/opt/omnis/webcheck.cjs', *selected('.html', '.css')])
        # Validation is build evidence, never invented browser behavior tests.
    return records, counts


def main():
    BUILD.mkdir(exist_ok=True)
    files = sorted(p for p in WORK.rglob('*') if p.is_file())
    detected = profiles([str(p.relative_to(WORK)) for p in files])
    results, counts, errors = [], empty_counts(), []
    for profile in detected:
        records, found = run_profile(profile, files)
        results.append({'profile': profile, 'commands': records, 'counts': found})
        for key in counts: counts[key] += found[key]
        if not records or any(r['exit_code'] or r.get('build_passed') is False for r in records):
            errors.append({'path': profile, 'message': 'A compiler, validation or test command failed; inspect captured output.'})
    if not detected: errors.append({'path': '.', 'message': 'No executable profile matches the captured source.'})
    records = [r for result in results for r in result['commands']]
    print(json.dumps({'command': ['omnis-polyglot', *detected], 'exit_code': int(bool(errors)), 'duration_seconds': round(time.monotonic()-STARTED,3),
        'stdout': json.dumps(results, ensure_ascii=True)[:500_000], 'counts': counts,
        'timed_out': any(r.get('timed_out') for r in records), 'output_truncated': any(r.get('output_truncated') for r in records) or len(json.dumps(results)) > 500_000,
        'build': {'passed': not errors, 'checks': 'Fixed isolated language compiler/test profiles; offline dependencies only.', 'errors': errors},
        'profiles': detected, 'limitations': ['Only captured source and installed offline dependencies.', 'HTML/CSS validation is not browser interaction testing.', 'C/C++ and R test counts identify executed test programs/scripts, not assertions.', 'Mobile device, Android/iOS signing and deployment are not performed.']}))


if __name__ == '__main__':
    main()
