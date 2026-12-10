import { DiffEditor } from '@monaco-editor/react';
import './SourceViewer';
import { useTheme } from './Theme';
import { sourceLanguage } from './languages';

export default function DiffViewer({ before, after, path }: { before: string; after: string; path: string }) {
  const { resolved } = useTheme();
  return <DiffEditor height="450px" original={before} modified={after} theme={resolved === 'dark' ? 'omnis' : 'vs'}
    language={sourceLanguage(path)}
    options={{ readOnly: true, originalEditable: false, renderSideBySide: true, minimap: { enabled: false },
      fontSize: 13, lineHeight: 23, scrollBeyondLastLine: false, automaticLayout: true }} />;
}
