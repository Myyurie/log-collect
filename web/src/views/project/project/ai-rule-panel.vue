<template>
	<!-- The mask covers the content area outside the panel; clicking it collapses the panel (ignored while analysis runs, so results aren't hidden when they arrive) -->
	<Transition name="ai-fade">
		<div v-if="visible" class="ai-mask" @click="onMaskClick" />
	</Transition>

	<!-- Slides in from the right of the content area; absolutely positioned relative to the nearest positioned ancestor (the content area of the project edit dialog) -->
	<Transition name="ai-slide">
		<div v-if="visible" class="ai-panel">
			<div class="ai-head">
				<div class="ai-head-title">
					<el-icon class="ai-head-icon"><MagicStick /></el-icon>
					<span>{{ t('project.aiRule.title') }}</span>
				</div>
				<button class="ai-close" type="button" :title="t('project.aiRule.collapse')" @click="close">
					<el-icon><Close /></el-icon>
				</button>
			</div>

			<p class="ai-tip">
				{{ t('project.aiRule.tip') }}
			</p>

			<el-input
				v-model="text"
				class="ai-textarea"
				type="textarea"
				:rows="16"
				resize="none"
				maxlength="20000"
				show-word-limit
				:placeholder="t('project.aiRule.placeholder')"
			/>

			<div class="ai-actions">
				<el-button size="large" @click="close">{{ t('common.cancel') }}</el-button>
				<el-button
					class="ai-submit"
					size="large"
					type="primary"
					:loading="loading"
					@click="submit"
				>
					{{ loading ? t('project.aiRule.analyzing') : t('project.aiRule.submit') }}
				</el-button>
			</div>

			<div v-if="reason" class="ai-reason">
				<span class="ai-reason-tag">{{ t('project.aiRule.reasonTag') }}</span>
				<span>{{ reason }}</span>
			</div>
		</div>
	</Transition>
</template>

<script setup lang="ts">
// Copyright 2026 Myyurie (https://github.com/Myyurie)
import { computed, ref, watch } from 'vue'
import { useI18n } from 'vue-i18n'
import { ElMessage } from 'element-plus'
import '@/styles/ai-panel.scss'
import { suggestRule, type RuleSuggestResult } from '@/api/ai'

const props = defineProps<{
	modelValue: boolean
}>()

const emit = defineEmits<{
	(e: 'update:modelValue', value: boolean): void
	/** Analysis result; the parent decides which form fields to fill */
	(e: 'apply', result: RuleSuggestResult): void
}>()

const visible = computed({
	get: () => props.modelValue,
	set: value => emit('update:modelValue', value)
})

const { t } = useI18n()

const text = ref('')
const loading = ref(false)
const reason = ref('')

// Each open starts a new analysis; clear the previous input and rationale
watch(
	() => props.modelValue,
	open => {
		if (!open) return
		text.value = ''
		reason.value = ''
	}
)

function close() {
	visible.value = false
}

function onMaskClick() {
	if (loading.value) return
	close()
}

async function submit() {
	const value = text.value.trim()
	if (!value) {
		ElMessage.warning(t('project.aiRule.emptyWarning'))
		return
	}
	loading.value = true
	try {
		const res = await suggestRule(value)
		reason.value = res.data.reason || ''
		emit('apply', res.data)
		ElMessage.success(res.message || t('project.aiRule.success'))
		// Result applied; collapse the panel so the user sees the form changes directly
		close()
	} catch {
		// Error toasts are shown centrally by the request interceptor; keep the panel open so the user can retry
	} finally {
		loading.value = false
	}
}
</script>

<style scoped lang="scss">
/* Shared panel styles live in styles/ai-panel.scss (shared with the filename-regex AI panel) */
</style>
