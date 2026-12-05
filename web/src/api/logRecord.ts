// Copyright 2026 Myyurie (https://github.com/Myyurie)
import request from '@/utils/request'

export interface LogRecordItem {
	id: string
	project_id: string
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
