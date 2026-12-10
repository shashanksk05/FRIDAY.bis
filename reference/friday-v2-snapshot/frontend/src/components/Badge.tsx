import type { Badge as BadgeT, GraphStandard } from '../types';

/** "Is the ISI mark compulsory for this product?" at a glance. The full reason is in the tooltip. */
export function Badge({ badge, small }: { badge: BadgeT; small?: boolean }) {
  return (
    <span className={`badge ${badge.level}${small ? ' sm' : ''}`} title={badge.detail}>
      {badge.label}
    </span>
  );
}

export function BadgeRow({ standards }: { standards: GraphStandard[] }) {
  const withBadge = standards.filter((s) => s.badge);
  if (!withBadge.length) return null;
  return (
    <div className="badges">
      {withBadge.map((s) => (
        <span key={s.id}><b>{s.id}</b><Badge badge={s.badge!} /></span>
      ))}
    </div>
  );
}
