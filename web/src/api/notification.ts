// Copyright 2026 Myyurie (https://github.com/Myyurie)
import request from '@/utils/request'

// Display info for channel types: one-to-one with backend consts/channel_const.py.
// Types are a fixed enum shared by both ends; add an entry on each side when adding a channel.
export interface ChannelTypeMeta {
	value: string
	label: string
	desc: string
	icon: string
}

export const CHANNEL_TYPES: ChannelTypeMeta[] = [
	{ value: 'email', label: 'Email', desc: 'SMTP email notification', icon: 'Message' },
	{ value: 'feishu', label: 'Feishu', desc: 'Feishu custom bot', icon: 'Promotion' },
	{ value: 'dingtalk', label: 'DingTalk', desc: 'DingTalk custom bot', icon: 'ChatDotRound' },
	{ value: 'wecom', label: 'WeCom', desc: 'WeCom group bot', icon: 'ChatLineRound' },
	{ value: 'discord', label: 'Discord', desc: 'Discord channel webhook', icon: 'ChatDotRound' },
	{ value: 'slack', label: 'Slack', desc: 'Slack incoming webhook', icon: 'ChatLineRound' },
	{ value: 'mattermost', label: 'Mattermost', desc: 'Mattermost incoming webhook', icon: 'ChatSquare' },
	{ value: 'googlechat', label: 'Google Chat', desc: 'Google Chat space webhook', icon: 'ChatRound' },
	{ value: 'msteams', label: 'Microsoft Teams', desc: 'Teams incoming webhook', icon: 'Connection' },
	{ value: 'twitch', label: 'Twitch', desc: 'Twitch channel chat message', icon: 'VideoCamera' },
	{ value: 'webhook', label: 'Webhook', desc: 'Generic HTTP webhook (POST JSON)', icon: 'Link' }
]

// Unregistered registered-types fall back to the type name to avoid blank rows in the list
export function channelMeta(type: string): ChannelTypeMeta {
	return (
		CHANNEL_TYPES.find(t => t.value === type) ?? {
			value: type,
			label: type,
			desc: '',
			icon: 'Bell'
		}
	)
}

/** Channel config item (JSON structure varies by channel.type, each sub-component defines its own) */
export type ChannelConfigValue = Record<string, any>

export interface ChannelItem {
	id: string
	name: string
	type: string
	config: ChannelConfigValue
	enabled: number
	created_at: string | null
	updated_at: string | null
}

export interface ChannelOption {
	value: string
	label: string
	desc: string
	icon: string
}

export interface ConfigItem {
	id: string
	name: string
	project_ids: string[]
	project_names: string[]
	channel_id: string
	channel_name: string | null
	channel_type: string | null
	levels: string[]
	interval_minutes: number
	dedup_by_error: number
	enabled: number
	active: number
	created_at: string | null
	updated_at: string | null
}

export interface ConfigSetOptions {
	projects: { id: string; name: string }[]
	channels: { id: string; name: string; type: string }[]
	levels: string[]
	default_interval_minutes: number
}

// ========== Notification channels ==========

// Available channel types (only those registered in the engine and actually sendable at runtime)
export function getChannelOptions() {
	return request({
		url: '/notification_channels/getOptions',
		method: 'GET'
	})
}

export function getChannelList(params: {
	skip?: number
	limit?: number
	keyword?: string
	enabled?: boolean
}) {
	return request({
		url: '/notification_channels',
		method: 'GET',
		params
	})
}

export function getChannel(channelId: string) {
	return request({
		url: `/notification_channels/${channelId}`,
		method: 'GET'
	})
}

export function createChannel(
	data: {
		name: string
		type: string
		config: ChannelConfigValue
		enabled?: boolean
	},
	alertOnError = false
) {
	return request({
		url: '/notification_channels',
		method: 'POST',
		data,
		alertOnError
	})
}

// type is immutable; updates only submit name / config / enabled
export function updateChannel(
	channelId: string,
	data: {
		name?: string
		config?: ChannelConfigValue
		enabled?: boolean
	},
	alertOnError = false
) {
	return request({
		url: `/notification_channels/${channelId}`,
		method: 'PATCH',
		data,
		alertOnError
	})
}

// Test channel config: actually send a test message using the form's (possibly unsaved) type + config
export function testChannel(
	data: { type: string; config: ChannelConfigValue },
	alertOnError = false
) {
	return request({
		url: '/notification_channels/test',
		method: 'POST',
		data,
		alertOnError
	})
}

// Soft delete: backend sets enabled to 0, the row is retained
export function deleteChannel(channelId: string) {
	return request({
		url: `/notification_channels/${channelId}`,
		method: 'DELETE'
	})
}

export function restoreChannel(channelId: string) {
	return request({
		url: `/notification_channels/${channelId}/restore`,
		method: 'PATCH'
	})
}

// ========== Notification configs ==========

// Fetch projects / channels / levels all at once, the page sends only one request
export function getConfigSetOptions() {
	return request({
		url: '/notification_configs/setOptions',
		method: 'GET'
	})
}

export function getConfigList(params: {
	skip?: number
	limit?: number
	keyword?: string
	project_id?: string
	enabled?: boolean
}) {
	return request({
		url: '/notification_configs',
		method: 'GET',
		params
	})
}

export function getConfig(configId: string) {
	return request({
		url: `/notification_configs/${configId}`,
		method: 'GET'
	})
}

export function createConfig(
	data: {
		name: string
		project_ids: string[]
		channel_id: string
		levels: string[]
		interval_minutes?: number
		dedup_by_error?: boolean
		enabled?: boolean
	},
	alertOnError = false
) {
	return request({
		url: '/notification_configs',
		method: 'POST',
		data,
		alertOnError
	})
}

export function updateConfig(
	configId: string,
	data: {
		name?: string
		project_ids?: string[]
		channel_id?: string
		levels?: string[]
		interval_minutes?: number
		dedup_by_error?: boolean
		enabled?: boolean
		active?: boolean
	},
	alertOnError = false
) {
	return request({
		url: `/notification_configs/${configId}`,
		method: 'PATCH',
		data,
		alertOnError
	})
}

// Soft delete: backend sets enabled to 0, the row is retained
export function deleteConfig(configId: string) {
	return request({
		url: `/notification_configs/${configId}`,
		method: 'DELETE'
	})
}

export function restoreConfig(configId: string) {
	return request({
		url: `/notification_configs/${configId}/restore`,
		method: 'PATCH'
	})
}
