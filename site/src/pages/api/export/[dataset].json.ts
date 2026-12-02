import type { APIRoute } from 'astro';
import { getClubs, getMeets, getRankings, getDocuments, getGlossary } from '../../../lib/data';

const DATASETS: Record<string, () => unknown> = {
  meets: getMeets,
  clubs: () => getClubs().map(({ athleteIds, ...rest }) => rest),
  rankings: getRankings,
  documents: getDocuments,
  glossary: getGlossary,
};

export function getStaticPaths() {
  return Object.keys(DATASETS).map((dataset) => ({ params: { dataset } }));
}

export const GET: APIRoute = ({ params }) => {
  const fn = DATASETS[params.dataset || ''];
  if (!fn) return new Response('Not found', { status: 404 });
  return new Response(JSON.stringify(fn(), null, 2), {
    headers: { 'Content-Type': 'application/json; charset=utf-8' },
  });
};
