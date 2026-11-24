import { createContext, useContext, useState, useEffect, type ReactNode } from 'react';
import { getMe, getToken } from '../services/api';

interface AuthContextType {
  isAuthenticated: boolean;
  username: string | null;
  loading: boolean;
  logout: () => void;
  setAuthenticated: (val: boolean, username: string) => void;
}

const AuthContext = createContext<AuthContextType>({
  isAuthenticated: false,
  username: null,
  loading: true,
  logout: () => {},
  setAuthenticated: () => {},
});

export const useAuth = () => useContext(AuthContext);

export const AuthProvider = ({ children }: { children: ReactNode }) => {
  const [isAuthenticated, setIsAuthenticated] = useState(false);
  const [username, setUsername] = useState<string | null>(null);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    const token = getToken();
    if (token) {
      getMe()
        .then(data => {
          setIsAuthenticated(true);
          setUsername(data.username);
        })
        .catch(() => {
          import('../services/api').then(({ clearToken }) => clearToken());
        })
        .finally(() => setLoading(false));
    } else {
      setLoading(false);
    }
  }, []);

  const logout = () => {
    import('../services/api').then(({ clearToken }) => clearToken());
    setIsAuthenticated(false);
    setUsername(null);
  };

  const setAuthenticated = (val: boolean, uname: string) => {
    setIsAuthenticated(val);
    setUsername(uname);
  };

  return (
    <AuthContext.Provider value={{ isAuthenticated, username, loading, logout, setAuthenticated }}>
      {children}
    </AuthContext.Provider>
  );
};
