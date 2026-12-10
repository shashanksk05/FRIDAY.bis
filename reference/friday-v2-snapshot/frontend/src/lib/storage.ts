// Small wrappers around localStorage (it can be unavailable, e.g. in private windows).

export function load<T>(key: string, fallback: T): T {
  try {
    const v = localStorage.getItem('friday.' + key);
    return v === null ? fallback : (JSON.parse(v) as T);
  } catch {
    return fallback;
  }
}

export function save(key: string, value: unknown): void {
  try {
    localStorage.setItem('friday.' + key, JSON.stringify(value));
  } catch {
    /* storage unavailable */
  }
}

export function newId(): string {
  const bytes = new Uint8Array(16);
  crypto.getRandomValues(bytes);
  return Array.from(bytes, (b) => b.toString(16).padStart(2, '0')).join('');
}

/** A random id for this browser: chat history is stored under it (there is no login). */
export function clientId(): string {
  let id = load<string>('client', '');
  if (!/^[a-f0-9]{32}$/.test(id)) {
    id = newId();
    save('client', id);
  }
  return id;
}
