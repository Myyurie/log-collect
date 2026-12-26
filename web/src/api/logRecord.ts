// Copyright 2026 Myyurie (https://github.com/Myyurie)
import request from '@/utils/request'

export interface LogRecordItem {
	id: string
	project_id: string
	/** Project display name resolved by the backend (may be null if the project was deleted) */
	project_name: string | null
	file_id: string
	rule_id: string | null
	classification_id: string | null
	timestamp: string
	collected_at: string | null
	level: string
	level_value: number
	/** Preview of the first 30 characters in the list, full text in the detail view */
	content: string
	message: string | null
	filename: string | null
	extra: string | null
}

export function getLogList(params: {
	skip?: number
	limit?: number
	project_id?: string
	level?: string
	start_time?: string
	end_time?: string
	/** Supports * and ? wildcards */
	filename?: string
	content?: string
	/** content treated as RE2 regex instead of literal contains */
	content_regex?: boolean
}) {
	return request({
		url: '/log-records',
		method: 'GET',
		params
	})
}

export function getLogDetail(recordId: string) {
	return request({
		url: `/log-records/${recordId}`,
		method: 'GET'
	})
}

export interface IntegratedLogs {
	total: number
	truncated: boolean
	limit: number
	files: string[]
	items: LogRecordItem[]
}

// Integrated view: full content of all matched logs + distinct file list (same filters as the list)
export function getIntegratedLogs(params: {
	limit?: number
	project_id?: string
	level?: string
	start_time?: string
	end_time?: string
	filename?: string
	content?: string
	content_regex?: boolean
}) {
	return request({
		url: '/log-records/integrated',
		method: 'GET',
		params
	})
}
