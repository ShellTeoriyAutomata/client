import { useState } from "react";
import { Button, Input, Notice } from "../ui/components";

type Props = {
  alphabet: readonly string[];
  classes: ReadonlyMap<string, readonly string[]>;
  template: string;
  initialWord: string;
};

function mark(symbol?: string) {
  return symbol === undefined ? "ε" : symbol === " " ? "␣" : symbol;
}

export function Trace({ alphabet, classes, template, initialWord }: Props) {
  const [word, setWord] = useState(initialWord);
  const [tick, setTick] = useState(0);
  const input = Array.from(word);
  const tokens = Array.from(template);
  const valid = input.every(symbol => alphabet.includes(symbol));
  const loaded = Math.min(tick, tokens.length);
  const offset = Math.max(0, tick - tokens.length - 1);
  const token = tokens[offset];
  const symbol = input[offset];
  const loading = tick < tokens.length;
  const beginning = tick === tokens.length;
  const matching = !loading && !beginning;
  const matches = token !== undefined && symbol !== undefined &&
    (classes.get(token)?.includes(symbol) ?? token === symbol);
  const terminal = matching && !matches;
  const reason = token === undefined ? (symbol === undefined ? "Слово допущено" : "Лишний входной символ")
    : symbol === undefined ? "Входная цепочка закончилась" : "Символ не подходит к вершине магазина";
  const [finished, setFinished] = useState(false);
  const stack = loading || beginning ? tokens.slice(tokens.length - loaded) : tokens.slice(offset);
  const state = finished ? (token === undefined && symbol === undefined ? "qf" : "qerr")
    : tick === 0 ? "q0" : loading || beginning ? "q1" : `q${offset + 2}`;

  function reset() { setTick(0); setFinished(false); }

  return <section aria-labelledby="pushdown-trace-title">
    <h3 id="pushdown-trace-title">Пошаговое моделирование</h3>
    <label>Слово для тренировки <Input maxLength={256} value={word}
      onChange={event => { setWord(event.target.value); reset(); }} /></label>
    {!valid && <Notice>Во входном слове есть символы вне алфавита.</Notice>}
    <dl aria-live="polite">
      <dt>Состояние и такт</dt><dd><code>{state}</code> · {tick + Number(finished)}</dd>
      <dt>Входная лента</dt><dd><code>{matching ? <>
        {input.slice(0, offset).map(mark).join(" ")} <mark>{mark(symbol)}</mark> {input.slice(offset + 1).map(mark).join(" ")}
      </> : input.map(mark).join(" ") || "ε"}</code></dd>
      <dt>Магазин, вершина слева</dt><dd><code>{stack.map(mark).join(" ")} [Z0]</code></dd>
    </dl>
    {finished && <p role="status">{reason}</p>}
    <Button disabled={!valid || finished} onClick={() => terminal ? setFinished(true) : setTick(tick + 1)}>
      Следующий такт
    </Button>{" "}
    <Button variant="secondary" onClick={reset}>Сначала</Button>
  </section>;
}
