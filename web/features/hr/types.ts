export type HrTaskStatus = "pending" | "running" | "done" | "failed";

export type HrTaskSummary = {
  id: string;
  status: HrTaskStatus;
  tenantId: string;
  createdAt: string;
  updatedAt: string;
};

export type HrRouteKey =
  | "jd"
  | "rubric"
  | "candidate"
  | "resume"
  | "evaluation"
  | "result";
