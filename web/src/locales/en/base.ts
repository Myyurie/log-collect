// Copyright 2026 Myyurie (https://github.com/Myyurie)
/**
 * English messages. Keys mirror locales/zh-CN.ts one-to-one.
 */
export default {
	// ===== Common =====
	common: {
		confirm: 'Confirm',
		cancel: 'Cancel',
		save: 'Save',
		reset: 'Reset',
		search: 'Search',
		refresh: 'Refresh',
		loading: 'Loading',
		empty: 'No data',
		scrollLeft: 'Scroll left (or use the mouse wheel)',
		scrollRight: 'Scroll right (or use the mouse wheel)',
		underConstruction: 'This page is under construction',
		refreshTokenFailed: 'Failed to refresh token',
		loginExpired: 'Session expired, please sign in again',
		requestFailed: 'Request failed',
		networkError: 'Network error, please try again later',
		invalidEmail: 'Invalid email address',
		passwordTooShort: 'Password must be at least {len} characters',
		passwordNeedLetterDigit: 'Password must contain both letters and digits',
		close: 'Close',
		operationFailed: 'Operation failed',
		gotIt: 'Got it',
		aiProviderMissing: 'AI provider not configured',
		goConfigure: 'Go to Settings',
		unit: {
			item: 'items',
			count: 'total',
			piece: 'items'
		}
	},


	// ===== Sidebar menu =====
	menu: {
		home: 'Home',
		overview: 'Overview',
		project: 'Projects',
		projectList: 'My Projects',
		classification: 'Log Classification',
		logs: 'Logs',
		logQuery: 'Log Search',
		analysis: 'Analysis Reports',
		notification: 'Notifications',
		notificationConfig: 'Configs',
		notificationChannel: 'Channels',
		systemLog: 'System Logs',
		loginLog: 'Login Logs',
		operationLog: 'Operation Logs',
		settings: 'Settings',
		userManage: 'User Management',
		llmProvider: 'AI Providers',
		systemConfig: 'System Settings',
		noChild: 'This menu has no sub pages'
	},

	// ===== Layout shell =====
	shell: {
		refresh: 'Refresh',
		pageRefreshed: 'Page refreshed',
		expandSidebar: 'Expand sidebar',
		collapseSidebar: 'Collapse sidebar',
		home: 'Home',
		refreshTab: 'Refresh this tab',
		closeTab: 'Close this tab',
		closeOtherTabs: 'Close other tabs',
		closeAllTabs: 'Close all tabs'
	},

	// ===== User menu =====
	user: {
		changePassword: 'Change Password',
		changeLanguage: 'Language',
		logout: 'Sign Out',
		loggedOut: 'Signed out',
		notLoggedIn: 'Not signed in',
		passwordChanged: 'Password changed. Please sign in again.',
		languageZh: '简体中文',
		languageEn: 'English',
		languageJa: '日本語',
		themeLight: 'Light Mode',
		themeDark: 'Dark Mode'
	},

	// ===== Overview =====
	overview: {
		title: 'Overview',
		updatedAt: 'Updated at {time}',

		kpi: {
			todayTotal: 'Logs Today',
			todayError: 'Errors Today',
			todayWarn: 'Warnings Today',
			todaySent: 'Alerts Today',
			projectCount: 'Active Projects',
			monitoredFiles: 'Monitored Files'
		},

		health: {
			panelTitle: 'Health',
			collectorTitle: 'Log Collector',
			collectorRunning: 'Collector is running normally',
			collectorInit: 'Collector is initializing: scanning and registering log files',
			// Medium latency (yellow): above LATENCY_OK_SECONDS
			collectorFair: 'Collector is moderately delayed',
			badgeFair: 'High latency',
			// Poor latency (orange): above LATENCY_SLOW_SECONDS
			collectorPoor: 'Collector is significantly delayed',
			badgePoor: 'Very high latency',
			// Appends ", collection latency X" after {status}
			collectorWithLatency: '{status}, collection latency {latency}',
			collectorStopped: 'Collector is not running, please check it',
			badgeRunning: 'Running',
			badgeInit: 'Initializing',
			badgeStopped: 'Stopped',
			diskTotal: 'Total',
			diskFree: 'Free',
			chUsed: 'ClickHouse usage',
			diskLabel: 'Disk {path}',
			cpuCores: 'Logical cores',
			cpuLoad: 'Current load',
			cpuLabel: 'CPU Load',
			memUsed: 'Used',
			memTotal: 'Total',
			memLabel: 'Memory'
		},

		trend: {
			title: '24-Hour Log Trend',
			subtitle: 'Stacked by level',
			empty: 'No logs in the last 24 hours',
			seriesUnit: '{value} items'
		},

		latestErrors: {
			title: 'Latest Errors',
			more: 'View all',
			empty: 'No error logs'
		},

		latestNotifications: {
			title: 'Recent Alerts',
			empty: 'No alert records',
			statusSent: 'Sent',
			statusFailed: 'Failed'
		}
	},

	// ===== Backend error messages (keys match main/i18n/catalog.py) =====
	errors: {
		'error.internal': 'Internal server error',
		'error.validation.failed': 'Invalid request parameters',
		'error.auth.invalid_token': 'Invalid or expired token',
		'error.auth.session_expired': 'Session expired, please sign in again',
		'error.auth.credentials_stale': 'Credentials are no longer valid, please sign in again',
		'error.auth.bad_credentials': 'Incorrect username or password',
		'error.auth.locked': 'Too many attempts. Account temporarily locked, please try again later.',
		'error.permission.denied': 'Permission denied',
		'error.permission.super_required': 'Super administrator required',
		'error.not_found.project': 'Project not found',
		'error.not_found.resource': 'Resource not found',
		'error.project.type_immutable': 'Project type cannot be changed after creation',
		'error.project.container_no_root_path': 'Container projects do not use a log root path',
		'error.project.container_no_rule_engine': 'Container projects do not use the rule engine',
		'error.classification.matcher_required':
			'At least one of match pattern and keywords is required'
	}
}
