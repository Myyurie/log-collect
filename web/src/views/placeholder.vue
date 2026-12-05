<script setup lang="ts">
// Copyright 2026 Myyurie (https://github.com/Myyurie)
import { useI18n } from 'vue-i18n'

const { t } = useI18n()
</script>

<template>
	<div class="placeholder">
		<el-empty :description="t('common.underConstruction')" />
	</div>
</template>

<style scoped>
.placeholder {
	display: flex;
	align-items: center;
	justify-content: center;
	height: 100%;
	min-height: 400px;
	background: var(--bg-card);
	border-radius: 8px;
	border: 1px solid var(--line-field);
	box-shadow: 0 2px 10px rgba(61, 140, 255, 0.07);
}
</style>
