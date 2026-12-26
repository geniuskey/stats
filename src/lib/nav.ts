// name: 정식 이름(페이지·메뉴·공유 카드). title: 질문형 부제(홈 카드·검색 제목)
export const SERVICES = [
  { slug: "me", name: "소득·자산 분포 속 위치", title: "나는 어디쯤?", short: "나는 어디쯤", desc: "내 나이·연봉·가구소득·순자산이 통계 분포에서 차지하는 위치", combo: ["연말정산", "일자리 소득", "가계금융", "생명표"] },
  { slug: "oecd", name: "OECD 속 한국", title: "해외와 견주면 한국은 어느 수준일까?", short: "OECD 비교", desc: "이 사이트의 주제마다 OECD 38개 회원국 사이에 한국을 놓아 본 순위와 거리", combo: ["OECD", "세계은행", "38개 회원국", "임금·빈곤·의료·교육"] },
  { slug: "korea", name: "인구 장기 전망", title: "대한민국의 미래", short: "대한민국", desc: "출생·사망·이동을 결합한 2050년 인구와 고령화 전망", combo: ["출생", "사망", "이민", "연령별 인구"] },
  { slug: "world", name: "세계 속 한국의 인구", title: "한국은 몇 년 뒤의 일본인가?", short: "세계 속 한국", desc: "UN 세계인구전망으로 잰 나라 간 고령화 시차와 세계 순위, 과거 UN 전망 채점", combo: ["UN 세계인구전망", "14개 나라", "과거 UN 전망", "출생 실측"] },
  { slug: "births", name: "출생아 나우캐스트", title: "올해 아기는 몇 명 태어날까?", short: "출생", desc: "월별 출생·혼인으로 공식 발표보다 먼저 추정한 올해와 내년 출생아", combo: ["월별 출생", "혼인", "합계출산율", "과거 오차"] },
  { slug: "dongne", name: "동네 리포트", title: "우리 동네의 미래", short: "우리 동네", desc: "시군구 229곳의 인구·이사·집값·학교·의료·일자리를 한 장에", combo: ["인구 추계", "실거래가", "전입신고", "학교·의료"] },
  { slug: "move", name: "연령별 인구이동", title: "누가, 어디로 이사 가나?", short: "이사", desc: "행정동 전입신고로 본 나이별·지역별 인구이동", combo: ["전입신고", "연령", "행정동", "시군구"] },
  { slug: "school", name: "초등학교 학령인구 전망", title: "학교는 얼마나 남을까?", short: "학교", desc: "지역별 초등학생 수·학급 수 전망", combo: ["출생아", "학령인구", "학교", "교원"] },
  { slug: "univ", name: "대학 충원 전망", title: "대학은 얼마나 남을까?", short: "대학", desc: "18세 인구로 본 시도별 대학 입학 자리 채움률 전망", combo: ["18세 인구", "대학 입학자", "고교 졸업자"] },
  { slug: "care", name: "의료·돌봄 수급 전망", title: "우리 동네 의료·돌봄", short: "의료·돌봄", desc: "고령화로 늘어나는 의료 수요와 요양 시설·인력·소아과 공백", combo: ["연령별 인구", "요양시설", "의료인력", "진료비"] },
  { slug: "wage", name: "실질임금과 구매력", title: "내 월급의 실질 가치", short: "실질 월급", desc: "물가·주거비·세금을 반영한 실질 구매력", combo: ["임금", "물가", "주거비", "세금"] },
  { slug: "housing", name: "주택구입 부담", title: "집값을 감당할 수 있을까?", short: "집값 부담", desc: "지역별 주택구입 부담의 변화", combo: ["소득", "주택가격", "금리", "대출"] },
  { slug: "industry", name: "산업별 인력 수급 전망", title: "대한민국 산업의 미래", short: "산업", desc: "산업구조와 고용수요의 변화", combo: ["산업별 고용", "생산", "수출", "인구"] },
  { slug: "commerce", name: "상권 활력 지수", title: "소멸하는 상권, 성장하는 상권", short: "상권", desc: "상권 변화의 조기 신호", combo: ["사업체", "창업·폐업", "가구", "인구"] },
  { slug: "retire", name: "노후 소득과 은퇴 자금", title: "은퇴 후 대한민국", short: "은퇴", desc: "은퇴 후 생활비와 자금 시나리오", combo: ["기대수명", "연금", "물가", "가계지출"] },
  { slug: "track", name: "예측 성적표", title: "이 사이트의 예측은 얼마나 맞았나?", short: "성적표", desc: "이 사이트의 예측이 얼마나 맞았는지: 과거 검증과 실시간 채점", combo: ["백테스트", "실시간 장부", "공식 추계 비교"] },
] as const;

/** 주제(SERVICES)가 아닌 페이지: 도구와 자료 */
export const PAGES = [
  { slug: "compare", name: "동네 비교", desc: "두세 동네를 나란히 놓고 16개 지표와 추이 비교" },
  { slug: "map", name: "지도로 보기", desc: "이사 흐름 타임랩스, 예산으로 동네 찾기, 2045년까지 연도 재생" },
  { slug: "life", name: "내 인생 연표", desc: "나와 아이, 동네와 나라에 다가올 일을 연도순으로" },
  { slug: "data", name: "데이터 내려받기", desc: "시군구 229곳 통합 지표와 연도별 추계 CSV" },
  { slug: "methodology", name: "방법론과 한계", desc: "모든 지표를 어떻게 계산했는지" },
  { slug: "glossary", name: "용어 사전", desc: "지표가 무엇을 뜻하는지" },
  { slug: "changes", name: "수정 이력", desc: "고친 오류와 바꾼 방법" },
] as const;

// 상단 메뉴 묶음: 보는 사람의 관심이 동네인지, 내 삶인지, 나라 전체인지로 나눈다
export const NAV_GROUPS = [
  { title: "우리 동네", slugs: ["dongne", "compare", "map", "move", "school", "care", "commerce"] },
  { title: "내 삶", slugs: ["life", "me", "wage", "housing", "retire"] },
  { title: "대한민국", slugs: ["korea", "births", "univ", "industry", "world", "oecd"] },
  { title: "검증과 자료", slugs: ["track", "data", "methodology", "glossary", "changes"] },
] as const;
export const pageInfo = (slug: string): { slug: string; name: string; desc: string } => (SERVICES.find((s) => s.slug === slug) ?? PAGES.find((s) => s.slug === slug))!;

/** 주제 페이지 끝에 붙는 '이어지는 질문'과, 우리 동네 상자에 보여 줄 지표(lib/indicators) */
export const NEXT: Record<string, { related: string[]; keys: string[] }> = {
  korea: { related: ["births", "world", "industry"], keys: ["ch2045", "old2045"] },
  births: { related: ["korea", "school", "univ"], keys: ["stu2035", "netYouth"] },
  world: { related: ["korea", "oecd", "retire"], keys: ["old2025", "old2045"] },
  oecd: { related: ["world", "wage", "me"], keys: ["burden", "docs"] },
  dongne: { related: ["move", "commerce", "care"], keys: ["ch2045", "old2045", "jobs"] },
  move: { related: ["dongne", "housing", "commerce"], keys: ["net", "netYouth"] },
  school: { related: ["births", "univ", "dongne"], keys: ["stu2035", "classSize"] },
  univ: { related: ["school", "births", "move"], keys: ["netYouth", "stu2035"] },
  care: { related: ["retire", "dongne", "korea"], keys: ["old75x", "beds", "docs"] },
  me: { related: ["wage", "housing", "retire"], keys: ["price84", "burden"] },
  wage: { related: ["me", "housing", "industry"], keys: ["burden", "jobs"] },
  housing: { related: ["wage", "move", "me"], keys: ["price84", "burden", "jeonse"] },
  retire: { related: ["care", "wage", "korea"], keys: ["old2045", "beds"] },
  industry: { related: ["korea", "commerce", "wage"], keys: ["jobs", "ch2045"] },
  commerce: { related: ["move", "industry", "dongne"], keys: ["vitality", "jobs"] },
};

/** 브라우저 탭·검색 결과 제목: "정식 이름 — 질문" */
export const pageTitle = (slug: string) => {
  const s = SERVICES.find((x) => x.slug === slug)!;
  return s.name === s.title ? s.name : `${s.name} — ${s.title}`;
};
export const svcName = (slug: string) => SERVICES.find((x) => x.slug === slug)!.name;
