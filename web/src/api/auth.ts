// Copyright 2026 Myyurie (https://github.com/Myyurie)
import request from '@/utils/request'

export interface TokenData {
	access_token: string
	refresh_token: string
	token_type: string
	expires_in: number
	refresh_expires_in: number
}

export function login(data: { username: string; password: string }) {
	return request({
		url: '/auth/login',
		method: 'POST',
		data,
	})
}

/** Whether first-time initialization is needed (no enabled super admin in the database yet) */
export function getSetupStatus() {
	return request({
		url: '/auth/setup-status',
		method: 'GET',
		silent: true
	})
}

/** First-time super admin initialization; email is the account */
export function setup(data: { email: string; password: string }) {
	return request({
		url: '/auth/setup',
		method: 'POST',
		data,
		silent: true
	})
}

export function refreshToken(data: { refresh_token: string }) {
	return request({
		url: '/auth/refresh',
		method: 'POST',
		data,
	})
}

export function logout() {
	return request({
		url: '/auth/logout',
		method: 'POST',
	})
}

export function changePassword(data: { old_password: string; new_password: string }) {
	return request({
		url: '/auth/change-password',
		method: 'POST',
		data,
	})
}

export interface AdminInfo {
	id: number
	username: string
	name: string | null
	email: string | null
	role: string | null
	/** Explicitly configured project permissions; unconfigured projects are derived from role */
	project_roles: Record<string, string>
	/** Global super is true: can perform platform-level operations (create/delete projects, user management) */
	unrestricted: boolean
	/** Currently writable project ids; all projects when unrestricted is true */
	writable_project_ids: string[]
	last_login_at: string | null
}

export function getAdminInfo() {
	return request({
		url: '/auth/me',
		method: 'GET',
	})
}
