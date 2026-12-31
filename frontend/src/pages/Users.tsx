import { zodResolver } from "@hookform/resolvers/zod";
import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { Plus } from "lucide-react";
import { useState } from "react";
import { useForm } from "react-hook-form";
import { toast } from "sonner";
import { z } from "zod";
import { useMe } from "../components/Layout";
import { Badge, Button, Card, Confirm, Empty, ErrorState, Field, Input, Modal, Pager, Skeleton } from "../components/ui";
import { api, ApiError } from "../lib/api";
import type { Page, Role, User } from "../lib/types";

const schema = z.object({
  full_name: z.string().min(2, "At least 2 characters"), email: z.string().email("Enter a valid email"),
  password: z.string().min(10, "10+ characters").regex(/[a-z]/, "Needs a lowercase letter").regex(/[A-Z]/, "Needs an uppercase letter").regex(/\d/, "Needs a digit"),
  role_id: z.string().min(1, "Choose a role"),
});

function CreateUser({ onClose }: { onClose: () => void }) {
  const qc = useQueryClient();
  const roles = useQuery({ queryKey: ["roles"], queryFn: () => api<Role[]>("/roles") });
  const f = useForm<z.infer<typeof schema>>({ resolver: zodResolver(schema) });
  const m = useMutation({
    mutationFn: (v: z.infer<typeof schema>) => api("/users", { method: "POST", body: { full_name: v.full_name, email: v.email, password: v.password, role_ids: [v.role_id] } }),
    onSuccess: () => { qc.invalidateQueries({ queryKey: ["users"] }); qc.invalidateQueries({ queryKey: ["dashboard"] }); toast.success("User created"); onClose(); },
    onError: (e) => toast.error(e instanceof ApiError ? e.message : "Failed"),
  });
  const e = f.formState.errors;
  return (
    <Modal title="Add user" onClose={onClose}>
      <form onSubmit={f.handleSubmit((v) => m.mutate(v))} className="space-y-3">
        <Field label="Full name" error={e.full_name?.message}><Input {...f.register("full_name")} /></Field>
        <Field label="Email" error={e.email?.message}><Input type="email" {...f.register("email")} /></Field>
        <Field label="Temporary password" error={e.password?.message}><Input type="password" autoComplete="new-password" {...f.register("password")} /></Field>
        <Field label="Role" error={e.role_id?.message}>
          <select {...f.register("role_id")} className="h-9 w-full rounded-md border border-border bg-surface px-2">
            <option value="">Select…</option>
            {roles.data?.map((r) => <option key={r.id} value={r.id}>{r.name}</option>)}
          </select>
        </Field>
        <div className="flex justify-end gap-2 pt-2"><Button type="button" variant="ghost" onClick={onClose}>Cancel</Button><Button type="submit" disabled={m.isPending}>Create user</Button></div>
      </form>
    </Modal>
  );
}

export default function Users() {
  const qc = useQueryClient();
  const me = useMe().data;
  const [page, setPage] = useState(1); const [q, setQ] = useState(""); const [adding, setAdding] = useState(false);
  const [toggle, setToggle] = useState<User | null>(null);
  const can = (p: string) => me?.permissions.includes(p);
  const list = useQuery({ queryKey: ["users", page, q], queryFn: () => api<Page<User>>(`/users?page=${page}&page_size=10${q ? `&q=${encodeURIComponent(q)}` : ""}`), placeholderData: (p) => p });
  const m = useMutation({
    mutationFn: (u: User) => api(`/users/${u.id}`, { method: "PATCH", body: { is_active: !u.is_active } }),
    onSuccess: () => { qc.invalidateQueries({ queryKey: ["users"] }); toast.success("User updated"); },
    onError: (e) => toast.error(e instanceof ApiError ? e.message : "Failed"),
  });
  return (
    <div className="space-y-4">
      <div className="flex items-center justify-between gap-3">
        <h1 className="text-xl font-semibold">Users</h1>
        <div className="flex gap-2">
          <Input placeholder="Search name or email…" aria-label="Search users" value={q} onChange={(e) => { setQ(e.target.value); setPage(1); }} className="w-64" />
          {can("users:create") && <Button onClick={() => setAdding(true)}><Plus size={16} />Add user</Button>}
        </div>
      </div>
      <Card>
        {list.isLoading ? <div className="space-y-2 p-4">{[0, 1, 2, 3].map((i) => <Skeleton key={i} className="h-8" />)}</div>
          : list.isError ? <ErrorState message="Could not load users" onRetry={() => list.refetch()} />
          : list.data!.items.length === 0 ? <Empty title="No users found" hint={q ? "Try a different search." : undefined} />
          : (
            <>
              <div className="overflow-x-auto">
                <table className="w-full text-left">
                  <thead className="border-b border-border text-muted"><tr><th className="px-4 py-2">Name</th><th className="px-4 py-2">Email</th><th className="px-4 py-2">Roles</th><th className="px-4 py-2">Status</th><th /></tr></thead>
                  <tbody className="divide-y divide-border">
                    {list.data!.items.map((u) => (
                      <tr key={u.id}>
                        <td className="px-4 py-2 font-medium">{u.full_name}</td><td className="px-4 py-2">{u.email}</td>
                        <td className="px-4 py-2">{u.roles.map((r) => r.name).join(", ") || "—"}</td>
                        <td className="px-4 py-2"><Badge tone={u.is_active ? "good" : "bad"}>{u.is_active ? "Active" : "Inactive"}</Badge></td>
                        <td className="px-4 py-2 text-right">
                          {can("users:edit") && u.id !== me?.user.id && <Button variant="ghost" onClick={() => setToggle(u)}>{u.is_active ? "Deactivate" : "Activate"}</Button>}
                        </td>
                      </tr>
                    ))}
                  </tbody>
                </table>
              </div>
              <Pager page={list.data!.page} pageSize={list.data!.page_size} total={list.data!.total} onPage={setPage} />
            </>
          )}
      </Card>
      {adding && <CreateUser onClose={() => setAdding(false)} />}
      {toggle && <Confirm title={`${toggle.is_active ? "Deactivate" : "Activate"} user`} body={`${toggle.full_name} will ${toggle.is_active ? "lose" : "regain"} access immediately.`}
        confirmLabel={toggle.is_active ? "Deactivate" : "Activate"} onConfirm={() => m.mutate(toggle)} onClose={() => setToggle(null)} />}
    </div>
  );
}
