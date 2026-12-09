import { useEffect, useState } from "react";
import { useTeacherApi } from "../../apps/teacher/connection/api";
import { getLabAccess, setLabAccess, type LabAccessView } from "../api-client";
import type { TeacherLabConnection } from "../sdk-client/src";
import { Button, Notice } from "../ui/components";

const path = { lab_id: "pushdown-automaton" };

export function Access(props: TeacherLabConnection) {
  const connection = useTeacherApi(props);
  const [access, setAccess] = useState<LabAccessView>();
  const [error, setError] = useState("");
  const [busy, setBusy] = useState(false);
  const [reload, setReload] = useState(0);

  useEffect(() => {
    const controller = new AbortController();
    void getLabAccess({ ...connection, path, signal: controller.signal }).then(({ data }) => {
      if (controller.signal.aborted) return;
      if (data) setAccess(data);
      else setError("Не удалось загрузить настройки доступа.");
    }).catch(() => {
      if (!controller.signal.aborted) setError("Не удалось загрузить настройки доступа.");
    });
    return () => controller.abort();
  }, [connection, reload]);

  async function toggle(current: LabAccessView) {
    setError("");
    setBusy(true);
    try {
      const { data } = await setLabAccess({ ...connection, path, body: {
        allow_start: !current.allow_start, finish_active: false, base_revision: current.revision,
      } });
      if (!data) throw new Error();
      setAccess(data);
    } catch {
      setAccess(undefined);
      setError("Изменение не подтверждено. Запросите актуальное состояние.");
    } finally { setBusy(false); }
  }

  return <section aria-labelledby="pushdown-access">
    <h3 id="pushdown-access">Доступ к работе</h3>
    {error && <Notice tone="error">{error} <Button variant="ghost" onClick={() => {
      setError("");
      setReload(value => value + 1);
    }}>Обновить</Button></Notice>}
    {access && <><p role="status">{access.allow_start ? "Студенты могут начать новую попытку." : "Новые попытки закрыты."}</p>
      <Button busy={busy} disabled={busy} variant={access.allow_start ? "secondary" : "primary"}
        onClick={() => void toggle(access)}>{access.allow_start ? "Закрыть новые попытки" : "Открыть доступ"}</Button></>}
  </section>;
}
