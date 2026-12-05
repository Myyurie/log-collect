<template>
	<el-dialog
		v-model="visible"
		width="720px"
		top="8vh"
		destroy-on-close
		:show-close="false"
		class="example-set-dialog"
		:close-on-click-modal="false"
		:close-on-press-escape="false"
	>
		<template #header>
			<div class="dlg-header">
				<div class="dlg-avatar">{{ t('setting.userSet.avatar') }}</div>
				<div class="dlg-heading">
					<div class="dlg-title-row">
						<h3 class="dlg-title">{{ isEdit ? t('setting.userSet.editTitle') : t('setting.userSet.createTitle') }}</h3>
						<span v-if="isEdit" class="dlg-pill">{{ form.username }}</span>
					</div>
					<p class="dlg-subtitle">{{ t('setting.userSet.subtitle') }}</p>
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
			<el-tabs v-model="activeTab" class="dlg-tabs">
				<el-tab-pane :label="t('setting.userSet.tabBase')" name="base">
					<div class="grid">
						<div class="field">
							<el-form-item :label="t('setting.userSet.username')" prop="username">
								<el-input
									v-model="form.username"
									:placeholder="t('setting.userSet.usernamePlaceholder')"
									maxlength="64"
									size="large"
									:disabled="isEdit"
									clearable
								/>
							</el-form-item>
						</div>

						<div class="field">
							<el-form-item :label="isEdit ? t('setting.userSet.passwordEditLabel') : t('setting.userSet.passwordLabel')" prop="password">
								<el-input
									v-model="form.password"
									type="password"
									show-password
									:placeholder="isEdit ? t('setting.userSet.passwordEditPlaceholder') : t('setting.userSet.passwordPlaceholder')"
									maxlength="128"
									size="large"
								/>
							</el-form-item>
						</div>

						<div class="field">
							<el-form-item :label="t('setting.userSet.name')" prop="name">
								<el-input v-model="form.name" :placeholder="t('setting.userSet.optional')" maxlength="64" size="large" clearable />
							</el-form-item>
						</div>

						<div class="field span-2">
							<el-form-item :label="t('setting.userSet.email')" prop="email">
								<el-input v-model="form.email" :placeholder="t('setting.userSet.optional')" maxlength="128" size="large" clearable />
							</el-form-item>
						</div>
					</div>
				</el-tab-pane>

				<el-tab-pane name="perms">
					<template #label>
						<span class="tab-label">
							{{ t('setting.userSet.tabPerms') }}
							<!-- Super admins don't show the matrix; hide the badge too, so there's no confusion of "N exceptions" with nothing visible -->
							<span v-if="!isSuperRole" class="tab-badge">{{ overrideCount }}</span>
						</span>
					</template>

					<div class="grid">
						<div class="field span-2">
							<el-form-item :label="t('setting.userSet.globalRole')" prop="role">
								<el-radio-group v-model="form.role" size="large">
									<el-radio-button value="super">{{ t('setting.userSet.roleSuperDesc') }}</el-radio-button>
									<el-radio-button value="viewer">{{ t('setting.userSet.roleViewerDesc') }}</el-radio-button>
								</el-radio-group>
								<p class="field-hint">
									{{ t('setting.userSet.roleHint') }}
								</p>
							</el-form-item>
						</div>
					</div>

					<!-- Super admins always have full read-write, so the project permission matrix is meaningless for them; replace it directly with an explanation -->
					<div v-if="isSuperRole" class="matrix-super-hint">
						<el-icon class="matrix-super-icon"><InfoFilled /></el-icon>
						<span>{{ t('setting.userSet.superHint') }}</span>
					</div>

					<div v-else class="matrix">
						<div class="matrix-head">
							<span class="matrix-pill">{{ t('setting.userSet.matrixCount', { count: overrideCount, total: projects.length }) }}</span>
							<span class="matrix-sub">
								{{ t('setting.userSet.matrixHint') }}
							</span>
						</div>

						<div v-loading="loadingProjects" class="matrix-body">
							<div
								v-for="p in projects"
								:key="p.id"
								class="matrix-row"
								:class="'lv-' + (overrides[p.id] || 'ghost')"
							>
								<span class="matrix-name" :title="p.name">{{ p.name }}</span>
								<el-radio-group v-model="overrides[p.id]" size="small" class="matrix-radio">
									<el-radio-button
										v-for="opt in MATRIX_ROLE_OPTIONS"
										:key="opt.value"
										:value="opt.value"
									>
										{{ opt.label }}
									</el-radio-button>
								</el-radio-group>
							</div>
							<div v-if="!loadingProjects && !projects.length" class="matrix-empty">
								{{ t('setting.userSet.noProjects') }}
							</div>
						</div>
					</div>
				</el-tab-pane>
			</el-tabs>
		</el-form>

		<template #footer>
			<div class="dlg-footer">
				<el-button text @click="reset">{{ t('common.reset') }}</el-button>
				<div class="footer-actions">
					<el-button size="large" @click="visible = false">{{ t('common.cancel') }}</el-button>
					<el-button size="large" type="primary" :loading="loading" @click="submit">
						{{ isEdit ? t('setting.userSet.saveEdit') : t('setting.userSet.createConfirm') }}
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
import '@/styles/set.scss'
import { createAdmin, updateAdmin, type AdminItem, type GlobalRole } from '@/api/admin'
import { getAllProjectOptions } from '@/api/project'

const { t } = useI18n()

/**
 * The three tiers of the project permission matrix. No "inherit":
 * unconfigured projects are derived from the global role, and the matrix is only shown when the global role is read-only,
 * at which point default_project_role is always none--completely equivalent to explicitly choosing "no permission",
 * so the default falls straight to none, and the intermediate "inherit" state is no longer needed.
 */
const MATRIX_ROLE_OPTIONS = computed<{ value: string; label: string }[]>(() => [
	{ value: 'super', label: t('setting.userSet.permRw') },
	{ value: 'viewer', label: t('setting.userSet.permViewer') },
	{ value: 'none', label: t('setting.userSet.permNone') }
])

const props = defineProps<{
	modelValue: boolean
	data?: AdminItem | null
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

const activeTab = ref('base')

const formRef = ref()
const loading = ref(false)
const loadingProjects = ref(false)
const projects = ref<{ id: string; name: string }[]>([])
/** Project id -> 'super' | 'viewer' | 'none', always has a value; none means "unconfigured" and is not written to the DB */
const overrides = reactive<Record<string, string>>({})

const form = reactive({
	username: '',
	password: '',
	name: '',
	email: '',
	role: 'viewer' as GlobalRole
})

/** Number of projects explicitly configured as read-write or read-only; no-permission isn't persisted and isn't counted */
const overrideCount = computed(
	() => projects.value.filter(p => overrides[p.id] && overrides[p.id] !== 'none').length
)

/**
 * Global super admin: the backend treats super admins as read-write on all projects, so per-project config has no effect
 * (see admin_service._resolve_role). Therefore the project permission matrix is not shown,
 * and project_roles is not submitted--avoiding the impression that "configuring it matters".
 */
const isSuperRole = computed(() => form.role === 'super')

const formRules = computed(() => ({
	username: [
		{ required: true, message: t('setting.userSet.usernameRequired'), trigger: 'blur' },
		{ min: 3, max: 64, message: t('setting.userSet.usernameLength'), trigger: 'blur' }
	],
	password: [
		{
			validator: (_r: unknown, value: string, cb: (e?: Error) => void) => {
				if (!isEdit.value && !value) return cb(new Error(t('setting.userSet.passwordRequired')))
				if (value && value.length < 8) return cb(new Error(t('setting.userSet.passwordMin')))
				if (value && (!/[A-Za-z]/.test(value) || !/[0-9]/.test(value)))
					return cb(new Error(t('setting.userSet.passwordNeedLetterDigit')))
				cb()
			},
			trigger: 'blur'
		}
	],
	email: [{ type: 'email', message: t('setting.userSet.emailInvalid'), trigger: 'blur' }]
}))

/** Every project must have an initial value: '' means inherit, otherwise none is selected in the radio group */
/** Every project must have a value: use the DB config if present, otherwise none (equivalent to the old "inherit") */
function seedOverrides() {
	for (const key of Object.keys(overrides)) delete overrides[key]
	for (const p of projects.value) {
		// Legacy data may carry '' or illegal values; normalize everything to none
		const saved = props.data?.project_roles?.[p.id]
		overrides[p.id] = saved === 'super' || saved === 'viewer' ? saved : 'none'
	}
}

function resetForm() {
	const d = props.data
	form.username = d?.username ?? ''
	form.password = ''
	form.name = d?.name ?? ''
	form.email = d?.email ?? ''
	form.role = (d?.role as GlobalRole) ?? 'viewer'

	seedOverrides()
	requestAnimationFrame(() => formRef.value?.clearValidate())
}

async function fetchProjects() {
	loadingProjects.value = true
	try {
		const res = await getAllProjectOptions()
		projects.value = res.data.projects ?? []
		// The project list arrives asynchronously; seed the initial values again once received
		seedOverrides()
	} catch {
		// Error toasts are shown centrally by the request interceptor
	} finally {
		loadingProjects.value = false
	}
}

// Rebuild the form from the passed-in data on every open; clear leftover validation state after closing
watch(
	() => props.modelValue,
	async open => {
		if (!open) return
		activeTab.value = 'base'
		resetForm()
		if (!projects.value.length) await fetchProjects()
	}
)

function reset() {
	resetForm()
}

/**
 * Submit only projects explicitly configured as read-write or read-only; "no permission" isn't persisted--the backend
 * already derives unconfigured projects as none by global role (default_project_role), so writing it in is just noise.
 *
 * Super admins return undefined rather than {}: an empty object in PATCH would be treated by the backend as "clear" and written to the DB
 * (admin_service.update maps {} to None), while super admins don't show the matrix at all
 * and have no selectable value to submit--only by not sending the field (PATCH semantics = leave untouched) can existing config be preserved,
 * taking effect again if the account is later downgraded to viewer.
 */
function collectProjectRoles(): Record<string, string> | undefined {
	if (isSuperRole.value) return undefined
	const result: Record<string, string> = {}
	for (const [pid, role] of Object.entries(overrides)) {
		if (role && role !== 'none') result[pid] = role
	}
	return result
}

function submit() {
	formRef.value?.validate(async (valid: boolean) => {
		// Validation fields are all on the "Basic Info" tab; switch back on failure, otherwise the user on the permissions tab won't see the error
		if (!valid) {
			activeTab.value = 'base'
			return
		}
		if (loading.value) return
		const project_roles = collectProjectRoles()
		loading.value = true
		try {
			if (isEdit.value && props.data) {
				await updateAdmin(props.data.id, {
					name: form.name.trim() || undefined,
					email: form.email.trim() || undefined,
					role: form.role,
					project_roles,
					...(form.password ? { password: form.password } : {})
				}, true)
			} else {
				await createAdmin({
					username: form.username.trim(),
					password: form.password,
					name: form.name.trim() || undefined,
					email: form.email.trim() || undefined,
					role: form.role,
					project_roles
				}, true)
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
.dlg-tabs {
	padding: 0 6px;

	:deep(.el-tabs__header) {
		margin-bottom: 16px;
	}
}

/* Tab text carries a badge with the count of individually configured projects */
.tab-label {
	display: inline-flex;
	align-items: center;
	gap: 6px;
}

.tab-badge {
	padding: 0 6px;
	border-radius: var(--radius-pill);
	font-size: 11px;
	font-weight: 600;
	font-variant-numeric: tabular-nums;
	color: var(--primary-deep);
	background: var(--primary-light);
	border: 1px solid var(--primary-border);
}

.field-hint {
	width: 100%;
	margin: 6px 0 0;
	font-size: 12px;
	line-height: 1.5;
	color: var(--text-faint);
}

/* ---- Project permission matrix ----
   The selected state doesn't rely only on Element Plus's default light-blue fill: color by permission tier (read-write green / read-only blue / no-permission gray),
   plus a same-color vertical bar on the left of the row. With many projects, one glance reveals "what permission each row has". */
.matrix {
	--lv-super: #17a968;
	--lv-viewer: var(--primary-color);
	--lv-none: #8b97a8;
}

.matrix-head {
	display: flex;
	align-items: center;
	gap: 8px;
	margin-bottom: 10px;
}

/* Super admin form: replace the matrix position with a one-line explanation */
.matrix-super-hint {
	display: flex;
	align-items: center;
	gap: 8px;
	padding: 12px 14px;
	border-radius: var(--radius-md);
	background: var(--primary-fill-soft);
	border: 1px solid var(--primary-border);
	font-size: 12.5px;
	line-height: 1.6;
	color: var(--text-body);
}

.matrix-super-icon {
	flex-shrink: 0;
	font-size: 15px;
	color: var(--primary-color);
}

/* Badge for individually configured count: lets the user know whether inheritance has been overridden */
.matrix-pill {
	padding: 1px 8px;
	border-radius: var(--radius-pill);
	font-size: 11px;
	font-weight: 600;
	font-variant-numeric: tabular-nums;
	color: var(--primary-deep);
	background: var(--primary-light);
	border: 1px solid var(--primary-border);
}

.matrix-sub {
	font-size: 12px;
	color: var(--text-faint);
}

.matrix-body {
	max-height: 300px;
	overflow-y: auto;
	border: 1px solid var(--line-soft);
	border-radius: var(--radius-md);
	background: var(--fill-subtle);
	padding: 4px 8px;
}

.matrix-row {
	display: flex;
	align-items: center;
	justify-content: space-between;
	gap: 12px;
	padding: 5px 8px 5px 0;
	border-radius: var(--radius-sm);
	/* Left color bar: absolutely positioned, to avoid expanding the row height */
	position: relative;

	&::before {
		content: '';
		position: absolute;
		left: 0;
		top: 6px;
		bottom: 6px;
		width: 3px;
		border-radius: 2px;
		background: var(--row-color, transparent);
	}

	&:hover {
		background: var(--bg-card);
	}

	&.lv-super {
		--row-color: var(--lv-super);
	}

	&.lv-viewer {
		--row-color: var(--lv-viewer);
	}

	&.lv-none {
		--row-color: var(--lv-none);
	}

	/* Fallback state: don't draw the color bar while overrides hasn't finished seeding (value missing) */
	&.lv-ghost {
		--row-color: transparent;
	}
}

.matrix-name {
	flex: 1;
	min-width: 0;
	padding-left: 10px;
	font-size: 13px;
	color: var(--text-body);
	overflow: hidden;
	text-overflow: ellipsis;
	white-space: nowrap;
}

/* Radio segmented control: shrink padding and font size so four tiers in one row don't blow out the row width */
.matrix-radio {
	flex-shrink: 0;
}

.matrix-radio :deep(.el-radio-button__inner) {
	padding: 5px 11px;
	font-size: 12.5px;
	font-weight: 500;
	color: var(--text-muted);
	background: transparent;
	border-color: var(--line-field);
}

.matrix-radio :deep(.el-radio-button__inner:hover) {
	color: var(--text-body);
	background: var(--bg-card);
}

/* Selected state: solid fill + white text + subtle shadow, far more noticeable than EP's default light background with border */
.matrix-row.lv-super .matrix-radio :deep(.el-radio-button.is-active .el-radio-button__inner) {
	background: var(--lv-super);
	border-color: var(--lv-super);
	color: #ffffff;
	box-shadow: none;
}

.matrix-row.lv-viewer .matrix-radio :deep(.el-radio-button.is-active .el-radio-button__inner) {
	background: var(--lv-viewer);
	border-color: var(--lv-viewer);
	color: #ffffff;
	box-shadow: none;
}

.matrix-row.lv-none .matrix-radio :deep(.el-radio-button.is-active .el-radio-button__inner) {
	background: var(--lv-none);
	border-color: var(--lv-none);
	color: #ffffff;
	box-shadow: none;
}

.matrix-empty {
	padding: 18px 0;
	text-align: center;
	font-size: 12.5px;
	color: var(--text-faint);
}
</style>
