// 시군구 통합 지표 (한 줄 = 시군구 하나)
import type { APIRoute } from "astro";
import { INDICATORS } from "../../lib/indicators";
import { REGIONS } from "../../lib/region";
import { csvResponse } from "../../lib/csv";
export const GET: APIRoute = () =>
  csvResponse([
    ["code", "sido", "name", ...INDICATORS.map((d) => d.key)],
    ...REGIONS.map((r) => [r.id, r.sido, r.name, ...INDICATORS.map((d) => (r.v[d.key] == null ? "" : Math.round(r.v[d.key]! * 1e4) / 1e4))]),
  ]);
