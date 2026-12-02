import type { APIRoute } from 'astro';
import { getAthletes, getClubs, getMeets } from '../lib/data';

export const GET: APIRoute = () => {
  const meets = getMeets().map((m) => ({
    t: 'gara',
    id: m.id,
    n: m.name,
    sub: [m.city, m.dateStart, m.ambito === 'vasca' ? 'Vasca' : 'Acque libere'].filter(Boolean).join(' · '),
    url: `/gara/${m.id}`,
  }));

  const clubs = getClubs().map((c) => ({
    t: 'societa',
    id: c.id,
    n: c.name,
    sub: `${c.athleteCount} atleti`,
    url: `/societa/${c.id}`,
  }));

  const allAthletes = getAthletes();
  const renderedAthletes =
    process.env.FULL_BUILD === '1'
      ? allAthletes.slice(0, 3500)
      : allAthletes.filter((a) => a.hasDetailedCard || a.resultCount >= 4).slice(0, 1850);

  const athletes = renderedAthletes.map((a) => ({
      t: 'atleta',
      id: a.id,
      n: a.name,
      sub: [a.currentCategory, a.clubName].filter(Boolean).join(' · '),
      url: `/atleta/${a.id}`,
    }));

  return new Response(JSON.stringify({ meets, clubs, athletes }), {
    headers: { 'Content-Type': 'application/json; charset=utf-8' },
  });
};
