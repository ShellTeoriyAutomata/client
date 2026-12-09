export const outcomes = [
  ["accept", "Слово допущено"],
  ["input-short", "Входная цепочка закончилась раньше шаблона"],
  ["input-long", "Во входной цепочке остались лишние символы"],
  ["mismatch", "Символ не соответствует вершине магазина"],
] as const;

export function Snapshot({ snapshot }: { snapshot: unknown }) {
  const value = typeof snapshot === "object" && snapshot && "outcome" in snapshot ? snapshot.outcome : undefined;
  return <p>{outcomes.find(([id]) => id === value)?.[1] ?? "Ответ не выбран"}</p>;
}
