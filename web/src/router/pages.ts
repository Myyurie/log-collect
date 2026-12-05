// Copyright 2026 Myyurie (https://github.com/Myyurie)
/**
 * Business pages that can be opened by the tab bar / cached by KeepAlive: path -> component name.
 * The component name must match each page's `defineOptions({ name })`, otherwise caching won't work.
 * Login and placeholder pages are not listed here (not part of the tab bar, not cached).
 */
export const PAGE_COMPONENT_NAMES: Record<string, string> = {
	'/home/overview': 'HomeOverview',
	'/project/project': 'ProjectProject',
	'/project/classification': 'ProjectClassification',
	'/log_record': 'LogRecordList',
	'/log_analysis': 'LogAnalysisReport',
	'/notification/channel': 'NotificationChannel',
	'/notification/config': 'NotificationConfig',
	'/llm/provider': 'LlmProvider',
	'/setting/login-log': 'SettingLoginLog',
	'/setting/operation-log': 'SettingOperationLog',
	'/setting/user': 'SettingUser',
	'/setting/system': 'SettingSystem'
}

export function pageName(path: string): string | undefined {
	return PAGE_COMPONENT_NAMES[path]
}
