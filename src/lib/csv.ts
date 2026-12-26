// CSV 만들기 (엑셀에서 한글이 깨지지 않게 BOM을 붙인다)
const cell = (v: unknown) => { const s = v == null ? "" : String(v); return /[",\n]/.test(s) ? `"${s.replace(/"/g, '""')}"` : s; };
export const csv = (rows: unknown[][]) => "\uFEFF" + rows.map((r) => r.map(cell).join(",")).join("\r\n") + "\r\n";
export const csvResponse = (rows: unknown[][]) => new Response(csv(rows), { headers: { "Content-Type": "text/csv; charset=utf-8" } });
