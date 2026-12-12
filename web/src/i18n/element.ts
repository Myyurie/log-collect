// Copyright 2026 Myyurie (https://github.com/Myyurie)
/**
 * Element Plus locale binding.
 *
 * Element Plus is installed with a plain object, which cannot switch reactively afterwards; here we use a reactive
 * config object instead. provideGlobalConfig tracks it as a dependency internally, so switching locale re-renders components.
 */
import { reactive, type App } from 'vue'
import { provideGlobalConfig } from 'element-plus'
import zhCn from 'element-plus/es/locale/lang/zh-cn.mjs'
import en from 'element-plus/es/locale/lang/en.mjs'
import ja from 'element-plus/es/locale/lang/ja.mjs'
import cache from '@/utils/cache'
import { currentLocale, setI18nLocale, type AppLocale } from './index'

function elementLocale(locale: AppLocale) {
	if (locale === 'ja') return ja
	return locale === 'en' ? en : zhCn
}

const elementConfig = reactive({ locale: elementLocale(currentLocale()) })

export function setupElementLocale(app: App): void {
	provideGlobalConfig(elementConfig, app, true)
}

/** Switch locale: update vue-i18n + Element Plus + local cache + <html lang> together */
export function applyLocale(locale: AppLocale): void {
	setI18nLocale(locale)
	elementConfig.locale = elementLocale(locale)
	cache.setLanguage(locale)
	document.documentElement.setAttribute('lang', locale)
}
