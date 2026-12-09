import { useEffect, useState } from 'react';
import { api } from './api';

export default function RepositoryFields({ repository, branch, update }: { repository: string; branch: string; update: (name: string, value: string) => void }) {
  const [repos, setRepos] = useState<{ repository: string; default_branch: string }[]>([]);
  const [branches, setBranches] = useState<{ name: string; commit: string }[]>([]);
  const [notice, setNotice] = useState('');
  useEffect(() => { void api<typeof repos>('/github/repositories').then(setRepos).catch(err => setNotice(err.message)); }, []);
  useEffect(() => {
    setBranches([]);
    if (!/^[\w.-]+\/[\w.-]+$/.test(repository)) return;
    let active = true;
    const id = window.setTimeout(() => { void api<typeof branches>(`/github/branches?repository=${encodeURIComponent(repository)}`)
      .then(data => { if (active) { setBranches(data); setNotice(''); } }).catch(err => { if (active) setNotice(err.message); }); }, 600);
    return () => { active = false; clearTimeout(id); };
  }, [repository]);
  return <div className="repository-choices"><div className="form-row"><label>Repository<input required maxLength={120} list="repo-options" placeholder="owner/repository" value={repository} onChange={e => { update('repository', e.target.value); const repo = repos.find(r => r.repository === e.target.value); if (repo) update('branch', repo.default_branch); }} /><datalist id="repo-options">{repos.map(r => <option key={r.repository} value={r.repository} />)}</datalist></label><label>Branch<input required maxLength={200} list="branch-options" value={branch} onChange={e => update('branch', e.target.value)} /><datalist id="branch-options">{branches.map(b => <option key={b.name} value={b.name} />)}</datalist></label></div><p>{notice || (repos.length ? `${repos.length} accessible repositories loaded. Branches are read from GitHub.` : 'Type a public repository, or connect GitHub in Configuration to browse accessible repositories.')}</p></div>;
}
