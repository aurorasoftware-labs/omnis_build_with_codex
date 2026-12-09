import { createContext, useContext } from 'react';

export type User = { uid: string; email: string; display_name: string; is_demo?: boolean };
export const AuthContext = createContext<{ user: User; mode: string; logout: () => Promise<void> } | null>(null);
export function useAuth() {
  const value = useContext(AuthContext);
  if (!value) throw new Error('OMNIS authentication context is unavailable');
  return value;
}
