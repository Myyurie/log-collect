<script setup lang="ts">
// Copyright 2026 Myyurie (https://github.com/Myyurie)
defineOptions({ name: "ProjectProject" })
import { computed, onMounted, reactive, ref } from 'vue'
import { useRouter } from 'vue-router'
import { useI18n } from 'vue-i18n'
import { ElMessage, ElMessageBox } from 'element-plus'
import FilterBar from '@/components/FilterBar/index.vue'
import '@/styles/list.scss'
import { useActivatedRefresh } from '@/composables/useActivatedRefresh'
import {
	deleteProject,
	getProject,
	getProjectList,
	updateProject,
	type ProjectItem
} from '@/api/project'
import { userStore } from '@/store/modules/user'
import FilesDialog from './files-dialog.vue'
import ProjectSet from './project-set.vue'

const store = userStore()
const { t } = useI18n()
/** Global super: creating/deleting/enabling/disabling projects are platform-level operations, super admin only */
const isSuper = computed(() => store.isSuper)
/** Whether a project is writable (edit details and rules). Super admin is always true; others by project permission */
function canWrite(projectId: string): boolean {
	return store.canWriteProject(projectId)
}

const keyword = ref('')
const router = useRouter()
const page = ref(1)
const pageSize = ref(10)
const total = ref(0)
const loading = ref(false)
const rows = ref<ProjectItem[]>([])

async function fetchList() {
	loading.value = true
	try {
		const res = await getProjectList({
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

function onPageChange(p: number) {
	page.value = p
	fetchList()
}

function onSizeChange(size: number) {
	pageSize.value = size
	page.value = 1
	fetchList()
}

onMounted(fetchList)
useActivatedRefresh(fetchList)

// ========== Create / edit dialog ==========
const setDialogData = reactive({
	visible: false,
	data: null as ProjectItem | null
})

function openEdit(row?: ProjectItem) {
	setDialogData.data = row ?? null
	setDialogData.visible = true
}

async function onSaved() {
	ElMessage.success(setDialogData.data ? t('project.list.saveSuccess') : t('project.list.createSuccess'))
	// Details include the inline rule engine; refetch once so the dialog data source stays in sync (accurate after clearing/changing rules and reopening)
	if (setDialogData.data?.id) {
		try {
			const res = await getProject(setDialogData.data.id)
			setDialogData.data = res.data
		} catch {
			// Error toasts are shown centrally by the request interceptor
		}
	}
	fetchList()
}

// ========== Delete (soft delete) / restore ==========
async function removeRow(row: ProjectItem) {
	try {
		await ElMessageBox.confirm(
			t('project.list.deleteConfirm', { name: row.name }),
			t('project.list.deleteTitle'),
			{
				type: 'warning',
				confirmButtonText: t('project.list.deleteButton'),
				cancelButtonText: t('common.cancel')
			}
		)
	} catch {
		return // user cancelled
	}
	try {
		await deleteProject(row.id)
		ElMessage.success(t('project.list.deletedSuccess'))
		// When deleting the only row left on the last page, step back one page
		if (rows.value.length === 1 && page.value > 1) page.value--
		fetchList()
	} catch {
		// Error toasts are shown centrally by the request interceptor
	}
}

async function restoreRow(row: ProjectItem) {
	try {
		await updateProject(row.id, { enabled: true })
		ElMessage.success(t('project.list.restored', { name: row.name }))
		fetchList()
	} catch {
		// Error toasts are shown centrally by the request interceptor
	}
}

function fmtTime(value: string | null): string {
	if (!value) return '-'
	return value.replace('T', ' ').slice(0, 19)
}

// Jump to the classification management page with project_id
function goClassification(row: ProjectItem) {
	router.push({ path: '/project/classification', query: { project_id: row.id } })
}

// ========== Monitored-file details dialog (content managed by FilesDialog itself) ==========
const filesDialog = reactive({
	visible: false,
	projectId: '',
	projectName: ''
})

function openFiles(row: ProjectItem) {
	if (row.source_type === 'container' || row.file_count <= 0) return
	filesDialog.projectId = row.id
	filesDialog.projectName = row.name
	filesDialog.visible = true
}

</script>

<template>
	<div class="example-list">
		<div class="table-card">
			<div class="card-head">
				<div class="ph-title-row">
					<h2 class="ph-title">{{ t('project.list.title') }}</h2>
					<span class="ph-pill">{{ t('project.list.count', { total }) }}</span>
				</div>

				<div class="card-tools">
					<div class="toolbar-right">
						<el-tooltip v-if="isSuper" :content="t('project.list.newProject')" placement="top">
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
				<el-input
					style="width: 300px"
					v-model="keyword"
					:placeholder="t('project.list.searchPlaceholder')"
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
					<el-table-column prop="name" :label="t('project.list.cols.name')" min-width="160" show-overflow-tooltip />
					<el-table-column :label="t('project.list.cols.source')" min-width="220" show-overflow-tooltip>
						<template #default="{ row }">
							{{ row.source_type === 'container'
								? t('project.list.sourceContainer', {
										name: row.container?.container_name || '-'
									})
								: row.root_path || '-' }}
						</template>
					</el-table-column>
					<el-table-column prop="description" :label="t('project.list.cols.description')" min-width="180" show-overflow-tooltip>
						<template #default="{ row }">
							{{ row.description || '-' }}
						</template>
					</el-table-column>
					<el-table-column prop="init_load" :label="t('project.list.cols.initLoad')" width="100">
						<template #default="{ row }">
							<el-tag :type="row.init_load === 1 ? 'success' : 'info'" size="small" effect="light">
								{{ row.init_load === 1 ? t('project.list.load') : t('project.list.skip') }}
							</el-tag>
						</template>
					</el-table-column>
					<el-table-column prop="enabled" :label="t('project.list.cols.status')" width="90">
						<template #default="{ row }">
							<el-tag :type="row.enabled === 1 ? 'success' : 'info'" size="small" effect="light">
								{{ row.enabled === 1 ? t('project.list.enabled') : t('project.list.deleted') }}
							</el-tag>
						</template>
					</el-table-column>
					<el-table-column :label="t('project.list.cols.fileCount')" width="110" align="center">
						<template #default="{ row }">
							<!-- Container type has no file concept; show `/` -->
							<span v-if="row.source_type === 'container'">/</span>
							<el-button
								v-else-if="row.file_count > 0"
								link
								type="primary"
								size="small"
								@click="openFiles(row)"
							>
								{{ row.file_count }}
							</el-button>
							<span v-else>0</span>
						</template>
					</el-table-column>
					<el-table-column :label="t('project.list.cols.lastActive')" width="170">
						<template #default="{ row }">
							{{ fmtTime(row.last_active_at) }}
						</template>
					</el-table-column>
					<el-table-column :label="t('project.list.cols.createdAt')" width="170">
						<template #default="{ row }">
							{{ fmtTime(row.created_at) }}
						</template>
					</el-table-column>
					<el-table-column :label="t('project.list.cols.actions')" width="190" fixed="right">
						<template #default="{ row }">
							<el-button
								v-if="canWrite(row.id)"
								link
								type="primary"
								size="small"
								@click="openEdit(row)"
							>
								{{ t('project.list.edit') }}
							</el-button>
							<el-button link type="primary" size="small" @click="goClassification(row)">
								{{ t('project.list.classification') }}
							</el-button>
							<!-- Delete/restore is soft-delete and enable/disable, a platform-level operation, super admin only -->
							<el-button
								v-if="isSuper && row.enabled === 1"
								link
								type="danger"
								size="small"
								@click="removeRow(row)"
							>
								{{ t('project.list.delete') }}
							</el-button>
							<el-button
								v-else-if="isSuper"
								link
								type="primary"
								size="small"
								@click="restoreRow(row)"
							>
								{{ t('project.list.restore') }}
							</el-button>
						</template>
					</el-table-column>
					<template #empty>
						<span>{{ t('project.list.empty') }}</span>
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

		<ProjectSet v-model="setDialogData.visible" :data="setDialogData.data" @saved="onSaved" />

		<FilesDialog
			v-model="filesDialog.visible"
			:project-id="filesDialog.projectId"
			:project-name="filesDialog.projectName"
		/>
	</div>
</template>
