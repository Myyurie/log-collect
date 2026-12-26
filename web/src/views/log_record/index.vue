<script setup lang="ts">
// Copyright 2026 Myyurie (https://github.com/Myyurie)
defineOptions({ name: "LogRecordList" })
import { onMounted, reactive, ref, computed } from 'vue'
import { useRoute } from 'vue-router'
import { useI18n } from 'vue-i18n'
import FilterBar from '@/components/FilterBar/index.vue'
import '@/styles/list.scss'
import { useActivatedRefresh } from '@/composables/useActivatedRefresh'
import { getProjectOptions } from '@/api/project'
import { getLogList, type LogRecordItem } from '@/api/logRecord'
import Detail from './detail.vue'
import IntegratedView from './integrated-view.vue'

function pad(n: number): string {
	return String(n).padStart(2, '0')
}

/** Date -> 'YYYY-MM-DDTHH:mm:ss' (the backend datetime accepts this format, avoiding timezone-suffix ambiguity) */
function toParam(d: Date): string {
	return `${d.getFullYear()}-${pad(d.getMonth() + 1)}-${pad(d.getDate())}T${pad(d.getHours())}:${pad(
		d.getMinutes()
	)}:${pad(d.getSeconds())}`
}

/** Date -> the value-format string of el-date-picker */
const PICKER_FORMAT = 'YYYY-MM-DD HH:mm:ss'

const projects = ref<{ id: string; name: string }[]>([])
const projectId = ref('')
const level = ref('')
// No time range by default; the user picks both start and end
const timeRange = ref<[string | null, string | null]>([null, null])
const filename = ref('')
const content = ref('')
const contentRegex = ref(false)

const LEVELS = [
	{ value: 'debug', label: 'debug' },
	{ value: 'info', label: 'info' },
	{ value: 'warn', label: 'warn' },
	{ value: 'error', label: 'error' }
]

const page = ref(1)
const pageSize = ref(20)
const total = ref(0)
const loading = ref(false)
const rows = ref<LogRecordItem[]>([])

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
		const res = await getLogList({
			skip: (page.value - 1) * pageSize.value,
			limit: pageSize.value,
			project_id: projectId.value || undefined,
			level: level.value || undefined,
			filename: filename.value.trim() || undefined,
			content: content.value.trim() || undefined,
			content_regex: contentRegex.value || undefined,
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

async function fetchProjects() {
	try {
		const res = await getProjectOptions()
		projects.value = res.data.projects ?? []
	} catch {
		// Error toasts are shown centrally by the request interceptor
	}
}

/** Project display name comes from the backend per row (always current, even for newly-created projects);
    falls back to the id if the project was deleted. */
function projectName(id: string, name?: string | null): string {
	return name || id
}

function doSearch() {
	page.value = 1
	fetchList()
}

function resetSearch() {
	projectId.value = ''
	level.value = ''
	timeRange.value = [null, null]
	filename.value = ''
	content.value = ''
	contentRegex.value = false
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

const route = useRoute()
const { t } = useI18n()

onMounted(async () => {
	// Supports arriving from other pages with filter conditions (e.g. home's "view more" with level=error)
	const queryLevel = route.query.level
	if (typeof queryLevel === 'string' && LEVELS.some(l => l.value === queryLevel)) {
		level.value = queryLevel
	}
	await fetchProjects()
	fetchList()
})
// Refresh when switching back from another tab; filter conditions and page number are kept by KeepAlive
useActivatedRefresh(fetchList)

// ========== Detail dialog: only pass the id, the child component fetches the data itself ==========
const detailData = reactive({
	visible: false,
	recordId: null as string | null,
	projectName: ''
})

function openDetail(row: LogRecordItem) {
	detailData.recordId = row.id
	detailData.projectName = projectName(row.project_id, row.project_name)
	detailData.visible = true
}

// ========== Integrated view: reuse the current filters ==========
const integratedVisible = ref(false)
const integratedFilters = computed(() => ({
	project_id: projectId.value || undefined,
	level: level.value || undefined,
	filename: filename.value.trim() || undefined,
	content: content.value.trim() || undefined,
	content_regex: contentRegex.value || undefined,
	...timeParams()
}))

function openIntegrated() {
	integratedVisible.value = true
}

function fmtTime(value: string | null): string {
	if (!value) return '—'
	return value.replace('T', ' ').slice(0, 19)
}

function levelTagType(lv: string): 'info' | 'warning' | 'danger' | 'success' {
	if (lv === 'error') return 'danger'
	if (lv === 'warn') return 'warning'
	if (lv === 'info') return 'success'
	return 'info'
}
</script>

<template>
	<div class="example-list">
		<div class="table-card">
			<div class="card-head">
				<div class="ph-title-row">
					<h2 class="ph-title">{{ t('log.list.title') }}</h2>
					<span class="ph-pill">{{ t('log.list.total', { total }) }}</span>
				</div>

				<div class="card-tools">
					<div class="toolbar-right">
						<el-button class="integrated-btn" @click="openIntegrated">
							<el-icon><Menu /></el-icon>
							<span>{{ t('log.list.integratedBtn') }}</span>
						</el-button>
						<el-tooltip :content="t('common.refresh')" placement="top">
							<el-button circle @click="fetchList">
								<el-icon><Refresh /></el-icon>
							</el-button>
						</el-tooltip>
					</div>
				</div>
			</div>

			<FilterBar class="card-search log-search" :bordered="false">
				<el-date-picker
					v-model="timeRange"
					type="datetimerange"
					class="time-range"
					value-format="YYYY-MM-DD HH:mm:ss"
					:range-separator="t('log.list.rangeSeparator')"
					:start-placeholder="t('log.list.startTime')"
					:end-placeholder="t('log.list.endTime')"
					:default-time="[new Date(2000, 0, 1, 0, 0, 0), new Date(2000, 0, 1, 23, 59, 59)]"
					@change="doSearch"
				/>
				<el-select
					v-model="projectId"
					class="status-filter project-filter"
					:placeholder="t('log.list.projectPlaceholder')"
					filterable
					clearable
					@change="doSearch"
				>
					<el-option v-for="p in projects" :key="p.id" :label="p.name" :value="p.id" />
				</el-select>
				<el-select
					v-model="level"
					class="status-filter"
					:placeholder="t('log.list.levelPlaceholder')"
					clearable
					@change="doSearch"
				>
					<el-option v-for="l in LEVELS" :key="l.value" :label="l.label" :value="l.value" />
				</el-select>
				<el-input
					v-model="filename"
					:placeholder="t('log.list.filenamePlaceholder')"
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
				<el-input
					v-model="content"
					:placeholder="contentRegex ? t('log.list.contentRegexPlaceholder') : t('log.list.contentPlaceholder')"
					class="search-input content-search"
					clearable
					@keyup.enter="doSearch"
					@clear="doSearch"
				>
					<template #suffix>
						<el-tooltip :content="t('log.list.contentRegexHint')" placement="top">
							<button
								class="regex-toggle-inside"
								:class="{ on: contentRegex }"
								type="button"
								@click.stop="contentRegex = !contentRegex; doSearch()"
							>
								.*
							</button>
						</el-tooltip>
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
					<el-table-column :label="t('log.list.colTime')" width="170">
						<template #default="{ row }">{{ fmtTime(row.timestamp) }}</template>
					</el-table-column>
					<el-table-column prop="level" :label="t('log.list.colLevel')" width="90">
						<template #default="{ row }">
							<el-tag :type="levelTagType(row.level)" size="small" effect="light">
								{{ row.level }}
							</el-tag>
						</template>
					</el-table-column>
					<el-table-column :label="t('log.list.colProject')" min-width="140" show-overflow-tooltip>
						<template #default="{ row }">
							{{ projectName(row.project_id, row.project_name) }}
						</template>
					</el-table-column>
					<el-table-column
						prop="filename"
						:label="t('log.list.colFilename')"
						min-width="160"
						show-overflow-tooltip
					>
						<template #default="{ row }">{{ row.filename || '—' }}</template>
					</el-table-column>
					<el-table-column :label="t('log.list.colContent')" min-width="320" show-overflow-tooltip>
						<template #default="{ row }">
							<span class="content-preview">{{ row.content }}</span>
						</template>
					</el-table-column>
					<el-table-column :label="t('log.list.colAction')" width="100" fixed="right">
						<template #default="{ row }">
							<el-button link type="primary" size="small" @click="openDetail(row)">
								{{ t('log.list.viewDetail') }}
							</el-button>
						</template>
					</el-table-column>
					<template #empty>
						<span>{{ t('log.list.empty') }}</span>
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

		<Detail
			v-model="detailData.visible"
			:record-id="detailData.recordId"
			:project-name="detailData.projectName"
		/>

		<IntegratedView v-model="integratedVisible" :filters="integratedFilters" />
	</div>
</template>

<style scoped lang="scss">
.log-search {
	flex-wrap: wrap;
}

/* The date-range picker's root element carries el-input__wrapper's class and doesn't get this component's scope id,
   so a plain .time-range selector won't apply; it must pierce through from the FilterBar root with :deep().
   The control is border-box: width already includes 10px padding on each side.
   flex-basis must be locked: otherwise flex shrink presses it down to 200px and clips the time text */
.log-search :deep(.time-range) {
	flex: 0 0 400px;
	width: 400px;
}

.project-filter {
	flex: 0 0 160px;
	width: 160px;
}

.content-preview {
	color: var(--text-body);
}

/* Compact regex toggle living inside the content search input (left of the search button) */
.content-search :deep(.el-input__suffix-inner) {
	display: flex;
	align-items: center;
	gap: 4px;
}

.regex-toggle-inside {
	display: inline-flex;
	align-items: center;
	justify-content: center;
	height: 24px;
	min-width: 26px;
	padding: 0 5px;
	border: 1px solid var(--line-field);
	border-radius: var(--radius-sm);
	background: var(--bg-card);
	color: var(--text-muted);
	font-size: 12px;
	font-weight: 700;
	cursor: pointer;
	transition:
		background 0.15s ease,
		color 0.15s ease,
		box-shadow 0.15s ease;

	&:active {
		transform: translateY(1px) scale(0.96);
	}

	&.on {
		background: var(--primary-light);
		color: var(--primary-color);
		border-color: var(--primary-border);
		box-shadow: inset 0 2px 3px rgba(61, 140, 255, 0.18);
	}
}

.integrated-btn {
	display: inline-flex;
	align-items: center;
	gap: 5px;

	span {
		font-size: 13px;
	}
}
</style>
