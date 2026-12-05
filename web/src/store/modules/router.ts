// Copyright 2026 Myyurie (https://github.com/Myyurie)
import { defineStore } from 'pinia'
import type { MenuItem } from '@/layout/types'
import { filterMenuByRole } from '@/api/menu'
import { PAGE_COMPONENT_NAMES } from '@/router/pages'
import { userStore } from './user'

export const routerStore = defineStore('routerStore', {
	state: () => ({
		// Sidebar menu, configured in src/api/menu.ts (decoupled from backend routing), filtered by current user role and stored
		menuJson: [] as MenuItem[],
		// Which role the menu was built for. Must rebuild when switching accounts (role change), otherwise the previous account's menu is reused
		menuRole: '' as string,
	}),
	getters: {
		menus: state => state.menuJson,
		/** Path -> component name, the tab bar uses it to translate paths into the KeepAlive include list */
		pageComponentMap: () => PAGE_COMPONENT_NAMES,
	},
	actions: {
		async setMenuJson() {
			const role = userStore().user?.role ?? ''
			if (this.menuJson.length && this.menuRole === role) return
			this.menuJson = filterMenuByRole(role)
			this.menuRole = role
		},
	},
})
