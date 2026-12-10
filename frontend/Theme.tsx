import { createContext, useContext, useEffect, useState, type ReactNode } from 'react';
import { Monitor, Moon, Sun } from 'lucide-react';
import { api } from './api';

type Mode = 'light' | 'dark' | 'system';
const ThemeContext = createContext<{ mode: Mode; resolved: 'light' | 'dark'; setMode: (mode: Mode) => void }>({ mode: 'light', resolved: 'light', setMode: () => {} });
function storedMode(): Mode { try { const value = localStorage.getItem('omnis-theme'); return value === 'dark' || value === 'system' ? value : 'light'; } catch { return 'light'; } }
export function ThemeProvider({ children }: { children: ReactNode }) {
  const [mode, setMode] = useState<Mode>(storedMode);
  const [systemDark, setSystemDark] = useState(() => window.matchMedia('(prefers-color-scheme: dark)').matches);
  const resolved = mode === 'system' ? systemDark ? 'dark' : 'light' : mode;
  useEffect(() => { const media = window.matchMedia('(prefers-color-scheme: dark)'); const changed = () => setSystemDark(media.matches); media.addEventListener('change', changed); return () => media.removeEventListener('change', changed); }, []);
  useEffect(() => { document.documentElement.dataset.theme = resolved; document.documentElement.style.colorScheme = resolved; try { localStorage.setItem('omnis-theme', mode); } catch { /* Session appearance still works without storage. */ } }, [mode, resolved]);
  return <ThemeContext.Provider value={{ mode, resolved, setMode }}>{children}</ThemeContext.Provider>;
}
export const useTheme = () => useContext(ThemeContext);
export function ThemeToggle({ persist = false }: { persist?: boolean }) {
  const { mode, setMode } = useTheme();
  const [error, setError] = useState('');
  async function change(value: Mode) { setMode(value); setError(''); if (persist) { try { await api('/preferences', { method: 'PUT', body: JSON.stringify({ theme: value }) }); } catch { setError('Appearance applied. Account sync failed; try again.'); } } }
  return <div className="theme-control">{mode === 'dark' ? <Moon size={15} /> : mode === 'light' ? <Sun size={15} /> : <Monitor size={15} />}<select aria-label="Appearance" value={mode} onChange={e => void change(e.target.value as Mode)}><option value="light">Light</option><option value="dark">Dark</option><option value="system">System</option></select>{error && <span className="theme-error" role="status">{error}</span>}</div>;
}
