import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { useEffect, useState } from "react";
import { toast } from "sonner";
import { useMe } from "../components/Layout";
import { Badge, Button, Card, ErrorState, Field, Input, Modal, Skeleton } from "../components/ui";
import { api, ApiError } from "../lib/api";
import type { PermCatalogue, Role } from "../lib/types";

export default function Roles() {
  const qc = useQueryClient();
  const me = useMe().data;
  const roles = useQuery({ queryKey: ["roles"], queryFn: () => api<Role[]>("/roles") });
  const cat = useQuery({ queryKey: ["perms"], queryFn: () => api<PermCatalogue>("/permissions") });
  const [sel, setSel] = useState<string | null>(null);
  const [draft, setDraft] = useState<Set<string>>(new Set());
  const [creating, setCreating] = useState(false); const [name, setName] = useState("");
  const role = roles.data?.find((r) => r.id === sel) ?? null;
  useEffect(() => { if (!sel && roles.data?.length) setSel(roles.data[0].id); }, [roles.data, sel]);
  useEffect(() => { setDraft(new Set(role?.permissions ?? [])); }, [role?.id, role?.permissions.join()]);

  const mine = new Set(me?.permissions ?? []);
  const editable = !!role && role.name !== "Company Admin" && !!me?.permissions.includes("roles:edit");
  const err = (e: unknown) => toast.error(e instanceof ApiError ? e.message : "Failed");
  const save = useMutation({
    mutationFn: () => api(`/roles/${role!.id}`, { method: "PUT", body: { name: role!.name, description: role!.description, permissions: [...draft] } }),
    onSuccess: () => { qc.invalidateQueries({ queryKey: ["roles"] }); toast.success("Role saved"); }, onError: err,
  });
  const create = useMutation({
    mutationFn: () => api<Role>("/roles", { method: "POST", body: { name, permissions: [] } }),
    onSuccess: (r) => { qc.invalidateQueries({ queryKey: ["roles"] }); setSel(r.id); setCreating(false); setName(""); toast.success("Role created"); }, onError: err,
  });
  const del = useMutation({
    mutationFn: () => api(`/roles/${role!.id}`, { method: "DELETE" }),
    onSuccess: () => { setSel(null); qc.invalidateQueries({ queryKey: ["roles"] }); toast.success("Role deleted"); }, onError: err,
  });

  if (roles.isLoading || cat.isLoading) return <Skeleton className="h-64" />;
  if (roles.isError || cat.isError || !cat.data) return <ErrorState message="Could not load roles" onRetry={() => { roles.refetch(); cat.refetch(); }} />;
  const toggle = (p: string) => setDraft((d) => { const n = new Set(d); n.has(p) ? n.delete(p) : n.add(p); return n; });
  const dirty = role && [...draft].sort().join() !== role.permissions.join();

  return (
    <div className="space-y-4">
      <div className="flex items-center justify-between"><h1 className="text-xl font-semibold">Roles & Permissions</h1>
        {me?.permissions.includes("roles:create") && <Button onClick={() => setCreating(true)}>New role</Button>}</div>
      <div className="grid gap-4 lg:grid-cols-[240px_1fr]">
        <Card className="p-2"><ul>{roles.data!.map((r) => (
          <li key={r.id}><button onClick={() => setSel(r.id)} className={`flex w-full items-center justify-between rounded px-3 py-2 text-left ${r.id === sel ? "bg-accent/10 text-accent" : "hover:bg-bg"}`}>
            {r.name}{!r.is_system && <Badge>custom</Badge>}</button></li>))}</ul></Card>
        {role && (
          <Card>
            <div className="flex items-center justify-between border-b border-border px-4 py-3">
              <div className="font-medium">{role.name}</div>
              <div className="flex gap-2">
                {!role.is_system && me?.permissions.includes("roles:delete") && <Button variant="danger" onClick={() => del.mutate()}>Delete</Button>}
                {editable && <Button disabled={!dirty || save.isPending} onClick={() => save.mutate()}>Save changes</Button>}
              </div>
            </div>
            {!editable && <div className="px-4 pt-3 text-muted">This role is read-only for you.</div>}
            <div className="overflow-x-auto p-4">
              <table className="w-full text-left"><thead className="text-muted"><tr><th className="py-1 pr-4">Module</th>{cat.data.actions.map((a) => <th key={a} className="px-2 capitalize">{a}</th>)}</tr></thead>
                <tbody>{cat.data.resources.map((r) => (
                  <tr key={r} className="border-t border-border"><td className="py-1.5 pr-4 capitalize">{r}</td>
                    {cat.data!.actions.map((a) => { const p = `${r}:${a}`; return (
                      <td key={a} className="px-2"><input type="checkbox" aria-label={p} checked={draft.has(p)} disabled={!editable || !mine.has(p)} onChange={() => toggle(p)} /></td>); })}
                  </tr>))}</tbody></table>
              <p className="mt-3 text-xs text-muted">You can only grant permissions you hold yourself.</p>
            </div>
          </Card>
        )}
      </div>
      {creating && <Modal title="New role" onClose={() => setCreating(false)}>
        <form onSubmit={(e) => { e.preventDefault(); create.mutate(); }} className="space-y-3">
          <Field label="Role name"><Input value={name} onChange={(e) => setName(e.target.value)} minLength={2} required /></Field>
          <div className="flex justify-end gap-2"><Button type="button" variant="ghost" onClick={() => setCreating(false)}>Cancel</Button><Button type="submit" disabled={create.isPending}>Create</Button></div>
        </form></Modal>}
    </div>
  );
}
