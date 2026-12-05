// Copyright 2026 Myyurie (https://github.com/Myyurie)
export interface MenuChild {
	id: number
	/** i18n key (e.g. menu.overview), rendered via t() in the current language */
	titleKey: string
	path: string
	/** Whitelist of visible global roles; omitted means visible to all roles. See store/modules/router.ts for filtering */
	roles?: string[]
}

/** Tab bar entry: one route path per tab, fullPath carries the query (params restored when switching back) */
export interface TabItem {
	id: number
	path: string
	fullPath: string
	titleKey: string
}

export interface MenuItem {
	id: number
	/** i18n key (e.g. menu.project), rendered via t() in the current language */
	titleKey: string
	icon?: string
	path?: string
	children?: MenuChild[]
}

export interface UserInfo {
	name: string
	nickname: string
	avatar?: string
}
