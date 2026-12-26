<script setup lang="ts">
// Copyright 2026 Myyurie (https://github.com/Myyurie)
import { computed, ref } from 'vue'
import { useRouter } from 'vue-router'
import { useI18n } from 'vue-i18n'
import { ElMessage } from 'element-plus'
import { ArrowRight, Lock, Moon, Sunny, Switch, SwitchButton } from '@element-plus/icons-vue'
import type { UserInfo } from '@/layout/types'
import { userStore } from '@/store/modules/user'
import { currentLocale } from '@/i18n'
import { applyLocale } from '@/i18n/element'
import { applyTheme, normalizeTheme, type ThemeMode } from '@/theme'
import cache from '@/utils/cache'
import PasswordSet from './PasswordSet.vue'

defineProps<{ user?: UserInfo; collapsed: boolean }>()

const router = useRouter()
const store = userStore()
const { t } = useI18n()

// Hover popup menu (pops upward)
const hovering = ref(false)
const langMenuOpen = ref(false)
const themeMenuOpen = ref(false)
// Language / theme dropdown is teleported to body: moving the mouse onto the dropdown already leaves user-wrap,
// so if only hover state is considered the first-level menu would disappear along with the dropdown. Hence "dropdown open" also counts as expanded.
const menuVisible = computed(
	() => hovering.value || langMenuOpen.value || themeMenuOpen.value
)
// Change password dialog
const passwordVisible = ref(false)

// Current language: follows i18n's reactive locale
const locale = computed(() => currentLocale())

// Current theme: updated immediately on switch, menu text shows "Light mode / Dark mode"
const theme = ref<ThemeMode>(normalizeTheme(cache.getTheme()))
const themeLabel = computed(() =>
	theme.value === 'dark' ? t('user.themeDark') : t('user.themeLight')
)

function changeLocale(value: string | number | boolean | Record<string, unknown> | undefined) {
	switch (value) {
		case 'en':
			applyLocale('en')
			break
		case 'ja':
			applyLocale('ja')
			break
		default:
			applyLocale('zh-CN')
	}
}

function onLangMenuVisible(visible: boolean) {
	langMenuOpen.value = visible
}

function changeTheme(value: string | number | boolean | Record<string, unknown> | undefined) {
	const mode: ThemeMode = value === 'dark' ? 'dark' : 'light'
	theme.value = mode
	applyTheme(mode)
}

function onThemeMenuVisible(visible: boolean) {
	themeMenuOpen.value = visible
}

async function handleLogout() {
	hovering.value = false
	langMenuOpen.value = false
	themeMenuOpen.value = false
	try {
		await store.logoutAction()
		ElMessage.success(t('user.loggedOut'))
	} finally {
		router.replace('/login')
	}
}

// Password changed: backend has bumped token_version, all tokens invalidated, only local state can be cleared and re-login
function onPasswordChanged() {
	store.clearLocal()
	ElMessage.success(t('user.passwordChanged'))
	router.replace('/login')
}
</script>

<template>
	<div class="user-wrap" @mouseenter="hovering = true" @mouseleave="hovering = false">
		<!-- Hover popup: upward-popping action menu -->
		<Transition name="menu-pop">
			<div v-show="menuVisible" class="user-menu">
				<button class="menu-item" type="button" @click="passwordVisible = true">
					<el-icon><Lock /></el-icon>
					<span>{{ t('user.changePassword') }}</span>
				</button>
				<el-dropdown
					trigger="hover"
					placement="right-start"
					@command="changeLocale"
					@visible-change="onLangMenuVisible"
				>
					<button class="menu-item" type="button">
						<el-icon><Switch /></el-icon>
						<span class="menu-label">{{ t('user.changeLanguage') }}</span>
						<el-icon class="menu-arrow"><ArrowRight /></el-icon>
					</button>
					<template #dropdown>
						<el-dropdown-menu>
							<el-dropdown-item command="zh-CN" :disabled="locale === 'zh-CN'">
								{{ t('user.languageZh') }}
							</el-dropdown-item>
							<el-dropdown-item command="en" :disabled="locale === 'en'">
								{{ t('user.languageEn') }}
							</el-dropdown-item>
							<el-dropdown-item command="ja" :disabled="locale === 'ja'">
								{{ t('user.languageJa') }}
							</el-dropdown-item>
						</el-dropdown-menu>
					</template>
				</el-dropdown>
				<el-dropdown
					trigger="hover"
					placement="right-start"
					@command="changeTheme"
					@visible-change="onThemeMenuVisible"
				>
					<button class="menu-item" type="button">
						<el-icon>
							<Moon v-if="theme === 'dark'" />
							<Sunny v-else />
						</el-icon>
						<span class="menu-label">{{ themeLabel }}</span>
						<el-icon class="menu-arrow"><ArrowRight /></el-icon>
					</button>
					<template #dropdown>
						<el-dropdown-menu>
							<el-dropdown-item command="light" :disabled="theme === 'light'">
								{{ t('user.themeLight') }}
							</el-dropdown-item>
							<el-dropdown-item command="dark" :disabled="theme === 'dark'">
								{{ t('user.themeDark') }}
							</el-dropdown-item>
						</el-dropdown-menu>
					</template>
				</el-dropdown>
				<div class="menu-sep"></div>
				<button class="menu-item is-danger" type="button" @click="handleLogout">
					<el-icon><SwitchButton /></el-icon>
					<span>{{ t('user.logout') }}</span>
				</button>
			</div>
		</Transition>

		<div class="sidebar-user" :class="{ collapsed }">
			<el-avatar :size="34" class="user-avatar">
				{{ user?.nickname?.charAt(0) || 'U' }}
			</el-avatar>
			<div v-if="!collapsed" class="user-meta">
				<div class="user-name">{{ user?.nickname || t('user.notLoggedIn') }}</div>
				<div class="user-account">{{ user?.name || '' }}</div>
			</div>
		</div>

		<!-- Change password dialog -->
		<PasswordSet v-model="passwordVisible" @success="onPasswordChanged" />
	</div>
</template>

<style scoped lang="scss">
.user-wrap {
	position: relative;
	flex-shrink: 0;
}

.user-menu {
	position: absolute;
	bottom: calc(100% + 6px);
	left: 12px;
	right: 12px;
	z-index: 20;
	padding: 6px;
	background: var(--bg-card);
	border: 1px solid var(--line-soft);
	border-radius: var(--radius-md);
	box-shadow: var(--shadow-raised);

	/* The 6px gap between menu and trigger area fires mouseleave, bridge it with an invisible pseudo-element */
	&::after {
		content: '';
		position: absolute;
		left: 0;
		right: 0;
		top: 100%;
		height: 6px;
	}
}

.menu-item {
	display: flex;
	align-items: center;
	gap: 8px;
	width: 100%;
	padding: 8px 10px;
	border: none;
	border-radius: var(--radius-sm);
	background: transparent;
	font-size: 13px;
	color: var(--text-strong, #2c4a70);
	cursor: pointer;
	transition: background 0.15s ease, color 0.15s ease;
	text-align: left;
	/* Kill the UA focus ring (white on dark color-scheme); the hover background stands in for it */
	outline: none;

	.el-icon {
		font-size: 15px;
		color: var(--primary-color);
	}

	&:hover {
		background: var(--primary-light);
		color: var(--primary-deep);
	}

	&.is-disabled {
		cursor: not-allowed;
		opacity: 0.45;

		.el-icon {
			color: var(--text-strong, #2c4a70);
		}

		&:hover {
			background: transparent;
		}
	}

	&.is-danger {
		.el-icon {
			color: var(--el-color-danger);
		}

		&:hover {
			background: var(--el-color-danger-light-9);
			color: var(--el-color-danger);
		}
	}
}

.user-menu :deep(.el-dropdown) {
	display: block;
	width: 100%;
}

/* Small triangle on the right: hints there is a submenu. Selector includes .menu-item to override icon default color */
.menu-item .menu-arrow {
	margin-left: auto;
	font-size: 12px;
	color: var(--text-faint, #9aa4b2);
}

.menu-item:hover .menu-arrow {
	color: var(--primary-deep);
}

.menu-sep {
	height: 1px;
	margin: 5px 8px;
	background: var(--line-soft);
}

/* Popup transition: fade up from below */
.menu-pop-enter-active,
.menu-pop-leave-active {
	transition: opacity 0.16s ease, transform 0.16s ease;
}

.menu-pop-enter-from,
.menu-pop-leave-to {
	opacity: 0;
	transform: translateY(6px);
}

.sidebar-user {
	display: flex;
	align-items: center;
	gap: 10px;
	padding: 12px 16px;
	background: transparent;
	flex-shrink: 0;
	/* Separate from the menu above: nearly invisible in light mode, use a brighter stroke in dark mode to avoid blurring together */
	border-top: 1px solid var(--line-card);

	&.collapsed {
		justify-content: center;
		padding: 12px 0;
	}

	.user-avatar {
		flex-shrink: 0;
		background: var(--primary-color);
		color: #fff;
		font-weight: 600;
	}

	.user-meta {
		overflow: hidden;
	}

	.user-name {
		font-size: 14px;
		font-weight: 600;
		color: var(--text-strong);
		white-space: nowrap;
		overflow: hidden;
		text-overflow: ellipsis;
	}

	.user-account {
		font-size: 12px;
		color: var(--text-muted);
		white-space: nowrap;
		overflow: hidden;
		text-overflow: ellipsis;
	}
}
</style>
