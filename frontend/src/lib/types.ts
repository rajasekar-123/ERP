export interface Role { id: string; name: string; description: string | null; is_system: boolean; permissions: string[] }
export interface User { id: string; email: string; full_name: string; is_active: boolean; branch_id: string | null; roles: Role[] }
export interface Me { user: User; company_id: string; company_name: string; permissions: string[]; enabled_modules: string[] }
export interface Page<T> { items: T[]; total: number; page: number; page_size: number }
export interface Audit { id: string; user_id: string | null; action: string; entity: string; entity_id: string | null; changes: Record<string, unknown>; created_at: string }
export interface Summary {
  company: string; currency: string; users: { total: number; active: number }; branches: number; roles: number;
  recent_activity: Audit[];
}
export interface PermCatalogue { resources: string[]; actions: string[]; all: string[] }
