// Copyright 2026 Myyurie (https://github.com/Myyurie)
import { createRouter, createWebHashHistory } from 'vue-router'
import { ElMessage } from 'element-plus'
import store from '@/store'
import i18n from '@/i18n'
import { getSetupStatus } from '@/api/auth'

const router = createRouter({
	history: createWebHashHistory(),
	routes: [
		{
			path: '/',
			redirect: '/home/overview'
		},
		{
			path: '/login',
			name: 'Login',
			component: () => import('@/views/auth/login.vue'),
			meta: { layout: 'blank' }
		},
		{
			path: '/setup',
			name: 'Setup',
			component: () => import('@/views/auth/setup.vue'),
			meta: { layout: 'blank' }
		},
		{
			path: '/home/overview',
			name: 'HomeOverview',
			component: () => import('@/views/home/overview.vue')
		},
		{
			path: '/project/project',
			name: 'ProjectProject',
			component: () => import('@/views/project/project/index.vue')
		},
		{
			path: '/project/classification',
			name: 'ProjectClassification',
			component: () => import('@/views/project/classification/index.vue')
		},
		{
			path: '/log_record',
			name: 'LogRecordList',
			component: () => import('@/views/log_record/index.vue')
		},
		{
			path: '/log_analysis',
			name: 'LogAnalysisReport',
			component: () => import('@/views/log_record/analysis.vue')
		},
		{
			path: '/notification/channel',
			name: 'NotificationChannel',
			component: () => import('@/views/notification/channel/index.vue'),
			meta: { superOnly: true }
		},
		{
			path: '/notification/config',
			name: 'NotificationConfig',
			component: () => import('@/views/notification/config/index.vue')
		},
		{
			path: '/llm/provider',
			name: 'LlmProvider',
			component: () => import('@/views/llm/provider/index.vue')
		},
		{
			path: '/setting/login-log',
			name: 'SettingLoginLog',
			component: () => import('@/views/setting/login-log/index.vue'),
			meta: { superOnly: true }
		},
		{
			path: '/setting/operation-log',
			name: 'SettingOperationLog',
			component: () => import('@/views/setting/operation-log/index.vue'),
			meta: { superOnly: true }
		},
		{
			path: '/setting/user',
			name: 'SettingUser',
			component: () => import('@/views/setting/user/index.vue'),
			meta: { superOnly: true }
		},
		{
			path: '/setting/system',
			name: 'SettingSystem',
			component: () => import('@/views/setting/system/index.vue'),
			meta: { superOnly: true }
		},
		// Unregistered menu paths fall through to a placeholder page
		{
			path: '/:pathMatch(.*)*',
			name: 'Placeholder',
			component: () => import('@/views/placeholder.vue')
		}
	]
})

// Whitelist: accessible even without a token
const whiteList = ['/login', '/setup']

// First-time setup status cache: switching accounts/logout does not change setup status, check once
let setupChecked = false
let needsSetup = false

async function ensureSetupChecked(): Promise<void> {
	if (setupChecked) return
	try {
		const res = await getSetupStatus()
		needsSetup = Boolean(res.data?.needs_setup)
	} catch {
		// Status endpoint failed (e.g. backend not ready): treat as "initialized" and proceed to the login page as usual
		needsSetup = false
	}
	setupChecked = true
}

/** Called by the setup page after initialization completes, to avoid the cached "pending setup" bouncing the login page back */
export function markSetupCompleted(): void {
	needsSetup = false
	setupChecked = true
}

// Before route load
router.beforeEach(async (to, _from, next) => {
	const userStore = store.userStore
	const routerStore = store.routerStore

	// Not logged in and no super admin in the database yet: go to setup for everything except the setup page
	await ensureSetupChecked()
	if (needsSetup && !userStore.token) {
		if (to.path === '/setup') next()
		else next('/setup')
		return
	}

	// Without a token, only the whitelist is allowed through
	if (!userStore.token) {
		if (to.path === '/setup') {
			next('/login')
		} else if (whiteList.includes(to.path)) {
			next()
		} else {
			next('/login')
		}
		return
	}

	if (to.path === '/login') {
		next('/')
		return
	}

	// If user info doesn't exist, fetch it first (including permission fields), then build the menu from it
	if (!userStore.user?.id) {
		try {
			await userStore.getUserInfoAction()
		} catch (e: any) {
			if (e?.code === 401) next('/login')
			return
		}
	}

	// Filter menu by role; role may differ after switching accounts, the store decides internally whether to rebuild
	await routerStore.setMenuJson()

	// Restore tab bar from cache after F5 (first entry/account switch also come here, restore is idempotent)
	store.tabsStore.restore()

	// Super-admin-only pages: blocked here on the frontend, backend endpoints have independent validation
	if (to.meta.superOnly && !userStore.isSuper) {
		ElMessage.error(i18n.global.t('errors.error.permission.super_required'))
		next(false)
		return
	}

	next()
})

export default router
