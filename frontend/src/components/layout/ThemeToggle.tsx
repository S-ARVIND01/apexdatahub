import { useEffect, useRef, useState } from 'react';
import { Moon, Sun } from 'lucide-react';

type Theme = 'light' | 'dark';
const storageKey = 'apex-theme';
const systemQuery = '(prefers-color-scheme: dark)';

function getPreference(): Theme | null {
  try {
    const stored = localStorage.getItem(storageKey);
    return stored === 'light' || stored === 'dark' ? stored : null;
  } catch {
    return null;
  }
}

export function ThemeToggle() {
  const preference = useRef<Theme | null>(getPreference());
  const animation = useRef<number | undefined>(undefined);
  const [theme, setTheme] = useState<Theme>(() =>
    document.documentElement.dataset.theme === 'dark' ? 'dark' : 'light',
  );

  useEffect(() => {
    const system = matchMedia(systemQuery);
    const apply = () => {
      const next = preference.current ?? (system.matches ? 'dark' : 'light');
      document.documentElement.dataset.theme = next;
      setTheme(next);
    };
    const syncPreference = (event: StorageEvent) => {
      if (event.key !== storageKey && event.key !== null) return;
      preference.current = getPreference();
      apply();
    };
    system.addEventListener('change', apply);
    window.addEventListener('storage', syncPreference);
    return () => {
      system.removeEventListener('change', apply);
      window.removeEventListener('storage', syncPreference);
      window.clearTimeout(animation.current);
      document.documentElement.classList.remove('theme-transition');
    };
  }, []);

  function toggle() {
    const next = theme === 'dark' ? 'light' : 'dark';
    const root = document.documentElement;
    root.classList.add('theme-transition');
    root.dataset.theme = next;
    window.clearTimeout(animation.current);
    animation.current = window.setTimeout(() => root.classList.remove('theme-transition'), 220);
    preference.current = next;
    setTheme(next);
    try { localStorage.setItem(storageKey, next); } catch { /* Theme still works for this visit. */ }
  }

  const label = theme === 'dark' ? 'Switch to light mode' : 'Switch to dark mode';

  return <button type="button" className="theme-toggle" title={label} aria-label={label} onClick={toggle}>
    {theme === 'dark' ? <Sun size={17} aria-hidden="true" /> : <Moon size={17} aria-hidden="true" />}
  </button>;
}
