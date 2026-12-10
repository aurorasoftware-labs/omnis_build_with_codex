"""Bounded recursive, source-only discovery. No imports, commands or remote links run."""
import ast
import base64
import hashlib
import posixpath
import re
from urllib.parse import quote, unquote, urlsplit

from backend.repository import safe_path, IGNORED_PARTS, source_record, architecture, MAX_FILES, MAX_SOURCE_BYTES

MAX_INSPECTION_FILES = 120
MAX_INSPECTION_BYTES = 1_000_000
MAX_INSPECTION_FILE_BYTES = 48_000
SOURCE_SUFFIXES = {'.py', '.js', '.jsx', '.ts', '.tsx', '.mjs', '.cjs', '.java', '.go', '.rs', '.c', '.h', '.cpp', '.hpp', '.cs', '.php', '.rb', '.swift', '.kt', '.kts', '.dart', '.scala', '.lua', '.sh', '.sql', '.vue', '.svelte', '.html', '.css', '.scss', '.md', '.json', '.toml', '.yaml', '.yml', '.txt'}


def inspectable(path):
    from pathlib import PurePosixPath
    file = PurePosixPath(path)
    excluded = {'.png', '.jpg', '.jpeg', '.gif', '.webp', '.ico', '.pdf', '.zip', '.gz', '.tar', '.exe', '.dll', '.so', '.woff', '.woff2', '.ttf', '.mp4', '.mp3', '.pem', '.key', '.p12', '.pfx', '.jks', '.sqlite', '.db'}
    return (safe_path(path) and not any(p in IGNORED_PARTS or p.startswith('.') for p in file.parts)
            and file.suffix.lower() not in excluded and 'lock' not in file.name.lower()
            and not any(name in file.name.lower() for name in ('service-account', 'service_account', 'credentials', 'id_rsa', 'id_ed25519')))


def inspect_sources(files, tree_paths, partial=False):
    findings = []
    paths = set(tree_paths)
    modules = {}
    for path in paths:
        if path.endswith('.py'):
            module = path[:-3].replace('/', '.')
            modules[module.removesuffix('.__init__')] = path
            if module.startswith('src.'):
                modules[module[4:].removesuffix('.__init__')] = path
    roots = {name.split('.')[0] for name in modules}

    def add(file, line, rule, message, confidence='high'):
        if len(findings) < 200:
            findings.append({'path': file['path'], 'line': line or 1, 'rule': rule,
                             'message': message, 'confidence': confidence, 'status': 'STATIC_FINDING'})

    for file in files:
        path, content = file['path'], file['content']
        if path.endswith('.py'):
            try:
                tree = ast.parse(content)
            except SyntaxError as error:
                add(file, error.lineno, 'python-syntax', error.msg)
                continue
            package = path[:-3].replace('/', '.').split('.')[:-1]
            if package and package[0] == 'src':
                package = package[1:]
            for node in ast.walk(tree):
                if isinstance(node, ast.Import):
                    names = [alias.name for alias in node.names]
                elif isinstance(node, ast.ImportFrom):
                    base = node.module or ''
                    if node.level:
                        if node.level > len(package):
                            add(file, node.lineno, 'relative-import', 'Relative import goes beyond the indexed package root.', 'medium')
                            continue
                        prefix = package[:len(package) - node.level + 1]
                        base = '.'.join(prefix + ([base] if base else []))
                    names = [base] if base else []
                else:
                    continue
                for name in names:
                    if name.split('.')[0] in roots and name not in modules and not any(m.startswith(name + '.') for m in modules):
                        add(file, node.lineno, 'local-import-target', f'Local import {name!r} has no matching Python module in the captured tree. Dynamic loaders or namespace layouts may explain it.', 'medium')
        elif path.lower().endswith(('.js', '.jsx', '.ts', '.tsx', '.mjs', '.cjs', '.vue', '.svelte')):
            for match in re.finditer(r'''(?:\bfrom\s*|\brequire\(\s*|\bimport\(\s*|\bimport\s*)['"](\.[^'"\n]+)['"]''', content):
                target = posixpath.normpath(posixpath.join(posixpath.dirname(path), match.group(1)))
                # Node/TS support extension substitution and directory index files.
                stem = re.sub(r'\.(?:m?js|cjs)$', '', target)
                options = {target, *(target + ext for ext in ('.js', '.jsx', '.ts', '.tsx', '.mjs', '.cjs', '.json', '.vue', '.svelte')),
                           *(target + '/index' + ext for ext in ('.js', '.jsx', '.ts', '.tsx', '.mjs', '.cjs')),
                           *(stem + ext for ext in ('.ts', '.tsx', '.mts', '.cts'))}
                if not options.intersection(paths):
                    add(file, content[:match.start()].count('\n') + 1, 'relative-js-import', f'Relative import {match.group(1)!r} has no matching file in the captured tree. Bundler plugins or generated files may explain it.', 'medium')
        elif path.lower().endswith('.md'):
            for match in re.finditer(r'!?\[[^\]\n]*\]\(([^\s)]+)(?:\s+[^)]*)?\)', content):
                target = urlsplit(match.group(1).strip('<>'))
                if target.scheme or target.netloc or not target.path or target.path.startswith('/'):
                    continue
                resolved = posixpath.normpath(posixpath.join(posixpath.dirname(path), unquote(target.path)))
                if resolved not in paths and not any(p.startswith(resolved.rstrip('/') + '/') for p in paths):
                    add(file, content[:match.start()].count('\n') + 1, 'relative-document-link', f'Relative link target {target.path!r} is absent from the captured tree.', 'medium')
    return {'findings': findings, 'files_inspected': len(files), 'tree_files': len(paths), 'partial': partial,
            'inspected_files': [{'path': f['path'], 'sha256': f['sha256']} for f in files],
            'execution': 'NOT_RUN', 'limits': {'files': MAX_INSPECTION_FILES, 'bytes': MAX_INSPECTION_BYTES},
            'limitations': ['Static Python syntax/local-import, JavaScript/TypeScript relative-import and Markdown file-link checks. Other supported source text is available for inspection, without a language compiler check. External URLs are not fetched.',
                            'Runtime, third-party imports, dynamic loading and business logic require further investigation and isolated tests.',
                            'No findings means no findings from these checks; it does not mean the repository is bug-free.',
                            'The repair snapshot and AI context are smaller than inspection coverage; only captured source can be repaired.']}


async def inspect_github(github, run):
    token = github.token(run['owner_uid'])
    root = '/repos/' + run['repository']
    commit = await github.request(token, 'GET', root + '/commits/' + quote(run['branch'], safe=''))
    revision = commit['sha']
    tree_sha = commit['commit']['tree']['sha']
    if not re.fullmatch('[a-f0-9]{40}', revision) or not re.fullmatch('[a-f0-9]{40}', tree_sha):
        raise ValueError('Invalid GitHub source identity.')
    tree = await github.request(token, 'GET', root + '/git/trees/' + tree_sha + '?recursive=1')
    entries = [e for e in tree.get('tree', []) if e.get('type') == 'blob']
    candidates = sorted([e for e in entries if inspectable(e['path']) and e.get('mode') in {'100644', '100755'}
                         and 0 <= e.get('size', MAX_INSPECTION_FILE_BYTES + 1) <= MAX_INSPECTION_FILE_BYTES],
                        key=lambda e: (e['path'].rsplit('.', 1)[-1] not in {s[1:] for s in SOURCE_SUFFIXES}, e['path']))
    files, size, stopped_early = [], 0, False
    # Anonymous GitHub access has a much lower shared API allowance. Keep a
    # useful bounded inspection rather than exhausting it on one large repo.
    file_budget = MAX_INSPECTION_FILES if token else min(24, MAX_INSPECTION_FILES)
    for entry in candidates[:file_budget]:
        if size + entry['size'] > MAX_INSPECTION_BYTES:
            break
        sha = entry['sha']
        if not re.fullmatch('[a-f0-9]{40}', sha):
            raise ValueError('Invalid GitHub blob identity.')
        try:
            blob = await github.request(token, 'GET', root + '/git/blobs/' + sha)
        except ValueError:
            if not files:
                raise
            stopped_early = True
            break
        if blob.get('encoding') != 'base64':
            continue
        raw = base64.b64decode(blob['content'])
        if len(raw) > MAX_INSPECTION_FILE_BYTES or hashlib.sha1(b'blob ' + str(len(raw)).encode() + b'\0' + raw).hexdigest() != sha:
            raise ValueError('Source size or integrity check failed.')
        try:
            content = raw.decode('utf-8')
        except UnicodeDecodeError:
            continue
        record = source_record(entry['path'], content)
        name = entry['path'].rsplit('/', 1)[-1]
        record['is_test'] = (record['is_test'] or name.lower().startswith(('test', 'spec'))
                             or bool(re.search(r'(?:[._-](?:test|spec)\.|(?:Test|Tests|Spec)\.(?:java|kt)$|_test\.go$)', name))
                             or any(part in {'test', 'tests', '__tests__'} for part in entry['path'].split('/'))
                             or (name.endswith(('.java', '.kt')) and bool(re.search(r'@(?:[\w.]+\.)?Test\b', content))))
        files.append({**record, 'mode': entry['mode']})
        size += len(raw)
    report = inspect_sources(files, [e['path'] for e in entries], bool(tree.get('truncated')) or len(files) < len(candidates) or stopped_early)
    report.update(revision=revision, eligible_files=len(candidates), source_bytes=size, tree_truncated=bool(tree.get('truncated')))
    report['file_budget'] = file_budget
    if not token:
        report['limitations'].append('Anonymous GitHub inspection is capped at 24 files to conserve API allowance; connect GitHub for the 120-file inspection limit.')
    if stopped_early:
        report['limitations'].append('GitHub reading stopped early because of access, network or rate limits; the remaining files were not inspected.')
    if not files:
        raise ValueError('No supported source text could be inspected.')
    # Preserve the trusted runner bounds. Prioritize findings, then unchanged tests.
    affected = {f['path'] for f in report['findings']}
    chosen, chosen_size = [], 0
    for file in sorted(files, key=lambda f: (f['path'] not in affected, not f['is_test'], not f['path'].endswith('.py'), f['path'])):
        length = len(file['content'].encode())
        if len(chosen) < MAX_FILES and chosen_size + length <= MAX_SOURCE_BYTES:
            chosen.append(file)
            chosen_size += length
    report['repair_snapshot_files'] = [f['path'] for f in chosen]
    index = {'source': 'github', 'repository': run['repository'], 'branch': run['branch'], 'revision': revision,
             'revision_kind': 'GitHub commit SHA', 'files': chosen, 'total_tree_files': len(entries),
             'truncated': bool(tree.get('truncated')) or len(chosen) < len(entries), 'languages': sorted({f['path'].rsplit('.', 1)[-1] for f in files}),
             'test_files': [f['path'] for f in chosen if f['is_test']], 'execution': 'NOT_RUN', 'architecture': architecture(chosen)}
    return index, report
