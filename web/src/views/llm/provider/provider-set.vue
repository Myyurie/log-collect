<template>
	<el-dialog
		v-model="visible"
		width="760px"
		top="6vh"
		destroy-on-close
		:show-close="false"
		class="example-set-dialog"
		:close-on-click-modal="false"
		:close-on-press-escape="false"
	>
		<template #header>
			<div class="dlg-header">
				<div class="dlg-avatar">{{ t('llm.providerSet.avatar') }}</div>
				<div class="dlg-heading">
					<div class="dlg-title-row">
						<h3 class="dlg-title">{{ isEdit ? t('llm.providerSet.editTitle') : t('llm.providerSet.createTitle') }}</h3>
						<span v-if="isEdit" class="dlg-pill">{{ form.name }}</span>
					</div>
					<p class="dlg-subtitle">{{ t('llm.providerSet.subtitle') }}</p>
				</div>
				<button class="dlg-close" type="button" :title="t('common.close')" @click="visible = false">
					<el-icon><Close /></el-icon>
				</button>
			</div>
		</template>

		<el-form
			ref="formRef"
			:model="form"
			:rules="formRules"
			label-position="top"
			@submit.prevent
		>
			<div class="grid">
				<div class="field span-2">
					<el-form-item :label="t('llm.providerSet.name')" prop="name">
						<el-input
							v-model="form.name"
							:placeholder="t('llm.providerSet.namePlaceholder')"
							maxlength="64"
							show-word-limit
							size="large"
							clearable
						/>
					</el-form-item>
				</div>

				<div class="field span-2">
					<el-form-item :label="t('llm.providerSet.apiFormat')" prop="api_format">
						<div class="status-seg fmt-seg">
							<button
								v-for="f in API_FORMATS"
								:key="f.value"
								type="button"
								class="status-opt"
								:class="{ active: form.api_format === f.value }"
								@click="pickFormat(f.value)"
							>
								<span class="status-dot" />
								<span class="status-copy">
									<span class="status-name">{{ f.label }}</span>
									<span class="status-desc">{{ t(`llm.providerSet.formatDesc.${f.value}`) }}</span>
								</span>
								<el-icon v-if="form.api_format === f.value" class="status-check">
									<Check />
								</el-icon>
							</button>
						</div>
					</el-form-item>
				</div>

				<div class="field span-2">
					<el-form-item :label="t('llm.providerSet.baseUrl')" prop="base_url">
						<el-input
							v-model="form.base_url"
							:placeholder="meta.base_url_hint || 'https://api.example.com/v1'"
							size="large"
							clearable
						/>
					</el-form-item>
				</div>

				<div class="field span-2">
					<el-form-item :label="t('llm.providerSet.apiKey')" prop="api_key">
						<el-input
							v-model="form.api_key"
							type="password"
							show-password
							:placeholder="isEdit ? t('llm.providerSet.apiKeyKeepHint') : 'sk-...'"
							size="large"
							clearable
						/>
						<p class="type-lock-hint">{{ t('llm.providerSet.apiKeySecureHint') }}</p>
						<p v-if="isEdit" class="type-lock-hint">
							{{ t('llm.providerSet.apiKeyMaskedHint') }}
						</p>
					</el-form-item>
				</div>

				<div class="field span-2">
					<el-form-item :label="t('llm.providerSet.model')" prop="selected_model" class="model-item">
						<div class="model-pane">
							<div class="model-bar">
								<span class="model-hint">
									{{ t('llm.providerSet.modelHint') }}
								</span>
								<el-button
									class="model-fetch-btn"
									size="small"
									:loading="fetching"
									@click="fetchModels"
								>
									<el-icon><Refresh /></el-icon>
									<span>{{ t('llm.providerSet.fetchModels') }}</span>
								</el-button>
							</div>

							<div v-if="models.length" class="model-grid">
								<button
									v-for="m in models"
									:key="m"
									type="button"
									class="model-card"
									:class="{ active: form.selected_model === m }"
									@click="form.selected_model = m"
								>
									<span class="model-name">{{ m }}</span>
									<el-icon v-if="form.selected_model === m" class="model-check">
										<Check />
									</el-icon>
								</button>
							</div>
							<div v-else class="model-empty">
								{{ t('llm.providerSet.noModels') }}
							</div>

							<div class="model-manual">
								<el-input
									v-model="manualModel"
									size="small"
									:placeholder="t('llm.providerSet.manualPlaceholder')"
									@keyup.enter="addManualModel"
								/>
								<el-button size="small" @click="addManualModel">{{ t('llm.providerSet.add') }}</el-button>
							</div>
						</div>
					</el-form-item>
				</div>
			</div>
		</el-form>

		<template #footer>
			<div class="dlg-footer">
				<span class="footer-hint">
					{{ form.selected_model ? t('llm.providerSet.selectedModel', { model: form.selected_model }) : t('llm.providerSet.noModelHint') }}
				</span>
				<div class="footer-actions">
					<el-button size="large" @click="visible = false">{{ t('common.cancel') }}</el-button>
					<el-button size="large" type="primary" :loading="loading" @click="submit">
						{{ isEdit ? t('llm.providerSet.save') : t('llm.providerSet.createConfirm') }}
					</el-button>
				</div>
			</div>
		</template>
	</el-dialog>
</template>

<script setup lang="ts">
// Copyright 2026 Myyurie (https://github.com/Myyurie)
import { computed, reactive, ref, watch } from 'vue'
import { ElMessage } from 'element-plus'
import { useI18n } from 'vue-i18n'
import '@/styles/set.scss'
import {
	API_FORMATS,
	createProvider,
	fetchProviderModels,
	formatMeta,
	updateProvider,
	type ProviderItem
} from '@/api/llmProvider'

const { t } = useI18n()

const props = defineProps<{
	modelValue: boolean
	data?: ProviderItem | null
}>()

const emit = defineEmits<{
	(e: 'update:modelValue', value: boolean): void
	(e: 'saved'): void
}>()

const visible = computed({
	get: () => props.modelValue,
	set: value => emit('update:modelValue', value)
})

const isEdit = computed(() => Boolean(props.data?.id))

const formRef = ref()
const loading = ref(false)
const fetching = ref(false)
/** The selectable list of models fetched / already present */
const models = ref<string[]>([])
const manualModel = ref('')

const form = reactive({
	name: '',
	api_format: '',
	base_url: '',
	api_key: '',
	selected_model: ''
})

const meta = computed(() => formatMeta(form.api_format))

const formRules = computed(() => ({
	name: [
		{ required: true, message: t('llm.providerSet.nameRequired'), trigger: 'blur' },
		{ min: 1, max: 64, message: t('llm.providerSet.nameLength'), trigger: 'blur' }
	],
	api_format: [{ required: true, message: t('llm.providerSet.apiFormatRequired'), trigger: 'change' }],
	base_url: [{ required: true, message: t('llm.providerSet.baseUrlRequired'), trigger: 'blur' }],
	// When editing an existing provider, the key may be left blank (meaning unchanged); required when creating
	api_key: isEdit.value
		? []
		: [{ required: true, message: t('llm.providerSet.apiKeyRequired'), trigger: 'blur' }]
}))

// Rebuild from the passed-in data on every open; clear leftover state after closing
watch(
	() => props.modelValue,
	open => {
		if (!open) return
		const d = props.data
		form.name = d?.name ?? ''
		form.api_format = d?.api_format ?? ''
		form.base_url = d?.base_url ?? ''
		form.api_key = d?.api_key ?? ''
		form.selected_model = d?.selected_model ?? ''
		models.value = d?.model_list ? [...d.model_list] : []
		manualModel.value = ''
		requestAnimationFrame(() => formRef.value?.clearValidate())
	}
)

// Format cards are single-select; selecting fixes it. The address is left for the user to fill; the placeholder only hints at that format's default endpoint
function pickFormat(value: string) {
	form.api_format = value
	// A card click doesn't trigger el-form-item's change validation, so manually clear the old error
	formRef.value?.clearValidate('api_format')
}

async function fetchModels() {
	// Fetching requires connection info first, so validate these three fields separately first
	try {
		await formRef.value?.validateField(['api_format', 'base_url', 'api_key'])
	} catch {
		return
	}

	fetching.value = true
	try {
		// When editing, the user may not have changed the key; the form then holds a mask: don't send it, let the backend use the stored one
		const keyChanged = form.api_key.trim() && !form.api_key.includes('*')
		const res = await fetchProviderModels({
			base_url: form.base_url.trim(),
			api_format: form.api_format,
			api_key: keyChanged ? form.api_key.trim() : undefined,
			provider_id: props.data?.id
		}, true)
		const list: string[] = res.data.models ?? []
		// Keep manually added models not returned by the API, so refreshing the list doesn't wipe them
		const kept = models.value.filter(m => !list.includes(m))
		models.value = [...new Set([...list, ...kept])]
		ElMessage.success(t('llm.providerSet.modelsFetched', { count: list.length }))
	} catch {
		// Error toasts are shown centrally by the request interceptor
	} finally {
		fetching.value = false
	}
}

function addManualModel() {
	const value = manualModel.value.trim()
	if (!value) return
	if (!models.value.includes(value)) models.value.push(value)
	form.selected_model = value
	manualModel.value = ''
}

function submit() {
	formRef.value?.validate(async (valid: boolean) => {
		if (!valid || loading.value) return

		// A mask means "reuse the original key": omit api_key so the backend keeps the stored value
		const keyValue = form.api_key.trim()
		const payload: Record<string, unknown> = {
			name: form.name.trim(),
			api_format: form.api_format,
			base_url: form.base_url.trim(),
			model_list: [...models.value],
			selected_model: form.selected_model
		}
		if (keyValue && !keyValue.includes('*')) payload.api_key = keyValue
		loading.value = true
		try {
			if (isEdit.value && props.data) await updateProvider(props.data.id, payload, true)
			else await createProvider(payload, true)
			visible.value = false
			emit('saved')
		} catch {
			// Error toasts are shown centrally by the request interceptor; keep the dialog open so the user can fix the config
		} finally {
			loading.value = false
		}
	})
}
</script>

<style scoped lang="scss">
.w-full {
	width: 100%;
}

.type-lock-hint {
	margin: 6px 0 0;
	font-size: 12px;
	line-height: 1.5;
	color: var(--text-muted);
}

/* Four format options: 2x2 cards, matching the two-line height of the description text */
.fmt-seg {
	grid-template-columns: 1fr 1fr;
}

/* Model section is a standalone block: separated from the options above, with a border to wrap it together */
.model-item {
	margin-top: 22px;
	margin-bottom: 16px;
	padding: 14px 16px;
	border: 1px solid var(--line-field);
	border-radius: var(--radius-lg);
	background: var(--fill-subtle);
}

/* Fetch button uses a white background to distinguish it from the card background */
.model-fetch-btn {
	background: var(--bg-card);
	border: 1px solid var(--line-field);
	color: var(--text-body);

	&:hover,
	&:focus {
		background: var(--bg-card);
		border-color: var(--line-hover);
		color: var(--primary-color);
	}
}

.model-pane {
	width: 100%;
}

.model-bar {
	display: flex;
	align-items: center;
	justify-content: space-between;
	gap: 12px;
	margin-bottom: 10px;
}

.model-hint {
	font-size: 12px;
	color: var(--text-muted);
}

.model-grid {
	display: grid;
	grid-template-columns: repeat(3, 1fr);
	gap: 8px;
	max-height: 210px;
	overflow-y: auto;
	padding: 2px;
}

.model-card {
	display: flex;
	align-items: center;
	justify-content: space-between;
	gap: 6px;
	padding: 9px 12px;
	border: 1px solid var(--line-field);
	border-radius: var(--radius-md);
	background: var(--fill-field);
	font-size: 12.5px;
	color: var(--text-body);
	cursor: pointer;
	text-align: left;
	transition:
		border-color 0.16s ease,
		background 0.16s ease,
		box-shadow 0.16s ease;

	&:hover {
		border-color: var(--line-hover);
		background: var(--bg-card);
	}

	&.active {
		border-color: var(--primary-border-strong);
		background: var(--primary-fill-soft);
		box-shadow: 0 0 0 3px rgba(61, 140, 255, 0.12);
		color: var(--primary-deep);
		font-weight: 600;
	}
}

.model-name {
	overflow: hidden;
	text-overflow: ellipsis;
	white-space: nowrap;
}

.model-check {
	flex-shrink: 0;
	font-size: 14px;
	color: var(--primary-color);
}

.model-empty {
	padding: 14px;
	border: 1px dashed var(--line-field);
	border-radius: var(--radius-md);
	background: var(--fill-subtle);
	font-size: 12.5px;
	color: var(--text-faint);
	text-align: center;
}

.model-manual {
	display: flex;
	gap: 8px;
	margin-top: 10px;
}

.footer-hint {
	font-size: 12px;
	color: var(--text-muted);
	overflow: hidden;
	text-overflow: ellipsis;
	white-space: nowrap;
}
</style>
