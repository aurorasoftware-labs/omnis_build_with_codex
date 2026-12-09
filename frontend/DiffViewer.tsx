import { DiffEditor } from '@monaco-editor/react';
import './SourceViewer';

export default function DiffViewer({ before, after, path }: { before: string; after: string; path: string }) {
  return <DiffEditor height="450px" original={before} modified={after} theme="omnis"
    language={path.endsWith('.py') ? 'python' : 'plaintext'}
    options={{ readOnly: true, originalEditable: false, renderSideBySide: true, minimap: { enabled: false },
      fontSize: 13, lineHeight: 23, scrollBeyondLastLine: false, automaticLayout: true }} />;
}
