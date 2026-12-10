export function sourceLanguage(path: string): string {
  const extension = path.split('.').pop()?.toLowerCase() || '';
  const languages: Record<string, string> = { py: 'python', js: 'javascript', mjs: 'javascript', cjs: 'javascript', jsx: 'javascript', ts: 'typescript', tsx: 'typescript', java: 'java', kt: 'kotlin', kts: 'kotlin', c: 'cpp', h: 'cpp', cpp: 'cpp', cc: 'cpp', hpp: 'cpp', rs: 'rust', r: 'r', dart: 'dart', go: 'go', html: 'html', css: 'css', md: 'markdown' };
  return languages[extension] || 'plaintext';
}
