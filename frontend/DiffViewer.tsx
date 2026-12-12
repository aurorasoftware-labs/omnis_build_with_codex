import { DiffEditor } from '@monaco-editor/react';
import { useEffect, useState } from 'react';
import type { editor as Monaco } from 'monaco-editor';
import './SourceViewer';
import { useTheme } from './Theme';
import { sourceLanguage } from './languages';

export default function DiffViewer({ before, after, path, sourceLine, openSource }: {
  before: string; after: string; path: string; sourceLine?: number; openSource: (path: string, line?: number) => void;
}) {
  const { resolved } = useTheme();
  const [editor, setEditor] = useState<Monaco.IStandaloneDiffEditor>();
  const [changes, setChanges] = useState<Monaco.ILineChange[]>([]);
  const [selected, setSelected] = useState(0);

  useEffect(() => {
    if (!editor) return;
    const update = () => {
      const items = editor.getLineChanges() ?? [];
      setChanges(items);
      setSelected(sourceLine === undefined ? 0 : items.reduce((closest, change, i) => {
        const distance = (item: Monaco.ILineChange) => Math.max(
          item.originalStartLineNumber - sourceLine,
          sourceLine - Math.max(item.originalStartLineNumber, item.originalEndLineNumber),
          0,
        );
        return distance(change) < distance(items[closest]) ? i : closest;
      }, 0));
    };
    const subscription = editor.onDidUpdateDiff(update);
    update();
    return () => subscription.dispose();
  }, [editor, sourceLine]);

  const change = changes[selected];
  const originalLine = change ? Math.max(1, change.originalStartLineNumber) : sourceLine;
  useEffect(() => {
    if (!editor || !change) return;
    editor.getOriginalEditor().revealLineInCenter(Math.max(1, change.originalStartLineNumber));
    editor.getModifiedEditor().revealLineInCenter(Math.max(1, change.modifiedStartLineNumber));
  }, [editor, change]);

  return <><div className="diff-navigation" aria-label="Diff navigation">
    <button className="button compact ghost" disabled={selected <= 0} onClick={() => setSelected(selected - 1)}>Previous change</button>
    <span role="status">{changes.length ? `Change ${selected + 1} of ${changes.length}` : 'Finding changed lines'}</span>
    <button className="button compact ghost" disabled={selected >= changes.length - 1} onClick={() => setSelected(selected + 1)}>Next change</button>
    <button className="button compact ghost" onClick={() => openSource(path, originalLine)}>View original source</button>
  </div><DiffEditor height="450px" original={before} modified={after} theme={resolved === 'dark' ? 'omnis' : 'vs'}
    language={sourceLanguage(path)}
    onMount={setEditor}
    options={{ readOnly: true, originalEditable: false, renderSideBySide: true, minimap: { enabled: false },
      fontSize: 13, lineHeight: 23, scrollBeyondLastLine: false, automaticLayout: true }} /></>;
}
