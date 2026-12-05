// Copyright 2026 Myyurie (https://github.com/Myyurie)
import request from '@/utils/request'

export interface OverviewKpi {
	today_total: number
	today_error: number
	today_warn: number
	today_sent_notification: number
	project_count: number
	/** Number of log files currently being monitored (within the scope of visible enabled projects) */
	monitored_files: number
}

export interface OverviewHealth {
	/** **Real** capacity of the disk the project resides on (host machine perspective, reflects actual risk) */
	host_disk_path: string
	host_disk_total: number
	host_disk_free: number
	host_disk_used_percent: number
	/** ClickHouse total usage (all databases) */
	ch_total_bytes: number
	/** Whether the log collection process is running (determined by app process heartbeat) */
	collector_running: boolean
	/** Collection status (three states): running=collecting normally / init=initial scan in progress / stopped=stopped */
	collector_status: 'running' | 'init' | 'stopped'
	/** Collection latency (seconds): maximum wait from new log hitting disk to being discovered. Tiers are determined by the frontend */
	collector_latency_seconds: number
	cpu_percent: number
	cpu_cores: number
	memory_used_percent: number
	memory_total: number
	memory_used: number
}

export interface OverviewTrendPoint {
	time: string
	levels: Record<string, number>
}

export interface OverviewErrorLog {
	id: string
	project_id: string
	/** Project name; falls back to project_id when the project is deleted or not registered */
	project_name: string
	/** First several characters of the log content after flattening line breaks */
	preview: string
	timestamp: string
}

export interface OverviewNotification {
	id: string
	title: string | null
	level: string | null
	status: string | null
	error: string | null
	created_at: string
}

export interface OverviewData {
	collected_at: string
	kpi: OverviewKpi
	health: OverviewHealth
	trend: OverviewTrendPoint[]
	latest_errors: OverviewErrorLog[]
	latest_notifications: OverviewNotification[]
}

export function getOverview() {
	return request({
		url: '/overview',
		method: 'GET'
	})
}
