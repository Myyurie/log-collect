// Copyright 2026 Myyurie (https://github.com/Myyurie)
import type { MenuItem } from '@/layout/types'

// Sidebar menu config: hardcoded on the frontend, decoupled from backend routing.
// Add/adjust menus directly here; icon takes an Element Plus icon name (or a sprite name under src/icons/svg)
// titleKey maps to the menu.* keys in src/locales/*.ts, rendered in the current language.
export const MENUS: MenuItem[] = [
	{
		id: 2,
		titleKey: 'menu.project',
		icon: 'Project',
		children: [
			{ id: 21, titleKey: 'menu.projectList', path: '/project/project' },
			{ id: 22, titleKey: 'menu.classification', path: '/project/classification' }
		]
	},
	{
		id: 3,
		titleKey: 'menu.logs',
		icon: 'Document',
		children: [
			{ id: 31, titleKey: 'menu.logQuery', path: '/log_record' },
			{ id: 32, titleKey: 'menu.analysis', path: '/log_analysis' }
		]
	},
	{
		id: 4,
		titleKey: 'menu.notification',
		icon: 'Bell',
		children: [
			{ id: 42, titleKey: 'menu.notificationConfig', path: '/notification/config' },
			{
				id: 41,
				titleKey: 'menu.notificationChannel',
				path: '/notification/channel',
				roles: ['super']
			}
		]
	},
	{
		id: 6,
		titleKey: 'menu.systemLog',
		icon: 'SystemLog',
		children: [
			{
				id: 55,
				titleKey: 'menu.loginLog',
				path: '/setting/login-log',
				roles: ['super']
			},
			{
				id: 56,
				titleKey: 'menu.operationLog',
				path: '/setting/operation-log',
				roles: ['super']
			}
		]
	},
	{
		id: 5,
		titleKey: 'menu.settings',
		icon: 'Setting',
		children: [
			{
				id: 54,
				titleKey: 'menu.userManage',
				path: '/setting/user',
				roles: ['super']
			},
			{ id: 51, titleKey: 'menu.llmProvider', path: '/llm/provider' },
			{
				id: 57,
				titleKey: 'menu.systemConfig',
				path: '/setting/system',
				roles: ['super']
			}
		]
	}
]

/**
 * Filter menu by global role: a child's `roles` is a whitelist, omitted means visible to all roles;
 * parent menus with no children after filtering are hidden entirely.
 * Frontend filtering only affects visibility; real enforcement is on the backend (every write endpoint validates independently).
 */
export function filterMenuByRole(role: string | null | undefined): MenuItem[] {
	return MENUS.map(m => {
		if (!m.children?.length) return m
		return { ...m, children: m.children.filter(c => !c.roles || c.roles.includes(role ?? '')) }
	}).filter(m => !m.children || m.children.length > 0)
}
