import { defineLabId, type LabScreenModule } from "../sdk-client/src";
import { Snapshot } from "./snapshot";

const metadata = {
  labId: defineLabId("pushdown-automaton"),
  title: "Распознавание магазинным автоматом",
  version: "0.1.0",
  stageTitles: { recognition: "Разбор входной цепочки" },
};

export const pushdownStudent: LabScreenModule<"student"> = {
  ...metadata,
  role: "student",
  inlinePracticeActions: true,
  loadScreen: () => import("./student"),
};

export const pushdownTeacher: LabScreenModule<"teacher"> = {
  ...metadata,
  role: "teacher",
  practicePresentation: { Snapshot, submissionNotes: () => [] },
  loadScreen: () => import("./teacher"),
};
