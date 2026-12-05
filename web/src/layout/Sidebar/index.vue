<script setup lang="ts">
// Copyright 2026 Myyurie (https://github.com/Myyurie)
import type { MenuItem, UserInfo } from '@/layout/types'
import SidebarTop from './components/SidebarTop.vue'
import SidebarMenu from './components/SidebarMenu.vue'
import SidebarUser from './components/SidebarUser.vue'

defineProps<{
	menus: MenuItem[]
	user?: UserInfo
	collapsed: boolean
}>()

defineEmits<{ (e: 'toggle'): void }>()
</script>

<template>
	<aside class="sidebar" :class="{ collapsed }">
		<SidebarTop :collapsed="collapsed" @toggle="$emit('toggle')" />
		<SidebarMenu :menus="menus" :collapsed="collapsed" />
		<SidebarUser :user="user" :collapsed="collapsed" />
	</aside>
</template>

<style scoped lang="scss">
.sidebar {
	/* Width is controlled by the parent grid track (220px / 0), this just fills the track, no width animation */
	width: 100%;
	min-width: 0;
	display: flex;
	flex-direction: column;
	background: var(--bg-sidebar);
	border-right: 1px solid var(--line-strong);
	overflow: hidden;

	&.collapsed {
		border-right: 0;
	}
}
</style>
