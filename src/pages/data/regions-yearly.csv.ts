// 시군구 × 연도: 인구 추계 세 시나리오, 고령 비중, 초등학생
import type { APIRoute } from "astro";
import { REGIONS, BY, SCHOOL_LAST, students } from "../../lib/region";
import { csvResponse } from "../../lib/csv";
export const GET: APIRoute = () =>
  csvResponse([
    ["code", "sido", "name", "year", "pop_kind", "pop_low", "pop_mid", "pop_high", "old65_share_mid", "elem_kind", "elem_students_mid"],
    ...REGIONS.flatMap((r) => {
      const S = r.dn.series, st = students(r);
      return Object.keys(S.mid).map(Number).map((y) => [r.id, r.sido, r.name, y, y <= BY ? "실측" : "추계", S.low[y]?.total, S.mid[y].total, S.high[y]?.total, S.mid[y].oldShare, st[y] == null ? "" : y <= SCHOOL_LAST ? "실측" : "추계", st[y] == null ? "" : Math.round(st[y])]);
    }),
  ]);
