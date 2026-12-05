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
				<div class="dlg-avatar">{{ t('notification.config.set.avatar') }}</div>
				<div class="dlg-heading">
					<div class="dlg-title-row">
						<h3 class="dlg-title">{{ isEdit ? t('notification.config.set.titleEdit') : t('notification.config.set.titleCreate') }}</h3>
						<span v-if="isEdit" class="dlg-pill">{{ form.name }}</span>
					</div>
					<p class="dlg-subtitle">{{ t('notification.config.set.subtitle') }}</p>
				</div>
				<button class="dlg-close" type="button" @click="visible = false" :title="t('common.close')">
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
					<el-form-item :label="t('notification.config.set.name')" prop="name">
						<el-input
							v-model="form.name"
							:placeholder="t('notification.config.set.namePlaceholder')"
							maxlength="64"
							show-word-limit
							size="large"
							clearable
						/>
					</el-form-item>
				</div>

				<div class="field span-2">
					<el-form-item :label="t('notification.config.set.channel')" prop="channel_id">
						<el-select
							v-model="form.channel_id"
							:placeholder="t('notification.config.set.channelPlaceholder')"
							size="large"
							filterable
							:disabled="!channels.length"
							class="w-full"
						>
							<el-option
								v-for="c in channels"
								:key="c.id"
								:label="t('notification.config.set.channelOption', { name: c.name, type: typeLabel(c.type) })"
								:value="c.id"
							/>
						</el-select>
					</el-form-item>
				</div>

				<div class="field span-2">
					<el-form-item :label="t('notification.config.set.projects')" prop="project_ids">
						<el-select
							v-model="form.project_ids"
							multiple
							filterable
							collapse-tags
							:max-collapse-tags="4"
							:placeholder="t('notification.config.set.projectsPlaceholder')"
							size="large"
							:disabled="!projects.length"
							class="w-full"
						>
							<el-option
								v-for="p in projects"
								:key="p.id"
								:label="p.name"
								:value="p.id"
							/>
						</el-select>
					</el-form-item>
				</div>

				<div class="field span-2">
					<el-form-item :label="t('notification.config.set.levels')" prop="levels">
						<div class="status-seg level-seg">
							<button
								v-for="lv in levels"
								:key="lv"
								type="button"
								class="status-opt"
								:class="{ active: form.levels.includes(lv) }"
								@click="toggleLevel(lv)"
							>
								<span class="status-dot" />
								<span class="status-copy">
									<span class="status-name">{{ lv }}</span>
									<span class="status-desc">{{ LEVEL_DESC[lv] ?? '' }}</span>
								</span>
								<el-icon v-if="form.levels.includes(lv)" class="status-check">
									<Check />
								</el-icon>
							</button>
						</div>
					</el-form-item>
				</div>

				<div class="field">
					<el-form-item :label="t('notification.config.set.interval')" prop="interval_minutes">
						<el-input-number
							v-model="form.interval_minutes"
							:min="1"
							:max="10080"
							size="large"
							controls-position="right"
							class="w-full"
						/>
					</el-form-item>
				</div>

				<div class="field">
					<el-form-item :label="t('notification.config.set.dedup')">
						<div class="status-seg">
							<button
								v-for="opt in DEDUP_OPTIONS"
								:key="String(opt.v)"
								type="button"
								class="status-opt"
								:class="{ active: form.dedup_by_error === opt.v }"
								@click="form.dedup_by_error = opt.v"
							>
								<span class="status-dot" />
								<span class="status-copy">
									<span class="status-name">{{ opt.t }}</span>
									<span class="status-desc">{{ opt.d }}</span>
								</span>
								<el-icon v-if="form.dedup_by_error === opt.v" class="status-check">
									<Check />
								</el-icon>
							</button>
						</div>
					</el-form-item>
				</div>
			</div>
		</el-form>

		<template #footer>
			<div class="dlg-footer">
				<span class="footer-hint">
					{{ form.dedup_by_error ? t('notification.config.set.dedupHintError') : t('notification.config.set.dedupHintProject') }}
				</span>
				<div class="footer-actions">
					<el-button size="large" @click="visible = false">{{ t('common.cancel') }}</el-button>
					<el-button size="large" type="primary" :loading="loading" @click="submit">
						{{ isEdit ? t('common.save') : t('notification.config.set.confirmCreate') }}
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
import '@/styles/set.scss'
import {
	channelMeta,
	createConfig,
	getConfigSetOptions,
	updateConfig,
	type ConfigItem,
	type ConfigSetOptions
} from '@/api/notification'

const props = defineProps<{
	modelValue: boolean
	data?: ConfigItem | null
	/** Project already selected on the list page, used as the default for new configs */
	defaultProjectId?: string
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

const { t } = useI18n()

// Channel type display names switch with the language; backend enum values stay unchanged
function typeLabel(type: string): string {
	if (type === 'email' || type === 'feishu') return t(`notification.channelType.${type}`)
	return channelMeta(type).label
}

// dedup_by_error is a UInt8 column; the UI uses 1/0 to align with the backend
const DEDUP_OPTIONS = computed(() => [
	{
		v: 1,
		t: t('notification.config.set.dedupByError'),
		d: t('notification.config.set.dedupByErrorDesc')
	},
	{
		v: 0,
		t: t('notification.config.set.dedupByProject'),
		d: t('notification.config.set.dedupByProjectDesc')
	}
])

const LEVEL_DESC = computed<Record<string, string>>(() => ({
	debug: t('notification.config.set.level.debug'),
	info: t('notification.config.set.level.info'),
	warn: t('notification.config.set.level.warn'),
	error: t('notification.config.set.level.error')
}))

const formRef = ref()
const loading = ref(false)
const options = ref<ConfigSetOptions>({
	projects: [],
	channels: [],
	levels: [],
	default_interval_minutes: 30
})

const projects = computed(() => options.value.projects)
const channels = computed(() => options.value.channels)
const levels = computed(() => options.value.levels)

const form = reactive({
	name: '',
	channel_id: '',
	project_ids: [] as string[],
	levels: [] as string[],
	interval_minutes: 30,
	dedup_by_error: 0
})

const formRules = computed(() => ({
	name: [
		{ required: true, message: t('notification.config.set.nameRequired'), trigger: 'blur' },
		{ min: 1, max: 64, message: t('notification.config.set.nameLength'), trigger: 'blur' }
	],
	channel_id: [
		{
			required: true,
			message: t('notification.config.set.channelRequired'),
			trigger: 'change'
		}
	],
	project_ids: [
		{
			type: 'array',
			required: true,
			message: t('notification.config.set.projectRequired'),
			trigger: 'change'
		}
	],
	levels: [
		{
			type: 'array',
			required: true,
			message: t('notification.config.set.levelRequired'),
			trigger: 'change'
		}
	]
}))

async function fetchOptions() {
	try {
		const res = await getConfigSetOptions()
		options.value = {
			projects: res.data.projects ?? [],
			channels: res.data.channels ?? [],
			levels: res.data.levels ?? [],
			default_interval_minutes: res.data.default_interval_minutes ?? 30
		}
	} catch {
		// Error toasts are shown centrally by the request interceptor
	}
}

onMounted(fetchOptions)

function resetForm() {
	const d = props.data
	form.name = d?.name ?? ''
	form.channel_id = d?.channel_id ?? ''
	form.project_ids = d?.project_ids ? [...d.project_ids] : []
	form.levels = d?.levels ? [...d.levels] : ['error']
	form.interval_minutes = d?.interval_minutes ?? options.value.default_interval_minutes
	form.dedup_by_error = d?.dedup_by_error ?? 0
	requestAnimationFrame(() => formRef.value?.clearValidate())
}

// Rebuild from the passed-in data on every open; clear leftover validation state after closing
watch(
	() => props.modelValue,
	async open => {
		if (!open) return
		await fetchOptions()
		resetForm()
		// When creating, if the list page has already filtered by project, default to it
		if (!props.data?.id && props.defaultProjectId && !form.project_ids.length) {
			form.project_ids = [props.defaultProjectId]
		}
	}
)

// Levels are multi-select cards; click to toggle the selected state
function toggleLevel(level: string) {
	const index = form.levels.indexOf(level)
	if (index >= 0) form.levels.splice(index, 1)
	else form.levels.push(level)
}

function submit() {
	formRef.value?.validate(async (valid: boolean) => {
		if (!valid || loading.value) return

		const payload = {
			name: form.name.trim(),
			channel_id: form.channel_id,
			project_ids: [...form.project_ids],
			levels: [...form.levels],
			interval_minutes: form.interval_minutes,
			dedup_by_error: form.dedup_by_error === 1
		}
		loading.value = true
		try {
			if (isEdit.value && props.data) {
				await updateConfig(props.data.id, payload, true)
			} else {
				await createConfig(payload, true)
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

<style scoped lang="scss">
.w-full {
	width: 100%;
}

/* Four level options; narrower so they don't wrap into two rows */
.level-seg {
	grid-template-columns: repeat(4, 1fr);
}
</style>
