// 시군구 229곳의 지표 값·순위만 (all.json에서 연도별 값을 뺀 것). 주제 페이지 아래 '우리 동네' 상자가 읽는다.
import type { APIRoute } from "astro";
import { REGIONS, regionData } from "../../lib/region";

export const GET: APIRoute = () =>
  new Response(JSON.stringify(Object.fromEntries(REGIONS.map((r) => { const { id, name, v } = regionData(r); return [r.id, { id, name, v }]; }))), { headers: { "Content-Type": "application/json" } });
