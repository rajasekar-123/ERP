import { useQuery } from "@tanstack/react-query";
import { Card, Empty, ErrorState, Skeleton } from "../components/ui";
import { api } from "../lib/api";
import type { Summary } from "../lib/types";

const Stat = ({ label, value, sub }: { label: string; value: number; sub?: string }) => (
  <Card className="p-4"><div className="text-muted">{label}</div><div className="mt-1 text-2xl font-semibold tabular-nums">{value}</div>{sub && <div className="text-xs text-muted">{sub}</div>}</Card>
);

export default function Dashboard() {
  const q = useQuery({ queryKey: ["dashboard"], queryFn: () => api<Summary>("/dashboard/summary") });
  if (q.isLoading) return <div className="grid gap-4 sm:grid-cols-3">{[0, 1, 2].map((i) => <Skeleton key={i} className="h-24" />)}</div>;
  if (q.isError || !q.data) return <ErrorState message="Could not load the dashboard" onRetry={() => q.refetch()} />;
  const d = q.data;
  return (
    <div className="space-y-6">
      <h1 className="text-xl font-semibold">{d.company}</h1>
      <div className="grid gap-4 sm:grid-cols-2 lg:grid-cols-4">
        <Stat label="Users" value={d.users.total} sub={`${d.users.active} active`} />
        <Stat label="Branches" value={d.branches} />
        <Stat label="Roles" value={d.roles} />
      </div>
      <Card>
        <div className="border-b border-border px-4 py-3 font-medium">Recent activity</div>
        {d.recent_activity.length === 0 ? <Empty title="No activity to show" hint="Actions in your company appear here for users with audit access." /> : (
          <ul className="divide-y divide-border">
            {d.recent_activity.map((a) => (
              <li key={a.id} className="flex justify-between px-4 py-2"><span>{a.action}</span><span className="text-muted">{new Date(a.created_at).toLocaleString()}</span></li>
            ))}
          </ul>
        )}
      </Card>
      <p className="text-muted">Financial, sales and inventory KPIs appear here as those modules are delivered.</p>
    </div>
  );
}
