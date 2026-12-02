import type { APIRoute } from 'astro';
import { getAthletes, getClubs, getMeets, getRankings, getSeasons } from '../lib/data';

export const GET: APIRoute = () => {
  const base = 'https://www.nuotomaster.it';
  const urls = [
    '/',
    '/calendario',
    '/classifiche',
    '/archivio',
    '/glossario',
    '/confronta',
    '/calcolatore',
    '/dati',
    '/classifiche/supermaster',
    '/classifiche/ironmaster',
    '/classifiche/extra',
    '/classifiche/individuali',
    '/classifiche/societa',
    '/classifiche/acque-libere',
    ...getSeasons().map((s) => `/archivio/${s.id}`),
    ...getMeets().flatMap((m) => [`/gara/${m.id}`, `/gara/${m.id}/documenti`]),
    ...getRankings().map((r) => `/classifiche/${r.type}/${r.id}`),
    ...getClubs().map((c) => `/societa/${c.id}`),
    ...(process.env.FULL_BUILD === '1'
      ? getAthletes()
      : getAthletes().filter((a) => a.hasDetailedCard || a.resultCount >= 4).slice(0, 1850)
    ).map((a) => `/atleta/${a.id}`),
  ];

  const xml = [
    '<?xml version="1.0" encoding="UTF-8"?>',
    '<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">',
    ...urls.map((u) => `  <url><loc>${base}${u}</loc></url>`),
    '</urlset>',
  ].join('\n');

  return new Response(xml, {
    headers: { 'Content-Type': 'application/xml; charset=utf-8' },
  });
};
