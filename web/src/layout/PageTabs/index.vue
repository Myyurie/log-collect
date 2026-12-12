<script setup lang="ts">
// Copyright 2026 Myyurie (https://github.com/Myyurie)
import { computed, nextTick, onBeforeUnmount, onMounted, ref } from 'vue'
import { useRouter } from 'vue-router'
import { useI18n } from 'vue-i18n'
import { Close, Refresh, CircleClose, FolderDelete, HomeFilled } from '@element-plus/icons-vue'
import type { TabItem } from '@/layout/types'
import { HOME_PATH } from '@/store/modules/tabs'
import TabScroll from './components/TabScroll.vue'

/**
 * History tab bar of opened pages. The secondary menu has moved into the left sidebar, so the original secondary menu's capsule style is reused here.
 */
const props = defineProps<{ tabs: TabItem[]; activePath: string }>()
const emit = defineEmits<{
	(e: 'refresh', path: string): void
	(e: 'close', path: string): void
	(e: 'close-others', path: string): void
	(e: 'close-all'): void
}>()

const router = useRouter()
const { t } = useI18n()
const tabScrollRef = ref<InstanceType<typeof TabScroll>>()
const tabRefs = ref<Record<string, HTMLElement | null>>({})

// ========== Context menu ==========
const menu = ref({ visible: false, x: 0, y: 0, path: '' })
const menuTarget = computed(() => props.tabs.find(tab => tab.path === menu.value.path))
const isHomeMenu = computed(() => menu.value.path === HOME_PATH)
const canCloseOther = computed(() => props.tabs.length > (isHomeMenu.value ? 1 : 2))

const MENU_ITEMS = [
	{ key: 'refresh', labelKey: 'shell.refreshTab', icon: Refresh },
	{ key: 'close', labelKey: 'shell.closeTab', icon: Close },
	{ key: 'closeOthers', labelKey: 'shell.closeOtherTabs', icon: CircleClose },
	{ key: 'closeAll', labelKey: 'shell.closeAllTabs', icon: FolderDelete, danger: true }
] as const
type MenuKey = (typeof MENU_ITEMS)[number]['key']

function openMenu(e: MouseEvent, path: string) {
	e.preventDefault()
	menu.value = { visible: true, x: e.clientX, y: e.clientY, path }
	nextTick(clampMenu)
}

/** Pull the menu inward when near an edge to avoid overflowing the viewport */
function clampMenu() {
	const el = document.querySelector<HTMLElement>('.page-tab-menu')
	const width = el?.offsetWidth ?? 168
	const height = el?.offsetHeight ?? 44
	const padding = 8
	menu.value.x = Math.min(menu.value.x, window.innerWidth - width - padding)
	menu.value.y = Math.min(menu.value.y, window.innerHeight - height - padding)
}

function hideMenu() {
	menu.value.visible = false
}

function onMenuSelect(key: MenuKey) {
	const path = menu.value.path
	hideMenu()
	if (key === 'refresh') emit('refresh', path)
	else if (key === 'close') emit('close', path)
	else if (key === 'closeOthers') emit('close-others', path)
	else emit('close-all')
}

function isDisabled(key: MenuKey): boolean {
	if (key === 'close') return isHomeMenu.value
	if (key === 'closeOthers') return !canCloseOther.value
	return false
}

// ========== Click and scroll sync ==========
function activate(tab: TabItem) {
	if (tab.fullPath !== router.currentRoute.value.fullPath) router.push(tab.fullPath)
}

function registerTabRef(path: string, el: unknown) {
	tabRefs.value[path] = (el as HTMLElement | null) ?? null
}

/** After tabs are added/removed/activated, scroll the current tab into view */
function syncScroll() {
	nextTick(() => {
		tabScrollRef.value?.refresh()
		tabScrollRef.value?.scrollIntoView(tabRefs.value[props.activePath])
	})
}

defineExpose({ syncScroll })

function onGlobalPointerDown(e: MouseEvent) {
	if (menu.value.visible && !(e.target as HTMLElement).closest('.page-tab-menu')) hideMenu()
}
function onGlobalKeydown(e: KeyboardEvent) {
	if (e.key === 'Escape') hideMenu()
}

onMounted(() => {
	window.addEventListener('pointerdown', onGlobalPointerDown, true)
	window.addEventListener('keydown', onGlobalKeydown)
	window.addEventListener('resize', hideMenu)
	window.addEventListener('blur', hideMenu)
})
onBeforeUnmount(() => {
	window.removeEventListener('pointerdown', onGlobalPointerDown, true)
	window.removeEventListener('keydown', onGlobalKeydown)
	window.removeEventListener('resize', hideMenu)
	window.removeEventListener('blur', hideMenu)
})
</script>

<template>
	<div class="page-tabs">
		<TabScroll ref="tabScrollRef" class="page-tabs-scroll">
			<div
				v-for="tab in tabs"
				:key="tab.path"
				:ref="el => registerTabRef(tab.path, el)"
				class="page-tab"
				:class="{ active: tab.path === activePath }"
				@click="activate(tab)"
				@contextmenu="openMenu($event, tab.path)"
			>
				<el-icon v-if="tab.path === HOME_PATH" class="page-tab-icon"><HomeFilled /></el-icon>
				<span class="page-tab-title">{{ t(tab.titleKey) }}</span>
				<button
					v-if="tab.path !== HOME_PATH"
					class="page-tab-close"
					type="button"
					:title="t('shell.closeTab')"
					@click.stop="emit('close', tab.path)"
				>
					<el-icon><Close /></el-icon>
				</button>
			</div>
		</TabScroll>

		<!-- Star link pinned to the top-right; English text intentionally not translated -->
		<a
			class="star-link"
			href="https://github.com/Myyurie/log-collect"
			target="_blank"
			rel="noopener noreferrer"
		>
			<svg class="star-icon" viewBox="0 0 24 24" width="15" height="15" aria-hidden="true">
				<path
					d="M12 2.5l2.9 6.1 6.6.9-4.8 4.6 1.2 6.6L12 17.5 6.1 20.7l1.2-6.6L2.5 9.5l6.6-.9L12 2.5z"
					fill="currentColor"
				/>
			</svg>
			<span>Star for me</span>
		</a>
	</div>

	<!-- Context menu is teleported to body to avoid being clipped by the tab bar's overflow -->
	<Teleport to="body">
		<div
			v-if="menu.visible && menuTarget"
			class="page-tab-menu"
			:style="{ left: menu.x + 'px', top: menu.y + 'px' }"
			@contextmenu.prevent
		>
			<button
				v-for="item in MENU_ITEMS"
				:key="item.key"
				class="page-tab-menu-item"
				:class="{ danger: item.danger }"
				type="button"
				:disabled="isDisabled(item.key)"
				@click="onMenuSelect(item.key)"
			>
				<el-icon><component :is="item.icon" /></el-icon>
				<span>{{ t(item.labelKey) }}</span>
			</button>
		</div>
	</Teleport>
</template>

<style scoped lang="scss">
/* History tab bar: reuses the original secondary menu's white capsule style */
.page-tabs {
	display: flex;
	align-items: center;
	height: 60px;
	padding: 0 16px;
	background: var(--bg-card);
	border-bottom: 1px solid var(--line-strong);
	box-shadow: 0 1px 4px rgba(31, 35, 41, 0.04);
	flex-shrink: 0;
}

.page-tabs-scroll {
	flex: 1;
	min-width: 0;
}

/* Top-right star link: English label, deliberately not i18n */
.star-link {
	flex-shrink: 0;
	display: inline-flex;
	align-items: center;
	gap: 5px;
	margin-left: 12px;
	padding: 5px 11px;
	border-radius: 8px;
	background: var(--bg-card);
	box-shadow: inset 0 0 0 1px var(--line-tab);
	font-size: 13px;
	font-weight: 600;
	color: var(--text-tab);
	text-decoration: none;
	white-space: nowrap;
	transition:
		color 0.18s,
		background 0.18s,
		box-shadow 0.18s,
		transform 0.08s;

	&:hover {
		color: var(--el-color-warning);
		background: var(--primary-fill-soft);
		box-shadow: inset 0 0 0 1px var(--primary-border);
	}

	&:active {
		transform: scale(0.97);
	}
}

.star-icon {
	color: var(--el-color-warning);
}

.page-tab {
	display: flex;
	align-items: center;
	gap: 6px;
	flex-shrink: 0;
	height: 34px;
	padding: 0 10px 0 14px;
	/* Even unselected tabs have a faint border, telling the user this is a clickable block.
	   Use an inner border (box-shadow inset) rather than border, so no 1px jitter when toggling active state */
	border-radius: 8px;
	background: var(--bg-card);
	box-shadow: inset 0 0 0 1px var(--line-tab);
	font-size: 14px;
	line-height: 1;
	color: var(--text-tab);
	cursor: pointer;
	white-space: nowrap;
	transition:
		background 0.2s,
		color 0.2s,
		box-shadow 0.2s;

	&:hover {
		color: var(--primary-color);
		background: var(--primary-fill-soft);
		box-shadow: inset 0 0 0 1px var(--primary-border);
	}

	&.active {
		background: var(--grad-primary);
		color: #ffffff;
		font-weight: 600;
		box-shadow:
			inset 0 0 0 1px transparent,
			0 3px 10px rgba(61, 140, 255, 0.35);

		&:hover {
			color: #ffffff;
			background: var(--grad-primary-hover);
		}
	}
}

/* Home icon: same color as text, follows the white text in active state */
.page-tab-icon {
	flex-shrink: 0;
	font-size: 15px;
}

/* Close button: always visible but has no background; light grey circle only appears when actually hovering the button */
.page-tab-close {
	display: flex;
	align-items: center;
	justify-content: center;
	width: 17px;
	height: 17px;
	padding: 0;
	border: none;
	border-radius: 50%;
	background: transparent;
	color: inherit;
	font-size: 10px;
	cursor: pointer;
	opacity: 0.55;
	transition:
		opacity 0.15s,
		background 0.15s;

	.page-tab:hover &,
	.page-tab.active & {
		opacity: 0.8;
	}

	&:hover {
		opacity: 1;
		background: rgba(31, 35, 41, 0.12);
	}

	.page-tab.active & {
		opacity: 0.85;

		&:hover {
			opacity: 1;
			background: rgba(255, 255, 255, 0.26);
		}
	}
}
</style>

<style lang="scss">
/* Context menu is teleported to body, cannot use scoped */
.page-tab-menu {
	position: fixed;
	z-index: 3000;
	min-width: 168px;
	padding: 5px;
	background: var(--bg-card);
	border: 1px solid var(--line-soft);
	border-radius: var(--radius-md);
	box-shadow: var(--shadow-raised);
}

.page-tab-menu-item {
	display: flex;
	align-items: center;
	gap: 8px;
	width: 100%;
	padding: 8px 10px;
	border: none;
	border-radius: var(--radius-sm);
	background: transparent;
	font-size: 13px;
	color: var(--text-strong);
	text-align: left;
	cursor: pointer;
	transition:
		background 0.15s,
		color 0.15s;

	/* Add a separator line before "Close all" to distinguish it from the three normal actions */
	&.danger {
		position: relative;
		margin-top: 5px;
	}

	&.danger::before {
		content: '';
		position: absolute;
		left: 4px;
		right: 4px;
		top: -3px;
		height: 1px;
		background: var(--line-soft);
	}

	.el-icon {
		font-size: 14px;
		color: var(--primary-color);
	}

	&:hover {
		background: var(--primary-light);
		color: var(--primary-deep);
	}

	&.danger .el-icon {
		color: var(--el-color-danger);
	}

	&.danger:hover {
		background: var(--el-color-danger-light-9);
		color: var(--el-color-danger);
	}

	&:disabled {
		opacity: 0.4;
		cursor: not-allowed;

		&:hover {
			background: transparent;
			color: var(--text-strong);
		}

		.el-icon {
			color: var(--text-faint);
		}
	}
}
</style>
