// 시군구 이름 검색 콤보박스 (상단 '내 정보', 홈, 인생 연표, 동네 비교가 함께 쓴다). 목록은 처음 쓸 때 받아 온다.
import type { Region } from "./profile";

type Reg = { id: string; name: string; sido: string; key: string; alias: string[]; via?: string };
const norm = (s: string) => s.replace(/\s+/g, "");
const labelOf = (r: { sido: string; name: string }) => (r.name.startsWith(r.sido) ? r.name : `${r.sido} ${r.name}`);

let regions: Reg[] = [];
let loading: Promise<void> | null = null;
export const loadRegions = () =>
  (loading ??= fetch(`${import.meta.env.BASE_URL}regions.json`)
    .then((r) => r.json())
    .then((list: [string, string, string, string[]?][]) => {
      regions = list.map(([id, name, sido, alias]) => ({ id, name, sido, key: norm(sido + name), alias: alias ?? [] }));
    })
    .catch(() => {
      loading = null;
    }));

function search(q: string): Reg[] {
  const k = norm(q);
  if (!k) return [];
  // 이름이 그 글자로 시작하는 곳 → 이름에 들어 있는 곳 → '시도+이름'이 그 글자로 시작하는 곳
  const a = regions.filter((r) => r.name.startsWith(k));
  const b = regions.filter((r) => !a.includes(r) && r.name.includes(k));
  const c = regions.filter((r) => !a.includes(r) && !b.includes(r) && r.key.startsWith(k)); // '서울 강남', '경기 수'
  // 일반구·새 구 이름(분당구 → 성남시)으로 찾은 곳은 어떤 이름으로 찾았는지 함께 보여 준다
  const seen = new Set([...a, ...b, ...c]);
  const d: Reg[] = [];
  for (const r of regions) {
    const hit = r.alias.find((x) => x.startsWith(k)) ?? r.alias.find((x) => x.includes(k) || norm(r.name + x).includes(k));
    if (hit && !seen.has(r)) d.push({ ...r, via: hit });
  }
  return [...a, ...b, ...c, ...d].slice(0, 8);
}

export interface Combo {
  set(r: Region | null): void;
  /** 비었으면 null, 고른 이름 그대로면 그 지역, 아니면 첫 후보. 맞는 곳이 없으면 undefined이고 입력칸에 안내를 띄운다 */
  resolve(): Region | null | undefined;
  close(): void;
}

export function regionCombo(input: HTMLInputElement, list: HTMLElement, onPick?: (r: Region) => void): Combo {
  let pick: Reg | null = null;
  let hits: Reg[] = [];
  let active = 0;
  const out = (r: Reg): Region => ({ id: r.id, name: r.name, sido: r.sido, sidoCode: r.id.slice(0, 2) });
  const optId = (r: Reg) => `${list.id}-${r.id}`;
  const close = () => {
    list.hidden = true;
    input.setAttribute("aria-expanded", "false");
    input.removeAttribute("aria-activedescendant");
  };
  const choose = (r: Reg) => {
    pick = r;
    input.value = labelOf(r);
    input.setCustomValidity("");
    close();
    onPick?.(out(r));
  };
  const draw = () => {
    hits = search(input.value);
    active = 0;
    list.innerHTML = "";
    hits.forEach((r, i) => {
      const li = document.createElement("li");
      li.id = optId(r);
      li.role = "option";
      li.setAttribute("aria-selected", String(i === active));
      li.textContent = r.via ? `${r.name} (${r.via})` : r.name;
      const sm = document.createElement("small");
      sm.textContent = r.sido;
      li.appendChild(sm);
      li.addEventListener("mousedown", (e) => e.preventDefault()); // 입력칸 포커스 유지
      li.addEventListener("click", () => choose(r));
      list.appendChild(li);
    });
    if (!hits.length && norm(input.value)) {
      const li = document.createElement("li");
      li.className = "born-combo-none";
      li.textContent = "맞는 시·군·구가 없습니다";
      list.appendChild(li);
    }
    const open = list.childElementCount > 0;
    list.hidden = !open;
    input.setAttribute("aria-expanded", String(open));
    if (hits.length) input.setAttribute("aria-activedescendant", optId(hits[0]));
  };
  const move = (d: number) => {
    if (!hits.length) return;
    active = (active + d + hits.length) % hits.length;
    list.querySelectorAll("li").forEach((li, i) => li.setAttribute("aria-selected", String(i === active)));
    const li = list.children[active] as HTMLElement;
    li.scrollIntoView({ block: "nearest" });
    input.setAttribute("aria-activedescendant", li.id);
  };
  input.addEventListener("focus", () => loadRegions());
  input.addEventListener("input", () => {
    input.setCustomValidity("");
    loadRegions()?.then(draw);
  });
  input.addEventListener("keydown", (e) => {
    const open = !list.hidden;
    if (e.key === "ArrowDown" || e.key === "ArrowUp") {
      e.preventDefault();
      if (!open) draw();
      else move(e.key === "ArrowDown" ? 1 : -1);
    } else if (e.key === "Enter" && open && hits.length) {
      e.preventDefault(); // 고르기만 하고 적용은 한 번 더 Enter
      choose(hits[active]);
    } else if (e.key === "Escape" && open) {
      e.preventDefault();
      e.stopPropagation(); // 창은 닫지 않고 목록만
      close();
    }
  });
  input.addEventListener("blur", () => setTimeout(close, 0));
  return {
    close,
    set(r) {
      pick = r ? { id: r.id, name: r.name, sido: r.sido, key: norm(r.sido + r.name), alias: [] } : null;
      input.value = pick ? labelOf(pick) : "";
      input.setCustomValidity("");
      close();
    },
    resolve() {
      const q = input.value.trim();
      if (!q) return null;
      if (pick && q === labelOf(pick)) return out(pick);
      const r = search(q)[0];
      if (r) return out(r);
      input.setCustomValidity(regions.length ? "목록에 있는 시·군·구를 골라 주세요" : "시·군·구 목록을 불러오는 중입니다. 잠시 뒤 다시 눌러 주세요");
      input.reportValidity();
      return undefined;
    },
  };
}
