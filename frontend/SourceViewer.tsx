import Editor, { loader } from '@monaco-editor/react';
import * as monaco from 'monaco-editor/editor/editor.api';
import EditorWorker from 'monaco-editor/editor/editor.worker?worker';
import 'monaco-editor/languages/definitions/python/register';
import 'monaco-editor/languages/definitions/markdown/register';
import 'monaco-editor/languages/definitions/javascript/register';
import 'monaco-editor/languages/definitions/typescript/register';
import 'monaco-editor/languages/definitions/java/register';
import 'monaco-editor/languages/definitions/kotlin/register';
import 'monaco-editor/languages/definitions/cpp/register';
import 'monaco-editor/languages/definitions/rust/register';
import 'monaco-editor/languages/definitions/r/register';
import 'monaco-editor/languages/definitions/dart/register';
import 'monaco-editor/languages/definitions/go/register';
import 'monaco-editor/languages/definitions/html/register';
import 'monaco-editor/languages/definitions/css/register';
import { sourceLanguage } from './languages';
import type { SourceFile } from './api';
import { useTheme } from './Theme';
import { useEffect, useRef } from 'react';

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
  const { resolved } = useTheme();
  const instance = useRef<monaco.editor.IStandaloneCodeEditor | null>(null);
  useEffect(() => { if (line && instance.current) { instance.current.revealLineInCenter(line); instance.current.setPosition({ lineNumber: line, column: 1 }); } }, [line, file.path]);
  return <Editor key={file.path} height="100%" path={file.path} value={file.content}
    language={sourceLanguage(file.path)}
    theme={resolved === 'dark' ? 'omnis' : 'vs'} loading={<div className="editor-loading">Opening source…</div>}
    onMount={(editor) => { instance.current = editor; if (line) { editor.revealLineInCenter(line); editor.setPosition({ lineNumber: line, column: 1 }); } }}
    options={{ readOnly: true, minimap: { enabled: false }, fontSize: 13, lineHeight: 24,
      padding: { top: 20 }, scrollBeyondLastLine: false, automaticLayout: true, wordWrap: 'on',
      renderLineHighlight: 'none', overviewRulerLanes: 0, folding: true }} />;
}
