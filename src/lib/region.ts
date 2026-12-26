// 시군구 통합 자료 (빌드 전용): 주제별 JSON을 시군구 하나로 묶고, 전국 순위·특징 문장·비슷한 동네를 계산한다.
// 동네 리포트·동네 비교·홈·/region/*.json·CSV가 모두 이 값을 쓴다.
import dongne from "../data/dongne.json";
import school from "../data/school.json";
import care from "../data/care.json";
import commerce from "../data/commerce.json";
import housingSgg from "../data/housing_sgg.json";
import move from "../data/move.json";
import { INDICATORS, show, type RegionData } from "./indicators";

const D = dongne as any, SC = school as any, CA = care as any, CO = commerce as any, HS = housingSgg as any, MV = move as any;
export const BY: number = D.meta.baseYear;
export const END: number = D.meta.end;
export const N: number = D.regions.length;
export const SCHOOL_LAST: number = SC.meta.lastActual;

const schoolByKey = Object.fromEntries((SC.regions as any[]).map((r) => [r.key, r]));
const careById = Object.fromEntries((CA.regions as any[]).filter((r) => r.level === "sgg").map((r) => [r.id, r]));
const comById = Object.fromEntries((CO.regions as any[]).map((r) => [r.id, r]));

export interface Region {
  id: string;
  name: string;
  sido: string;
  sidoCode: string;
  full: string;
  dn: any; // dongne
  sc: any | null; // school (세종은 시도 단위 자료를 쓴다)
  ca: any;
  co: any;
  hs: any;
  hy: { years: number[]; price84: (number | null)[]; burden: (number | null)[]; jeonse: (number | null)[] };
  mv: any;
  v: Record<string, number | null>;
  /** 농어촌 기본소득 시범 군: 발표 뒤 전입이 몰려 최근 1년 이사 지표가 평소와 다르다 */
  pilot: boolean;
}

const PILOT = new Set<string>([...MV.basicIncome.bi1, ...MV.basicIncome.bi1b, ...MV.basicIncome.bi2]);
const num = (x: any): number | null => (x == null || !isFinite(+x) ? null : +x);

export const REGIONS: Region[] = (D.regions as any[]).map((r) => {
  const sc = schoolByKey[r.key] ?? schoolByKey[r.sidoCode === "36" ? "36" : ""] ?? null;
  const ca = careById[r.id], co = comById[r.id], hs = HS.regions[r.id] ?? {}, mv = MV.regions[r.id];
  return {
    id: r.id, name: r.name, sido: r.sido, sidoCode: r.sidoCode,
    full: r.sido === "세종" ? "세종시" : `${r.sido} ${r.name}`,
    dn: r, sc, ca, co, hs, mv, pilot: PILOT.has(r.id),
    hy: { years: [...HS.yearly.years, HS.yearly.years.at(-1) + 1], price84: HS.yearly.price84[r.id] ?? [], burden: HS.yearly.burden[r.id] ?? [], jeonse: HS.yearly.jeonseRatio[r.id] ?? [] },
    v: {
      pop: num(r.m.pop2025),
      ch2045: num(r.m.ch2045),
      old2025: num(r.m.oldShare2025),
      old2045: num(r.m.oldShare2045),
      net: num(mv?.rate),
      netYouth: num(mv?.youthRate),
      price84: num(hs.price84),
      burden: num(hs.burden),
      jeonse: num(hs.jeonseRatio),
      stu2035: num(sc?.summary.change2035),
      classSize: num(sc?.classSize),
      old75x: ca ? ca.old75["2045"] / ca.old75[String(CA.meta.baseYear)] : null,
      beds: num(ca?.bedsPer100),
      docs: num(ca?.docsPer1000),
      jobs: num(r.m.empGrowth),
      vitality: num(co?.index),
    },
  };
});
export const regionById = Object.fromEntries(REGIONS.map((r) => [r.id, r])) as Record<string, Region>;

// ---- 전국 분포: 순위(높은 순, 같은 값은 같은 순위)와 중앙값
const sorted = Object.fromEntries(
  INDICATORS.map((d) => [d.key, REGIONS.map((r) => r.v[d.key]).filter((x): x is number => x != null).sort((a, b) => b - a)]),
) as Record<string, number[]>;
export const median = Object.fromEntries(
  Object.entries(sorted).map(([k, a]) => [k, a.length % 2 ? a[(a.length - 1) / 2] : (a[a.length / 2 - 1] + a[a.length / 2]) / 2]),
) as Record<string, number>;
export function rankOf(key: string, v: number | null): { rank: number; n: number; pos: number } | null {
  if (v == null) return null;
  const a = sorted[key];
  const rank = a.findIndex((x) => x <= v) + 1;
  // pos: 0(가장 낮음) ~ 1(가장 높음)
  return { rank, n: a.length, pos: a.length > 1 ? 1 - (rank - 1) / (a.length - 1) : 0.5 };
}

// ---- 특징: 전국 분포의 양 끝(상·하위 15%)에 있는 지표를 분야마다 하나씩, 가장 치우친 것부터
export interface Trait { key: string; text: string; high: boolean; rank: number; pos: number }
export function traits(r: Region, max = 3): Trait[] {
  const cand = INDICATORS.filter((d) => d.key !== "pop")
    .map((d) => ({ d, k: rankOf(d.key, r.v[d.key]) }))
    .filter((x) => x.k && (x.k.pos >= 0.85 || x.k.pos <= 0.15))
    .sort((a, b) => Math.abs(b.k!.pos - 0.5) - Math.abs(a.k!.pos - 0.5));
  const seen = new Set<string>();
  const out: Trait[] = [];
  for (const { d, k } of cand) {
    if (seen.has(d.group) || out.length >= max) continue;
    seen.add(d.group);
    const high = k!.pos >= 0.5;
    const nth = high ? k!.rank : k!.n - k!.rank + 1;
    out.push({
      key: d.key, high, rank: k!.rank, pos: k!.pos,
      text: `${josaI(d.long)} ${josaRo(show(d.key, r.v[d.key]))} 전국에서 ${nth === 1 ? "가장" : `${nth}번째로`} ${high ? "높습니다" : "낮습니다"}. 가운데 시군구는 ${show(d.key, median[d.key])}입니다.`,
    });
  }
  return out;
}
/** 읽는 소리에 맞춰 로/으로. 숫자·%도 읽는 대로 (3·6·0은 '으로', ㄹ 받침인 1·7·8은 '로') */
export function josaRo(w: string) {
  const ch = w.at(-1)!;
  if (/[036]/.test(ch)) return `${w}으로`;
  const c = ch.charCodeAt(0), t = c >= 0xac00 && c <= 0xd7a3 ? (c - 0xac00) % 28 : 0;
  return t && t !== 8 ? `${w}으로` : `${w}로`;
}
/** 받침에 맞춰 이/가 */
export function josaI(w: string) {
  const c = w.charCodeAt(w.length - 1);
  return c >= 0xac00 && c <= 0xd7a3 && (c - 0xac00) % 28 ? `${w}이` : `${w}가`;
}

// ---- 비슷한 동네: 인구 규모·고령화·인구 전망·집값·청년 이동을 표준화한 거리
const FEATS: [string, (v: Record<string, number | null>) => number | null][] = [
  ["pop", (v) => (v.pop ? Math.log(v.pop) : null)],
  ["old2025", (v) => v.old2025],
  ["ch2045", (v) => v.ch2045],
  ["price84", (v) => (v.price84 ? Math.log(v.price84) : null)],
  ["netYouth", (v) => v.netYouth],
];
export const SIMILAR_BASIS = "인구 규모, 65세 이상 비중, 2045년까지 인구 변화, 84㎡ 아파트 값, 20~34세 순이동";
const stats = FEATS.map(([, f]) => {
  const xs = REGIONS.map((r) => f(r.v)).filter((x): x is number => x != null);
  const mu = xs.reduce((a, b) => a + b, 0) / xs.length;
  return { mu, sd: Math.sqrt(xs.reduce((a, b) => a + (b - mu) ** 2, 0) / xs.length) || 1 };
});
const zs = Object.fromEntries(REGIONS.map((r) => [r.id, FEATS.map(([, f], i) => { const x = f(r.v); return x == null ? null : (x - stats[i].mu) / stats[i].sd; })]));
export function similar(r: Region, n = 4): Region[] {
  const a = zs[r.id];
  return REGIONS.filter((x) => x.id !== r.id)
    .map((x) => {
      let s = 0, c = 0;
      zs[x.id].forEach((z, i) => { if (z != null && a[i] != null) { s += (z - a[i]!) ** 2; c++; } });
      return { x, d: c >= 4 ? Math.sqrt(s / c) : Infinity };
    })
    .sort((p, q) => p.d - q.d)
    .slice(0, n)
    .map((p) => p.x);
}

/** 초등학생: 실측 + 중위 추계 */
export const students = (r: Region): Record<string, number> => (r.sc ? { ...r.sc.actual, ...r.sc.proj.mid } : {});

const r4 = (v: number) => Math.round(v * 1e4) / 1e4;
export function regionData(r: Region): RegionData {
  const S = r.dn.series;
  const pick = (s: string, k: string, f: (n: number) => number = (n) => n) => Object.fromEntries(Object.entries(S[s]).map(([y, o]: any) => [y, f(o[k])]));
  return {
    id: r.id, name: r.sido === "세종" ? r.full : r.name, sido: r.sido, by: BY, end: END, lastSchool: SCHOOL_LAST,
    v: Object.fromEntries(INDICATORS.map((d) => { const k = rankOf(d.key, r.v[d.key]); return [d.key, [r.v[d.key] == null ? null : r4(r.v[d.key]!), k?.rank ?? null, k?.n ?? sorted[d.key].length]]; })),
    s: {
      pop: pick("mid", "total"), old: pick("mid", "oldShare", r4),
      students: students(r), entrants: r.sc?.entrants ?? {},
      old75: r.ca?.old75 ?? {}, bedsPer100: r.ca?.bedsPer100ByYear ?? {},
      price84: Object.fromEntries(r.hy.years.map((y, i) => [y, r.hy.price84[i]]).filter(([, x]) => x != null)) as Record<string, number>,
    },
  };
}
