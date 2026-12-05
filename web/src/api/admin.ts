// Copyright 2026 Myyurie (https://github.com/Myyurie)
import request from '@/utils/request'

/** Global role: super can do platform-level operations; viewer is read-only */
export type GlobalRole = 'super' | 'viewer'

/** Project-level role: one more than global, none (completely invisible) */
export type ProjectRole = 'super' | 'viewer' | 'none'

export interface AdminItem {
	id: string
	username: string
	name: string | null
	email: string | null
	role: GlobalRole | null
	/** Only includes explicitly configured projects; unconfigured projects are derived from global role and don't appear here */
	project_roles: Record<string, ProjectRole>
	enabled: number
	created_at: string | null
	last_login_at: string | null
}

export interface AdminCreatePayload {
	username: string
	password: string
	name?: string
	email?: string
	role: GlobalRole
	project_roles?: Record<string, ProjectRole>
}

/** PATCH semantics: only submitted fields are updated; empty password means unchanged */
export interface AdminUpdatePayload {
	name?: string
	email?: string
	role?: GlobalRole
	project_roles?: Record<string, ProjectRole>
	enabled?: boolean
	password?: string
}

export function getAdminList(params: { skip?: number; limit?: number }) {
	return request({
		url: '/admins',
		method: 'GET',
		params
	})
}

export function getAdmin(adminId: string) {
	return request({
		url: `/admins/${adminId}`,
		method: 'GET'
	})
}

export function createAdmin(data: AdminCreatePayload, alertOnError = false) {
	return request({
		url: '/admins',
		method: 'POST',
		data,
		alertOnError
	})
}

export function updateAdmin(adminId: string, data: AdminUpdatePayload, alertOnError = false) {
	return request({
		url: `/admins/${adminId}`,
		method: 'PATCH',
		data,
		alertOnError
	})
}

export function deleteAdmin(adminId: string) {
	return request({
		url: `/admins/${adminId}`,
		method: 'DELETE'
	})
}
