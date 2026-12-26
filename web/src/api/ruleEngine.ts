// Copyright 2026 Myyurie (https://github.com/Myyurie)
export interface RuleEnginePayload {
	name?: string
	filename_pattern?: string
	split_pattern?: string
	/** Date format list: extraction regexes are derived by the backend, tried in order; empty = all system defaults */
	date_formats?: string[]
	/** Smart date-from-filename: off by default; when on, a missing body date is inferred from path/filename */
	smart_date_enabled?: boolean
	/** Custom path date format (strptime); only effective when smart_date_enabled is off */
	path_date_format?: string
	timezone?: string
	default_level?: string
	priority?: number
}

export interface DateFormatOption {
	format: string
	example: string
}
