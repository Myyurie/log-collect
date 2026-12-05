// Copyright 2026 Myyurie (https://github.com/Myyurie)
import request from '@/utils/request'

export interface ClassificationItem {
	id: string
	project_id: string
	rule_id: string | null
	name: string
	category: string | null
	match_pattern: string | null
	keywords: string | null
	keyword_mode: 'any' | 'all'
	level: string
	level_value: number
	priority: number
	enabled: number
	created_at: string | null
	updated_at: string | null
}

export function getClassificationList(params: {
	project_id: string
	skip?: number
	limit?: number
	keyword?: string
	enabled?: boolean
}) {
	return request({
		url: '/classifications',
		method: 'GET',
		params
	})
}

export function createClassification(
	data: {
		project_id: string
		name: string
		category?: string | null
		match_pattern?: string | null
		keywords?: string | null
		keyword_mode?: 'any' | 'all'
		level?: string
		priority?: number
		rule_id?: string
		enabled?: boolean
	},
	options: { alertOnError?: boolean; silent?: boolean } = {}
) {
	return request({
		url: '/classifications',
		method: 'POST',
		data,
		...options
	})
}

export function updateClassification(
	classificationId: string,
	data: {
		name?: string
		category?: string | null
		match_pattern?: string | null
		keywords?: string | null
		keyword_mode?: 'any' | 'all'
		level?: string
		priority?: number
		rule_id?: string
		enabled?: boolean
	},
	alertOnError = false
) {
	return request({
		url: `/classifications/${classificationId}`,
		method: 'PATCH',
		data,
		alertOnError
	})
}

// Soft delete: backend sets enabled to 0, the row is retained
export function deleteClassification(classificationId: string) {
	return request({
		url: `/classifications/${classificationId}`,
		method: 'DELETE'
	})
}
