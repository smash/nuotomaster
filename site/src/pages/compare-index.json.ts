import type { APIRoute } from 'astro';
import { getAthletes } from '../lib/data';

export const GET: APIRoute = () => {
  // Include athletes with personal bests (no FIN codes!)
  const list = getAthletes()
    .filter((a) => Object.keys(a.personalBests).length > 0)
    .slice(0, 3500)
    .map((a) => ({
      id: a.id,
      name: a.name,
      cat: a.currentCategory,
      club: a.clubName,
      pbs: Object.values(a.personalBests).map((pb) => ({
        ev: pb.eventCode,
        pool: pb.poolLength,
        cs: pb.timeCs,
        pts: pb.points,
        yr: pb.season,
      })),
    }));

  return new Response(JSON.stringify(list), {
    headers: { 'Content-Type': 'application/json; charset=utf-8' },
  });
};
