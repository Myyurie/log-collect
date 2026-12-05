// Copyright 2026 Myyurie (https://github.com/Myyurie)
import request from '@/utils/request'

export interface SystemConfig {
	log_retention_days: number
}

export function getSystemConfig() {
	return request({
		url: '/system/config',
		method: 'GET'
	})
}

export function updateSystemConfig(data: Partial<SystemConfig>) {
	return request({
		url: '/system/config',
		method: 'PUT',
		data
	})
}
