<script setup lang="ts">
// Copyright 2026 Myyurie (https://github.com/Myyurie)
defineOptions({ name: "SettingUser" })
import { computed, onMounted, reactive, ref } from 'vue'
import { ElMessage, ElMessageBox } from 'element-plus'
import { useI18n } from 'vue-i18n'
import '@/styles/list.scss'
import { useActivatedRefresh } from '@/composables/useActivatedRefresh'
import { deleteAdmin, getAdminList, updateAdmin, type AdminItem } from '@/api/admin'
import { userStore } from '@/store/modules/user'
import UserSet from './user-set.vue'

const { t } = useI18n()
const store = userStore()

const page = ref(1)
const pageSize = ref(20)
const total = ref(0)
const loading = ref(false)
const rows = ref<AdminItem[]>([])
/** The row currently toggling its enabled switch, to prevent repeated clicks */
const switching = ref('')

async function fetchList() {
	loading.value = true
	try {
		const res = await getAdminList({
			skip: (page.value - 1) * pageSize.value,
			limit: pageSize.value
		})
		rows.value = res.data.items ?? []
		total.value = res.data.total ?? 0
	} catch {
		// Error toasts are shown centrally by the request interceptor
	} finally {
		loading.value = false
	}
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
	data: null as AdminItem | null
})

function openEdit(row?: AdminItem) {
	setDialogData.data = row ?? null
	setDialogData.visible = true
}

function onSaved() {
	ElMessage.success(setDialogData.data ? t('setting.user.saveSuccess') : t('setting.user.createSuccess'))
	fetchList()
}

/** Enabled switch: disabling immediately invalidates all tokens of the account (backend token_version +1) */
async function toggleEnabled(row: AdminItem, value: boolean) {
	switching.value = row.id
	try {
		await updateAdmin(row.id, { enabled: value })
		ElMessage.success(value ? t('setting.user.enabled') : t('setting.user.disabled'))
		fetchList()
	} catch {
		// Error toasts are shown centrally by the request interceptor (e.g. the "last super admin" guard); refetch to correct the switch
		fetchList()
	} finally {
		switching.value = ''
	}
}

async function removeRow(row: AdminItem) {
	try {
		await ElMessageBox.confirm(
			t('setting.user.deleteConfirm', { name: row.username }),
			t('setting.user.deleteTitle'),
			{
				type: 'warning',
				confirmButtonText: t('setting.user.delete'),
				cancelButtonText: t('common.cancel')
			}
		)
	} catch {
		return // user cancelled
	}
	try {
		await deleteAdmin(row.id)
		ElMessage.success(t('setting.user.deleted'))
		if (rows.value.length === 1 && page.value > 1) page.value--
		fetchList()
	} catch {
		// Error toasts are shown centrally by the request interceptor (e.g. the "last super admin" guard)
	}
}

/**
 * Number of projects individually configured with permissions, used to hint "how many exceptions" in the list.
 * Count only read-write/read-only: no-permission and unconfigured are equivalent (both invisible to read-only users),
 * so a legacy 'none' value possibly left in the DB should not be counted as an exception.
 */
function overrideCount(row: AdminItem): number {
	return Object.values(row.project_roles ?? {}).filter(v => v === 'super' || v === 'viewer')
		.length
}

const isSelf = computed(() => (id: string) => id === String(store.user?.id ?? ''))

function fmtTime(value: string | null): string {
	if (!value) return '—'
	return value.replace('T', ' ').slice(0, 19)
}
</script>

<template>
	<div class="example-list">
		<div class="table-card">
			<div class="card-head">
				<div class="ph-title-row">
					<h2 class="ph-title">{{ t('setting.user.title') }}</h2>
					<span class="ph-pill">{{ t('setting.user.total', { total }) }}</span>
				</div>
				<div class="card-tools">
					<div class="toolbar-right">
						<el-tooltip :content="t('setting.user.create')" placement="top">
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

			<div class="table-wrap">
				<el-table
					v-loading="loading"
					:data="rows"
					stripe
					style="width: 100%"
					:border="false"
					scrollbar-always-on
				>
					<el-table-column prop="username" :label="t('setting.user.username')" min-width="140" show-overflow-tooltip>
						<template #default="{ row }">
							<span>{{ row.username }}</span>
							<el-tag v-if="isSelf(row.id)" size="small" effect="plain" class="self-tag">{{ t('setting.user.selfTag') }}</el-tag>
						</template>
					</el-table-column>
					<el-table-column :label="t('setting.user.name')" min-width="120" show-overflow-tooltip>
						<template #default="{ row }">{{ row.name || '—' }}</template>
					</el-table-column>
					<el-table-column :label="t('setting.user.globalRole')" width="120">
						<template #default="{ row }">
							<el-tag :type="row.role === 'super' ? 'danger' : 'info'" size="small" effect="light">
								{{ row.role === 'super' ? t('setting.user.roleSuper') : t('setting.user.roleViewer') }}
							</el-tag>
						</template>
					</el-table-column>
					<el-table-column :label="t('setting.user.projectPerm')" min-width="160">
						<template #default="{ row }">
							<span v-if="row.role === 'super' && !overrideCount(row)" class="perm-all">
								{{ t('setting.user.permAll') }}
							</span>
							<span v-else-if="row.role !== 'super' && !overrideCount(row)" class="perm-none">
								{{ t('setting.user.permNone') }}
							</span>
							<span v-else>
								{{ t('setting.user.permOverrides', { count: overrideCount(row) }) }}
							</span>
						</template>
					</el-table-column>
					<el-table-column :label="t('setting.user.status')" width="90">
						<template #default="{ row }">
							<el-switch
								:model-value="row.enabled === 1"
								:loading="switching === row.id"
								@change="(v: any) => toggleEnabled(row, Boolean(v))"
							/>
						</template>
					</el-table-column>
					<el-table-column :label="t('setting.user.lastLogin')" width="170">
						<template #default="{ row }">{{ fmtTime(row.last_login_at) }}</template>
					</el-table-column>
					<el-table-column :label="t('setting.user.operation')" width="140" fixed="right">
						<template #default="{ row }">
							<el-button link type="primary" size="small" @click="openEdit(row)">
								{{ t('setting.user.edit') }}
							</el-button>
							<el-button link type="danger" size="small" @click="removeRow(row)">
								{{ t('setting.user.delete') }}
							</el-button>
						</template>
					</el-table-column>
					<template #empty>
						<span>{{ t('setting.user.empty') }}</span>
					</template>
				</el-table>

				<div class="pagination">
					<el-pagination
						v-model:current-page="page"
						v-model:page-size="pageSize"
						:total="total"
						:page-sizes="[20, 50, 100]"
						layout="total, sizes, prev, pager, next, jumper"
						background
						@current-change="onPageChange"
						@size-change="onSizeChange"
					/>
				</div>
			</div>
		</div>

		<UserSet v-model="setDialogData.visible" :data="setDialogData.data" @saved="onSaved" />
	</div>
</template>

<style scoped lang="scss">
.self-tag {
	margin-left: 6px;
}

.perm-all {
	color: var(--text-body);
}

.perm-none {
	color: var(--text-faint);
}
</style>
