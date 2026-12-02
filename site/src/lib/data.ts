import fs from 'node:fs';
import path from 'node:path';

const DATA_ROOT = path.resolve(process.cwd(), '../data');

const cache = new Map<string, any>();

function readJson<T>(relPath: string): T {
  if (cache.has(relPath)) return cache.get(relPath) as T;
  const full = path.join(DATA_ROOT, relPath);
  const parsed = JSON.parse(fs.readFileSync(full, 'utf-8')) as T;
  cache.set(relPath, parsed);
  return parsed;
}

export interface MetaData {
  generatedAt: string;
  snapshotDate: string;
  counts: {
    athletes: number;
    athletesDetailed: number;
    clubs: number;
    meets: number;
    results: number;
    rankings: number;
    documents: number;
    seasons: number;
  };
}

export interface PersonalBest {
  ambito: 'vasca' | 'acque-libere';
  eventCode: string;
  poolLength: number | null;
  timeCs: number;
  timeRaw: string;
  points: number | null;
  season: string;
  date: string | null;
  city: string | null;
  meetId: string | null;
}

export interface Athlete {
  id: string;
  name: string;
  birthYear: number | null;
  gender: 'M' | 'F' | null;
  categoriesBySeason: Record<string, string>;
  currentCategory: string | null;
  clubId: string | null;
  clubName: string | null;
  ambiti: ('vasca' | 'acque-libere')[];
  seasons: string[];
  personalBests: Record<string, PersonalBest>;
  rankingPositions: {
    rankingId: string;
    title: string;
    rank: number;
    points: number | null;
    season: string;
  }[];
  hasDetailedCard: boolean;
  resultCount: number;
  source: string;
  updatedAt: string;
}

export interface Club {
  id: string;
  name: string;
  aliases: string[];
  finCode: string | null;
  fondoCode: string | null;
  ambiti: ('vasca' | 'acque-libere')[];
  seasons: string[];
  athleteIds: string[];
  athleteCount: number;
  medals: { gold: number; silver: number; bronze: number };
  rankingPositions: {
    rankingId: string;
    title: string;
    rank: number;
    points: number | null;
    season: string;
  }[];
  source: string;
  updatedAt: string;
}

export interface Meet {
  id: string;
  code: string;
  ambito: 'vasca' | 'acque-libere';
  season: string;
  name: string;
  city: string | null;
  region: string | null;
  dateStart: string | null;
  dateEnd: string | null;
  registrationDeadline: string | null;
  registrationStatus: 'aperte' | 'in-scadenza' | 'chiuse' | 'da-verificare';
  poolLength: number | null;
  sector: string | null;
  distance: string | null;
  circuitId: string;
  programEvents: string[];
  documentIds: string[];
  hasResults: boolean;
  resultCount: number;
  source: string;
  updatedAt: string;
}

export interface SwimResult {
  id: string;
  ambito: 'vasca' | 'acque-libere';
  season: string;
  meetId: string | null;
  meetName: string;
  date: string | null;
  city: string | null;
  athleteId: string;
  athleteName: string;
  clubId: string | null;
  clubName: string | null;
  eventCode: string;
  poolLength: number | null;
  category: string | null;
  gender: 'M' | 'F' | null;
  rank: number | null;
  timeRaw: string;
  timeCs: number | null;
  points: number | null;
  status: string;
  source: string;
  updatedAt: string;
}

export interface RankingMeta {
  id: string;
  ambito: 'vasca' | 'acque-libere';
  season: string;
  type: 'supermaster' | 'ironmaster' | 'extra' | 'individuali' | 'societa' | 'acque-libere';
  code: string;
  title: string;
  description: string;
  gender: 'M' | 'F' | null;
  category: string | null;
  sector: string | null;
  isArchive: boolean;
  entryCount: number;
  source: string;
  updatedAt: string;
}

export interface RankingDetail extends RankingMeta {
  entries: any[];
}

export interface DocumentItem {
  id: string;
  ambito: 'vasca' | 'acque-libere';
  season: string | null;
  type: string;
  title: string;
  date: string | null;
  meetId: string | null;
  sourcePath: string;
  sizeBytes: number;
  source: string;
  updatedAt: string;
}

export interface SeasonItem {
  id: string;
  label: string;
  ambiti: string[];
  meetsCount: number;
  rankingsCount: number;
  documentsCount: number;
}

export interface GlossaryItem {
  code: string;
  label: string;
  category: string;
  short: string;
}

export const getMeta = () => readJson<MetaData>('meta.json');
export const getAthletes = () => readJson<Athlete[]>('athletes.json');
export const getClubs = () => readJson<Club[]>('clubs.json');
export const getMeets = () => readJson<Meet[]>('meets.json');
export const getDocuments = () => readJson<DocumentItem[]>('documents.json');
export const getRankings = () => readJson<RankingMeta[]>('rankings.json');
export const getSeasons = () => readJson<SeasonItem[]>('seasons.json');
export const getGlossary = () => readJson<GlossaryItem[]>('glossary.json');

export function getRankingDetail(id: string): RankingDetail | null {
  const full = path.join(DATA_ROOT, 'rankings', `${id}.json`);
  if (!fs.existsSync(full)) return null;
  return JSON.parse(fs.readFileSync(full, 'utf-8')) as RankingDetail;
}

export function getMeetResults(meetId: string): SwimResult[] {
  const full = path.join(DATA_ROOT, 'results', 'by-meet', `${meetId}.json`);
  if (!fs.existsSync(full)) return [];
  return JSON.parse(fs.readFileSync(full, 'utf-8')) as SwimResult[];
}

export function getAthleteResults(athleteId: string): SwimResult[] {
  const full = path.join(DATA_ROOT, 'results', 'by-athlete', `${athleteId}.json`);
  if (!fs.existsSync(full)) return [];
  return JSON.parse(fs.readFileSync(full, 'utf-8')) as SwimResult[];
}

export function formatCs(cs: number | null | undefined): string {
  if (cs == null || Number.isNaN(cs)) return '—';
  const totalSec = Math.floor(cs / 100);
  const remCs = cs % 100;
  const totalMin = Math.floor(totalSec / 60);
  const remSec = totalSec % 60;
  const hours = Math.floor(totalMin / 60);
  const remMin = totalMin % 60;
  const pad = (n: number) => String(n).padStart(2, '0');
  if (hours > 0) return `${hours}:${pad(remMin)}'${pad(remSec)}.${pad(remCs)}`;
  if (remMin > 0) return `${remMin}'${pad(remSec)}.${pad(remCs)}`;
  return `${pad(remSec)}.${pad(remCs)}`;
}

export function formatDateIt(iso: string | null | undefined): string {
  if (!iso) return 'Data da definire';
  const m = /^(\d{4})-(\d{2})-(\d{2})$/.exec(iso);
  if (!m) return iso;
  const months = ['gen', 'feb', 'mar', 'apr', 'mag', 'giu', 'lug', 'ago', 'set', 'ott', 'nov', 'dic'];
  return `${parseInt(m[3], 10)} ${months[parseInt(m[2], 10) - 1]} ${m[1]}`;
}

export function formatSize(bytes: number): string {
  if (bytes >= 1024 * 1024) return `${(bytes / (1024 * 1024)).toFixed(1)} MB`;
  return `${Math.max(1, Math.round(bytes / 1024))} KB`;
}

export const RANKING_TYPE_META: Record<string, { label: string; description: string }> = {
  supermaster: {
    label: 'Circuito Supermaster',
    description: 'Somma dei migliori 5 punteggi tabellari stagionali in almeno 3 manifestazioni diverse.',
  },
  ironmaster: {
    label: 'Ironmaster',
    description: 'Premia gli atleti che completano tutte le 18 specialità individuali in una stagione.',
  },
  extra: {
    label: 'Classifiche Extra (Archivio 2023)',
    description: 'Classifiche speciali a tema (Pinna Alata, Tutto Delfo, Tutta Rana, ecc.) — dati archivio 2023.',
  },
  individuali: {
    label: 'Graduatorie Individuali per Categoria',
    description: 'Migliori tempi stagionali divisi per fascia d’età (U25, M20–M85), sesso e specialità.',
  },
  societa: {
    label: 'Classifiche Società',
    description: 'Graduatoria nazionale delle società master per stagione (2014–2026).',
  },
  'acque-libere': {
    label: 'Acque Libere per Settore',
    description: 'Classifiche nazionali Grand Prix 2026 per Sprint (MS), Mezzo Fondo (MF), Fondo (FO) e Gran Fondo (GF).',
  },
};
