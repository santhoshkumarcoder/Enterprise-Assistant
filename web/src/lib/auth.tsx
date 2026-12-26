"use client";

import {
  createContext,
  useCallback,
  useContext,
  useEffect,
  useState,
  type ReactNode,
} from "react";

const STORAGE_KEY = "enterprise-assistant.token";

interface AuthContextValue {
  token: string | null;
  setToken: (token: string) => void;
  clearToken: () => void;
}

const AuthContext = createContext<AuthContextValue | null>(null);

export function AuthProvider({ children }: { children: ReactNode }) {
  const [token, setTokenState] = useState<string | null>(null);
  const [hydrated, setHydrated] = useState(false);

  useEffect(() => {
    setTokenState(window.localStorage.getItem(STORAGE_KEY));
    setHydrated(true);
  }, []);

  const setToken = useCallback((next: string) => {
    window.localStorage.setItem(STORAGE_KEY, next);
    setTokenState(next);
  }, []);

  const clearToken = useCallback(() => {
    window.localStorage.removeItem(STORAGE_KEY);
    setTokenState(null);
  }, []);

  if (!hydrated) return null;

  return (
    <AuthContext.Provider value={{ token, setToken, clearToken }}>
      {token ? children : <ConnectScreen onConnect={setToken} />}
    </AuthContext.Provider>
  );
}

export function useAuth(): AuthContextValue {
  const ctx = useContext(AuthContext);
  if (!ctx) throw new Error("useAuth must be used within an AuthProvider");
  return ctx;
}

function ConnectScreen({ onConnect }: { onConnect: (token: string) => void }) {
  const [value, setValue] = useState("");
  return (
    <div className="flex flex-1 items-center justify-center bg-background p-6">
      <form
        className="w-full max-w-sm space-y-4 rounded-lg border bg-card p-6 text-card-foreground shadow-sm"
        onSubmit={(e) => {
          e.preventDefault();
          if (value.trim()) onConnect(value.trim());
        }}
      >
        <div className="space-y-1">
          <h1 className="text-lg font-semibold">Enterprise Assistant</h1>
          <p className="text-sm text-muted-foreground">
            Enter the bearer token issued by your administrator (see API_TOKENS).
          </p>
        </div>
        <input
          autoFocus
          type="password"
          value={value}
          onChange={(e) => setValue(e.target.value)}
          placeholder="tok_alice"
          className="w-full rounded-md border bg-background px-3 py-2 text-sm outline-none ring-offset-background focus-visible:ring-2 focus-visible:ring-ring"
        />
        <button
          type="submit"
          disabled={!value.trim()}
          className="w-full rounded-md bg-primary px-3 py-2 text-sm font-medium text-primary-foreground disabled:opacity-50"
        >
          Connect
        </button>
      </form>
    </div>
  );
}
