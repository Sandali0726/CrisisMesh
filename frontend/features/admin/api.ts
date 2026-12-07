import {api} from '@/lib/api-client';
import type {components} from '@/types/api.generated';
export type Profile = components['schemas']['Profile'];
export type Role = components['schemas']['Role'];
export type Audit = components['schemas']['Audit'];
export const users = (offset: number) => api<components['schemas']['ProfilePage']>(`/admin/users?limit=25&offset=${offset}`);
export const logs = (offset: number) => api<components['schemas']['AuditPage']>(`/admin/audit-logs?limit=25&offset=${offset}`);
export const changeRole = (id: string, role: Role) => api<Profile>(`/admin/users/${encodeURIComponent(id)}/role`, {method:'PATCH',body:JSON.stringify({role})});
