<template>
	<!-- The mask covers the content area outside the panel; clicking it collapses the panel (ignored while generating) -->
	<Transition name="ai-fade">
		<div v-if="visible" class="ai-mask" @click="onMaskClick" />
	</Transition>

	<!-- Same position as the rule-engine AI panel: slides in from the right of the content area, above the edit dialog -->
	<Transition name="ai-slide">
		<div v-if="visible" class="ai-panel">
			<div class="ai-head">
				<div class="ai-head-title">
					<el-icon class="ai-head-icon"><MagicStick /></el-icon>
					<span>{{ t('project.aiFilename.title') }}</span>
				</div>
				<button class="ai-close" type="button" :title="t('common.close')" @click="close">
					<el-icon><Close /></el-icon>
				</button>
			</div>

			<p class="ai-tip">
				{{ t('project.aiFilename.tip') }}
			</p>

			<div class="fn-field">
				<div class="fn-label">
					<span>{{ t('project.aiFilename.includeLabel') }}</span>
					<span class="fn-required">{{ t('project.aiFilename.required') }}</span>
				</div>
				<el-input
					v-model="includeText"
					class="ai-textarea"
					type="textarea"
					:rows="4"
					resize="none"
					:placeholder="t('project.aiFilename.includePlaceholder')"
				/>
			</div>

			<div class="fn-field">
				<div class="fn-label">
					<span>{{ t('project.aiFilename.excludeLabel') }}</span>
					<span class="fn-optional">{{ t('project.aiFilename.optional') }}</span>
				</div>
				<el-input
					v-model="excludeText"
					class="ai-textarea"
					type="textarea"
					:rows="3"
					resize="none"
					:placeholder="t('project.aiFilename.excludePlaceholder')"
				/>
			</div>

			<div class="ai-actions">
				<el-button size="large" @click="close">{{ t('common.cancel') }}</el-button>
				<el-button
					class="ai-submit"
					size="large"
					type="primary"
					:loading="loading"
					@click="submit"
				>
					{{ loading ? t('project.aiFilename.generating') : t('project.aiFilename.submit') }}
				</el-button>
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
import { suggestFilenamePattern } from '@/api/ai'

const props = defineProps<{
	modelValue: boolean
}>()

const emit = defineEmits<{
	(e: 'update:modelValue', value: boolean): void
	/** Generated regex; the parent fills it into the form */
	(e: 'apply', pattern: string): void
}>()

const visible = computed({
	get: () => props.modelValue,
	set: value => emit('update:modelValue', value)
})

const { t } = useI18n()

const includeText = ref('')
const excludeText = ref('')
const loading = ref(false)

// Each open is a new inference; clear the previous input
watch(
	() => props.modelValue,
	open => {
		if (!open) return
		includeText.value = ''
		excludeText.value = ''
	}
)

function splitLines(text: string): string[] {
	return text
		.split('\n')
		.map(line => line.trim())
		.filter(Boolean)
}

function close() {
	visible.value = false
}

function onMaskClick() {
	if (loading.value) return
	close()
}

async function submit() {
	const include = splitLines(includeText.value)
	if (!include.length) {
		ElMessage.warning(t('project.aiFilename.emptyWarning'))
		return
	}
	loading.value = true
	try {
		const res = await suggestFilenamePattern(include, splitLines(excludeText.value))
		const data = res.data
		// Fill the result into the form and collapse the panel: match info goes into the toast, and the user sees the regex back on the form
		emit('apply', data.pattern)
		close()
		const extra = data.excluded_hit.length
			? t('project.aiFilename.misfire', {
					files: data.excluded_hit.join(t('project.aiFilename.listSeparator'))
				})
			: ''
		ElMessage.success(
			t('project.aiFilename.success', {
				matched: data.matched.length,
				total: data.matched.length + data.missed.length,
				extra
			})
		)
	} catch {
		// Error toasts are shown centrally by the request interceptor (e.g. missing required samples); keep the panel open so examples can be edited
	} finally {
		loading.value = false
	}
}
</script>

<style scoped lang="scss">
/* Shared panel styles live in styles/ai-panel.scss (shared with the rule-engine AI panel); only this panel's specifics are kept here */

.fn-field {
	margin-bottom: 12px;
}
.fn-label {
	display: flex;
	align-items: center;
	gap: 6px;
	margin-bottom: 6px;
	font-size: 12.5px;
	font-weight: 600;
	color: var(--text-label);
}

.fn-required,
.fn-optional {
	padding: 1px 6px;
	border-radius: var(--radius-pill);
	font-size: 11px;
	font-weight: 500;
}

.fn-required {
	color: #d14343;
	background: rgba(209, 67, 67, 0.1);
}

.fn-optional {
	color: var(--text-muted);
	background: var(--fill-subtle);
}

</style>