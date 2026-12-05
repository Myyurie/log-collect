<script setup lang="ts">
// Copyright 2026 Myyurie (https://github.com/Myyurie)
defineOptions({ name: "SettingOperationLog" })
import { onMounted, ref } from 'vue'
import { useI18n } from 'vue-i18n'
import FilterBar from '@/components/FilterBar/index.vue'
import '@/styles/list.scss'
import { useActivatedRefresh } from '@/composables/useActivatedRefresh'
import { getOperationLogList, type OperationLogItem } from '@/api/adminLog'

const { t } = useI18n()

const timeRange = ref<[string | null, string | null]>([null, null])
/** Operating user: exact match on the backend, not a fuzzy search */
const username = ref('')

const page = ref(1)
const pageSize = ref(20)
const total = ref(0)
const loading = ref(false)
const rows = ref<OperationLogItem[]>([])

/** Convert the time-range control value ('YYYY-MM-DD HH:mm:ss') to API params; end time may be left empty */
function timeParams(): { start_time?: string; end_time?: string } {
	const [start, end] = timeRange.value ?? []
	return {
		start_time: start ? start.replace(' ', 'T') : undefined,
		end_time: end ? end.replace(' ', 'T') : undefined
	}
}

async function fetchList() {
	loading.value = true
	try {
		const res = await getOperationLogList({
			skip: (page.value - 1) * pageSize.value,
			limit: pageSize.value,
			username: username.value.trim() || undefined,
			...timeParams()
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
	timeRange.value = [null, null]
	username.value = ''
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

function fmtTime(value: string | null): string {
	if (!value) return '—'
	return value.replace('T', ' ').slice(0, 19)
}

/** The path is already a full /api/v1 path; keep only the business segment in the table (strip the gateway prefix) */
function fmtPath(value: string | null): string {
	if (!value) return '—'
	return value.replace(/^\/api\/v\d+/, '')
}
</script>

<template>
	<div class="example-list">
		<div class="table-card">
			<div class="card-head">
				<div class="ph-title-row">
					<h2 class="ph-title">{{ t('setting.operationLog.title') }}</h2>
					<span class="ph-pill">{{ t('setting.log.total', { total }) }}</span>
				</div>

				<div class="card-tools">
					<div class="toolbar-right">
						<el-tooltip :content="t('common.refresh')" placement="top">
							<el-button circle @click="fetchList">
								<el-icon><Refresh /></el-icon>
							</el-button>
						</el-tooltip>
					</div>
				</div>
			</div>

			<FilterBar class="card-search admin-log-search" :bordered="false">
				<el-date-picker
					v-model="timeRange"
					type="datetimerange"
					class="time-range"
					value-format="YYYY-MM-DD HH:mm:ss"
					:range-separator="t('setting.dateRange.to')"
					:start-placeholder="t('setting.dateRange.start')"
					:end-placeholder="t('setting.dateRange.end')"
					:default-time="[new Date(2000, 0, 1, 0, 0, 0), new Date(2000, 0, 1, 23, 59, 59)]"
					@change="doSearch"
				/>
				<el-input
					v-model="username"
					:placeholder="t('setting.loginLog.userPlaceholder')"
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
					<el-table-column :label="t('setting.log.time')" width="170">
						<template #default="{ row }">{{ fmtTime(row.created_at) }}</template>
					</el-table-column>
					<el-table-column :label="t('setting.log.user')" width="140" show-overflow-tooltip>
						<template #default="{ row }">{{ row.username || '—' }}</template>
					</el-table-column>
					<el-table-column :label="t('setting.operationLog.method')" width="90">
						<template #default="{ row }">
							<el-tag size="small" effect="light">{{ row.method || '—' }}</el-tag>
						</template>
					</el-table-column>
					<el-table-column :label="t('setting.operationLog.path')" min-width="220" show-overflow-tooltip>
						<template #default="{ row }">{{ fmtPath(row.path) }}</template>
					</el-table-column>
					<el-table-column :label="t('setting.operationLog.detail')" min-width="200" show-overflow-tooltip>
						<template #default="{ row }">{{ row.detail || '—' }}</template>
					</el-table-column>
					<el-table-column prop="ip" label="IP" width="150" show-overflow-tooltip>
						<template #default="{ row }">{{ row.ip || '—' }}</template>
					</el-table-column>
					<el-table-column :label="t('setting.log.result')" width="90">
						<template #default="{ row }">
							<el-tag :type="row.success === 1 ? 'success' : 'danger'" size="small" effect="light">
								{{ row.success === 1 ? t('setting.log.success') : t('setting.log.failed') }}
							</el-tag>
						</template>
					</el-table-column>
					<template #empty>
						<span>{{ t('setting.operationLog.empty') }}</span>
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
	</div>
</template>

<style scoped lang="scss">
/* The date-range picker's root element carries el-input__wrapper's class and doesn't get this component's scope id,
   so a plain .time-range selector won't apply; it must pierce through from the FilterBar root with :deep().
   The control is border-box: width already includes 10px padding on each side.
   flex-basis must be locked: otherwise flex shrink presses it down to 200px and clips the time text */
.admin-log-search :deep(.time-range) {
	flex: 0 0 400px;
	width: 400px;
}
</style>
