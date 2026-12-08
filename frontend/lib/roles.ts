import type { components } from '../types/api.generated';
export const roles = ['citizen','coordinator','responder','admin'] as const;
export type Role = typeof roles[number];
export const homes: Record<Role,string> = {citizen:'/citizen',coordinator:'/command',responder:'/responder',admin:'/admin'};
export function isRole(v: unknown): v is Role {return typeof v==='string' && roles.some(r=>r===v)}
export function allowed(actual:Role, required:Role){return actual===required;}
export type Principal=components['schemas']['Principal'];
