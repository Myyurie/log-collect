// Copyright 2026 Myyurie (https://github.com/Myyurie)
/**
 * Log analysis report status constants.
 *
 * Values map one-to-one to backend consts/analysis_const.py, keep both in sync when changing.
 * Pages and the API layer take statuses uniformly from here, do not scatter literals.
 */
export const ANALYSIS_STATUS = {
	running: 'running',
	done: 'done',
	failed: 'failed'
} as const

export type AnalysisStatus = (typeof ANALYSIS_STATUS)[keyof typeof ANALYSIS_STATUS]

/** Status display info: i18n key + Element Plus tag type */
export const ANALYSIS_STATUS_META: Record<
	AnalysisStatus,
	{ labelKey: string; tagType: 'warning' | 'success' | 'danger' }
> = {
	[ANALYSIS_STATUS.running]: { labelKey: 'analysis.status.running', tagType: 'warning' },
	[ANALYSIS_STATUS.done]: { labelKey: 'analysis.status.done', tagType: 'success' },
	[ANALYSIS_STATUS.failed]: { labelKey: 'analysis.status.failed', tagType: 'danger' }
}

/** Log level options (multi-select, only error selected by default) */
export const ANALYSIS_LEVELS = [
	{ value: 'debug', label: 'debug' },
	{ value: 'info', label: 'info' },
	{ value: 'warn', label: 'warn' },
	{ value: 'error', label: 'error' }
] as const

/** Analysis progress polling interval (milliseconds) */
export const ANALYSIS_POLL_INTERVAL = 2500
