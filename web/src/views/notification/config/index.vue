<script setup lang="ts">
// Copyright 2026 Myyurie (https://github.com/Myyurie)
defineOptions({ name: "NotificationConfig" })
import { onMounted, reactive, ref } from 'vue'
import { useI18n } from 'vue-i18n'
import { useRouter } from 'vue-router'
import { ElMessage, ElMessageBox } from 'element-plus'
import FilterBar from '@/components/FilterBar/index.vue'
import '@/styles/list.scss'
import { useActivatedRefresh } from '@/composables/useActivatedRefresh'
import {
	channelMeta,
	deleteConfig,
	getChannelList,
	getConfigList,
	updateConfig,
	type ConfigItem
} from '@/api/notification'
import { getProjectOptions } from '@/api/project'
import { userStore } from '@/store/modules/user'
import ConfigSet from './config-set.vue'

const store = userStore()
const { t } = useI18n()
const router = useRouter()

// Channel type display names and descriptions switch with the language; backend enum values stay unchanged
function typeLabel(type: string): string {
	const meta = channelMeta(type)
	if (type === 'email' || type === 'feishu') return t(`notification.channelType.${type}`)
	return meta.label
}

// Project dropdown: used both for list filtering and as the default bound project for new configs.
// Only fetch id/name, using getOptions rather than config's setOptions--
// the latter is fetched by config-set itself when needed, avoiding duplicate requests in the same load
const projects = ref<{ id: string; name: string }[]>([])
const projectId = ref('')

async function fetchProjects() {
	try {
		const res = await getProjectOptions()
		projects.value = res.data.projects ?? []
	} catch {
		// Error toasts are shown centrally by the request interceptor
	}
}

const keyword = ref('')
const page = ref(1)
const pageSize = ref(10)
const total = ref(0)
const loading = ref(false)
const rows = ref<ConfigItem[]>([])

async function fetchList() {
	loading.value = true
	try {
		const res = await getConfigList({
			skip: (page.value - 1) * pageSize.value,
			limit: pageSize.value,
			keyword: keyword.value.trim() || undefined,
			project_id: projectId.value || undefined
		})
		rows.value = res.data.items ?? []
		total.value = res.data.total ?? 0
	} catch {
		// Error toasts are shown centrally by the request interceptor
	} finally {
		loading.value = false
	}
}

function doSearch() {
	page.value = 1
	fetchList()
}

function resetSearch() {
	keyword.value = ''
	projectId.value = ''
	page.value = 1
	fetchList()
}

function onProjectChange() {
	page.value = 1
	fetchList()
}

function onPageChange(p: number) {
	page.value = p
	fetchList()
}

function onSizeChange(size: number) {
	pageSize.value = size
	page.value = 1
	fetchList()
}

onMounted(async () => {
	await fetchProjects()
	fetchList()
	checkChannel()
})
// Refresh only the config list when switching back to this page; project dropdown options change infrequently, so don't refetch
useActivatedRefresh(() => {
	fetchList()
	checkChannel()
})

// ========== Create / edit dialog ==========
const setDialogData = reactive({
	visible: false,
	data: null as ConfigItem | null
})

// Returns true if a usable channel exists; otherwise prompts and guides to configure one on the channel page
async function ensureChannel(): Promise<boolean> {
	try {
		const res = await getChannelList({ skip: 0, limit: 1, enabled: true })
		if ((res.data.total ?? 0) > 0) return true
	} catch {
		return false // error toasts are shown centrally by the request interceptor
	}
	try {
		await ElMessageBox.confirm(
			t('notification.config.needChannelMsg'),
			t('notification.config.needChannelTitle'),
			{
				type: 'warning',
				confirmButtonText: t('notification.config.needChannelGo'),
				cancelButtonText: t('common.cancel')
			}
		)
		router.push('/notification/channel')
	} catch {
		// user cancelled
	}
	return false
}

let prompting = false
// Check on entering / switching back to the list; prompt if no channel (only one prompt at a time)
async function checkChannel() {
	if (prompting) return
	prompting = true
	try {
		await ensureChannel()
	} finally {
		prompting = false
	}
}

async function openEdit(row?: ConfigItem) {
	if (!row && !(await ensureChannel())) return
	setDialogData.data = row ?? null
	setDialogData.visible = true
}

function onSaved() {
	ElMessage.success(setDialogData.data ? t('notification.config.saved') : t('notification.config.created'))
	fetchList()
}

// ========== Enable / disable (only active=1 configs produce notifications, independent of deletion) ==========
const togglingId = ref('')

async function toggleActive(row: ConfigItem, value: boolean) {
	togglingId.value = row.id
	try {
		await updateConfig(row.id, { active: value })
		row.active = value ? 1 : 0
		ElMessage.success(
			value
				? t('notification.config.enabledMsg', { name: row.name })
				: t('notification.config.disabledMsg', { name: row.name })
		)
	} catch {
		// Error toasts are shown centrally by the request interceptor
	} finally {
		togglingId.value = ''
	}
}

// ========== Delete (soft delete) / restore ==========
async function removeRow(row: ConfigItem) {
	try {
		await ElMessageBox.confirm(t('notification.config.deleteConfirm', { name: row.name }), t('notification.config.deleteTitle'), {
			type: 'warning',
			confirmButtonText: t('notification.config.delete'),
			cancelButtonText: t('common.cancel')
		})
	} catch {
		return // user cancelled
	}
	try {
		await deleteConfig(row.id)
		ElMessage.success(t('notification.config.deletedMsg'))
		// When deleting the only row left on the last page, step back one page
		if (rows.value.length === 1 && page.value > 1) page.value--
		fetchList()
	} catch {
		// Error toasts are shown centrally by the request interceptor
	}
}

function levelTagType(level: string): 'info' | 'warning' | 'danger' | 'success' {
	if (level === 'error') return 'danger'
	if (level === 'warn') return 'warning'
	if (level === 'info') return 'success'
	return 'info'
}

function fmtTime(value: string | null): string {
	if (!value) return '-'
	return value.replace('T', ' ').slice(0, 19)
}
</script>

<template>
	<div class="example-list">
		<div class="table-card">
			<div class="card-head">
				<div class="ph-title-row">
					<h2 class="ph-title">{{ t('notification.config.title') }}</h2>
					<span class="ph-pill">{{ t('notification.config.total', { total }) }}</span>
				</div>

				<div class="card-tools">
					<div class="toolbar-right">
						<el-tooltip v-if="store.canWriteAnyProject()" :content="t('notification.config.create')" placement="top">
							<el-button circle @click="openEdit()">
								<el-icon><Plus /></el-icon>
							</el-button>
						</el-tooltip>
						<el-tooltip :content="t('common.refresh')" placement="top">
							<el-button circle @click="fetchList">
								<el-icon><Refresh /></el-icon>
							</el-button>
						</el-tooltip>
					</div>
				</div>
			</div>

			<FilterBar class="card-search" :bordered="false">
				<el-select
					v-model="projectId"
					class="status-filter project-filter"
					:placeholder="t('notification.config.allProjects')"
					filterable
					clearable
					@change="onProjectChange"
				>
					<el-option v-for="p in projects" :key="p.id" :label="p.name" :value="p.id" />
				</el-select>
				<el-input
					v-model="keyword"
					:placeholder="t('notification.config.searchPlaceholder')"
					class="search-input"
					clearable
					@keyup.enter="doSearch"
					@clear="doSearch"
				>
					<template #suffix>
						<el-button class="search-btn" type="primary" @click="doSearch">
							<el-icon><Search /></el-icon>
						</el-button>
					</template>
				</el-input>
				<el-button @click="resetSearch">{{ t('common.reset') }}</el-button>
			</FilterBar>

			<div class="table-wrap">
				<el-table
					v-loading="loading"
					:data="rows"
					stripe
					style="width: 100%"
					:border="false"
					scrollbar-always-on
				>
					<el-table-column prop="name" :label="t('notification.config.colName')" min-width="160" show-overflow-tooltip />
					<el-table-column :label="t('notification.config.colProjects')" min-width="200">
						<template #default="{ row }">
							<div class="tag-cell">
								<el-tag
									v-for="(name, i) in (row.project_names ?? []).slice(0, 2)"
									:key="i"
									size="small"
									effect="light"
								>
									{{ name }}
								</el-tag>
								<el-tooltip
									v-if="(row.project_names ?? []).length > 2"
									:content="(row.project_names ?? []).join(t('notification.listSeparator'))"
									placement="top"
								>
									<el-tag size="small" type="info" effect="light">
										+{{ row.project_names.length - 2 }}
									</el-tag>
								</el-tooltip>
							</div>
						</template>
					</el-table-column>
					<el-table-column :label="t('notification.config.colChannel')" min-width="160">
						<template #default="{ row }">
							<div class="tag-cell">
								<el-tag size="small" effect="light">
									{{ row.channel_name || row.channel_id }}
								</el-tag>
								<el-tag v-if="row.channel_type" size="small" type="info" effect="plain">
									{{ typeLabel(row.channel_type) }}
								</el-tag>
							</div>
						</template>
					</el-table-column>
					<el-table-column :label="t('notification.config.colLevels')" min-width="150">
						<template #default="{ row }">
							<div class="tag-cell">
								<el-tag
									v-for="lv in row.levels"
									:key="lv"
									:type="levelTagType(lv)"
									size="small"
									effect="light"
								>
									{{ lv }}
								</el-tag>
							</div>
						</template>
					</el-table-column>
					<el-table-column :label="t('notification.config.colFrequency')" width="150">
						<template #default="{ row }">
							<div class="tag-cell">
								<span class="freq-text">{{ t('notification.config.frequency', { minutes: row.interval_minutes }) }}</span>
								<el-tag size="small" type="info" effect="plain">
									{{ row.dedup_by_error === 1 ? t('notification.config.dedupByError') : t('notification.config.dedupByProject') }}
								</el-tag>
							</div>
						</template>
					</el-table-column>
					<el-table-column :label="t('notification.config.colStatus')" width="110">
						<template #default="{ row }">
							<el-switch
								:model-value="row.active === 1"
								:loading="togglingId === row.id"
								:disabled="!store.canWriteAllProjects(row.project_ids ?? [])"
								@change="(v: string | number | boolean) => toggleActive(row, Boolean(v))"
							/>
						</template>
					</el-table-column>
					<el-table-column :label="t('notification.config.colCreatedAt')" width="170">
						<template #default="{ row }">
							{{ fmtTime(row.created_at) }}
						</template>
					</el-table-column>
					<el-table-column :label="t('notification.config.colActions')" width="140" fixed="right">
						<template #default="{ row }">
							<el-button
								v-if="store.canWriteAllProjects(row.project_ids ?? [])"
								link
								type="primary"
								size="small"
								@click="openEdit(row)"
							>
								{{ t('notification.config.edit') }}
							</el-button>
							<el-button
								v-if="store.canWriteAllProjects(row.project_ids ?? [])"
								link
								type="danger"
								size="small"
								@click="removeRow(row)"
							>
								{{ t('notification.config.delete') }}
							</el-button>
							<span v-else class="readonly-hint">
								{{ t('notification.config.readonly') }}
							</span>
						</template>
					</el-table-column>
					<template #empty>
						<span>{{ t('notification.config.empty') }}</span>
					</template>
				</el-table>

				<div class="pagination">
					<el-pagination
						v-model:current-page="page"
						v-model:page-size="pageSize"
						:total="total"
						:page-sizes="[10, 20, 50]"
						layout="total, sizes, prev, pager, next, jumper"
						background
						@current-change="onPageChange"
						@size-change="onSizeChange"
					/>
				</div>
			</div>
		</div>

		<ConfigSet
			v-model="setDialogData.visible"
			:data="setDialogData.data"
			:default-project-id="projectId"
			@saved="onSaved"
		/>
	</div>
</template>

<style scoped lang="scss">
.project-filter {
	flex: 0 0 180px;
	width: 180px;
}

.tag-cell {
	display: flex;
	align-items: center;
	gap: 6px;
	flex-wrap: wrap;
}

.freq-text {
	font-size: 13px;
	color: var(--text-body);
}

.readonly-hint {
	font-size: 12.5px;
	color: var(--text-faint);
}
</style>
