import { useMemo, useState } from 'react';
import { Search } from 'lucide-react';
import type { SourceFile } from './api';
import { searchSource } from './searchCapturedSource';

export default function SourceSearch({ files, inspect }: {
  files: SourceFile[];
  inspect: (path: string, line?: number) => void;
}) {
  const [query, setQuery] = useState('');
  const { matches, truncated } = useMemo(() => searchSource(files, query), [files, query]);

  return <div className="source-search">
    <label className="search-box">
      <Search size={15} aria-hidden="true" />
      <input type="search" aria-label="Search captured source" placeholder="Search file names and source" maxLength={150}
        value={query} onChange={event => setQuery(event.target.value)} />
    </label>
    {query.trim() && <>
      <p role="status">{truncated ? 'Showing the first 50 matches.' : matches.length ? `${matches.length} matches.` : 'No matches in captured source.'}</p>
      {matches.length > 0 && <ul aria-label="Source search results">
        {matches.map(({ path, line, preview }) => <li key={JSON.stringify([path, line])}>
          <button type="button" className="source-link" onClick={() => inspect(path, line)}>
            {path}{line === undefined ? '' : `:${line}`}
          </button>
          {preview && <code>{preview}</code>}
        </li>)}
      </ul>}
    </>}
  </div>;
}
