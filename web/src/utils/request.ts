// Copyright 2026 Myyurie (https://github.com/Myyurie)
import axios from 'axios'
import { ElMessage, ElMessageBox } from 'element-plus'
import cache from '@/utils/cache'
import i18n from '@/i18n'
import store from '@/store'

// Write-type requests can set a flag on config: business errors use a modal, queries still use a toast
declare module 'axios' {
	export interface AxiosRequestConfig {
		/** Business errors shown via modal */
		alertOnError?: boolean
		/** Fully silent, caller aggregates notifications itself */
		silent?: boolean
	}
}

const baseURL = import.meta.env.VITE_API_URL as string

// Main instance: business requests
const service = axios.create({
	baseURL,
	timeout: 60000,
	headers: { 'Content-Type': 'application/json;charset=UTF-8' },
})

// Refresh-only instance: no response interceptor attached, avoids recursive refresh on refresh failure
const refreshService = axios.create({
	baseURL,
	timeout: 60000,
	headers: { 'Content-Type': 'application/json;charset=UTF-8' },
})

// Request interceptor: attach Bearer token
service.interceptors.request.use(
	(config: any) => {
		const token = cache.getToken()
		if (token) {
			config.headers.Authorization = 'Bearer ' + token
		}
		// Language is read directly from current i18n state: takes effect on subsequent requests immediately after switching
		config.headers['Accept-Language'] = cache.getLanguage()
		return config
	},
	error => {
		return Promise.reject(error)
	}
)

// Login redirect debounce: concurrent 401s are handled only once
let redirecting = false

function handleUnauth(message: string) {
	// Clear cache and store in sync to avoid the guard reading a stale token and redirecting repeatedly
	cache.setToken('')
	cache.setRefreshToken('')
	cache.setTokenExpireAt(0)
	stopTokenRefresh()
	store.userStore?.setToken('')
	store.userStore?.setUser(null)

	// Already on the login page (e.g. wrong password): only notify, don't redirect
	if (location.hash.startsWith('#/login')) {
		if(message != ''){
			ElMessage.error(message )
		}
		return
	}
	if (redirecting) return
	redirecting = true
	if(message != ''){
		ElMessage.error(message )
	}
	location.hash = '#/login'
	setTimeout(() => (redirecting = false), 1000)
}

// On concurrent 401s share the same refresh, so refresh token rotation doesn't invalidate each other
let refreshing: Promise<string> | null = null

async function refreshAccessToken(): Promise<string> {
	if (refreshing) return refreshing

	refreshing = (async () => {
		const refreshTokenValue = cache.getRefreshToken()
		if (!refreshTokenValue) {
			throw new Error('no refresh token')
		}
		// Bare axios: the refresh endpoint itself must not go through the interceptor, otherwise failures recurse
		const { data } = await refreshService.post('/auth/refresh', {
			refresh_token: refreshTokenValue,
		})
		if (data.code !== 0) {
			throw new Error(data.message || i18n.global.t('common.refreshTokenFailed'))
		}
		const tokens = data.data
		store.userStore?.setToken(tokens.access_token)
		cache.setRefreshToken(tokens.refresh_token)
		cache.setTokenExpireAt(Date.now() + tokens.expires_in * 1000)
		// Unified entry for active/passive refresh: reschedule the next active refresh after a successful renewal
		scheduleTokenRefresh()
		return tokens.access_token as string
	})()

	try {
		return await refreshing
	} finally {
		refreshing = null
	}
}

// ---------- Active refresh: renew access token before it expires ----------

// Advance margin: trigger refresh when less than 60s remain until expiry
const REFRESH_AHEAD_MS = 60_000
let refreshTimer: number | null = null

export function scheduleTokenRefresh() {
	if (refreshTimer !== null) {
		clearTimeout(refreshTimer)
		refreshTimer = null
	}
	if (!cache.getToken() || !cache.getRefreshToken()) return
	const expireAt = cache.getTokenExpireAt()
	if (!expireAt) return

	const delay = expireAt - REFRESH_AHEAD_MS - Date.now()
	if (delay <= 0) {
		// Already within the advance window, refresh immediately; failures aren't notified, left to passive 401 fallback
		refreshAccessToken().catch(() => {})
		return
	}
	refreshTimer = window.setTimeout(() => {
		refreshTimer = null
		refreshAccessToken().catch(() => {})
	}, delay)
}

export function stopTokenRefresh() {
	if (refreshTimer !== null) {
		clearTimeout(refreshTimer)
		refreshTimer = null
	}
}

// Background tab timers are throttled, recalculate once when returning to foreground
document.addEventListener('visibilitychange', () => {
	if (!document.hidden) scheduleTokenRefresh()
})

/** Whether this request has already been replayed or should not be replayed */
function isRefreshable(config: any): boolean {
	if (!config || config.__isRetry || !cache.getRefreshToken()) return false
	// Refresh/logout endpoints themselves are not replayed
	const url = config.url || ''
	return !url.includes('/auth/refresh') && !url.includes('/auth/logout')
}

function handle401(errorOrRes: any): Promise<any> {
	const config = errorOrRes?.config
	if (!isRefreshable(config)) {
		handleUnauth('')
		return Promise.reject(errorOrRes)
	}
	config.__isRetry = true
	return refreshAccessToken()
		.then(token => {
			config.headers = { ...config.headers, Authorization: 'Bearer ' + token }
			return service.request(config)
		})
		.catch(() => {
			// Refresh failed: session fully expired, clear everything and redirect to login
			handleUnauth(i18n.global.t('common.loginExpired'))
			return Promise.reject(errorOrRes)
		})
}

// Business error notifications: write-type use a modal, query-type use a toast. Modals queue serially to avoid stacking on concurrency
let errorBoxOpen = false
const pendingErrors: string[] = []

function showErrorBox(message: string) {
	pendingErrors.push(message)
	if (errorBoxOpen) return
	errorBoxOpen = true
	const showNext = () => {
		const next = pendingErrors.shift()
		if (!next) {
			errorBoxOpen = false
			return
		}
		ElMessageBox.alert(next, i18n.global.t('common.operationFailed'), {
			type: 'error',
			confirmButtonText: i18n.global.t('common.gotIt')
		})
			.catch(() => {})
			.finally(showNext)
	}
	showNext()
}

function notifyError(config: any, message: string, providerMissing = false) {
	if (config?.silent) return
	if (providerMissing) {
		showProviderMissing(message)
		return
	}
	if (config?.alertOnError) showErrorBox(message)
	else ElMessage.error(message)
}

/**
 * AI provider missing: show a confirmation box, cancel stays on the current page, confirm navigates to the "AI model provider" config page.
 * Uses native location instead of router: the request layer should not depend on the router instance.
 */
function showProviderMissing(message: string) {
	if (errorBoxOpen) {
		// If a dialog is already queued, don't stack another, avoiding multiple popups from repeated clicks
		return
	}
	errorBoxOpen = true
	ElMessageBox.confirm(message, i18n.global.t('common.aiProviderMissing'), {
		type: 'warning',
		confirmButtonText: i18n.global.t('common.goConfigure'),
		cancelButtonText: i18n.global.t('common.cancel')
	})
		.then(() => {
			location.hash = '#/llm/provider'
		})
		.catch(() => {})
		.finally(() => {
			errorBoxOpen = false
		})
}

// Response interceptor
service.interceptors.response.use(
	(response: any) => {
		const res = response.data
		// Unified backend structure: { code, message, data }, code === 0 means success
		if (res.code === 0) {
			return res
		}
		if (res.code === 401) {
			return handle401({ ...res, config: response.config })
		}
		notifyError(
			response.config,
			res.message || i18n.global.t('common.requestFailed'),
			!!res.provider_missing
		)
		return Promise.reject(res)
	},
	(error: any) => {
		// Business exceptions (401/403/422 etc.) return an HTTP status code + unified structure from the backend
		const res = error.response?.data
		if (error.response?.status === 401) {
			return handle401({ ...res, config: error.config })
		}
		notifyError(
			error.config,
			res?.message || error.message || i18n.global.t('common.networkError'),
			!!res?.provider_missing
		)
		return Promise.reject(res || error)
	}
)

// Export axios instance
export default service
