// 시군구 통합 자료 읽기 (같은 페이지에서 한 번만 받는다).
// 사는 곳은 이 브라우저에만 두기로 했으므로, 지역 코드가 들어간 주소를 요청하지 않고 전국 묶음을 받아 여기서 고른다.
import type { RegionData, RegionSummary } from "./indicators";
const cache = new Map<string, Promise<Record<string, any> | null>>();
function bundle(name: string) {
  let p = cache.get(name);
  if (!p) {
    p = fetch(`${import.meta.env.BASE_URL}region/${name}.json`)
      .then((r) => (r.ok ? r.json() : null))
      .catch(() => null)
      .then((d) => { if (!d) cache.delete(name); return d; });
    cache.set(name, p);
  }
  return p;
}
const pick = async (name: string, id: string) => { const d = await bundle(name); return d && Object.hasOwn(d, id) ? d[id] : null; };
/** 지표와 연도별 값 (홈·비교·연표) */
export const fetchRegion = (id: string): Promise<RegionData | null> => pick("all", id);
/** 지표 값·순위만 (주제 페이지) */
export const fetchSummary = (id: string): Promise<RegionSummary | null> => pick("summary", id);
