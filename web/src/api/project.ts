// Copyright 2026 Myyurie (https://github.com/Myyurie)
import request from '@/utils/request'
import type { RuleEnginePayload } from './ruleEngine'

export interface RuleEngineItem extends Required<Pick<RuleEnginePayload, 'priority'>> {
	id: string
	project_id: string
	name: string
	filename_pattern: string | null
	split_pattern: string | null
	date_formats: string[]
	timezone: string | null
	default_level: string | null
	enabled: number
	created_at: string | null
	updated_at: string | null
}

export interface ContainerItem {
	id: string
	project_id: string
	container_name: string
	stdout_level: string | null
	stderr_level: string | null
	last_ns: number
	enabled: number
}

export interface ProjectItem {
	id: string
	name: string
	source_type: 'file' | 'container'
	root_path: string | null
	description: string | null
	enabled: number
	init_load: number
	init_load_max: number
	rule_engine: RuleEngineItem | null
	container: ContainerItem | null
	created_at: string | null
	updated_at: string | null
	/** Number of files matching the current filename rule; -1 for container type, frontend shows `/` */
	file_count: number
	last_active_at: string | null
}

export interface ProjectFileItem {
	id: string
	filename: string
	/** Real path on the host machine */
	host_path: string
	updated_at: string | null
	record_count: number
}

/** Rule engine date format options: format string + example rendered with the current time */
export interface DateFormatOption {
	format: string
	example: string
}

export interface SelectOption {
	value: string
	label: string
}

export interface ProjectSetOptions {
	timezones: SelectOption[]
	default_timezone: string
	levels: string[]
	default_level: string
	source_types: SelectOption[]
}

export interface ContainerPayload {
	container_name: string
	stdout_level?: string
	stderr_level?: string
}

export interface ContainerOption {
	value: string
	label: string
	state: string
	status: string
}

// Container dropdown: source data comes from the docker-api container list
export function getContainerOptions() {
	return request({
		url: '/docker/containers/options',
		method: 'GET'
	})
}

// Dropdown options (timezone / log level), data source is backend core/timezone_options.py and consts/level_const.py
export function getSetOptions() {
	return request({
		url: '/projects/setOptions',
		method: 'GET'
	})
}

// Project dropdown options (id + name), used by project selectors on other pages. Filtered by current user permissions
export function getProjectOptions() {
	return request({
		url: '/projects/getOptions',
		method: 'GET'
	})
}

// All projects (no permission filtering), used only by the project permission matrix in user management, requires super
export function getAllProjectOptions() {
	return request({
		url: '/projects/getAllOptions',
		method: 'GET'
	})
}

export function getProjectList(params: {
	skip?: number
	limit?: number
	keyword?: string
	enabled?: boolean
}) {
	return request({
		url: '/projects',
		method: 'GET',
		params
	})
}

export function getProject(projectId: string) {
	return request({
		url: `/projects/${projectId}`,
		method: 'GET'
	})
}

export function createProject(
	data: {
		name: string
		source_type?: 'file' | 'container'
		root_path?: string
		description?: string
		init_load?: boolean
		init_load_max?: number
		rule_engine?: RuleEnginePayload
		container?: ContainerPayload
	},
	alertOnError = false
) {
	return request({
		url: '/projects',
		method: 'POST',
		data,
		alertOnError
	})
}

// rule_engine semantics: omitted = unchanged; {} = clear; {...} = create or overwrite
// source_type cannot be changed after creation
export function updateProject(
	projectId: string,
	data: {
		name?: string
		root_path?: string
		description?: string
		init_load?: boolean
		init_load_max?: number
		enabled?: boolean
		rule_engine?: RuleEnginePayload
		container?: ContainerPayload
	},
	alertOnError = false
) {
	return request({
		url: `/projects/${projectId}`,
		method: 'PATCH',
		data,
		alertOnError
	})
}

// Delete is a soft delete: backend sets enabled to 0, the row is retained
export function deleteProject(projectId: string) {
	return request({
		url: `/projects/${projectId}`,
		method: 'DELETE'
	})
}

// Date format options: formats are dropdown candidates, demos are examples for the description area (covering all directives).
// When formats are passed, examples for those custom formats are also returned (%b/%B etc. are locale-dependent and must be rendered by the backend).
export function getDateFormatOptions(formats?: string[]) {
	return request({
		url: '/projects/dateFormatOptions',
		method: 'GET',
		params: formats?.length ? { formats: formats.join('|') } : {}
	})
}

// Monitored file details: file list filtered by the current filename rule, supports pagination and filename search
export function getProjectFiles(
	projectId: string,
	params: { skip?: number; limit?: number; keyword?: string }
) {
	return request({
		url: `/projects/${projectId}/files`,
		method: 'GET',
		params
	})
}
