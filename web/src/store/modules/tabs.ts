// Copyright 2026 Myyurie (https://github.com/Myyurie)
import { nextTick } from 'vue'
import { defineStore } from 'pinia'
import cache from '@/utils/cache'
import type { TabItem } from '@/layout/types'
import { routerStore } from './router'
import { userStore } from './user'

/** Fixed home page: cannot be closed, always leftmost */
export const HOME_PATH = '/home/overview'

type TabRecord = { path: string; fullPath: string }

/**
 * Opened tabs. Only route addresses are stored; page state is held in KeepAlive memory,
 * so after F5 the tabs remain but page filters/forms return to their initial state.
 */
export const tabsStore = defineStore('tabsStore', {
	state: () => ({
		// Each tab stores the full address (including query), so parameters are restored when switching back
		items: [] as TabRecord[],
		// Refresh count per page, part of the KeepAlive cache key: +1 means a new instance
		refreshEpoch: {} as Record<string, number>,
		// Component names currently being rebuilt: temporarily removed from include to force KeepAlive to unload the old instance
		rebuilding: [] as string[],
		// Which account tabs have been restored for, avoiding re-reading localStorage on every navigation
		restoredFor: '',
	}),
	getters: {
		__adminId: () => userStore().user?.id ?? '',
		pathMap(): Record<string, string> {
			return Object.fromEntries(this.items.map(it => [it.path, it.fullPath]))
		},
		/** Cache list. KeepAlive's include matches by component name, so paths can only be reverse-looked-up to component names here */
		cachedPages(): string[] {
			const map = routerStore().pageComponentMap
			return this.items
				.map(it => map[it.path])
				.filter((name): name is string => !!name && !this.rebuilding.includes(name))
		},
	},
	actions: {
		/** Restore the tab bar from localStorage after F5 / account switch (page data itself is not restored) */
		restore() {
			const adminId = this.__adminId
			if (!adminId || this.restoredFor === adminId) return
			this.restoredFor = adminId
			this.refreshEpoch = {}
			this.rebuilding = []
			const known = routerStore().pageComponentMap
			this.items = cache
				.getTabs(adminId)
				.map(fullPath => ({ path: fullPath.split('?')[0], fullPath }))
				.filter(it => known[it.path])
			if (!this.items.some(it => it.path === HOME_PATH)) {
				this.items.unshift({ path: HOME_PATH, fullPath: HOME_PATH })
			}
			this.persist()
		},
		persist() {
			cache.setTabs(this.__adminId, this.items.map(it => it.fullPath))
		},
		/**
		 * Register a tab synchronously before navigation commits, returns the cache key the page should currently have.
		 * When the same page's address changes (e.g. navigating with a query), the instance is rebuilt automatically so the new params take effect.
		 */
		track(path: string, fullPath: string): string {
			if (!routerStore().pageComponentMap[path]) return ''
			if (!this.items.some(it => it.path === HOME_PATH)) {
				this.items.unshift({ path: HOME_PATH, fullPath: HOME_PATH })
			}
			const existing = this.items.find(it => it.path === path)
			if (!existing) {
				this.items.push({ path, fullPath })
			} else if (existing.fullPath !== fullPath) {
				existing.fullPath = fullPath
				this.refresh(path)
			}
			this.persist()
			return this.cacheKey(path)
		},
		/** Close and return the tab address to switch to next (right neighbor first, then left neighbor) */
		close(path: string): string | null {
			if (path === HOME_PATH) return null
			const index = this.items.findIndex(it => it.path === path)
			if (index < 0) return null
			this.items.splice(index, 1)
			this.persist()
			return (this.items[index] ?? this.items[index - 1])?.fullPath ?? HOME_PATH
		},
		closeOthers(path: string) {
			this.items = this.items.filter(it => it.path === HOME_PATH || it.path === path)
			this.persist()
		},
		closeAll() {
			this.items = this.items.filter(it => it.path === HOME_PATH)
			this.persist()
		},
		/**
		 * Refresh a single page: change the cache key to rebuild the page; also briefly remove the component name from include,
		 * so KeepAlive truly unloads the old instance (stopping polling and other side effects), then re-includes it.
		 */
		refresh(path: string) {
			const name = routerStore().pageComponentMap[path]
			if (!name) return
			this.refreshEpoch[path] = (this.refreshEpoch[path] ?? 0) + 1
			if (!this.rebuilding.includes(name)) this.rebuilding.push(name)
			nextTick().then(() => {
				this.rebuilding = this.rebuilding.filter(n => n !== name)
			})
		},
		/** KeepAlive cache key: path + refresh count */
		cacheKey(path: string): string {
			return `${path}#${this.refreshEpoch[path] ?? 0}`
		},
		/** List used for tab bar rendering */
		toTabs(titleMap: Record<string, string>): TabItem[] {
			return this.items.map((it, index) => ({
				id: index,
				path: it.path,
				fullPath: it.fullPath,
				titleKey: titleMap[it.path] ?? 'menu.home'
			}))
		},
		reset() {
			this.items = []
			this.refreshEpoch = {}
			this.rebuilding = []
			this.restoredFor = ''
		},
	},
})
