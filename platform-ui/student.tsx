import type { StudentAttemptScreenProps } from "../sdk-client/src";
import { Button, Notice } from "../ui/components";
import { outcomes } from "./snapshot";
import { Training } from "./training";

export default function PushdownStudent(props: StudentAttemptScreenProps) {
  const condition = props.practice?.assignment.condition;
  const stage = "recognition";
  const editable = !props.readOnly && props.attemptActions.editable_stages.includes(stage);
  const template = condition?.template;
  const word = condition?.word;
  if (typeof template !== "string" || typeof word !== "string") {
    return <Notice>Условие практики пока недоступно.</Notice>;
  }
  const classes = condition?.classes;
  const symbols = typeof classes === "object" && classes && !Array.isArray(classes) ? Object.entries(classes) : [];
  const alphabet = Array.isArray(condition?.alphabet)
    ? condition.alphabet.filter((symbol): symbol is string => typeof symbol === "string") : [];
  const sets = new Map(symbols.map(([name, value]) => [name, Array.isArray(value)
    ? value.filter((symbol): symbol is string => typeof symbol === "string") : []]));
  const showTrace = props.practice?.assignment.difficulty === "easy"
    && props.practice.progress.confirmed_stages.includes(stage);
  return <section aria-labelledby="pushdown-title">
    <h2 id="pushdown-title">Разбор входной цепочки</h2>
    <dl>
      <dt>Входное слово</dt><dd><code>{word || "ε"}</code></dd>
      <dt>Шаблон и начальный магазин после загрузки</dt><dd><code>{template} [Z0]</code></dd>
      <dt>Классы символов</dt><dd>{symbols.map(([key, set]) =>
        <div key={key}><code>{key} = {Array.isArray(set) ? set.join(" ") : ""}</code></div>)}</dd>
    </dl>
    <fieldset disabled={!editable}>
      <legend>Чем завершится распознавание?</legend>
      {outcomes.map(([value, title]) => <div key={value}><label>
        <input type="radio" name="pushdown-outcome" checked={props.draft.outcome === value}
          onChange={() => props.setDraft({ ...props.draft, outcome: value })} /> {title}
      </label></div>)}
    </fieldset>
    {props.submitStage && props.attemptActions.submit_stages.includes(stage) &&
      <Button busy={props.checkingStage === stage} disabled={!editable || !props.canSendPractice}
        onClick={() => void props.submitStage?.(stage)}>Отправить</Button>}
    {!props.readOnly && props.editStage && props.attemptActions.edit_stages.includes(stage) &&
      <Button variant="secondary" disabled={!props.canSendPractice}
        onClick={() => void props.editStage?.(stage)}>Изменить ответ</Button>}
    {props.primaryAction}
    {props.actionStatus}
    {showTrace && <Training alphabet={alphabet} classes={sets} template={template} initialWord={word} />}
  </section>;
}
