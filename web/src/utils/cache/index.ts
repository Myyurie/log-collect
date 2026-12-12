// Copyright 2026 Myyurie (https://github.com/Myyurie)
import { Storage } from '@/utils/storage'
import CacheKey from '@/utils/cache/key'

// Cache
class Cache {
	getToken = (): string => {
		return Storage.getItem(CacheKey.TokenKey) || ''
	}

	setToken = (value: string) => {
		Storage.setItem(CacheKey.TokenKey, value)
	}

	getRefreshToken = (): string => {
		return Storage.getItem(CacheKey.RefreshTokenKey) || ''
	}

	setRefreshToken = (value: string) => {
		Storage.setItem(CacheKey.RefreshTokenKey, value)
	}

	getTokenExpireAt = (): number => {
		return Number(Storage.getItem(CacheKey.TokenExpireAtKey)) || 0
	}

	setTokenExpireAt = (value: number) => {
		Storage.setItem(CacheKey.TokenExpireAtKey, value)
	}

	getLanguage = (): string => {
		const stored = Storage.getItem(CacheKey.LangKey)
		if (stored) return stored
		// First visit: match the browser's system language. zh* -> Chinese, ja* -> Japanese, en* -> English;
		// if none of the supported languages match, fall back to English.
		const langs = navigator.languages?.length ? navigator.languages : [navigator.language]
		for (const lang of langs) {
			const v = (lang || '').toLowerCase()
			if (v.startsWith('zh')) return 'zh-CN'
			if (v.startsWith('ja')) return 'ja'
			if (v.startsWith('en')) return 'en'
		}
		return 'en'
	}

	setLanguage = (value: string) => {
		Storage.setItem(CacheKey.LangKey, value)
	}

	getTheme = (): string => {
		return Storage.getItem(CacheKey.ThemeKey) || 'light'
	}

	setTheme = (value: string) => {
		Storage.setItem(CacheKey.ThemeKey, value)
	}

	getSidebarOpened = (): boolean => {
		return Storage.getItem(CacheKey.SidebarOpenedKey) ?? true
	}

	setSidebarOpened = (value: boolean) => {
		Storage.setItem(CacheKey.SidebarOpenedKey, value)
	}

	/** id of a report actively dismissed via "New analysis" (scoped by account, independent across accounts) */
	getAnalysisDismissed = (adminId: string): string => {
		if (!adminId) return ''
		return Storage.getItem(`${CacheKey.AnalysisDismissedKey}:${adminId}`) || ''
	}

	setAnalysisDismissed = (adminId: string, reportId: string) => {
		if (!adminId) return
		Storage.setItem(`${CacheKey.AnalysisDismissedKey}:${adminId}`, reportId)
	}

	/** Opened tab addresses (scoped by account, independent across accounts) */
	getTabs = (adminId: string): string[] => {
		if (!adminId) return []
		const stored = Storage.getItem(`${CacheKey.TabsKey}:${adminId}`)
		return Array.isArray(stored) ? stored : []
	}

	setTabs = (adminId: string, fullPaths: string[]) => {
		if (!adminId) return
		Storage.setItem(`${CacheKey.TabsKey}:${adminId}`, fullPaths)
	}
}

export default new Cache()
