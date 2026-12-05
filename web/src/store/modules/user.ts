// Copyright 2026 Myyurie (https://github.com/Myyurie)
import { defineStore } from 'pinia'
import { login, logout, getAdminInfo, type AdminInfo } from '@/api/auth'
import { scheduleTokenRefresh, stopTokenRefresh } from '@/utils/request'
import cache from '@/utils/cache'

export const userStore = defineStore('userStore', {
	state: () => ({
		user: null as AdminInfo | null,
		token: cache.getToken(),
	}),
	getters: {
		/** Global super: the sole credential for platform-level operations (user management, create/delete projects, enable/disable projects) */
		isSuper(state): boolean {
			return !!state.user?.unrestricted
		},
		/** Set of currently writable project ids, used for button visibility and pre-submit checks */
		writableProjectIds(state): Set<string> {
			return new Set(state.user?.writable_project_ids ?? [])
		},
	},
	actions: {
		setUser(val: AdminInfo | null) {
			this.user = val
		},
		setToken(val: string) {
			this.token = val
			cache.setToken(val)
		},
		// User login: store access token in store + cache, refresh token is only cached
		async loginAction(loginForm: { username: string; password: string }) {
			const res = await login(loginForm)
			this.setToken(res.data.access_token)
			cache.setRefreshToken(res.data.refresh_token)
			cache.setTokenExpireAt(Date.now() + res.data.expires_in * 1000)
			scheduleTokenRefresh()
		},
		// Get current logged-in admin info
		async getUserInfoAction() {
			const res = await getAdminInfo()
			this.setUser(res.data)
		},
		// User logout
		async logoutAction() {
			try {
				await logout()
			} finally {
				this.clearLocal()
			}
		},
		/** Whether the current user can write to a given project. When unrestricted is true, all projects are writable */
		canWriteProject(projectId: string): boolean {
			if (!projectId) return false
			return this.isSuper || this.writableProjectIds.has(projectId)
		},
		/**
		 * Whether all projects in a set are writable. Used for objects bound to multiple projects (e.g. notification configs):
		 * if any project is not writable the whole thing is immutable, consistent with backend notification_config_service.
		 */
		canWriteAllProjects(projectIds: string[]): boolean {
			if (!projectIds.length) return false
			return this.isSuper || projectIds.every(id => this.writableProjectIds.has(id))
		},
		/** Whether there is any writable project: determines whether "create" entry points appear */
		canWriteAnyProject(): boolean {
			return this.isSuper || this.writableProjectIds.size > 0
		},
		// Clear only local state (token / user info / timers), do not call the logout endpoint.
		// After a password change all tokens are invalidated, calling logout would just get a 401
		clearLocal() {
			stopTokenRefresh()
			cache.setTokenExpireAt(0)
			this.setUser(null)
			this.setToken('')
			cache.setRefreshToken('')
		},
	},
})
