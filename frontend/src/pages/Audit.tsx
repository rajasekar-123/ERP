import { useQuery } from "@tanstack/react-query";
import { useState } from "react";
import { Card, Empty, ErrorState, Pager, Skeleton } from "../components/ui";
import { api } from "../lib/api";
import type { Audit as A, Page } from "../lib/types";

export default function Audit() {
  const [page, setPage] = useState(1);
  const q = useQuery({ queryKey: ["audit", page], queryFn: () => api<Page<A>>(`/audit-logs?page=${page}&page_size=15`), placeholderData: (p) => p });
  return (
    <div className="space-y-4">
      <h1 className="text-xl font-semibold">Audit Log</h1>
      <Card>
        {q.isLoading ? <div className="space-y-2 p-4">{[0, 1, 2].map((i) => <Skeleton key={i} className="h-8" />)}</div>
          : q.isError ? <ErrorState message="Could not load the audit log" onRetry={() => q.refetch()} />
          : q.data!.items.length === 0 ? <Empty title="No audit entries yet" />
          : (<>
            <table className="w-full text-left"><thead className="border-b border-border text-muted"><tr><th className="px-4 py-2">When</th><th className="px-4 py-2">Action</th><th className="px-4 py-2">Entity</th><th className="px-4 py-2">Details</th></tr></thead>
              <tbody className="divide-y divide-border">{q.data!.items.map((a) => (
                <tr key={a.id}><td className="px-4 py-2 whitespace-nowrap">{new Date(a.created_at).toLocaleString()}</td><td className="px-4 py-2">{a.action}</td><td className="px-4 py-2">{a.entity}</td>
                  <td className="px-4 py-2 font-mono text-xs text-muted">{JSON.stringify(a.changes)}</td></tr>))}</tbody></table>
            <Pager page={q.data!.page} pageSize={q.data!.page_size} total={q.data!.total} onPage={setPage} />
          </>)}
      </Card>
    </div>
  );
}
