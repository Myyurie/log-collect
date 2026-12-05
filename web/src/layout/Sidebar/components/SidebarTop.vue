<script setup lang="ts">
// Copyright 2026 Myyurie (https://github.com/Myyurie)
import { useRouter } from 'vue-router'
import { useI18n } from 'vue-i18n'

defineProps<{ collapsed: boolean }>()
const emit = defineEmits<{ (e: 'toggle'): void }>()

const router = useRouter()
const { t } = useI18n()

function goHome() {
	router.push('/')
}
</script>

<template>
	<div class="sidebar-top" :class="{ collapsed }">
		<el-tooltip :content="t('shell.home')" placement="bottom" :disabled="!collapsed">
			<button class="icon-btn" @click="goHome">
				<el-icon :size="18"><HomeFilled /></el-icon>
			</button>
		</el-tooltip>
		<el-tooltip :content="collapsed ? t('shell.expandSidebar') : t('shell.collapseSidebar')" placement="bottom">
			<button class="icon-btn" @click="emit('toggle')">
				<el-icon :size="18"><Expand v-if="collapsed" /><Fold v-else /></el-icon>
			</button>
		</el-tooltip>
	</div>
</template>

<style scoped lang="scss">
.sidebar-top {
	display: flex;
	align-items: center;
	justify-content: space-between;
	padding: 14px 16px;
	flex-shrink: 0;

	&.collapsed {
		padding: 14px 12px;
	}
}

.icon-btn {
	display: inline-flex;
	align-items: center;
	justify-content: center;
	width: 36px;
	height: 36px;
	border: none;
	border-radius: 8px;
	background: transparent;
	color: var(--primary-deep);
	cursor: pointer;
	transition: all 0.2s;

	&:hover {
		background: var(--primary-light);
		color: var(--primary-color);
	}
}
</style>
