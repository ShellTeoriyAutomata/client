import { useContext, useEffect, useState } from "react";
import { TeacherRuntimeScope } from "../../apps/teacher/connection/runtime";
import type { TeacherLabScreenProps } from "../sdk-client/src";
import { Button, Input, Notice } from "../ui/components";
import { Access } from "./access";

type Exercise = {
  alphabet: string; classes: Record<string, string>; template: string; word: string;
  difficulty: "easy" | "medium" | "hard"; seconds: number;
};
type Publication = { revision: number; exercise: Exercise };
const fields = {
  alphabet: "Алфавит терминалов",
  template: "Шаблон", word: "Входная цепочка",
} as const;

export default function PushdownEditor({ port, secret }: TeacherLabScreenProps) {
  const { transport } = useContext(TeacherRuntimeScope);
  const endpoint = `http://127.0.0.1:${port}/api/v1/admin/pushdown/address`;
  const [data, setData] = useState<Publication>();
  const [busy, setBusy] = useState(false);
  const [message, setMessage] = useState("");
  const [error, setError] = useState("");
  const [loadVersion, setLoadVersion] = useState(0);

  useEffect(() => {
    const controller = new AbortController();
    const send = transport ?? fetch;
    void send(new Request(endpoint, { headers: { "X-Lab-Admin": secret }, signal: controller.signal }))
      .then(async response => {
        if (!response.ok) throw new Error();
        const publication: Publication = await response.json();
        if (!controller.signal.aborted) {
          setData(previous => previous ?? publication);
          setError("");
        }
      })
      .catch(() => { if (!controller.signal.aborted) setError("Не удалось загрузить задание."); });
    return () => controller.abort();
  }, [endpoint, secret, transport, loadVersion]);

  function update<K extends keyof Exercise>(key: K, value: Exercise[K]) {
    setData(previous => previous && { ...previous, exercise: { ...previous.exercise, [key]: value } });
    setMessage("");
  }

  async function publish(publication: Publication) {
    setBusy(true);
    setError("");
    setMessage("");
    try {
      const send = transport ?? fetch;
      const response = await send(new Request(endpoint, {
        method: "PUT", headers: { "X-Lab-Admin": secret, "Content-Type": "application/json" },
        body: JSON.stringify(publication),
      }));
      if (response.status === 409) {
        setError("Вариант уже изменился. Скопируйте нужные правки и загрузите актуальную версию.");
      } else if (response.status === 422) {
        setError("Проверьте алфавит, классы, шаблон, слово и время. В слове должны быть только символы алфавита.");
      } else if (!response.ok) {
        throw new Error();
      } else {
        setData(await response.json() as Publication);
        setMessage("Вариант опубликован для новых попыток.");
      }
    } catch {
      setError("Подтверждение публикации не получено. Повторите отправку.");
    } finally {
      setBusy(false);
    }
  }

  return <section aria-labelledby="pushdown-editor">
    <Access port={port} secret={secret} />
    <h2 id="pushdown-editor">Вариант «Адрес»</h2>
    {error && <Notice>{error}</Notice>}
    {error && <Button variant="secondary" disabled={busy} onClick={() => {
      if (!data || window.confirm("Загрузить вариант с сервера и сбросить локальные правки?")) {
        setData(undefined);
        setLoadVersion(version => version + 1);
      }
    }}>Загрузить с сервера</Button>}
    {!data && !error && <p role="status">Загрузка задания…</p>}
    {message && <p role="status">{message}</p>}
    {data && <form onSubmit={event => { event.preventDefault(); void publish(data); }}>
      <fieldset disabled={busy}>
        {Object.entries(fields).map(([field, label]) => {
          const key = field as keyof typeof fields;
          return <div key={key}><label>{label} <Input value={data.exercise[key]}
            onChange={event => update(key, event.target.value)} /></label></div>;
        })}
        <fieldset><legend>Классы символов</legend>
          {Object.entries(data.exercise.classes).map(([name, members]) => <div key={name}>
            <label>Класс {name} <Input required maxLength={256} value={members}
              onChange={event => update("classes", { ...data.exercise.classes, [name]: event.target.value })} /></label>
            <Button variant="ghost" aria-label={`Удалить класс ${name}`} onClick={() => update("classes",
              Object.fromEntries(Object.entries(data.exercise.classes).filter(([key]) => key !== name)))}>
              Удалить
            </Button>
          </div>)}
          <label>Добавить класс <select value="" onChange={event => {
            if (event.target.value) update("classes", { ...data.exercise.classes, [event.target.value]: "" });
          }}>
            <option value="">Выберите обозначение</option>
            {Array.from("ABCDEFGHIJKLMNOPQRSTUVWXYZ").filter(name => !(name in data.exercise.classes))
              .map(name => <option key={name} value={name}>{name}</option>)}
          </select></label>
        </fieldset>
        <label>Лимит, секунд <Input type="number" min={1} max={86400} required
          value={data.exercise.seconds || ""} onChange={event => update("seconds", Number(event.target.value))} /></label>
        <div><label>Сложность <select value={data.exercise.difficulty}
          onChange={event => update("difficulty", event.target.value as Exercise["difficulty"])}>
          <option value="easy">Лёгкая</option><option value="medium">Средняя</option><option value="hard">Сложная</option>
        </select></label></div>
        <Button type="submit" busy={busy}>Опубликовать вариант</Button>
      </fieldset>
    </form>}
  </section>;
}
