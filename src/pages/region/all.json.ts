// 시군구 229곳의 통합 자료 한 묶음 (지표 + 연도별 값). 홈·동네 비교·인생 연표가 읽는다.
// 지역마다 파일을 나누지 않는 이유: 요청 주소만으로 사는 곳이 드러나지 않게 하려는 것이다.
import type { APIRoute } from "astro";
import { REGIONS, regionData } from "../../lib/region";

export const GET: APIRoute = () =>
  new Response(JSON.stringify(Object.fromEntries(REGIONS.map((r) => [r.id, regionData(r)]))), { headers: { "Content-Type": "application/json" } });
