// 내 정보 설정 창의 '사는 곳' 후보: [시군구 코드, 이름, 시도, 다른 이름들] (빌드 때 정적 파일로 생성)
// 다른 이름: 지도에선 시로 합친 일반구(분당구·일산동구…)와 2026년 인천 행정체제 개편으로 생긴 구
import type { APIRoute } from "astro";
import dongne from "../data/dongne.json";
import lawd from "../../etl/molit/lawd.json";

const RENAMED: Record<string, string[]> = { "28110": ["영종구", "제물포구"], "28140": ["제물포구"], "28260": ["서해구", "검단구"] };

export const GET: APIRoute = () => {
  const regs = (dongne as any).regions as any[];
  const name = Object.fromEntries(regs.map((r) => [r.id, r.name as string]));
  const alias: Record<string, string[]> = structuredClone(RENAMED);
  for (const c of (lawd as any).codes as { code: string; name: string }[]) {
    const p = c.code.slice(0, 4) + "0";
    if (!name[c.code] && name[p] && c.name.startsWith(name[p]) && c.name.length > name[p].length) (alias[p] ??= []).push(c.name.slice(name[p].length));
  }
  const list = regs
    .map((r) => (alias[r.id] ? [r.id, r.name, r.sido, alias[r.id]] : [r.id, r.name, r.sido]))
    .sort((a: any[], b: any[]) => (a[2] + a[1]).localeCompare(b[2] + b[1], "ko"));
  return new Response(JSON.stringify(list), { headers: { "Content-Type": "application/json" } });
};
