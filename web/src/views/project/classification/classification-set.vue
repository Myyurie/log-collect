<template>
	<el-dialog
		v-model="visible"
		width="640px"
		top="10vh"
		destroy-on-close
		:show-close="false"
		class="example-set-dialog"
		:close-on-click-modal="false"
		:close-on-press-escape="false"
	>
		<template #header>
			<div class="dlg-header">
				<div class="dlg-avatar">{{ t('classification.set.avatar') }}</div>
				<div class="dlg-heading">
					<div class="dlg-title-row">
						<h3 class="dlg-title">
							{{
								isEdit
									? t('classification.set.editTitle')
									: t('classification.set.createTitle')
							}}
						</h3>
						<span v-if="isEdit" class="dlg-pill">{{ form.name }}</span>
					</div>
					<p class="dlg-subtitle">{{ t('classification.set.subtitle') }}</p>
				</div>
				<button
					class="dlg-close"
					type="button"
					@click="visible = false"
					:title="t('common.close')"
				>
					<el-icon><Close /></el-icon>
				</button>
			</div>
		</template>

		<div class="rule-hint">
			<div class="rule-hint-title">
				<el-icon><InfoFilled /></el-icon>{{ t('classification.set.ruleTitle') }}
			</div>
			<ul>
				<li>
					{{ t('classification.set.rule1Before') }}<strong>{{
						t('classification.set.rule1Strong')
					}}</strong>{{ t('classification.set.rule1After') }}
				</li>
				<li>
					{{ t('classification.set.rule2Before') }}<strong>{{
						t('classification.set.rule2Strong')
					}}</strong>{{ t('classification.set.rule2After') }}
				</li>
				<li>
					{{ t('classification.set.rule3Before') }}<strong>{{
						t('classification.set.rule3Strong')
					}}</strong>{{ t('classification.set.rule3After') }}
				</li>
				<li>
					{{ t('classification.set.rule4Before') }}<strong>{{
						t('classification.set.rule4Strong')
					}}</strong>{{ t('classification.set.rule4After') }}
				</li>
			</ul>
		</div>

		<el-form
			ref="formRef"
			:model="form"
			:rules="formRules"
			label-position="top"
			@submit.prevent
		>
			<div class="grid">
				<div class="field">
					<el-form-item :label="t('classification.set.name')" prop="name">
						<el-input
							v-model="form.name"
							:placeholder="t('classification.set.namePlaceholder')"
							maxlength="64"
							size="large"
							clearable
						/>
					</el-form-item>
				</div>

				<div class="field">
					<el-form-item :label="t('classification.set.category')" prop="category">
						<el-input
							v-model="form.category"
							:placeholder="t('classification.set.categoryPlaceholder')"
							maxlength="64"
							size="large"
							clearable
						/>
					</el-form-item>
				</div>

				<div class="field span-2">
					<el-form-item :label="t('classification.set.matchPattern')" prop="match_pattern">
						<el-input
							v-model="form.match_pattern"
							:placeholder="t('classification.set.matchPatternPlaceholder')"
							maxlength="512"
							size="large"
							clearable
						/>
					</el-form-item>
				</div>

				<div class="field span-2">
					<el-form-item :label="t('classification.set.keywords')" prop="keywords">
						<el-input-tag
							v-model="form.keywords"
							:placeholder="t('classification.set.keywordsPlaceholder')"
							size="large"
							clearable
							:max="50"
						/>
						<div class="field-hint">
							{{ t('classification.set.keywordsHint') }}
						</div>
					</el-form-item>
				</div>

				<div class="field span-2">
					<el-form-item :label="t('classification.set.keywordMode')" prop="keyword_mode">
						<el-radio-group
							v-model="form.keyword_mode"
							size="large"
							:disabled="!form.keywords.length"
						>
							<el-radio-button value="any">
								{{ t('classification.set.keywordModeAny') }}
							</el-radio-button>
							<el-radio-button value="all">
								{{ t('classification.set.keywordModeAll') }}
							</el-radio-button>
						</el-radio-group>
						<div v-if="!form.keywords.length" class="field-hint">
							{{ t('classification.set.keywordModeHint') }}
						</div>
					</el-form-item>
				</div>

				<div class="field">
					<el-form-item :label="t('classification.set.level')" prop="level">
						<el-select v-model="form.level" size="large">
							<el-option v-for="opt in LEVELS" :key="opt.value" :label="opt.label" :value="opt.value" />
						</el-select>
					</el-form-item>
				</div>

				<div class="field">
					<el-form-item :label="t('classification.set.priority')" prop="priority">
						<el-input-number
							v-model="form.priority"
							:min="0"
							:max="9999"
							size="large"
							controls-position="right"
							class="w-full"
						/>
					</el-form-item>
				</div>
			</div>
		</el-form>

		<template #footer>
			<div class="dlg-footer">
				<el-button text @click="reset">{{ t('common.reset') }}</el-button>
				<div class="footer-actions">
					<el-button size="large" @click="visible = false">{{ t('common.cancel') }}</el-button>
					<el-button size="large" type="primary" :loading="loading" @click="submit">
						{{ isEdit ? t('classification.set.editSubmit') : t('classification.set.createSubmit') }}
					</el-button>
				</div>
			</div>
		</template>
	</el-dialog>
</template>

<script setup lang="ts">
// Copyright 2026 Myyurie (https://github.com/Myyurie)
import { computed, reactive, ref, watch } from 'vue'
import { useI18n } from 'vue-i18n'
import { ElMessage } from 'element-plus'
import '@/styles/set.scss'
import {
	createClassification,
	updateClassification,
	type ClassificationItem
} from '@/api/classification'

const props = defineProps<{
	modelValue: boolean
	projectId: string
	data?: ClassificationItem | null
}>()

const emit = defineEmits<{
	(e: 'update:modelValue', value: boolean): void
	(e: 'saved'): void
}>()

const { t } = useI18n()

const visible = computed({
	get: () => props.modelValue,
	set: value => emit('update:modelValue', value)
})

const isEdit = computed(() => Boolean(props.data?.id))

// level_value is derived from level by the backend; the frontend doesn't fill it
const LEVELS = computed(() => [
	{ value: 'debug', label: t('classification.set.levelDebug') },
	{ value: 'info', label: t('classification.set.levelInfo') },
	{ value: 'warn', label: t('classification.set.levelWarn') },
	{ value: 'error', label: t('classification.set.levelError') }
])

const formRef = ref()
const loading = ref(false)

const form = reactive({
	name: '',
	category: '',
	match_pattern: '',
	keywords: [] as string[],
	keyword_mode: 'any' as 'any' | 'all',
	level: 'info',
	priority: 0
})

// "At least one of regex / keywords" is validated uniformly at submit; here only length is checked
const formRules = computed(() => ({
	name: [
		{ required: true, message: t('classification.set.nameRequired'), trigger: 'blur' },
		{ max: 64, message: t('classification.set.max64'), trigger: 'blur' }
	],
	match_pattern: [{ max: 512, message: t('classification.set.max512'), trigger: 'blur' }],
	category: [{ max: 64, message: t('classification.set.max64'), trigger: 'blur' }]
}))

function parseKeywords(raw: string | null): string[] {
	if (!raw) return []
	return raw
		.split(/[,\n\r]/)
		.map(item => item.trim())
		.filter(Boolean)
}

function resetForm() {
	const d = props.data
	form.name = d?.name ?? ''
	form.category = d?.category ?? ''
	form.match_pattern = d?.match_pattern ?? ''
	form.keywords = parseKeywords(d?.keywords ?? null)
	form.keyword_mode = d?.keyword_mode === 'all' ? 'all' : 'any'
	form.level = d?.level ?? 'info'
	form.priority = d?.priority ?? 0
	requestAnimationFrame(() => formRef.value?.clearValidate())
}

// Rebuild the form from the passed-in data on every open; clear leftover validation state after closing
watch(
	() => props.modelValue,
	open => {
		if (!open) return
		resetForm()
	}
)

function reset() {
	resetForm()
}

function submit() {
	formRef.value?.validate(async (valid: boolean) => {
		if (!valid || loading.value) return

		const regex = form.match_pattern.trim()
		const keywords = form.keywords.map(k => k.trim()).filter(Boolean)
		if (!regex && !keywords.length) {
			ElMessage.warning(t('classification.set.matcherRequired'))
			return
		}

		// Send null explicitly when clearing: sending undefined would be dropped by JSON.stringify,
		// and the backend's exclude_unset would treat it as "unmodified", so the old value can't be cleared
		const payload = {
			name: form.name.trim(),
			category: form.category.trim() || null,
			match_pattern: regex || null,
			// Store newline-separated, consistent with the backend keyword parsing
			keywords: keywords.length ? keywords.join('\n') : null,
			keyword_mode: form.keyword_mode,
			level: form.level,
			priority: form.priority
		}
		loading.value = true
		try {
			if (isEdit.value && props.data) {
				await updateClassification(props.data.id, payload, true)
			} else {
				await createClassification({ ...payload, project_id: props.projectId }, { alertOnError: true })
			}
			visible.value = false
			emit('saved')
		} catch {
			// Error toasts are shown centrally by the request interceptor
		} finally {
			loading.value = false
		}
	})
}
</script>

<style scoped>
.w-full {
	width: 100%;
}

.rule-hint {
	margin-bottom: 16px;
	padding: 12px 16px;
	border-radius: var(--radius-md, 8px);
	background: var(--el-fill-color-light);
	font-size: 13px;
	line-height: 1.7;
	color: var(--el-text-color-regular);

	ul {
		margin: 6px 0 0;
		padding-left: 18px;
	}

	strong {
		color: var(--el-color-primary);
	}
}

.rule-hint-title {
	display: flex;
	align-items: center;
	gap: 6px;
	font-weight: 600;
	color: var(--el-text-color-primary);
}

.field-hint {
	margin-top: 4px;
	font-size: 12px;
	color: var(--el-text-color-secondary);
}
</style>
