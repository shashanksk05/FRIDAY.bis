export type View = 'home' | 'chat' | 'graph' | 'documents' | 'history' | 'settings';
export const VIEWS: View[] = ['home', 'chat', 'graph', 'documents', 'history', 'settings'];

export const viewFromHash = (): View => {
  const v = location.hash.replace('#/', '') as View;
  return VIEWS.includes(v) ? v : 'home';
};

export const go = (v: View) => { location.hash = '#/' + v; };
