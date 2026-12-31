import { createContext, useContext } from "react";

export interface Auth {
  username: string;
  signOut: () => void;
}

/** The signed-in user; null when sign-in is off or the app is rendered without the gate. */
export const AuthContext = createContext<Auth | null>(null);

export function useAuth(): Auth | null {
  return useContext(AuthContext);
}
