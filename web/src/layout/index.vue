<script setup lang="ts">
// Copyright 2026 Myyurie (https://github.com/Myyurie)
import { computed, nextTick, onBeforeUnmount, ref, watch } from 'vue'
import { useRoute, useRouter } from 'vue-router'
import { useI18n } from 'vue-i18n'
import { ElMessage } from 'element-plus'
import type { UserInfo } from '@/layout/types'
import { routerStore } from '@/store/modules/router'
import { userStore } from '@/store/modules/user'
import { appStore } from '@/store/modules/app'
import { HOME_PATH, tabsStore } from '@/store/modules/tabs'
import Sidebar from './Sidebar/index.vue'
import SidebarMenu from './Sidebar/components/SidebarMenu.vue'
import SidebarUser from './Sidebar/components/SidebarUser.vue'
import PageTabs from './PageTabs/index.vue'
import SvgIcon from '@/components/SvgIcon/index.vue'

const route = useRoute()
const router = useRouter()
const { t } = useI18n()
const store = routerStore()
const app = appStore()
const tabs = tabsStore()
const user = computed<UserInfo>(() => {
	const info = userStore().user
	return {
		name: info?.username || '',
		nickname: info?.name || info?.username || '',
		avatar: ''
	}
})

// Sidebar collapsed state: from appStore (persisted to localStorage), kept after refresh
const collapsed = computed(() => !app.sidebarOpened)
// Temporary hover expand (peek): in collapsed state, expand temporarily when the mouse slides to the left, collapse again when it leaves
const peeking = ref(false)
const isCollapsed = computed(() => collapsed.value && !peeking.value)

// Menu is preloaded into routerStore by the route guard, read-only here
const menus = computed(() => store.menus)

// Tab bar titles are reverse-looked-up from the menu config by path
const titleMap = computed(() => {
	const map: Record<string, string> = {}
	for (const m of menus.value) {
		for (const c of m.children ?? []) map[c.path] = c.titleKey
		if (m.path) map[m.path] = m.titleKey
	}
	return map
})
const tabItems = computed(() => tabs.toTabs(titleMap.value))

/** Normalize current path: non-business pages like login and placeholder produce no tab and don't participate in caching */
const pagePath = computed(() => (store.pageComponentMap[route.path] ? route.path : ''))

/** KeepAlive cache list: added/removed as tabs open/close, closing destroys the page instance */
const cachedPages = computed(() => tabs.cachedPages)

const contentRef = ref<HTMLElement>()
// KeepAlive cache key of the current page; a change means remount
const pageKey = ref('')
// Scroll position of each tab when switched away. In memory only: after F5 it returns to the top of the page as required
const scrollMemory = new Map<string, number>()

watch(
	() => route.fullPath,
	() => {
		const path = pagePath.value
		if (!path) {
			pageKey.value = ''
			return
		}
		// Register the tab and get the cache key before rendering; same page with a new query automatically rebuilds the instance
		pageKey.value = tabs.track(path, route.fullPath)
	},
	// pre: earlier than child rendering, mounts directly onto the correct cached instance when entering a tab
	{ immediate: true, flush: 'pre' }
)

watch(
	pagePath,
	(path, previous) => {
		if (previous && contentRef.value) scrollMemory.set(previous, contentRef.value.scrollTop)
		if (path) nextTick(() => restoreScroll(path))
	},
	{ flush: 'post' }
)

function restoreScroll(path: string) {
	if (contentRef.value) contentRef.value.scrollTop = scrollMemory.get(path) ?? 0
}

function rememberScroll(path: string) {
	if (contentRef.value && path) scrollMemory.set(path, contentRef.value.scrollTop)
}

/** Refresh current page: change the cache key, old instance is evicted and truly unloaded then rebuilt */
function refreshPage() {
	const path = pagePath.value
	if (!path) return
	tabs.refresh(path)
	pageKey.value = tabs.cacheKey(path)
	scrollMemory.delete(path)
	if (contentRef.value) contentRef.value.scrollTop = 0
	ElMessage.success(t('shell.pageRefreshed'))
}

/** Refresh a specific tab (may be a background tab, naturally a new instance when switched back) */
function refreshTab(path: string) {
	if (path === pagePath.value) refreshPage()
	else tabs.refresh(path)
}

function closeTab(path: string) {
	const isActive = path === pagePath.value
	if (isActive) rememberScroll(path)
	scrollMemory.delete(path)
	const next = tabs.close(path)
	// Only need to navigate when closing the current page; closing a background tab shouldn't interrupt the current page
	if (isActive && next) router.push(next)
}

function closeOthers(path: string) {
	rememberScroll(pagePath.value)
	tabs.closeOthers(path)
	// Clear scroll memory along with the closed tabs
	const kept = new Set([HOME_PATH, path])
	Array.from(scrollMemory.keys()).forEach(k => {
		if (!kept.has(k)) scrollMemory.delete(k)
	})
	if (pagePath.value !== path && pagePath.value !== HOME_PATH) {
		router.push(tabs.pathMap[path] ?? path)
	}
}

function closeAll() {
	rememberScroll(pagePath.value)
	tabs.closeAll()
	scrollMemory.clear()
	if (pagePath.value !== HOME_PATH) router.push(HOME_PATH)
}

function toggleSidebar() {
	app.setSidebarOpened()
	peeking.value = false
}

function peekSidebar() {
	peeking.value = true
}

function unpeekSidebar() {
	peeking.value = false
}

// After F5 the browser also restores scroll itself, conflicting with the tab's scroll memory; handled uniformly by the layout
if ('scrollRestoration' in history) history.scrollRestoration = 'manual'

// Clear tab bar when logging out (local token cleared)
function onStorage(e: StorageEvent) {
	if (e.key === 'token' && !e.newValue) {
		tabs.reset()
		scrollMemory.clear()
	}
}
window.addEventListener('storage', onStorage)
onBeforeUnmount(() => window.removeEventListener('storage', onStorage))
</script>

<template>
	<div class="app-layout" :class="{ collapsed }">
		<!-- Left sidebar -->
		<Sidebar :menus="menus" :user="user" :collapsed="collapsed" @toggle="toggleSidebar" />

		<!-- Right main area -->
		<div class="main">
			<!-- History tabs: keep the white capsule style of the original secondary menu, placed at the top -->
			<PageTabs
				:tabs="tabItems"
				:active-path="pagePath"
				@refresh="refreshTab"
				@close="closeTab"
				@close-others="closeOthers"
				@close-all="closeAll"
			/>
			<main ref="contentRef" class="content">
				<router-view v-slot="{ Component }">
					<keep-alive :include="cachedPages">
						<component :is="Component" :key="pageKey" />
					</keep-alive>
				</router-view>
			</main>
		</div>

		<!-- Collapsed state: top-left pull tab, click to expand permanently (slides in after collapse animation ends) -->
		<Transition name="handle">
			<button v-if="isCollapsed" class="expand-handle" @click="toggleSidebar" :title="t('shell.expandSidebar')">
				<SvgIcon icon="PullTab" class="expand-handle-icon" />
			</button>
		</Transition>
		<!-- Collapsed state: full-height transparent hot zone on the left, hover triggers floating expand -->
		<div v-show="isCollapsed" class="peek-zone" @mouseenter="peekSidebar"></div>

		<!-- Collapsed hover: floating panel, takes no layout space, excludes SidebarTop -->
		<Transition name="peek">
			<aside v-if="collapsed && peeking" class="floating-sidebar" @mouseleave="unpeekSidebar" @click="unpeekSidebar">
				<SidebarMenu :menus="menus" :collapsed="false" />
				<SidebarUser :user="user" :collapsed="false" />
			</aside>
		</Transition>
	</div>
</template>

<style scoped lang="scss">
.app-layout {
	position: relative;
	display: grid;
	grid-template-columns: 220px minmax(0, 1fr);
	grid-template-rows: minmax(0, 1fr);
	height: 100vh;
	overflow: hidden;
	/* Collapse animation driven by grid track interpolation: only the container track changes, avoiding per-frame reflow + full-screen gradient repaint */
	transition: grid-template-columns 0.25s ease;

	&.collapsed {
		grid-template-columns: 0 minmax(0, 1fr);
	}
}

/* Collapsed state: top-left pull tab, same y-axis as the secondary menu's top button, click to expand permanently */
.expand-handle {
	position: absolute;
	left: 0;
	/* PageTabs 50px + secondary menu 56px, the pull tab is centered at their boundary */
	top: 80px;
	z-index: 11;
	display: flex;
	align-items: center;
	justify-content: center;
	width: 26px;
	height: 48px;
	border: none;
	background: transparent;
	color: var(--text-muted);
	font-size: 22px;
	cursor: pointer;
}

/* Pull tab icon rotated 90° counterclockwise */
.expand-handle-icon {
	transform: rotate(-90deg);
}

/* Pull tab enter: after the grid collapse animation (0.25s) ends, slide in from the left edge */
.handle-enter-active {
	transition: transform 0.25s ease 0.25s;
}
.handle-enter-from {
	transform: translateX(-100%);
}
.handle-leave-active {
	transition: transform 0.15s ease;
}
.handle-leave-to {
	transform: translateX(-100%);
}

/* Collapsed state: full-height transparent hot zone on the left, hover triggers floating expand */
.peek-zone {
	position: absolute;
	left: 0;
	top: 0;
	bottom: 0;
	width: 20px;
	z-index: 10;
}

/* Collapsed hover: floating panel, overlays on content, doesn't push content */
.floating-sidebar {
	position: absolute;
	left: 0;
	top: 0;
	bottom: 0;
	width: 220px;
	z-index: 12;
	display: flex;
	flex-direction: column;
	background: var(--bg-sidebar);
	border-right: 1px solid var(--line-strong);
	box-shadow: 2px 0 12px rgba(31, 35, 41, 0.12);
}

/* Floating panel slides in from the left */
.peek-enter-active {
	transition: transform 0.18s ease;
}
.peek-enter-from {
	transform: translateX(-100%);
}
.peek-leave-active {
	transition: transform 0.18s ease;
}
.peek-leave-to {
	transform: translateX(-100%);
}

.main {
	display: flex;
	flex-direction: column;
	min-width: 0;
	/* Grey-white base tone: solid color is most raster-efficient, radial gradient ambient light removed */
	background: var(--bg-page);
}

.content {
	flex: 1;
	padding: 16px;
	overflow-y: auto;
	/* Solid grey-white background: sets off the white cards, also most raster-efficient */
	background: var(--bg-page);
}
</style>
