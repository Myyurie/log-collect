<script setup lang="ts">
// Copyright 2026 Myyurie (https://github.com/Myyurie)
import { computed } from 'vue'
import { useRoute, useRouter } from 'vue-router'
import { useI18n } from 'vue-i18n'
import type { MenuItem } from '@/layout/types'
import SvgIcon from '@/components/SvgIcon/index.vue'

const props = defineProps<{ menus: MenuItem[]; collapsed: boolean }>()

const route = useRoute()
const router = useRouter()
const { t } = useI18n()

const activePath = computed(() => route.path)

/** First-level menu that the current route hits: auto-expands on page entry (el-menu's uniqueOpened collapses the others) */
function parentIdOf(path: string): string {
	const parent = props.menus.find(m =>
		m.children?.length ? m.children.some(c => c.path === path) : m.path === path
	)
	return parent?.children?.length ? String(parent.id) : ''
}

/** Force rebuild via defaultOpeneds + key: make the parent first-level menu auto-expand on route change */
const openedKey = computed(() => {
	const id = parentIdOf(activePath.value)
	return `${id}-${props.menus.length}`
})

const defaultOpened = computed(() => {
	const id = parentIdOf(activePath.value)
	return id ? [id] : []
})

function onSelect(index: string) {
	if (index !== route.path) router.push(index)
}

/** First-level menu icon: a default is given when not specified in the menu config */
function menuIcon(m: MenuItem): string {
	return m.icon || (m.children?.length ? 'Menu' : 'Document')
}
</script>

<template>
	<div class="sidebar-menu-wrap">
		<el-menu
			:key="openedKey"
			class="sidebar-menu"
			:default-active="activePath"
			:default-openeds="defaultOpened"
			:collapse="collapsed"
			:collapse-transition="false"
			:unique-opened="true"
			background-color="transparent"
			@select="onSelect"
		>
			<template v-for="m in menus" :key="m.id">
				<!-- Has submenus: expandable first-level menu -->
				<el-sub-menu v-if="m.children?.length" :index="String(m.id)">
					<template #title>
						<SvgIcon :icon="menuIcon(m)" class="menu-icon" />
						<span class="menu-title">{{ t(m.titleKey) }}</span>
					</template>
					<el-menu-item v-for="c in m.children" :key="c.path" :index="c.path">
						<span class="child-dot" />
						<span>{{ t(c.titleKey) }}</span>
					</el-menu-item>
				</el-sub-menu>
				<!-- No submenus: a direct page entry -->
				<el-menu-item v-else :index="m.path ?? String(m.id)">
					<SvgIcon :icon="menuIcon(m)" class="menu-icon" />
					<span class="menu-title">{{ t(m.titleKey) }}</span>
				</el-menu-item>
			</template>
		</el-menu>
		<!-- Bottom gradient mask: when the menu is long and scrolls, content fades into the background -->
		<div class="menu-fade"></div>
	</div>
</template>

<style scoped lang="scss">
.sidebar-menu-wrap {
	flex: 1;
	position: relative;
	min-height: 0;
	padding: 6px 10px 0;
}

.sidebar-menu {
	--el-menu-hover-bg-color: var(--bg-menu-hover);
	--el-menu-text-color: var(--text-menu);
	--el-menu-active-color: var(--primary-color);
	--el-menu-item-height: 42px;
	--el-menu-sub-item-height: 38px;
	--el-menu-bg-color: transparent;

	height: 100%;
	overflow-y: auto;
	overscroll-behavior: contain;
	padding-bottom: 10px;
	border-right: none;

	/* Hidden fine scrollbar: transparent normally, appears only when hovering the menu area */
	&::-webkit-scrollbar {
		width: 6px;
	}
	&::-webkit-scrollbar-track {
		background: transparent;
	}
	&::-webkit-scrollbar-thumb {
		background: transparent;
		border-radius: 3px;
	}
	&:hover::-webkit-scrollbar-thumb {
		background: rgba(31, 35, 41, 0.2);
	}

	/* First-level menu: grey text normally, turns blue on hover. Icon and text spread apart to avoid crowding */
	:deep(.el-sub-menu__title),
	:deep(> .el-menu-item) {
		height: 44px;
		margin-bottom: 4px;
		padding: 0 14px !important;
		border-radius: 8px;
		gap: 12px;
		color: var(--text-menu);
		font-size: 14px;

		> .el-icon,
		> .svg-icon {
			margin-right: 0;
			flex-shrink: 0;
		}

		&:hover {
			color: var(--primary-color);
			background: var(--bg-menu-hover);
		}
	}

	/* First-level menu's expand arrow pushed to the far right, not occupying the gap between icon and text */
	:deep(.el-sub-menu__icon-arrow) {
		margin-left: auto;
		font-size: 12px;
		color: var(--text-faint);
	}

	/* Standalone-link first-level menu (e.g. home) selected: solid primary background + white text, clearly visible */
	:deep(> .el-menu-item.is-active) {
		background: var(--grad-primary);
		color: #ffffff;
		font-weight: 600;
		box-shadow: 0 3px 10px rgba(61, 140, 255, 0.32);

		&:hover {
			background: var(--grad-primary-hover);
			color: #ffffff;
		}
	}

	/* Expanded first-level menu: white background lifts up. Use is-opened rather than is-active,
	   so when manually expanding another menu, the highlight follows "the expanded one" */
	:deep(.el-sub-menu.is-opened > .el-sub-menu__title) {
		background: var(--bg-card);
		color: var(--primary-color);
		font-weight: 600;
		box-shadow: 0 2px 8px rgba(61, 140, 255, 0.18);
	}

	/* First-level menu of the current page but not expanded (e.g. manually viewing another menu): only tint the text color,
	   keep the same blue language as the expanded state, without competing visually with the expanded item */
	:deep(.el-sub-menu.is-active:not(.is-opened) > .el-sub-menu__title) {
		color: var(--primary-deep);
		font-weight: 600;
	}

	/* Expanded first-level menu's white lift uses light-mode light background, switch to a slightly brighter menu background in dark mode */
	html.dark & :deep(.el-sub-menu.is-opened > .el-sub-menu__title) {
		background: var(--bg-elevated);
	}

	/* Second-level menu: indentation + left vertical line to form hierarchy */
	:deep(.el-menu--inline) {
		padding: 2px 0 4px;
	}

	:deep(.el-menu--inline .el-menu-item) {
		height: 45px;
		margin: 2px 0 2px 18px;
		padding-left: 14px !important;
		border-left: 2px solid var(--line-soft);
		border-radius: 0 8px 8px 0;
		color: var(--text-menu-sub);
		font-size: 13px;

		&:hover {
			background: var(--bg-menu-hover);
			color: var(--primary-color);
		}

		&.is-active {
			background: var(--primary-light);
			color: var(--primary-deep);
			font-weight: 600;
			border-left-color: var(--primary-color);
		}
	}
}

.menu-icon {
	flex-shrink: 0;
	font-size: 18px;
}

/* Regular second-level items use a dot instead of an icon, keeping the list tidy */
.child-dot {
	flex-shrink: 0;
	width: 5px;
	height: 5px;
	margin: 0 5px;
	border-radius: 50%;
	background: currentColor;
	opacity: 0.45;
}

.menu-title {
	overflow: hidden;
	text-overflow: ellipsis;
}

.menu-fade {
	position: absolute;
	left: 0;
	right: 0;
	bottom: 0;
	height: 44px;
	pointer-events: none;
	/* Pure gradient mask: no backdrop-filter (per-frame resampled blur, noticeably janky while scrolling) */
	background: linear-gradient(180deg, var(--sidebar-fade-from) 0%, var(--sidebar-fade-to) 100%);
}

/* Collapsed state: Element Plus's popup submenu is attached under body, supplement the colors */
:global(.sidebar-collapsed-popup .el-menu-item.is-active) {
	color: var(--primary-color);
	font-weight: 600;
}
</style>
