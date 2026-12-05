// Copyright 2026 Myyurie (https://github.com/Myyurie)
import request from '@/utils/request'

/** Common filter conditions for global log queries: time range filters by created_at, username is an exact match */
export interface AdminLogQuery {
	skip?: number
	limit?: number
	/** Operating user, backend matches by equality (not fuzzy) */
	username?: string
	start_time?: string
	end_time?: string
}

export interface LoginLogItem {
	id: string
	/** Submitted username (the account may not exist) */
	username: string
	/** Matched admin ID, empty if no match */
	admin_id: string | null
	/** 1=success 0=failure */
	success: number
	ip: string | null
	user_agent: string | null
	/** Failure reason */
	message: string | null
	created_at: string | null
}

export interface OperationLogItem {
	id: string
	admin_id: string
	username: string | null
	/** HTTP method */
	method: string | null
	/** Request path */
	path: string | null
	/** Target object (e.g. project_id / user_id) */
	target: string | null
	/** Additional description */
	detail: string | null
	ip: string | null
	/** 1=success 0=failure */
	success: number
	created_at: string | null
}

export function getLoginLogList(params: AdminLogQuery) {
	return request({
		url: '/admin-logs/login',
		method: 'GET',
		params
	})
}

export function getOperationLogList(params: AdminLogQuery) {
	return request({
		url: '/admin-logs/operation',
		method: 'GET',
		params
	})
}
