// Copyright 2026 Myyurie (https://github.com/Myyurie)
import { defineStore } from 'pinia'
import cache from '@/utils/cache'

export const appStore = defineStore('appStore', {
	state: () => ({
		// whether sidebar is expanded
		sidebarOpened: cache.getSidebarOpened(),
		// internationalization
		language: cache.getLanguage(),
	}),
	actions: {
		setSidebarOpened() {
			this.sidebarOpened = !this.sidebarOpened
			cache.setSidebarOpened(this.sidebarOpened)
		},
		setLanguage(locale: string) {
			this.language = locale
			cache.setLanguage(locale)
		},
	}
})
