import Editor, { loader } from '@monaco-editor/react';
import * as monaco from 'monaco-editor/editor/editor.api';
import EditorWorker from 'monaco-editor/editor/editor.worker?worker';
import 'monaco-editor/languages/definitions/python/register';
import 'monaco-editor/languages/definitions/markdown/register';
import type { SourceFile } from './api';

(globalThis as typeof globalThis & { MonacoEnvironment: unknown }).MonacoEnvironment = {
  getWorker: () => new EditorWorker(),
};
loader.config({ monaco });
monaco.editor.defineTheme('omnis', {
  base: 'vs-dark', inherit: true, rules: [],
  colors: { 'editor.background': '#141619', 'editorLineNumber.foreground': '#626973',
    'editor.lineHighlightBackground': '#1c2025', 'editor.selectionBackground': '#38452c' },
});

export default function SourceViewer({ file, line }: { file: SourceFile; line?: number }) {
  return <Editor key={file.path} height="100%" path={file.path} value={file.content}
    language={file.path.endsWith('.py') ? 'python' : file.path.endsWith('.md') ? 'markdown' : 'plaintext'}
    theme="omnis" loading={<div className="editor-loading">Opening source…</div>}
    onMount={(editor) => { if (line) { editor.revealLineInCenter(line); editor.setPosition({ lineNumber: line, column: 1 }); } }}
    options={{ readOnly: true, minimap: { enabled: false }, fontSize: 13, lineHeight: 24,
      padding: { top: 20 }, scrollBeyondLastLine: false, automaticLayout: true, wordWrap: 'on',
      renderLineHighlight: 'none', overviewRulerLanes: 0, folding: true }} />;
}
