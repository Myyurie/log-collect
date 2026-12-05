<script setup lang="ts">
// Copyright 2026 Myyurie (https://github.com/Myyurie)
defineOptions({ name: "ProjectClassification" })
import { computed, onMounted, reactive, ref } from 'vue'
import { useRoute } from 'vue-router'
import { useI18n } from 'vue-i18n'
import { ElMessage, ElMessageBox } from 'element-plus'
import FilterBar from '@/components/FilterBar/index.vue'
import '@/styles/list.scss'
import { useActivatedRefresh } from '@/composables/useActivatedRefresh'
import '@/styles/ai-btn.scss'
import { getProjectOptions } from '@/api/project'
import { userStore } from '@/store/modules/user'
import {
	deleteClassification,
	getClassificationList,
	updateClassification,
	type ClassificationItem
} from '@/api/classification'
import AiClassificationPanel from './ai-classification-panel.vue'
import ClassificationSet from './classification-set.vue'

const route = useRoute()
const { t } = useI18n()

// Project dropdown: used to filter the classification list (creating a classification also relies on it to get project_id)
const projects = ref<{ id: string; name: string }[]>([])
const projectId = ref<string>((route.query.project_id as string) || '')

const store = userStore()
/** Whether the currently selected project is writable: determines whether create/edit/delete buttons appear */
const canWrite = computed(() => store.canWriteProject(projectId.value))

async function fetchProjects() {
	try {
		const res = await getProjectOptions()
		projects.value = res.data.projects ?? []
		// If the query carries project_id, don't force-select a default; otherwise select the first project
		if (!projectId.value && projects.value.length) {
			projectId.value = projects.value[0].id
		}
	} catch {
		// Error toasts are shown centrally by the request interceptor
	}
}

const keyword = ref('')
const page = ref(1)
const pageSize = ref(10)
const total = ref(0)
const loading = ref(false)
const rows = ref<ClassificationItem[]>([])

async function fetchList() {
	if (!projectId.value) {
		rows.value = []
		total.value = 0
		return
	}
	loading.value = true
	try {
		const res = await getClassificationList({
			project_id: projectId.value,
			skip: (page.value - 1) * pageSize.value,
			limit: pageSize.value,
			keyword: keyword.value.trim() || undefined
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
})
// Refresh only the classification list when switching back to this page; fetchList clears the list itself when no project is selected
useActivatedRefresh(fetchList)

// ========== Create / edit dialog ==========
const setDialogData = reactive({
	visible: false,
	data: null as ClassificationItem | null
})

function openEdit(row?: ClassificationItem) {
	setDialogData.data = row ?? null
	setDialogData.visible = true
}

function onSaved() {
	ElMessage.success(
		setDialogData.data
			? t('classification.list.saveSuccess')
			: t('classification.list.createSuccess')
	)
	fetchList()
}

// ========== AI classification assistant ==========
const aiOpen = ref(false)

function onAiCreated() {
	page.value = 1
	fetchList()
}

// ========== Delete (soft delete) / restore ==========
async function removeRow(row: ClassificationItem) {
	try {
		await ElMessageBox.confirm(
			t('classification.list.deleteConfirm', { name: row.name }),
			t('classification.list.deleteTitle'),
			{
				type: 'warning',
				confirmButtonText: t('classification.list.delete'),
				cancelButtonText: t('common.cancel')
			}
		)
	} catch {
		return // user cancelled
	}
	try {
		await deleteClassification(row.id)
		ElMessage.success(t('classification.list.deleteSuccess'))
		if (rows.value.length === 1 && page.value > 1) page.value--
		fetchList()
	} catch {
		// Error toasts are shown centrally by the request interceptor
	}
}

async function restoreRow(row: ClassificationItem) {
	try {
		await updateClassification(row.id, { enabled: true })
		ElMessage.success(t('classification.list.restoreSuccess', { name: row.name }))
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
</script>

<template>
	<div class="example-list">
		<div class="table-card">
			<div class="card-head">
				<div class="ph-title-row">
					<h2 class="ph-title">{{ t('classification.list.title') }}</h2>
					<span class="ph-pill">{{ t('classification.list.total', { total }) }}</span>
				</div>

				<div class="card-tools">
					<div class="toolbar-right">
						<el-tooltip
							:content="
								canWrite
									? t('classification.list.aiTipWritable')
									: t('classification.list.aiTipReadonly')
							"
							placement="top"
						>
							<button
								class="ai-btn"
								:class="{ active: aiOpen }"
								type="button"
								:disabled="!projectId || !canWrite"
								@click="aiOpen = true"
							>
								<el-icon class="ai-btn-icon"><MagicStick /></el-icon>
								<span class="ai-btn-text">{{ t('classification.list.aiAssistant') }}</span>
							</button>
						</el-tooltip>
						<el-tooltip v-if="canWrite" :content="t('classification.list.create')" placement="top">
							<el-button circle :disabled="!projectId" @click="openEdit()">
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
					:placeholder="t('classification.list.projectPlaceholder')"
					filterable
					@change="onProjectChange"
				>
					<el-option
						v-for="p in projects"
						:key="p.id"
						:label="p.name"
						:value="p.id"
					/>
				</el-select>
				<el-input
					v-model="keyword"
					:placeholder="t('classification.list.searchPlaceholder')"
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
					<el-table-column
						prop="name"
						:label="t('classification.list.colName')"
						min-width="150"
						show-overflow-tooltip
					/>
					<el-table-column prop="category" :label="t('classification.list.colCategory')" width="110">
						<template #default="{ row }">{{ row.category || '-' }}</template>
					</el-table-column>
					<el-table-column :label="t('classification.list.colMatch')" min-width="280">
						<template #default="{ row }">
							<div v-if="row.match_pattern" class="match-regex" :title="row.match_pattern">
								<el-tag size="small" type="info" effect="plain">
									{{ t('classification.list.regex') }}
								</el-tag>
								<span class="match-text">{{ row.match_pattern }}</span>
							</div>
							<div v-if="row.keywords" class="match-kws">
								<el-tag size="small" type="info" effect="plain">
									{{
										t('classification.list.keywordMode', {
											mode:
												row.keyword_mode === 'all'
													? t('classification.list.modeAll')
													: t('classification.list.modeAny')
										})
									}}
								</el-tag>
								<span class="match-text">{{ row.keywords.replace(/\n/g, ' / ') }}</span>
							</div>
							<span v-if="!row.match_pattern && !row.keywords">-</span>
						</template>
					</el-table-column>
					<el-table-column prop="level" :label="t('classification.list.colLevel')" width="90">
						<template #default="{ row }">
							<el-tag :type="levelTagType(row.level)" size="small" effect="light">
								{{ row.level }}
							</el-tag>
						</template>
					</el-table-column>
					<el-table-column prop="priority" :label="t('classification.list.colPriority')" width="70" />
					<el-table-column prop="enabled" :label="t('classification.list.colStatus')" width="90">
						<template #default="{ row }">
							<el-tag :type="row.enabled === 1 ? 'success' : 'info'" size="small" effect="light">
								{{ row.enabled === 1 ? t('classification.list.statusEnabled') : t('classification.list.statusDeleted') }}
							</el-tag>
						</template>
					</el-table-column>
					<el-table-column :label="t('classification.list.colAction')" width="140" fixed="right">
						<template #default="{ row }">
							<el-button
								v-if="canWrite"
								link
								type="primary"
								size="small"
								@click="openEdit(row)"
							>
								{{ t('classification.list.edit') }}
							</el-button>
							<el-button
								v-if="canWrite && row.enabled === 1"
								link
								type="danger"
								size="small"
								@click="removeRow(row)"
							>
								{{ t('classification.list.delete') }}
							</el-button>
							<el-button
								v-else-if="canWrite"
								link
								type="primary"
								size="small"
								@click="restoreRow(row)"
							>
								{{ t('classification.list.restore') }}
							</el-button>
							<span v-if="!canWrite" class="readonly-hint">
								{{ t('classification.list.readonly') }}
							</span>
						</template>
					</el-table-column>
					<template #empty>
						<span>
							{{
								projectId
									? t('classification.list.emptyNoData')
									: t('classification.list.emptyNoProject')
							}}
						</span>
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

		<ClassificationSet
			v-model="setDialogData.visible"
			:project-id="projectId"
			:data="setDialogData.data"
			@saved="onSaved"
		/>

		<AiClassificationPanel v-model="aiOpen" :project-id="projectId" @created="onAiCreated" />
	</div>
</template>

<style scoped lang="scss">
.project-filter {
	flex: 0 0 180px;
	width: 180px;
}

.readonly-hint {
	font-size: 12.5px;
	color: var(--text-faint);
}

.match-regex,
.match-kws {
	display: flex;
	align-items: center;
	gap: 6px;
	min-width: 0;
}

.match-kws {
	margin-top: 4px;
}

.match-text {
	overflow: hidden;
	text-overflow: ellipsis;
	white-space: nowrap;
	font-size: 12.5px;
	color: var(--el-text-color-regular);
}
</style>
