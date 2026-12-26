// 시군구 통합 지표의 정의 (데이터 없음 — 서버·브라우저 공용). 값은 lib/region.ts가 빌드 때 채운다.
import { compact, int, pct } from "./format";

export type GroupKey = "people" | "move" | "home" | "school" | "care" | "work";
export const GROUPS: { key: GroupKey; name: string; slug: string }[] = [
  { key: "people", name: "인구", slug: "dongne" },
  { key: "move", name: "이사", slug: "move" },
  { key: "home", name: "집", slug: "housing" },
  { key: "school", name: "학교", slug: "school" },
  { key: "care", name: "의료·돌봄", slug: "care" },
  { key: "work", name: "일자리·상권", slug: "commerce" },
];

type Show = "int" | "pctS" | "pct" | "price" | "burden" | "ratio" | "per1k" | "students" | "x" | "beds" | "docs" | "yrS" | "idx";
export interface Indicator {
  key: string;
  group: GroupKey;
  label: string;
  /** 문장 속 이름 (특징 문장·비교표 설명) */
  long: string;
  show: Show;
  unit: string; // CSV 단위
  def: string; // 정의 (데이터 사전)
}

export const INDICATORS: Indicator[] = [
  { key: "pop", group: "people", label: "인구", long: "인구", show: "int", unit: "명", def: "2025년 말 주민등록인구(내국인)" },
  { key: "ch2045", group: "people", label: "2045년까지 인구 변화", long: "2045년까지의 인구 변화율", show: "pctS", unit: "비율", def: "2025년 대비 2045년 인구 변화율, 자체 추계 중위" },
  { key: "old2025", group: "people", label: "65세 이상 비중", long: "65세 이상 비중", show: "pct", unit: "비율", def: "2025년 말 주민등록인구 중 65세 이상 비율" },
  { key: "old2045", group: "people", label: "2045년 65세 이상 비중", long: "2045년 65세 이상 비중", show: "pct", unit: "비율", def: "2045년 인구 중 65세 이상 비율, 자체 추계 중위" },
  { key: "net", group: "move", label: "순이동 (1천 명당)", long: "주민 1천 명당 순이동", show: "per1k", unit: "명/1천 명", def: "최근 12개월 전입 − 전출을 주민 1천 명당으로 환산" },
  { key: "netYouth", group: "move", label: "20~34세 순이동 (1천 명당)", long: "20~34세 순이동", show: "per1k", unit: "명/1천 명", def: "최근 12개월 20~34세 전입 − 전출을 전체 주민 1천 명당으로 환산" },
  { key: "price84", group: "home", label: "84㎡ 아파트 값", long: "전용 84㎡ 아파트 값", show: "price", unit: "만원", def: "최근 12개월 아파트 매매 실거래 ㎡당 가격의 중앙값 × 84 (거래 20건 미만은 비움)" },
  { key: "burden", group: "home", label: "주택구입 부담률", long: "주택구입 부담률", show: "burden", unit: "%", def: "시도 평균 가구소득으로 84㎡ 아파트를 LTV 50%·30년 상환으로 살 때 월소득 대비 상환액" },
  { key: "jeonse", group: "home", label: "전세가율", long: "전세가율", show: "burden", unit: "%", def: "아파트 매매가격 대비 전세 보증금 비율" },
  { key: "stu2035", group: "school", label: "2035년까지 초등학생 변화", long: "2035년까지의 초등학생 변화율", show: "pctS", unit: "비율", def: "2026년 대비 2035년 초등학생 수 변화율, 자체 추계 중위" },
  { key: "classSize", group: "school", label: "초등 학급당 학생", long: "초등학교 학급당 학생 수", show: "students", unit: "명", def: "2026년 초등학교 학급당 학생 수" },
  { key: "old75x", group: "care", label: "2045년 75세 이상 (지금의)", long: "75세 이상 인구의 증가 배율", show: "x", unit: "배", def: "2045년 75세 이상 인구 ÷ 2025년, 자체 추계 중위" },
  { key: "beds", group: "care", label: "요양 정원 (75세+ 100명당)", long: "75세 이상 100명당 요양시설 정원", show: "beds", unit: "명", def: "2025년 노인요양시설 등 입소 정원 ÷ 75세 이상 인구 × 100" },
  { key: "docs", group: "care", label: "의사 (1천 명당)", long: "주민 1천 명당 의사 수", show: "docs", unit: "명", def: "의료기관 종사 의사 수 ÷ 인구 × 1,000 (큰 병원이 있는 시군구가 높음)" },
  { key: "jobs", group: "work", label: "일자리 증감 (연평균)", long: "일자리 연평균 증감률", show: "yrS", unit: "%/년", def: "전 산업 사업체 종사자 수의 연평균 증감률, 2020→2024년" },
  { key: "vitality", group: "work", label: "상권 활력 지수", long: "상권 활력 지수", show: "idx", unit: "점", def: "소매·음식숙박업 사업체·종사자·순진입률과 소비인구·청년 이동의 합성 지수 (50 = 평균)" },
];
export const IND = Object.fromEntries(INDICATORS.map((d) => [d.key, d])) as Record<string, Indicator>;

/** 만원 → "3억 2,000만" 대신 짧게 "3.2억" */
export const eok = (man: number) => (Math.abs(man) >= 10000 ? `${(man / 10000).toFixed(1).replace(/\.0$/, "")}억` : `${int(man)}만`);

export function show(key: string, v: number | null | undefined): string {
  if (v == null || !isFinite(v)) return "자료 없음";
  switch (IND[key].show) {
    case "int": return `${v >= 1e6 ? compact(v) : int(v)}명`;
    case "pctS": return pct(v, 0, true);
    case "pct": return pct(v, 0);
    case "price": return `${eok(v)}원`;
    case "burden": return `${v.toFixed(1)}%`;
    case "ratio": return pct(v, 0);
    case "per1k": return `${v > 0 ? "+" : ""}${v.toFixed(1)}명`;
    case "students": return `${v.toFixed(1)}명`;
    case "x": return `${v.toFixed(1)}배`;
    case "beds": return `${v.toFixed(1)}명`;
    case "docs": return `${v.toFixed(1)}명`;
    case "yrS": return `${v > 0 ? "+" : ""}${v.toFixed(1)}%`;
    case "idx": return v.toFixed(1);
  }
}

/** 브라우저로 보내는 시군구 하나의 자료 (/region/all.json의 한 항목) */
export interface RegionData {
  id: string;
  name: string;
  sido: string;
  by: number;
  end: number;
  /** 지표별 [값, 전국 순위(높은 순), 값이 있는 시군구 수] */
  v: Record<string, [number | null, number | null, number]>;
  s: {
    pop: Record<string, number>;
    old: Record<string, number>;
    students: Record<string, number>;
    entrants: Record<string, number>;
    old75: Record<string, number>;
    bedsPer100: Record<string, number>;
    price84: Record<string, number>;
  };
  lastSchool: number;
}
/** 연도별 값을 뺀 요약 */
export type RegionSummary = Pick<RegionData, "id" | "name" | "v">;
