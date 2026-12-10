// Copyright 2026 Myyurie (https://github.com/Myyurie)
import request from '@/utils/request'

/** Rule engine config inferred by AI, fields map one-to-one to the rule options on the project edit page */
export interface RuleSuggestResult {
	/** Whether the logs contain a date; if false, date formats are meaningless, only the split pattern is filled */
	has_date: boolean
	split_pattern: string
	/** Formats selected by AI from the system built-ins */
	matched_formats: string[]
	/** Formats written by AI when built-ins don't cover them */
	custom_formats: string[]
	/** Merged result of the two above, used directly in the form */
	date_formats: string[]
	/** Inferred basis, shown to the user to decide whether to adopt */
	reason: string
}

// Paste log text to let AI infer the rule engine config. Calls an external LLM, so the timeout is relaxed
export function suggestRule(logText: string) {
	return request({
		url: '/ai/rule_suggest',
		method: 'POST',
		data: { log_text: logText },
		timeout: 180000,
		alertOnError: true
	})
}

/** A classification suggested by AI, fields map one-to-one to the classification edit form */
export interface SuggestedClassification {
	/** base=level-based fallback base classification (lower priority); refined=problem-specific refined classification */
	kind: 'base' | 'refined'
	name: string
	category: string
	match_pattern: string
	keywords: string
	level: 'debug' | 'info' | 'warn' | 'error'
	priority: number
	/** Determination basis, shown to the user to decide whether to adopt */
	reason: string
}

export interface ClassificationSuggestResult {
	/** Already sorted by priority descending */
	items: SuggestedClassification[]
	reason: string
}

// Combine the project's rule engine config + log samples to have AI suggest classifications to create
export function suggestClassifications(projectId: string, logText: string, requirement = '') {
	return request({
		url: '/ai/classification_suggest',
		method: 'POST',
		data: { project_id: projectId, log_text: logText, requirement },
		timeout: 180000,
		alertOnError: true
	})
}

/** Filename matching regex inferred by AI from samples; match results are measured server-side */
export interface FilenamePatternResult {
	pattern: string
	/** Matched "want to match" samples */
	matched: string[]
	/** Missed "want to match" samples, normally empty */
	missed: string[]
	/** Falsely matched "do not want to match" samples, normally empty */
	excluded_hit: string[]
	reason: string
}

// Derive a matching regex from filename examples; include is required, exclude is for exclusion, e.g. .gz / .bak
export function suggestFilenamePattern(includeNames: string[], excludeNames: string[]) {
	return request({
		url: '/ai/filename_pattern_suggest',
		method: 'POST',
		data: { include_names: includeNames, exclude_names: excludeNames },
		timeout: 180000,
		alertOnError: true
	})
}
