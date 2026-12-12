// Copyright 2026 Myyurie (https://github.com/Myyurie)
/**
 * i18n setup: the locale is persisted in localStorage (cache.getLanguage).
 * Locale switching drives Element Plus component text via elementLocaleRef in src/i18n/element.ts.
 */
import { createI18n } from 'vue-i18n'
import en from '@/locales/en'
import zhCN from '@/locales/zh-CN'
import ja from '@/locales/ja'
import cache from '@/utils/cache'

export type AppLocale = 'zh-CN' | 'en' | 'ja'

export const SUPPORTED_LOCALES: { value: AppLocale }[] = [
	{ value: 'zh-CN' },
	{ value: 'en' },
	{ value: 'ja' }
]

export function normalizeLocale(raw: string | null | undefined): AppLocale {
	if (!raw) return 'en'
	const v = raw.toLowerCase()
	if (v.startsWith('zh')) return 'zh-CN'
	if (v.startsWith('ja')) return 'ja'
	if (v.startsWith('en')) return 'en'
	return 'en'
}

const initial = normalizeLocale(cache.getLanguage())

export const i18n = createI18n({
	legacy: false,
	globalInjection: true,
	// Backend message keys themselves contain dots (e.g. 'error.auth.session_expired' in the error catalog);
	// without flatJson they would be treated as nested paths and fail to resolve
	flatJson: true,
	locale: initial,
	fallbackLocale: 'en',
	messages: { 'zh-CN': zhCN, en, ja }
})

/** Current locale (reactive) */
export function currentLocale(): AppLocale {
	return normalizeLocale(i18n.global.locale.value)
}

/** Switch only the vue-i18n locale; see element.ts for Element Plus switching */
export function setI18nLocale(locale: AppLocale): void {
	i18n.global.locale.value = locale
}

document.documentElement.setAttribute('lang', initial)

export default i18n
