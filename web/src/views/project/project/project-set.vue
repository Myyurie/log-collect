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
				<div class="dlg-avatar">{{ t('project.set.avatar') }}</div>
				<div class="dlg-heading">
					<div class="dlg-title-row">
						<h3 class="dlg-title">{{ isEdit ? t('project.set.titleEdit') : t('project.set.titleCreate') }}</h3>
						<span v-if="isEdit" class="dlg-pill">{{ form.name }}</span>
					</div>
					<p class="dlg-subtitle">{{ t('project.set.subtitle') }}</p>
				</div>
				<button class="dlg-close" type="button" @click="visible = false" :title="t('common.close')">
					<el-icon><Close /></el-icon>
				</button>
			</div>
		</template>

		<!-- The content area acts as the panel's positioning container: the panel covers only the form area, leaving the title bar and footer buttons unaffected -->
		<div class="dlg-body-wrap">
			<el-tabs v-model="activeTab" class="dlg-tabs">
			<el-tab-pane :label="t('project.set.tabBase')" name="base">
				<el-form
					ref="formRef"
					:model="form"
					:rules="formRules"
					label-position="top"
					@submit.prevent
				>
					<div class="grid">
						<div class="field span-2">
							<el-form-item :label="t('project.set.name')" prop="name">
								<el-input
									v-model="form.name"
									:placeholder="t('project.set.namePlaceholder')"
									maxlength="64"
									show-word-limit
									size="large"
									clearable
								/>
							</el-form-item>
						</div>

						<!-- Source type: cannot be changed after creation -->
					<div class="field span-2">
						<el-form-item :label="t('project.set.sourceType')" prop="source_type">
							<div class="status-seg">
								<button
									v-for="opt in sourceTypeOptions"
									:key="opt.value"
									type="button"
									class="status-opt"
									:class="{ active: form.source_type === opt.value, disabled: isEdit }"
									:disabled="isEdit"
									@click="onSourceTypeChange(opt.value)"
								>
									<span class="status-dot" />
									<span class="status-copy">
										<span class="status-name">{{ sourceTypeLabel(opt) }}</span>
										<span class="status-desc">
											{{ opt.value === 'file' ? t('project.set.sourceTypeFileDesc') : t('project.set.sourceTypeContainerDesc') }}
										</span>
									</span>
									<el-icon v-if="form.source_type === opt.value" class="status-check">
										<Check />
									</el-icon>
								</button>
							</div>
							<p v-if="isEdit" class="type-lock-hint">{{ t('project.set.typeLockHint') }}</p>
						</el-form-item>
					</div>

					<div v-if="isFile" class="field span-2">
						<el-form-item :label="t('project.set.rootPath')" prop="root_path">
							<el-input
								v-model="form.root_path"
								:placeholder="t('project.set.rootPathPlaceholder')"
								maxlength="512"
								size="large"
								clearable
							/>
						</el-form-item>
					</div>

					<!-- Container type: pick a container + default levels for the two streams -->
					<template v-else>
						<div class="field span-2">
							<el-form-item :label="t('project.set.container')" prop="container_name">
								<el-select
									v-model="form.container_name"
									:placeholder="t('project.set.containerPlaceholder')"
									size="large"
									filterable
									clearable
									class="w-full"
									:loading="containerLoading"
								>
									<el-option
										v-for="c in containerOptions"
										:key="c.value"
										:label="t('project.set.containerOption', { label: c.label, state: c.state })"
										:value="c.value"
									/>
								</el-select>
							</el-form-item>
						</div>

						<div class="field">
							<el-form-item :label="t('project.set.stdoutLevel')">
								<el-select
									v-model="form.stdout_level"
									:placeholder="t('project.set.levelFallbackPlaceholder')"
									size="large"
									clearable
								>
									<el-option v-for="l in levels" :key="l" :label="l" :value="l" />
								</el-select>
							</el-form-item>
						</div>

						<div class="field">
							<el-form-item :label="t('project.set.stderrLevel')">
								<el-select
									v-model="form.stderr_level"
									:placeholder="t('project.set.levelFallbackPlaceholder')"
									size="large"
									clearable
								>
									<el-option v-for="l in levels" :key="l" :label="l" :value="l" />
								</el-select>
							</el-form-item>
						</div>
					</template>

					<div v-if="isFile" class="field span-2">
						<el-form-item :label="t('project.set.initLoad')" prop="init_load">
							<div class="status-seg">
								<button
									v-for="opt in INIT_OPTIONS"
									:key="String(opt.v)"
									type="button"
									class="status-opt"
									:class="{ active: form.init_load === opt.v }"
									@click="form.init_load = opt.v"
								>
									<span class="status-dot" />
									<span class="status-copy">
										<span class="status-name">{{ initOptionName(opt) }}</span>
										<span class="status-desc">{{ initOptionDesc(opt) }}</span>
									</span>
									<el-icon v-if="form.init_load === opt.v" class="status-check">
										<Check />
									</el-icon>
								</button>
							</div>
						</el-form-item>
					</div>

					<!-- Container type: how many historical records to backfill at most on first collection -->
					<div v-else class="field span-2">
						<el-form-item :label="t('project.set.initLoadMax')" prop="init_load_max">
							<el-input-number
								v-model="form.init_load_max"
								:min="0"
								:max="1000000"
								:step="100"
								size="large"
								controls-position="right"
								class="w-full"
							/>
						<span class="type-lock-hint">{{ t('project.set.initLoadMaxHint') }}</span>
						</el-form-item>
					</div>

						<div class="field span-2">
							<el-form-item :label="t('project.set.description')" prop="description">
								<el-input
									v-model="form.description"
									type="textarea"
									:rows="3"
									:placeholder="t('project.set.descriptionPlaceholder')"
									maxlength="400"
									show-word-limit
								/>
							</el-form-item>
						</div>
					</div>
				</el-form>
			</el-tab-pane>

			<el-tab-pane v-if="isFile" :label="t('project.set.tabRule')" name="rule">
				<el-form ref="ruleFormRef" :model="rule" label-position="top" @submit.prevent>
					<div class="grid">
						<div class="field span-2">
							<el-form-item :label="t('project.set.filenamePattern')" class="split-item">
								<template #label>
									<span class="label-row">
										<span>{{ t('project.set.filenamePattern') }}</span>
										<button
											class="ai-btn"
											:class="{ active: aiFile.open }"
											type="button"
											:title="t('project.set.aiFilenameHint')"
											@click="aiFile.open = true"
										>
											<el-icon class="ai-btn-icon"><MagicStick /></el-icon>
											<span class="ai-btn-text">{{ t('project.set.aiAssistant') }}</span>
										</button>
									</span>
								</template>
								<el-input
									v-model="rule.filename_pattern"
									:placeholder="t('project.set.filenamePatternPlaceholder')"
									maxlength="512"
									size="large"
									clearable
								/>
							</el-form-item>
						</div>

						<div class="field span-2">
							<el-form-item :label="t('project.set.splitPattern')" class="split-item">
								<template #label>
									<span class="label-row">
										<span>{{ t('project.set.splitPattern') }}</span>
										<button
											class="ai-btn"
											:class="{ active: ai.open }"
											type="button"
											:title="t('project.set.aiSplitHint')"
											@click="openAiPanel"
										>
											<el-icon class="ai-btn-icon"><MagicStick /></el-icon>
											<span class="ai-btn-text">{{ t('project.set.aiAssistant') }}</span>
										</button>
									</span>
								</template>
								<el-input
									v-model="rule.split_pattern"
									:placeholder="t('project.set.splitPatternPlaceholder')"
									maxlength="512"
									size="large"
									clearable
								/>
							</el-form-item>
						</div>

						<div class="field span-2">
							<el-form-item>
								<template #label>
									<span class="label-row">
										<span>{{ t('project.set.dateFormats') }}</span>
										<el-tooltip :content="t('project.set.dateFormatsTip')" placement="top">
											<el-icon class="tip-icon"><QuestionFilled /></el-icon>
										</el-tooltip>
									</span>
								</template>
								<el-select
									v-model="rule.date_formats"
									multiple
									filterable
									allow-create
									default-first-option
									collapse-tags
									:max-collapse-tags="4"
									:reserve-keyword="false"
									size="large"
									class="df-select"
									:placeholder="t('project.set.dateFormatsPlaceholder')"
								>
									<el-option
										v-for="opt in formatOptions"
										:key="opt.format"
										:label="opt.format"
										:value="opt.format"
									>
										<span class="df-opt">
											<span class="df-fmt">{{ opt.format }}</span>
											<span class="df-eg">{{ opt.example }}</span>
										</span>
									</el-option>
								</el-select>
								<p class="df-hint">
									{{ t('project.set.dateFormatsHint') }}
									<span class="df-egs">
										<el-tooltip
											v-for="opt in demoFormats"
											:key="opt.format"
											:content="opt.format"
											placement="top"
										>
											<span class="df-eg-item">{{ opt.example }}</span>
										</el-tooltip>
									</span>
								</p>
							</el-form-item>
						</div>

						<div class="field span-2">
							<el-form-item>
								<template #label>
									<span class="label-row">
										<el-checkbox v-model="rule.smart_date_enabled">
											{{ t('project.set.smartDate') }}
										</el-checkbox>
										<el-tooltip :content="t('project.set.smartDateTip')" placement="top">
											<el-icon class="tip-icon"><QuestionFilled /></el-icon>
										</el-tooltip>
									</span>
								</template>
							</el-form-item>
						</div>

						<div v-if="!rule.smart_date_enabled" class="field span-2">
							<el-form-item :label="t('project.set.pathDateFormat')">
								<el-input
									v-model="rule.path_date_format"
									:placeholder="t('project.set.pathDateFormatPlaceholder')"
									maxlength="64"
									size="large"
									clearable
								/>
							</el-form-item>
						</div>

						<div class="field">
							<el-form-item :label="t('project.set.defaultLevel')">
								<el-select
									v-model="rule.default_level"
									:placeholder="t('project.set.defaultLevelPlaceholder')"
									size="large"
									clearable
								>
									<el-option v-for="l in levels" :key="l" :label="l" :value="l" />
								</el-select>
							</el-form-item>
						</div>
					</div>
				</el-form>
			</el-tab-pane>
		</el-tabs>

			<!-- AI assist: slides in from the right of the content area; paste a log to fill in rule options -->
		<AiRulePanel v-model="ai.open" @apply="applySuggestion" />
		<AiFilenamePanel v-model="aiFile.open" @apply="applyFilenamePattern" />
		</div>

		<template #footer>
			<div class="dlg-footer">
				<el-button text @click="reset">{{ t('common.reset') }}</el-button>
				<div class="footer-actions">
					<el-button
						v-if="activeTab === 'rule' && isFile"
						size="large"
						type="danger"
						plain
						@click="clearRule"
					>
							{{ t('project.set.clearRule') }}
						</el-button>
						<el-button size="large" @click="visible = false">{{ t('common.cancel') }}</el-button>
						<el-button size="large" type="primary" :loading="loading" @click="submit">
							{{ isEdit ? t('common.save') : t('project.set.confirmCreate') }}
						</el-button>
				</div>
			</div>
		</template>
	</el-dialog>
</template>

<script setup lang="ts">
// Copyright 2026 Myyurie (https://github.com/Myyurie)
import { computed, onMounted, reactive, ref, watch } from 'vue'
import { useI18n } from 'vue-i18n'
import { ElMessage, ElMessageBox } from 'element-plus'
import '@/styles/set.scss'
import '@/styles/ai-btn.scss'
import { type RuleSuggestResult } from '@/api/ai'
import AiFilenamePanel from './ai-filename-panel.vue'
import AiRulePanel from './ai-rule-panel.vue'
import {
	createProject,
	getContainerOptions,
	getDateFormatOptions,
	getSetOptions,
	updateProject,
	type ContainerOption,
	type ContainerPayload,
	type DateFormatOption,
	type ProjectItem,
	type SelectOption
} from '@/api/project'
import type { RuleEnginePayload } from '@/api/ruleEngine'

const props = defineProps<{
	modelValue: boolean
	data?: ProjectItem | null
}>()

const emit = defineEmits<{
	(e: 'update:modelValue', value: boolean): void
	(e: 'saved'): void
}>()

const visible = computed({
	get: () => props.modelValue,
	set: value => emit('update:modelValue', value)
})

const { t } = useI18n()

const isEdit = computed(() => Boolean(props.data?.id))

/** Currently selected source type; on edit use the saved value (and it can't be changed) */
const isFile = computed(() => form.source_type !== 'container')

/** Whether a container restart is needed: a new file-type project, or the log root dir changed on edit */
const rootPathChanged = computed(() => {
	if (form.source_type !== 'file') return false
	if (!isEdit.value) return Boolean(form.root_path.trim())
	return (props.data?.root_path ?? '').trim() !== form.root_path.trim()
})

const activeTab = ref('base')

// Source type options are provided by the backend (projects/setOptions' source_types); label uses i18n, since backend copy may be Chinese-only
const sourceTypeOptions = ref<SelectOption[]>([
	{ value: 'file', label: '' },
	{ value: 'container', label: '' }
])

/** Source type display name: built-in types use i18n, others fall back to the backend label */
function sourceTypeLabel(opt: SelectOption): string {
	if (opt.value === 'file') return t('project.set.sourceTypeFile')
	if (opt.value === 'container') return t('project.set.sourceTypeContainer')
	return opt.label
}

// Container dropdown: only fetch when the container type is selected
const containerOptions = ref<ContainerOption[]>([])
const containerLoading = ref(false)
let containersLoaded = false

async function fetchContainers() {
	if (containersLoaded || containerLoading.value) return
	containerLoading.value = true
	try {
		const res = await getContainerOptions()
		containerOptions.value = res.data.containers ?? []
		containersLoaded = true
	} catch {
		// Error toasts are shown centrally by the request interceptor
	} finally {
		containerLoading.value = false
	}
}

function onSourceTypeChange(value: string) {
	if (isEdit.value) return
	form.source_type = value
	if (value === 'container') {
		activeTab.value = 'base'
		fetchContainers()
	}
}

// init_load is a UInt8 column; the UI uses 1/0 to align with the backend
const INIT_OPTIONS = [{ v: 1 }, { v: 0 }]

/** Init option copy: switches with the language */
function initOptionName(opt: (typeof INIT_OPTIONS)[number]): string {
	return t(opt.v === 1 ? 'project.set.initOptions.load' : 'project.set.initOptions.skip')
}

function initOptionDesc(opt: (typeof INIT_OPTIONS)[number]): string {
	return t(opt.v === 1 ? 'project.set.initOptions.loadDesc' : 'project.set.initOptions.skipDesc')
}

const DATE_SOURCE_OPTIONS = [
	{ v: 'filename' as const },
	{ v: 'content' as const }
]

const LEVELS = ['debug', 'info', 'warn', 'error']

// Timezone / level options are provided by the backend; the frontend doesn't hardcode them
const timezones = ref<SelectOption[]>([])
const defaultTimezone = ref('')
const levels = ref<string[]>(LEVELS)
const defaultLevel = ref('info')

async function fetchOptions() {
	if (timezones.value.length) return
	try {
		const res = await getSetOptions()
		timezones.value = res.data.timezones ?? []
		defaultTimezone.value = res.data.default_timezone ?? ''
		levels.value = res.data.levels ?? LEVELS
		defaultLevel.value = res.data.default_level ?? 'info'
		if (res.data.source_types?.length) sourceTypeOptions.value = res.data.source_types
	} catch {
		// Error toasts are shown centrally by the request interceptor
	}
}

onMounted(fetchOptions)

// The cleared state is derived from ruleEmptied; no separate flag is kept
// Rule snapshot when the dialog opens, used to tell whether the user has edited
const ruleSnapshot = ref('')

const formRef = ref()
const loading = ref(false)

const form = reactive({
	name: '',
	source_type: 'file' as 'file' | 'container',
	root_path: '',
	description: '',
	init_load: 0,
	init_load_max: 0,
	container_name: '',
	stdout_level: '',
	stderr_level: ''
})

const rule = reactive({
	name: t('project.set.defaultRuleName'),
	filename_pattern: '',
	split_pattern: '',
	// Date format multi-select: the extraction regex is derived by the backend from the formats; empty = all system defaults
	date_formats: [] as string[],
	smart_date_enabled: false,
	path_date_format: '',
	timezone: '',
	default_level: '',
	priority: 0
})

const formRules = computed(() => ({
	name: [
		{ required: true, message: t('project.set.rules.nameRequired'), trigger: 'blur' },
		{ min: 1, max: 64, message: t('project.set.rules.nameLength'), trigger: 'blur' }
	],
	// Only file type needs a root path; container type validates the container name instead
	...(isFile.value
		? {
				root_path: [
					{ required: true, message: t('project.set.rules.rootPathRequired'), trigger: 'blur' },
					{ max: 512, message: t('project.set.rules.rootPathMax'), trigger: 'blur' }
				]
			}
		: {
				container_name: [
					{ required: true, message: t('project.set.rules.containerRequired'), trigger: 'change' }
				]
			}),
	description: [{ max: 400, message: t('project.set.rules.descriptionMax'), trigger: 'blur' }]
}))

function resetForm() {
	const d = props.data
	form.name = d?.name ?? ''
	form.source_type = d?.source_type ?? 'file'
	form.root_path = d?.root_path ?? ''
	form.description = d?.description ?? ''
	form.init_load = d?.init_load ?? 0
	form.init_load_max = d?.init_load_max ?? 0
	form.container_name = d?.container?.container_name ?? ''
	form.stdout_level = d?.container?.stdout_level ?? ''
	form.stderr_level = d?.container?.stderr_level ?? ''
	if (form.source_type === 'container') fetchContainers()
	requestAnimationFrame(() => formRef.value?.clearValidate())
}

// Rule defaults for a new project: filenames only accept .log; date formats come from the common options provided by the backend (all selected);
// split rule left empty = split by newline (parser.split_stream's empty-mode branch).
const DEFAULT_FILENAME_PATTERN = '\\.log$'

// Date format options (format + example rendered at the current time), provided by /projects/dateFormatOptions
const formatOptions = ref<DateFormatOption[]>([])
// Hint-area examples: fixed demo moment, covering all supported directives (separate from the dropdown candidates)
const demoFormats = ref<DateFormatOption[]>([])
async function fetchFormatOptions() {
	if (formatOptions.value.length) return
	try {
		const res = await getDateFormatOptions()
		formatOptions.value = res.data.formats ?? []
		demoFormats.value = res.data.demos ?? []
	} catch {
		// Error toasts are shown centrally by the request interceptor
	}
}

// Unchecking: only removes from the selected list; the option itself stays in the list (can be re-checked)
// A format newly added by the user via allow-create isn't in the option list; add an entry so the dropdown can show its example
watch(
	() => rule.date_formats,
	list => {
		fillExamples([...list])
	},
	{ deep: true }
)

/**
 * Fill in examples for custom formats. Must go through the backend: %b/%B/%a/%A depend on locale,
 * and frontend JS month names may differ from Python, so local assembly would show e.g. `%b 15 01:13:40`.
 */
async function fillExamples(formats: string[]) {
	const missing = formats.filter(
		f => !formatOptions.value.some(o => o.format === f)
	)
	if (!missing.length) return
	try {
		const res = await getDateFormatOptions(missing)
		const got: DateFormatOption[] = res.data.examples ?? []
		for (const item of got) {
			if (!formatOptions.value.some(o => o.format === item.format)) {
				formatOptions.value.push(item)
			}
		}
	} catch {
		// Error toasts are shown centrally by the request interceptor; a missing example doesn't affect saving
	}
}

function resetRule() {
	const r = props.data?.rule_engine
	rule.name = r?.name ?? t('project.set.defaultRuleName')
	rule.filename_pattern = r?.filename_pattern ?? DEFAULT_FILENAME_PATTERN
	rule.split_pattern = r?.split_pattern ?? ''
	// An empty date_formats = don't parse log time, use collection time directly (in the UI, nothing checked).
	// Both create and edit display the DB value as-is, avoiding "looks all-selected but cleared after saving".
	rule.date_formats = [...(r?.date_formats ?? [])]
	rule.smart_date_enabled = Boolean(r?.smart_date_enabled)
	rule.path_date_format = r?.path_date_format ?? ''
	rule.timezone = r?.timezone ?? defaultTimezone.value
	rule.default_level = r?.default_level ?? defaultLevel.value
	rule.priority = r?.priority ?? 0
	// The snapshot is used to tell whether the user really changed the rules (changing back to the original also counts as unchanged)
	ruleSnapshot.value = JSON.stringify(rule)
}

// All fields empty = rule void; when submitting send {} so the backend soft-deletes it
const ruleEmptied = computed(() => {
	return (
		!rule.filename_pattern.trim() &&
		!rule.split_pattern.trim() &&
		rule.date_formats.length === 0 &&
		!rule.smart_date_enabled &&
		!rule.path_date_format.trim()
	)
})

// Rebuild the form from the passed-in data on every open; clear leftover validation state after closing
watch(
	() => props.modelValue,
	async open => {
		if (!open) return
		activeTab.value = 'base'
		ai.open = false
		aiFile.open = false
		// Options may not be back yet (first open can precede the request response); fetch them first before setting defaults
		await Promise.all([fetchOptions(), fetchFormatOptions()])
		resetForm()
		resetRule()
	}
)

function reset() {
	if (activeTab.value === 'rule') resetRule()
	else resetForm()
}

// ========== AI-assisted filling ==========
const ai = reactive({ open: false })
const aiFile = reactive({ open: false })

function openAiPanel() {
	activeTab.value = 'rule'
	ai.open = true
}

/** Filename matching regex: fill directly into the corresponding form field after AI generation */
function applyFilenamePattern(pattern: string) {
	rule.filename_pattern = pattern
}

/** Fill the AI result into the rule form; when there's no date, fill only the split regex and keep date formats as-is */
function applySuggestion(data: RuleSuggestResult) {
	rule.split_pattern = data.split_pattern || ''
	if (!data.has_date || !data.date_formats?.length) return
	// The AI may return a custom format not in the dropdown; add it to the options so the UI can see and save it
	fillExamples(data.date_formats)
	rule.date_formats = [...data.date_formats]
}

// Clear the form (keeping defaults like timezone/level); on submit an empty form is judged as cleared
function clearRule() {
	rule.filename_pattern = ''
	rule.split_pattern = ''
	rule.date_formats = []
	rule.smart_date_enabled = false
	rule.path_date_format = ''
	rule.name = t('project.set.defaultRuleName')
	rule.priority = 0
	rule.timezone = defaultTimezone.value
	rule.default_level = defaultLevel.value
}

function rulePayload(): RuleEnginePayload {
	return {
		name: rule.name.trim() || t('project.set.defaultRuleName'),
		filename_pattern: rule.filename_pattern.trim() || undefined,
		split_pattern: rule.split_pattern.trim() || undefined,
		date_formats: rule.date_formats.length ? [...rule.date_formats] : undefined,
		smart_date_enabled: rule.smart_date_enabled,
		path_date_format: rule.path_date_format.trim() || undefined,
		timezone: rule.timezone.trim() || undefined,
		default_level: rule.default_level || undefined,
		priority: rule.priority
	}
}

function containerPayload(): ContainerPayload {
	return {
		container_name: form.container_name,
		stdout_level: form.stdout_level || undefined,
		stderr_level: form.stderr_level || undefined
	}
}

function submit() {
	formRef.value?.validate(async (valid: boolean) => {
		// Validation fields are all on the "Basic Info" tab; switch back on failure, otherwise the user on the rule engine tab won't see the red text
		if (!valid) {
			activeTab.value = 'base'
			ElMessage.warning(t('project.set.validationFailed'))
			return
		}
		if (loading.value) return

		if (isFile.value) {
			// All rule fields empty -> send {} so the backend soft-deletes it
			const ruleEngine = ruleEmptied.value ? {} : rulePayload()

			// Prompt confirmation when the rule engine hasn't been edited
			if (JSON.stringify(ruleEngine) === '{}') {
				try {
					await ElMessageBox.confirm(
						t('project.set.ruleEmptyConfirm'),
						t('project.set.ruleEmptyTitle'),
						{
							type: 'warning',
							confirmButtonText: t('project.set.ruleEmptyConfirmButton'),
							cancelButtonText: t('common.cancel')
						}
					)
				} catch {
					return // user cancelled
				}
			}

			const payload = {
				name: form.name.trim(),
				root_path: form.root_path.trim(),
				description: form.description.trim() || undefined,
				init_load: form.init_load === 1,
				rule_engine: ruleEngine
			}
			await save(payload)
			return
		}

		// Container type: no root_path / rule_engine / init_load
		const payload = {
			name: form.name.trim(),
			description: form.description.trim() || undefined,
			init_load_max: form.init_load_max,
			container: containerPayload()
		}
		await save(payload)
	})
}

async function save(payload: Record<string, unknown>) {
	// Take the snapshot before saving: on success show the prompt, on failure don't
	const needComposeRestart = rootPathChanged.value
	let ok = false
	loading.value = true
	try {
		if (isEdit.value && props.data) {
			await updateProject(props.data.id, payload, true)
		} else {
			await createProject(
				form.source_type === 'container'
					? { ...payload, source_type: 'container' }
					: { ...payload, source_type: 'file' },
				true
			)
		}
		ok = true
		visible.value = false
		emit('saved')
	} catch {
		// Error toasts are shown centrally by the request interceptor
	} finally {
		loading.value = false
	}

	// The backend has rewritten the collection mounts in compose.yaml, but the container must be restarted to actually mount the new dir
	if (ok && needComposeRestart) {
		await ElMessageBox.alert(
			t('project.set.composeRestartConfirm'),
			t('project.set.composeRestartTitle'),
			{
				type: 'warning',
				dangerouslyUseHTMLString: true,
				confirmButtonText: t('project.set.composeRestartDone')
			}
		).catch(() => {})
	}
}
</script>

<style scoped lang="scss">
.dlg-tabs {
	padding: 0 6px;

	:deep(.el-tabs__header) {
		margin-bottom: 16px;
	}
}

/* Positioning anchor for the panel: the panel covers only this content area */
.dlg-body-wrap {
	position: relative;
	overflow: hidden;
	border-radius: var(--radius-md);
	/* Offset .el-dialog__body's padding (20px 26px 4px), so this container extends to the padding's outer edge:
	   the AI mask uses inset:0 to fill here, otherwise a ring of un-dimmed padding shows on the left/right/bottom.
	   Whatever it expands by, add back the same padding, so content position stays unchanged. */
	margin: -20px -26px -4px;
	padding: 20px 26px 4px;
}

.w-full {
	width: 100%;
}

.type-lock-hint {
	display: block;
	margin-top: 6px;
	font-size: 12px;
	color: var(--el-text-color-secondary);
}

.df-select {
	width: 100%;
}

.df-opt {
	display: flex;
	align-items: center;
	gap: 12px;

	.df-fmt {
		font-family: ui-monospace, SFMono-Regular, Menlo, monospace;
		font-size: 12.5px;
		color: var(--text-label);
	}

	.df-eg {
		font-size: 12px;
		color: var(--text-muted);
	}
}

.df-hint {
	margin: 4px 0 0;
	font-size: 12px;
	line-height: 1.9;
	color: var(--text-muted);
}

.tip-icon {
	font-size: 14px;
	color: var(--text-faint);
	cursor: help;
	vertical-align: middle;

	&:hover {
		color: var(--primary-color);
	}
}

/* Example list: two per row, monospace, dashed underline hints it's hoverable */
.df-egs {
	display: inline-grid;
	grid-template-columns: repeat(2, auto);
	justify-items: start;
	gap: 0 16px;
	margin-left: 4px;
}

.df-eg-item {
	font-family: ui-monospace, SFMono-Regular, Menlo, monospace;
	color: var(--primary-color);
	cursor: help;
	border-bottom: 1px dashed currentColor;
}

.df-eg-item:hover {
	color: var(--primary-deep);
}

.status-opt.disabled {
	cursor: not-allowed;
	opacity: 0.6;
}
</style>