import type { SourceFile } from './api';

const RESULT_LIMIT = 50;

export function searchSource(files: SourceFile[], query: string) {
  const term = query.trim().toLowerCase();
  const matches: { path: string; line?: number; preview?: string }[] = [];
  if (!term) return { matches, truncated: false };

  for (const file of files) {
    if (file.path.toLowerCase().includes(term)) matches.push({ path: file.path });
    const lines = file.content.split(/\r?\n/);
    for (const [offset, line] of lines.entries()) {
      const index = line.toLowerCase().indexOf(term);
      if (index === -1) continue;
      const start = Math.max(0, index - 45);
      matches.push({ path: file.path, line: offset + 1, preview: line.slice(start, start + 150).trim() });
      if (matches.length > RESULT_LIMIT) break;
    }
    if (matches.length > RESULT_LIMIT) return { matches: matches.slice(0, RESULT_LIMIT), truncated: true };
  }
  return { matches, truncated: false };
}
