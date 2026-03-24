import { Card, CardContent, CardDescription, CardHeader, CardTitle } from "@/components/ui/card";

export function HrWorkflowShell() {
  return (
    <Card>
      <CardHeader>
        <CardTitle>HR 评估工作流（脚手架）</CardTitle>
        <CardDescription>已预留 JD、Rubric、候选人、简历、评估、结果六段式流程。</CardDescription>
      </CardHeader>
      <CardContent className="text-muted-foreground">当前仅为工程化骨架，后续按领域切片逐步填充。</CardContent>
    </Card>
  );
}
