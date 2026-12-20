// OECD 국제 비교 (src/data/intl.json) 공용 도구 — 허브 페이지(/oecd/)와 주제별 페이지가 함께 쓴다.
import data from "../data/intl.json";

export interface Indicator {
  key: string;
  label: string;
  unit: string;
  fmt: "pct" | "pct1" | "dec1" | "dec2" | "int" | "man";
  pages: string[];
  desc: string;
  source: string;
  kor: number;
  year: number;
  refYear: number;
  rank: number;
  n: number;
  mean: number;
  median: number;
  max: string;
  min: string;
  values: Record<string, [number, number]>;
  series: Record<string, Record<string, number>>;
  hist: Record<string, { rank: number; n: number; mean: number }>;
  trendOnly?: undefined;
}

/** 나라 사이 같은 해 수준 비교가 맞지 않는 지표(연간 노동시간): 순위 없이 한국 추세만 */
export interface TrendIndicator {
  key: string;
  label: string;
  unit: string;
  fmt: Indicator["fmt"];
  pages: string[];
  desc: string;
  source: string;
  trendOnly: true;
  /** 순위를 매기지 않는 까닭 (출처의 안내) */
  caveat: string;
  kor: number;
  year: number;
  first: [number, number];
  series: { KOR: Record<string, number> };
}

export type AnyIndicator = Indicator | TrendIndicator;

export const INTL = data as unknown as {
  meta: { members: number; peers: string[]; cover: number; stale: number; stale_kept: string[]; sources: string[] };
  names: Record<string, string>;
  headline: { n: number; trend: string[]; top: string[]; bottom: string[] };
  indicators: AnyIndicator[];
};

/** 순위를 매기는 지표만 (순위·평균·한눈에 그림·맨 앞/맨 뒤는 이것만 쓴다) */
export const RANKED: Indicator[] = INTL.indicators.filter((d): d is Indicator => !d.trendOnly);
/** 한국 추세만 보는 지표 */
export const TRENDS: TrendIndicator[] = INTL.indicators.filter((d): d is TrendIndicator => !!d.trendOnly);
export const IND: Record<string, Indicator> = Object.fromEntries(RANKED.map((d) => [d.key, d]));
export const TREND: Record<string, TrendIndicator> = Object.fromEntries(TRENDS.map((d) => [d.key, d]));
export const ANY: Record<string, AnyIndicator> = Object.fromEntries(INTL.indicators.map((d) => [d.key, d]));
export const cname = (iso: string) => INTL.names[iso] ?? iso;
export const forPage = (slug: string) => INTL.indicators.filter((d) => d.pages.includes(slug));

/** 추세 지표의 처음→마지막 변화 ("2008년 2,228시간 → 2025년 1,833시간, 395시간(18%) 줄어듦") */
export function trendChange(d: TrendIndicator) {
  const [y0, v0] = d.first;
  const diff = d.kor - v0;
  const rel = diff / v0;
  const dir = diff < 0 ? "줄어듦" : "늘어남";
  return {
    from: y0, to: d.year, v0, v1: d.kor, diff, rel,
    text: `${y0}년 ${fmtVal(d, v0)} → ${d.year}년 ${fmtVal(d, d.kor)}`,
    delta: `${fmtVal(d, Math.abs(diff))}(${nf(0).format(Math.abs(rel) * 100)}%) ${dir}`,
  };
}

const nf = (d: number) => new Intl.NumberFormat("ko-KR", { minimumFractionDigits: d, maximumFractionDigits: d });

/** 값 + 단위 ("17.9회", "37.7%", "6.1만 달러") */
export function fmtVal(d: Pick<Indicator, "fmt" | "unit">, v: number | null | undefined, withUnit = true): string {
  if (v == null || !isFinite(v)) return "–";
  const u = withUnit && d.unit ? d.unit : "";
  switch (d.fmt) {
    case "pct":
      return nf(0).format(v * 100) + "%";
    case "pct1":
      return nf(1).format(v * 100) + "%";
    case "dec1":
      return nf(1).format(v) + u;
    case "dec2":
      return nf(2).format(v) + u;
    case "man":
      return nf(1).format(v / 1e4) + "만" + (u ? " " + u : "");
    default:
      return nf(0).format(v) + u;
  }
}

/** 한국이 몇 배·몇 % 차이인지: OECD 평균 대비 */
export function vsMean(d: Indicator): string {
  const r = d.kor / d.mean;
  if (r >= 1.5) return `OECD 평균의 ${nf(1).format(r)}배`;
  if (r <= 0.67) return `OECD 평균의 ${nf(0).format(r * 100)}%`;
  const diff = d.kor - d.mean;
  const pp = d.fmt === "pct" || d.fmt === "pct1";
  const s = diff > 0 ? "높음" : "낮음";
  return pp ? `OECD 평균보다 ${nf(1).format(Math.abs(diff) * 100)}%p ${s}` : `OECD 평균보다 ${fmtVal(d, Math.abs(diff))} ${s}`;
}

/** 순위 문구: 가운데보다 위면 "높은 순", 아래면 "낮은 순"으로 센다 */
export function rankInfo(d: Pick<Indicator, "rank" | "n">) {
  const fromLow = d.n - d.rank + 1;
  if (d.rank === 1) return { side: "high" as const, place: 1, short: "가장 높음", text: `${d.n}개국 중 가장 높음` };
  if (fromLow === 1) return { side: "low" as const, place: 1, short: "가장 낮음", text: `${d.n}개국 중 가장 낮음` };
  if (d.rank <= fromLow) return { side: "high" as const, place: d.rank, short: `높은 순 ${d.rank}위`, text: `${d.n}개국 중 높은 순 ${d.rank}위` };
  return { side: "low" as const, place: fromLow, short: `낮은 순 ${fromLow}위`, text: `${d.n}개국 중 낮은 순 ${fromLow}위` };
}

/** 순위 변화: 회원국 대부분이 값을 낸 첫해와 마지막 해 */
export function rankChange(d: Indicator) {
  const ys = Object.keys(d.hist).map(Number).sort((a, b) => a - b);
  if (ys.length < 2) return null;
  const a = ys[0], b = ys[ys.length - 1];
  return { from: a, to: b, rankFrom: d.hist[a].rank, rankTo: d.hist[b].rank, nFrom: d.hist[a].n, nTo: d.hist[b].n };
}

/** 한 페이지의 지표 중 한국이 가장 끝에 가까운 것 (제목에 쓴다) */
export function mostExtreme(list: Indicator[]) {
  return [...list].sort((a, b) => rankInfo(a).place - rankInfo(b).place)[0];
}

/** 그림 아래 표·CSV: 나라 × 지표 */
export function intlTable(list: Indicator[]) {
  const isos = Object.keys(INTL.names).sort((a, b) => (a === "KOR" ? -1 : b === "KOR" ? 1 : cname(a).localeCompare(cname(b), "ko")));
  return {
    headers: ["나라", ...list.map((d) => `${d.label}${d.unit ? ` (${d.unit})` : ""}`)],
    rows: [
      ...isos.map((i) => [cname(i), ...list.map((d) => (d.values[i] ? `${fmtVal(d, d.values[i][0], false)}${d.values[i][1] !== d.refYear ? ` (${d.values[i][1]})` : ""}` : "–"))]),
      ["OECD 평균(단순)", ...list.map((d) => fmtVal(d, d.mean, false))],
    ],
  };
}

/** 괄호 설명을 뗀 짧은 이름 ("실제 은퇴 나이 (남성)" → "실제 은퇴 나이") */
export const shortLabel = (d: Pick<Indicator, "label">) => d.label.replace(/\s*\(.*\)$/, "");

/** 받침에 따라 은/는, 이/가 */
export function josa(word: string, pair: "은는" | "이가" = "은는") {
  const c = word.replace(/\s*\(.*\)$/, "").at(-1)!.charCodeAt(0);
  const batchim = c >= 0xac00 && c <= 0xd7a3 && (c - 0xac00) % 28 !== 0;
  return pair === "은는" ? (batchim ? "은" : "는") : batchim ? "이" : "가";
}

/** 지표 묶음의 기본 설명: "한국은 A에서 가장 높고, B는 낮은 순 2위입니다." 식으로 끝에 가까운 것부터 */
export function groupSummary(list: Indicator[]) {
  const parts = [...list].sort((a, b) => rankInfo(a).place - rankInfo(b).place).map((d) => `${shortLabel(d)} ${rankInfo(d).short}`);
  return `한국은 ${parts.join(", ")}입니다.`;
}
