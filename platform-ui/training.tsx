import { useState } from "react";
import { Button, Input, Notice } from "../ui/components";
import { Trace } from "./trace";

type Props = {
  alphabet: readonly string[];
  classes: ReadonlyMap<string, readonly string[]>;
  template: string;
  initialWord: string;
};

function symbols(source: string): Set<string> {
  const tokens = Array.from(source);
  const expanded = new Set<string>();
  function literal(token: string) { return token === "␣" ? " " : token; }
  for (let index = 0; index < tokens.length; index += 1) {
    const token = tokens[index]!;
    const end = tokens[index + 2];
    if (token === "\\") {
      const escaped = tokens[++index];
      if (!escaped) throw new Error("После обратной косой черты нужен символ.");
      expanded.add(literal(escaped));
    } else if (tokens[index + 1] === "-" && end !== undefined) {
      const first = token.codePointAt(0)!;
      const last = end.codePointAt(0)!;
      if (last < first || last - first > 256) throw new Error("Проверьте границы диапазона.");
      for (let point = first; point <= last; point += 1) expanded.add(String.fromCodePoint(point));
      index += 2;
    } else {
      expanded.add(literal(token));
    }
  }
  return expanded;
}

function readClasses(source: string, alphabet: Set<string>) {
  const definitions = new Map<string, Set<string>>();
  for (const line of source.split("\n").filter(value => value.trim())) {
    const rule = /^([A-Z])\s*=\s*\{(.*)\}$/.exec(line.trim());
    const [, name, body] = rule ?? [];
    if (!name || body === undefined || definitions.has(name)) throw new Error("Запишите каждый класс один раз в виде D = {0-9}.");
    definitions.set(name, symbols(body));
  }
  const resolved = new Map<string, string[]>();
  const visiting = new Set<string>();
  function resolve(name: string): string[] {
    const ready = resolved.get(name);
    if (ready) return ready;
    const definition = definitions.get(name);
    if (!definition?.size || visiting.has(name)) throw new Error(`Проверьте определение класса ${name} и его ссылки.`);
    visiting.add(name);
    const members = new Set<string>();
    for (const token of definition) {
      if (/^[A-Z]$/.test(token)) for (const member of resolve(token)) members.add(member);
      else if (alphabet.has(token)) members.add(token);
      else throw new Error(`Символ «${token}» класса ${name} отсутствует в алфавите.`);
    }
    visiting.delete(name);
    const result = Array.from(members);
    resolved.set(name, result);
    return result;
  }
  for (const name of definitions.keys()) resolve(name);
  return resolved;
}

function asSetText(values: readonly string[]) {
  return values.map(value => value === " " ? "␣" : ["-", "\\"].includes(value) ? `\\${value}` : value).join("");
}

export function Training(props: Props) {
  const [alphabetText, setAlphabet] = useState(asSetText(props.alphabet));
  const [description, setDescription] = useState(
    Array.from(props.classes, ([name, values]) => `${name} = {${asSetText(values)}}`).join("\n"),
  );
  const [template, setTemplate] = useState(props.template);
  const [run, setRun] = useState({ version: 0, props });
  const [error, setError] = useState("");
  return <section aria-label="Тренировка со своей конфигурацией">
    <form onSubmit={event => {
      event.preventDefault();
      try {
        const alphabet = symbols(alphabetText);
        if (!alphabet.size || [...alphabet].some(token => /^[a-z]$/i.test(token))) {
          throw new Error("В алфавите терминалов нужны символы без латинских букв.");
        }
        const classes = readClasses(description, alphabet);
        if (!template || Array.from(template).some(token => !alphabet.has(token) && !classes.has(token))) {
          throw new Error("Шаблон должен содержать только объявленные терминалы и классы.");
        }
        setRun(current => ({ version: current.version + 1,
          props: { alphabet: [...alphabet], classes, template, initialWord: props.initialWord } }));
        setError("");
      } catch (problem) {
        setError(problem instanceof Error ? problem.message : "Проверьте конфигурацию.");
      }
    }}>
      <h3>Настройка тренировки</h3>
      <p>Пробел обозначается как ␣. Диапазон записывается как 0-9, ссылка на другой класс — его буквой.</p>
      <div><label>Алфавит <Input value={alphabetText} maxLength={1024}
        onChange={event => setAlphabet(event.target.value)} /></label></div>
      <div><label>Классы символов <textarea value={description} maxLength={2048} rows={3}
        onChange={event => setDescription(event.target.value)} /></label></div>
      <div><label>Шаблон <Input value={template} maxLength={256}
        onChange={event => setTemplate(event.target.value)} /></label></div>
      {error && <Notice tone="error">{error}</Notice>}
      <Button type="submit">Применить конфигурацию</Button>
    </form>
    <Trace key={run.version} {...run.props} />
  </section>;
}
