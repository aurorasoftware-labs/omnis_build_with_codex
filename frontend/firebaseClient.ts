import { initializeApp } from 'firebase/app';
import { createUserWithEmailAndPassword, getAuth, GoogleAuthProvider, onAuthStateChanged, sendPasswordResetEmail,
  signInWithEmailAndPassword, signInWithPopup, signOut, updateProfile } from 'firebase/auth';
import config from './firebase-config.json';
import { setTokenProvider } from './api';

const app = initializeApp(config);
const auth = getAuth(app);
setTokenProvider(async () => auth.currentUser ? auth.currentUser.getIdToken() : null);

export async function ready() {
  await auth.authStateReady();
  return auth.currentUser;
}
export async function login(email: string, password: string) { return (await signInWithEmailAndPassword(auth, email, password)).user; }
export async function register(email: string, password: string, name: string) {
  const result = await createUserWithEmailAndPassword(auth, email, password);
  await updateProfile(result.user, { displayName: name });
  await result.user.getIdToken(true);
  return result.user;
}
export async function google() { return (await signInWithPopup(auth, new GoogleAuthProvider())).user; }
export async function reset(email: string) { await sendPasswordResetEmail(auth, email); }
export async function logout() { await signOut(auth); }
