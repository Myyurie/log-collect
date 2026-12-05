// Copyright 2026 Myyurie (https://github.com/Myyurie)
import request from '@/utils/request'

// Display info for API formats: one-to-one with backend consts/llm_const.py.
// Formats are a fixed enum shared by both ends; add an entry on each side when adding a format.
export interface ApiFormatMeta {
	value: string
	label: string
	base_url_hint: string
}

export const API_FORMATS: ApiFormatMeta[] = [
	{
		value: 'anthropic_messages',
		label: 'Anthropic Messages',
		base_url_hint: 'https://api.anthropic.com'
	},
	{
		value: 'openai_chat_completions',
		label: 'OpenAI Chat Completions',
		base_url_hint: 'https://api.openai.com/v1'
	},
	{
		value: 'openai_responses',
		label: 'OpenAI Responses API',
		base_url_hint: 'https://api.openai.com/v1'
	},
	{
		value: 'google_gemini',
		label: 'Google Gemini',
		base_url_hint: 'https://generativelanguage.googleapis.com'
	}
]

// Unregistered formats fall back to the format name to avoid blank rows in the list
export function formatMeta(value: string): ApiFormatMeta {
	return (
		API_FORMATS.find(f => f.value === value) ?? {
			value,
			label: value,
			base_url_hint: ''
		}
	)
}

export interface ProviderItem {
	id: string
	name: string
	base_url: string
	api_format: string
	api_key: string
	model_list: string[]
	selected_model: string
	/** Whether currently active (globally unique, 1/0 aligns with backend UInt8) */
	selected: number
	/** Whether enabled (0 means soft-deleted) */
	enabled: number
	created_at: string | null
	updated_at: string | null
}

export interface ProviderPayload {
	name: string
	base_url: string
	api_format: string
	api_key: string
	model_list: string[]
	selected_model: string
}

export interface FetchModelsPayload {
	base_url: string
	api_format: string
	/** Masked or omitted: backend uses the saved key by provider_id */
	api_key?: string
	provider_id?: string
}

export function getProviderList(params: {
	skip?: number
	limit?: number
	keyword?: string
	enabled?: boolean
}) {
	return request({
		url: '/llm_providers',
		method: 'GET',
		params
	})
}

export function getProvider(providerId: string) {
	return request({
		url: `/llm_providers/${providerId}`,
		method: 'GET'
	})
}

export function createProvider(data: ProviderPayload, alertOnError = false) {
	return request({
		url: '/llm_providers',
		method: 'POST',
		data,
		alertOnError
	})
}

export function updateProvider(providerId: string, data: Partial<ProviderPayload>, alertOnError = false) {
	return request({
		url: `/llm_providers/${providerId}`,
		method: 'PATCH',
		data,
		alertOnError
	})
}

// Soft delete: backend sets enabled to 0, the row is retained
export function deleteProvider(providerId: string) {
	return request({
		url: `/llm_providers/${providerId}`,
		method: 'DELETE'
	})
}

export function restoreProvider(providerId: string) {
	return request({
		url: `/llm_providers/${providerId}/restore`,
		method: 'PATCH'
	})
}

// Active toggle: enabling a provider makes the backend automatically deactivate the others
export function setProviderSelected(providerId: string, selected: boolean) {
	return request({
		url: `/llm_providers/${providerId}/selected`,
		method: 'PATCH',
		params: { selected }
	})
}

// Fetch model list during add/edit: config may be unsaved, so submit the form's connection info directly
export function fetchProviderModels(data: FetchModelsPayload, alertOnError = false) {
	return request({
		url: '/llm_providers/fetch_models',
		method: 'POST',
		data,
		// Fetching the list hits the external provider API, slower than normal CRUD
		timeout: 35000,
		alertOnError
	})
}
