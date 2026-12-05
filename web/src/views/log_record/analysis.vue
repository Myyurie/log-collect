<script setup lang="ts">
// Copyright 2026 Myyurie (https://github.com/Myyurie)
defineOptions({ name: "LogAnalysisReport" })
import { computed, onActivated, onBeforeUnmount, onMounted, ref, watch } from 'vue'
import { useI18n } from 'vue-i18n'
import { ElMessage } from 'element-plus'
import '@/styles/list.scss'
import { getProjectOptions } from '@/api/project'
import {
	cancelAnalysis,
	getAnalysisReport,
	getAnalysisReports,
	previewAnalysis,
	startAnalysis,
	type AnalysisFilterPayload,
	type AnalysisPreview,
	type AnalysisReport
} from '@/api/analysisReport'
import {
	ANALYSIS_LEVELS,
	ANALYSIS_POLL_INTERVAL,
	ANALYSIS_STATUS,
	ANALYSIS_STATUS_META,
	type AnalysisStatus
} from '@/consts/analysis'
import AnalysisReportDialog from './analysis-report.vue'
import cache from '@/utils/cache'
import { userStore } from '@/store/modules/user'

const { t } = useI18n()

const PICKER_FORMAT = 'YYYY-MM-DD HH:mm:ss'
const PREVIEW_SIZE = 8
/** Refresh before this early-morning hour, and the default statistics range falls back to "yesterday 18:00 ~ now" */
const EARLY_HOUR = 6

function pad(n: number): string {
	return String(n).padStart(2, '0')
}

function fmtDate(d: Date): string {
	return `${d.getFullYear()}-${pad(d.getMonth() + 1)}-${pad(d.getDate())}`
}

function fmtDateTime(d: Date): string {
	return `${fmtDate(d)} ${pad(d.getHours())}:${pad(d.getMinutes())}:${pad(d.getSeconds())}`
}

/**
 * Default time range: today 00:00:00 ~ 23:59:59;
 * before 6 AM, use yesterday 18:00:00 ~ now (today's first logs usually haven't arrived yet).
 */
function defaultRange(): [string, string] {
	const now = new Date()
	if (now.getHours() >= EARLY_HOUR) {
		return [`${fmtDate(now)} 00:00:00`, `${fmtDate(now)} 23:59:59`]
	}
	const yesterday = new Date(now)
	yesterday.setDate(yesterday.getDate() - 1)
	return [`${fmtDate(yesterday)} 18:00:00`, fmtDateTime(now)]
}

// ========== Filters ==========
const projects = ref<{ id: string; name: string }[]>([])
const projectId = ref('')
const timeRange = ref<[string | null, string | null]>(defaultRange())
const levels = ref<string[]>(['error'])
const keywords = ref<string[]>([])
const keywordInput = ref('')

const report = ref<AnalysisReport | null>(null)
const preview = ref<AnalysisPreview | null>(null)
const previewLoading = ref(false)
const submitting = ref(false)
/** "New analysis" clicked: don't auto-restore the latest record during this open session */
const creatingNew = ref(false)
/** Submitted after clicking "New analysis": the new record must also display normally when done/failed */
const startedNew = ref(false)

const isRunning = computed(() => report.value?.status === ANALYSIS_STATUS.running)
const isDone = computed(() => report.value?.status === ANALYSIS_STATUS.done)
const isFailed = computed(() => report.value?.status === ANALYSIS_STATUS.failed)

/** Analyzing or submitting: filters and submit button are all locked */
const locked = computed(() => submitting.value || isRunning.value)

/** Matched logs exceed the per-analysis limit: orange hint at the preview */
const overflow = computed(
	() => !!preview.value && preview.value.total > preview.value.max_analysable
)

const statusMeta = computed(() =>
	report.value ? ANALYSIS_STATUS_META[report.value.status] : null
)

async function fetchProjects() {
	try {
		const res = await getProjectOptions()
		projects.value = res.data.projects ?? []
	} catch {
		// Error toasts are shown centrally by the request interceptor
	}
}

function projectNameOf(id: string | undefined): string {
	if (!id) return ''
	return projects.value.find(p => p.id === id)?.name ?? id
}

/** Picker value 'YYYY-MM-DD HH:mm:ss' -> API param 'YYYY-MM-DDTHH:mm:ss' (the backend datetime accepts this format) */
function toApiTime(value: string | null | undefined): string | null {
	return value ? value.replace(' ', 'T') : null
}

/** API-returned time -> picker value */
function toPickerTime(value: string | null | undefined): string | null {
	return value ? value.slice(0, 19).replace('T', ' ') : null
}

function buildPayload(): AnalysisFilterPayload {
	return {
		project_id: projectId.value,
		start_time: toApiTime(timeRange.value?.[0]),
		end_time: toApiTime(timeRange.value?.[1]),
		levels: [...levels.value],
		keywords: [...keywords.value]
	}
}

function validate(): boolean {
	if (!projectId.value) {
		ElMessage.warning(t('analysis.error.noProject'))
		return false
	}
	const [start, end] = timeRange.value ?? []
	if (!start || !end) {
		ElMessage.warning(t('analysis.error.noTime'))
		return false
	}
	if (start > end) {
		ElMessage.warning(t('analysis.error.timeInvalid'))
		return false
	}
	if (!levels.value.length) {
		ElMessage.warning(t('analysis.error.noLevels'))
		return false
	}
	return true
}

// ========== Multiple keyword groups ==========
/** Truncated text for display: at most 50 characters; the full content is shown via title hover */
function keywordText(kw: string): string {
	return kw.length > 50 ? kw.slice(0, 50) : kw
}

function addKeyword() {
	const kw = keywordInput.value.trim()
	if (!kw) return
	if (!keywords.value.includes(kw)) keywords.value.push(kw)
	keywordInput.value = ''
	schedulePreview()
}

function removeKeyword(index: number) {
	keywords.value.splice(index, 1)
	schedulePreview()
}

// ========== Log preview (dog-eared page) ==========
let previewTimer: ReturnType<typeof setTimeout> | undefined

function schedulePreview() {
	clearTimeout(previewTimer)
	previewTimer = setTimeout(loadPreview, 350)
}

async function loadPreview() {
	if (!projectId.value || !timeRange.value?.[0] || !timeRange.value?.[1] || !levels.value.length) {
		preview.value = null
		return
	}
	previewLoading.value = true
	try {
		const res = await previewAnalysis(buildPayload())
		preview.value = res.data
	} catch {
		preview.value = null
	} finally {
		previewLoading.value = false
	}
}

function previewTime(value: string | null): string {
	if (!value) return '—'
	return value.replace('T', ' ').slice(5, 19)
}

function previewText(content: string | null): string {
	return (content || '').replace(/\s+/g, ' ').slice(0, 90)
}

// ========== Submit and polling ==========
let pollTimer: ReturnType<typeof setInterval> | null = null

function stopPolling() {
	if (pollTimer) {
		clearInterval(pollTimer)
		pollTimer = null
	}
}

async function pollOnce() {
	const current = report.value
	if (!current) return
	try {
		const res = await getAnalysisReport(current.id, true)
		report.value = res.data
		if (res.data.status !== ANALYSIS_STATUS.running) {
			stopPolling()
			// The newly submitted task finished; clear the "ignore recent record" flag so a refresh restores normally too
			if (startedNew.value) {
				startedNew.value = false
				creatingNew.value = false
				cache.setAnalysisDismissed(adminId(), '')
			}
			// Staying on this page, the analysis went from running to done: auto-open the report dialog
			if (res.data.status === ANALYSIS_STATUS.done) {
				openReportDialog(res.data)
			}
		}
	} catch {
		// Transient errors like network blips keep polling; don't abort forcibly
	}
}

function startPolling() {
	stopPolling()
	pollTimer = setInterval(pollOnce, ANALYSIS_POLL_INTERVAL)
	pollOnce()
}

function adminId(): string {
	return userStore().user?.id ?? ''
}

/** Fill the form back from the report's filter snapshot */
function applyReportFilters(r: AnalysisReport) {
	projectId.value = r.project_id
	timeRange.value = [toPickerTime(r.start_time), toPickerTime(r.end_time)]
	levels.value = r.levels.length ? [...r.levels] : ['error']
	keywords.value = [...(r.keywords ?? [])]
}

/** Submit ("Submit analysis" and "Resubmit" after failure share the same entry; filters come from the form) */
async function submit() {
	if (!validate()) return
	submitting.value = true
	try {
		// The backend reuses the same row when a record is already analyzing, so confirm the AI provider is available before starting
		const res = await startAnalysis(buildPayload())
		report.value = res.data
		// Started from "New analysis": the ignore flag must be cleared once the task finishes
		startedNew.value = creatingNew.value
		creatingNew.value = false
		startPolling()
	} catch {
		// Error toasts (including AI provider unavailable) are shown centrally by the request interceptor
	} finally {
		submitting.value = false
	}
}

async function cancelRun() {
	if (!report.value) return
	try {
		const res = await cancelAnalysis(report.value.id)
		report.value = res.data
		stopPolling()
	} catch {
		// Error toasts are shown centrally by the request interceptor
	}
}

/** "New analysis": record the ignored report id and clear the form back to defaults */
function startNewAnalysis() {
	creatingNew.value = true
	startedNew.value = false
	if (report.value) cache.setAnalysisDismissed(adminId(), report.value.id)
	report.value = null
	stopPolling()
	projectId.value = ''
	timeRange.value = defaultRange()
	levels.value = ['error']
	keywords.value = []
	keywordInput.value = ''
	preview.value = null
}

/**
 * Page load:
 * - If there's an analyzing record: show it first regardless of whether "New analysis" was clicked (the task is still running)
 * - Otherwise read the latest record; if it's the one the user ignored by clicking "New analysis", treat it as a new analysis (empty form)
 */
async function restoreLatest() {
	// "New analysis" already clicked: don't restore the latest record
	if (cache.getAnalysisDismissed(adminId())) {
		creatingNew.value = true
		report.value = null
		return
	}

	let latest: AnalysisReport | null = null
	try {
		const res = await getAnalysisReports({ skip: 0, limit: 1, mine: true })
		latest = (res.data.items ?? [])[0] ?? null
	} catch {
		// Error toasts are shown centrally by the request interceptor
	}

	// No history: empty form
	if (!latest) {
		creatingNew.value = true
		return
	}

	// The latest record is the current state: keep polling while analyzing, show as-is when done/failed
	applyReportFilters(latest)
	report.value = latest
	loadPreview()
	if (latest.status === ANALYSIS_STATUS.running) startPolling()
}

onMounted(async () => {
	await fetchProjects()
	await restoreLatest()
})

// Refresh the current tab's list when switching back to this page: the history tab refreshes the report list; the analyze tab re-reads the latest report
// (when "New analysis" has been clicked, restoreLatest skips itself, so the user's input isn't overwritten)
let activatedOnce = false
onActivated(async () => {
	if (!activatedOnce) {
		activatedOnce = true
		return
	}
	if (activeTab.value === 'history') fetchHistory()
	else await restoreLatest()
})

onBeforeUnmount(() => {
	stopPolling()
	clearTimeout(previewTimer)
})

// ========== Report display ==========
// Analysis report dialog (shared by the analyze page and history reports; shows the currently selected report in the dialog)
const reportDialogVisible = ref(false)
const dialogReport = ref<AnalysisReport | null>(null)

function openReportDialog(source?: AnalysisReport | null) {
	// Template @click passes an event object; fall back to the current report when it isn't a report object
	const picked =
		source && !(source instanceof Event) && 'id' in source
			? (source as AnalysisReport)
			: report.value
	if (!picked) return
	dialogReport.value = picked
	reportDialogVisible.value = true
}

// ========== Tabs and history reports ==========
const activeTab = ref<'analyze' | 'history'>('analyze')

const historyRows = ref<AnalysisReport[]>([])
const historyTotal = ref(0)
const historyPage = ref(1)
const historySize = ref(10)
const historyLoading = ref(false)
let historyTimer: ReturnType<typeof setInterval> | null = null
/** History report polling interval: refresh in real time while the list has analyzing records */
const HISTORY_POLL_INTERVAL = 5000

function stopHistoryPolling() {
	if (historyTimer) {
		clearInterval(historyTimer)
		historyTimer = null
	}
}

/** Keep polling only while the list still has analyzing reports; stop once all finish, avoiding needless requests */
function syncHistoryPolling() {
	stopHistoryPolling()
	if (activeTab.value !== 'history') return
	if (!historyRows.value.some(r => r.status === ANALYSIS_STATUS.running)) return
	historyTimer = setInterval(fetchHistory, HISTORY_POLL_INTERVAL)
}

async function fetchHistory() {
	historyLoading.value = true
	try {
		const res = await getAnalysisReports({
			skip: (historyPage.value - 1) * historySize.value,
			limit: historySize.value
		})
		historyRows.value = res.data.items ?? []
		historyTotal.value = res.data.total ?? 0
	} catch {
		// Error toasts are shown centrally by the request interceptor
	} finally {
		historyLoading.value = false
		syncHistoryPolling()
	}
}

function onHistoryPageChange(page: number) {
	historyPage.value = page
	fetchHistory()
}

function onHistorySizeChange(size: number) {
	historySize.value = size
	historyPage.value = 1
	fetchHistory()
}

async function cancelHistoryRun(row: AnalysisReport) {
	try {
		await cancelAnalysis(row.id)
		fetchHistory()
	} catch {
		// Error toasts are shown centrally by the request interceptor
	}
}

function fmtHistoryTime(value: string | null | undefined): string {
	if (!value) return '—'
	return value.replace('T', ' ').slice(0, 19)
}

function levelTagType(level: string): 'info' | 'warning' | 'danger' | 'success' {
	if (level === 'error') return 'danger'
	if (level === 'warn') return 'warning'
	if (level === 'info') return 'success'
	return 'info'
}

watch(activeTab, tab => {
	if (tab === 'history') {
		fetchHistory()
	} else {
		stopHistoryPolling()
	}
})

onBeforeUnmount(stopHistoryPolling)
</script>

<template>
	<div class="analysis-page">
		<div class="analysis-main">
			<section class="table-card filter-card">
				<div class="card-head">
					<div class="ph-title-row">
						<h2 class="ph-title">{{ t('analysis.title') }}</h2>
						<el-tag
							v-if="statusMeta"
							:type="statusMeta.tagType"
							size="small"
							effect="light"
							round
						>
							{{ t(statusMeta.labelKey) }}
						</el-tag>
					</div>
					<p class="card-sub">{{ t('analysis.subtitle') }}</p>
				</div>

				<!-- Tab switch: Analyze / History reports (inside the filter card, at the top of the form area) -->
				<el-tabs v-model="activeTab" class="analysis-tabs">
					<el-tab-pane :label="t('analysis.tabs.analyze')" name="analyze" />
					<el-tab-pane :label="t('analysis.tabs.history')" name="history" />
				</el-tabs>

				<div v-show="activeTab === 'analyze'" class="filter-body">
					<el-form class="filter-form" label-position="top" @submit.prevent>
						<div class="filter-grid">
							<el-form-item :label="t('analysis.filter.project')" required>
								<el-select
									v-model="projectId"
									:placeholder="t('analysis.filter.projectPlaceholder')"
									filterable
									:disabled="locked"
									@change="schedulePreview"
								>
									<el-option v-for="p in projects" :key="p.id" :label="p.name" :value="p.id" />
								</el-select>
							</el-form-item>

							<el-form-item :label="t('analysis.filter.levels')" required>
								<el-select
									v-model="levels"
									multiple
									collapse-tags
									:placeholder="t('analysis.filter.levelsPlaceholder')"
									:disabled="locked"
									@change="schedulePreview"
								>
									<el-option
										v-for="lv in ANALYSIS_LEVELS"
										:key="lv.value"
										:label="lv.label"
										:value="lv.value"
									/>
								</el-select>
							</el-form-item>

							<el-form-item
								:label="t('analysis.filter.timeRange')"
								class="time-item span-2"
								required
							>
								<el-date-picker
									v-model="timeRange"
									type="datetimerange"
									class="time-range"
									:value-format="PICKER_FORMAT"
									:range-separator="t('analysis.filter.rangeSeparator')"
									:start-placeholder="t('analysis.filter.startTime')"
									:end-placeholder="t('analysis.filter.endTime')"
									:default-time="[new Date(2000, 0, 1, 0, 0, 0), new Date(2000, 0, 1, 23, 59, 59)]"
									:disabled="locked"
									@change="schedulePreview"
								/>
							</el-form-item>

							<el-form-item :label="t('analysis.filter.keywords')" class="span-2">
								<div class="keyword-field">
									<div v-if="keywords.length" class="keyword-list">
										<el-tooltip
											v-for="(kw, index) in keywords"
											:key="kw"
											:content="kw"
											placement="top"
											:show-after="300"
										>
											<el-tag
												closable
												:disable-transitions="true"
												class="keyword-tag"
												@close="removeKeyword(index)"
											>
												{{ keywordText(kw) }}
											</el-tag>
										</el-tooltip>
									</div>
									<el-input
										v-model="keywordInput"
										:placeholder="t('analysis.filter.keywordsPlaceholder')"
										class="keyword-input"
										:disabled="locked"
										clearable
										@keyup.enter="addKeyword"
										@blur="addKeyword"
									>
										<template #suffix>
											<el-button class="keyword-add" size="small" @click="addKeyword">
												{{ t('analysis.filter.keywordAdd') }}
											</el-button>
										</template>
									</el-input>
								</div>
							</el-form-item>
						</div>

						<div class="filter-actions">
							<!-- Analyzing: placeholder button, not clickable -->
							<el-button
								v-if="isRunning"
								type="primary"
								size="large"
								class="submit-btn"
								:loading="true"
								disabled
							>
								{{ t('analysis.filter.submitting') }}
							</el-button>

							<!-- Done: view report directly / new analysis -->
							<template v-else-if="isDone">
								<el-button
									type="primary"
									size="large"
									class="submit-btn"
									@click="openReportDialog"
								>
									{{ t('analysis.filter.viewReport') }}
								</el-button>
								<el-button
									size="large"
									class="new-btn"
									:disabled="submitting"
									@click="startNewAnalysis"
								>
									{{ t('analysis.filter.newAnalysis') }}
								</el-button>
							</template>

							<!-- Failed: resubmit (primary) / new analysis (outlined) -->
							<template v-else-if="isFailed">
								<el-button
									type="primary"
									size="large"
									class="submit-btn"
									:loading="submitting"
									@click="submit"
								>
									{{ t('analysis.filter.resubmit') }}
								</el-button>
								<el-button
									size="large"
									class="new-btn"
									:disabled="submitting"
									@click="startNewAnalysis"
								>
									{{ t('analysis.filter.newAnalysis') }}
								</el-button>
							</template>

							<!-- Initial / new analysis: submit -->
							<template v-else>
								<el-button
									type="primary"
									size="large"
									class="submit-btn"
									:loading="submitting"
									@click="submit"
								>
									{{ submitting ? t('analysis.filter.submitting') : t('analysis.filter.submit') }}
								</el-button>
							</template>
						</div>
						<!-- Status card: follows directly below the action buttons -->
						<section
							v-if="isRunning"
							class="state-card state-inline"
						>
							<div class="orbit">
								<span></span><span></span><span></span>
							</div>
							<h3 class="state-title">{{ t('analysis.progress.title') }}</h3>
							<p class="state-desc">
								{{
									report?.total_logs
										? t('analysis.progress.desc', { total: report.total_logs })
										: t('analysis.progress.waiting')
								}}
							</p>
							<el-button text type="danger" @click="cancelRun">
								{{ t('analysis.progress.cancel') }}
							</el-button>
						</section>

						<section v-else-if="isFailed" class="state-card state-inline failed">
							<div class="state-icon">!</div>
							<h3 class="state-title">{{ t('analysis.status.failed') }}</h3>
							<p class="state-desc">{{ report?.error_message || '—' }}</p>
						</section>

						<section v-else-if="isDone" class="state-card state-inline done">
							<div class="done-icon">✓</div>
							<h3 class="state-title">{{ t('analysis.status.done') }}</h3>
							<p class="state-desc">
								{{ t('analysis.progress.doneDesc', { total: report?.total_logs ?? 0, groups: report?.group_count ?? 0 }) }}
							</p>
							<el-button type="primary" @click="openReportDialog">
								{{ t('analysis.filter.viewReport') }}
							</el-button>
						</section>
					</el-form>

					<!-- Log preview: dog-eared page, in the top-right within the form's border -->
					<aside class="preview-panel">
						<div v-loading="previewLoading" class="preview-sheet">
							<div class="sheet-fold"></div>
							<div class="sheet-head">
								<span class="sheet-title">{{ t('analysis.preview.title') }}</span>
								<span class="sheet-count">
									{{ t('analysis.preview.total', { total: preview?.total ?? 0 }) }}
								</span>
							</div>

							<div v-if="overflow" class="sheet-overflow">
								{{
									t('analysis.preview.overflow', {
										total: preview?.total ?? 0,
										limit: preview?.max_analysable ?? 0
									})
								}}
							</div>

							<ul v-if="preview?.logs.length" class="sheet-list">
								<li v-for="log in preview.logs.slice(0, PREVIEW_SIZE)" :key="log.id" class="sheet-item">
									<div class="sheet-meta">
										<span class="sheet-time">{{ previewTime(log.timestamp) }}</span>
										<span class="sheet-dot" :class="'lv-' + log.level"></span>
										<span class="sheet-level">{{ log.level }}</span>
									</div>
									<p class="sheet-text">{{ previewText(log.content) }}</p>
								</li>
							</ul>
							<div v-else-if="!previewLoading" class="sheet-empty">
								{{ t('analysis.preview.empty') }}
							</div>

							<div class="sheet-foot">{{ t('analysis.preview.hint') }}</div>
						</div>
					</aside>
				</div>

				<!-- ========== History reports ========== -->
				<div v-show="activeTab === 'history'" class="history-pane">

					<div class="table-wrap">
					<el-table v-loading="historyLoading" :data="historyRows" stripe style="width: 100%">
						<el-table-column :label="t('analysis.history.colStatus')" width="120">
							<template #default="{ row }">
								<el-tag
									:type="ANALYSIS_STATUS_META[row.status as AnalysisStatus].tagType"
									size="small"
									effect="light"
								>
									{{ t(ANALYSIS_STATUS_META[row.status as AnalysisStatus].labelKey) }}
								</el-tag>
							</template>
						</el-table-column>
						<el-table-column
							:label="t('analysis.history.colProject')"
							min-width="150"
							show-overflow-tooltip
						>
							<template #default="{ row }">{{ projectNameOf(row.project_id) }}</template>
						</el-table-column>
						<el-table-column
							:label="t('analysis.history.colCreator')"
							min-width="120"
							show-overflow-tooltip
						>
							<template #default="{ row }">{{ row.creator_name || '—' }}</template>
						</el-table-column>
						<el-table-column :label="t('analysis.history.colTimeRange')" min-width="320">
							<template #default="{ row }">
								{{ fmtHistoryTime(row.start_time) }} ~ {{ fmtHistoryTime(row.end_time) }}
							</template>
						</el-table-column>
						<el-table-column :label="t('analysis.history.colLevels')" min-width="120">
							<template #default="{ row }">
								<el-tag
									v-for="lv in row.levels"
									:key="lv"
									size="small"
									:type="levelTagType(lv)"
									effect="plain"
									class="level-tag"
								>
									{{ lv }}
								</el-tag>
							</template>
						</el-table-column>
						<el-table-column
							:label="t('analysis.history.colKeywords')"
							min-width="160"
							show-overflow-tooltip
						>
							<template #default="{ row }">
								{{ (row.keywords ?? []).join(' / ') || '—' }}
							</template>
						</el-table-column>
						<el-table-column :label="t('analysis.history.colCounts')" width="180">
							<template #default="{ row }">
								<span class="count-cell">
									{{ t('analysis.report.totalLogs') }} {{ row.total_logs }} ·
									{{ t('analysis.report.groupCount') }} {{ row.group_count }}
								</span>
							</template>
						</el-table-column>
						<el-table-column :label="t('analysis.history.colCreatedAt')" width="170">
							<template #default="{ row }">{{ fmtHistoryTime(row.created_at) }}</template>
						</el-table-column>
						<el-table-column :label="t('analysis.history.colAction')" width="150" fixed="right">
							<template #default="{ row }">
								<el-button
									v-if="row.status === ANALYSIS_STATUS.done"
									link
									type="primary"
									size="small"
									@click="openReportDialog(row)"
								>
									{{ t('analysis.history.viewReport') }}
								</el-button>
								<el-button
									v-else-if="row.status === ANALYSIS_STATUS.running"
									link
									type="danger"
									size="small"
									@click="cancelHistoryRun(row)"
								>
									{{ t('analysis.progress.cancel') }}
								</el-button>
								<span v-else class="fail-tip" :title="row.error_message || ''">
									{{ t('analysis.history.failedTip') }}
								</span>
							</template>
						</el-table-column>
						<template #empty>
							<span>{{ t('analysis.history.empty') }}</span>
						</template>
					</el-table>

					<div class="pagination">
						<el-pagination
							v-model:current-page="historyPage"
							v-model:page-size="historySize"
							:total="historyTotal"
							:page-sizes="[10, 20, 50]"
							layout="total, sizes, prev, pager, next, jumper"
							background
							@current-change="onHistoryPageChange"
							@size-change="onHistorySizeChange"
						/>
					</div>
					</div>
				</div>
			</section>
		</div>

		<!-- Analysis report dialog (shared by the analyze page and history reports) -->
		<AnalysisReportDialog
			v-model="reportDialogVisible"
			:report="dialogReport"
			:project-name="projectNameOf(dialogReport?.project_id)"
		/>
	</div>
</template>

<style scoped lang="scss">
.analysis-page {
	display: block;
	height: 100%;
	min-height: 0;
}

.analysis-main {
	display: flex;
	flex-direction: column;
	gap: 16px;
	min-width: 0;
}

.analysis-tabs {
	flex-shrink: 0;
	padding: 4px 20px 0;
	border-bottom: 1px solid var(--line-soft);

	:deep(.el-tabs__header) {
		margin: 0;
	}
}

.history-pane {
	height: auto;

	.table-wrap {
		margin-top:40px
	}
}

.history-head {
	display: flex;
	justify-content: flex-end;
	padding: 12px 20px 0;
}

.level-tag {
	margin-right: 4px;
}

.count-cell {
	font-variant-numeric: tabular-nums;
	color: var(--text-label);
}

.fail-tip {
	font-size: 12px;
	color: var(--text-muted);
	cursor: help;
}

.card-sub {
	margin-top: 4px;
	font-size: 12.5px;
	color: var(--text-muted);
}

.filter-card {
	height: auto;
	flex-shrink: 0;
}

/* Form area: filters on the left + log preview on the right, both within the card's border; centered overall, to avoid stretching full-width on large screens */
.filter-body {
	display: flex;
	align-items: flex-start;
	justify-content: center;
	gap: 20px;
	padding: 18px 20px 20px;
}

.filter-form {
	flex: 0 1 auto;
	min-width: 0;
}

/* Fixed two-column upper bound: large screens no longer stretch infinitely with the container */
.filter-grid {
	display: grid;
	grid-template-columns: repeat(2, minmax(220px, 300px));
	gap: 4px 16px;
	align-items: start;
}

.filter-grid .span-2 {
	grid-column: span 2;
}

.filter-grid :deep(.el-form-item) {
	margin-bottom: 14px;
}

.filter-grid :deep(.el-select) {
	width: 100%;
}

/* The date-range control gets clipped time text when flex-shrunk in the form; lock the width */
.time-item :deep(.time-range) {
	width: 100%;
	max-width: 100%;
	flex: 1 1 auto;
}

/* Keyword input: taller and wider, so multiple keyword groups wrap inside the box */
.keyword-field {
	display: flex;
	flex-direction: column;
	gap: 8px;
	width: 100%;
	max-width: 616px;
}

.keyword-list {
	display: flex;
	flex-wrap: wrap;
	gap: 8px;
}

.keyword-tag {
	max-width: 100%;
	height: 30px;
	padding: 0 10px;
	font-size: 12.5px;
	line-height: 28px;
}

.keyword-input {
	width: 100%;

	:deep(.el-input__wrapper) {
		min-height: 44px;
		padding: 6px 4px 6px 12px;
	}

	:deep(.el-input__inner) {
		font-size: 13.5px;
	}
}

.keyword-add {
	flex-shrink: 0;
	margin-right: 4px;
}

/* Submit button: centered below the filter column (excluding the log preview width) */
.filter-actions {
	display: flex;
	justify-content: center;
	margin-top: 4px;
}

.submit-btn {
	min-width: 140px;
	background: var(--grad-primary);
	border: none;
	font-weight: 600;
	box-shadow: var(--shadow-control);
}

/* "New analysis": outlined button, distinguished from the primary solid button */
.new-btn {
	min-width: 120px;
	font-weight: 600;
	border-color: var(--primary-border-strong);
	color: var(--primary-deep);
	background: var(--bg-card);

	&:hover {
		border-color: var(--primary-color);
		color: var(--primary-color);
		background: var(--primary-light);
	}
}

.filter-actions {
	gap: 12px;
}

/* In-form status card: below the action buttons, matching the filter column width */
.state-inline {
	margin-top: 14px;
	padding: 22px 16px;
	background: var(--fill-subtle);
	box-shadow: none;

	&.done {
		border-color: var(--line-success);
	}
}

.done-icon {
	display: flex;
	align-items: center;
	justify-content: center;
	width: 44px;
	height: 44px;
	border-radius: 50%;
	background: var(--bg-success-soft);
	color: var(--text-success);
	font-size: 22px;
	font-weight: 700;
}

/* ========== Analyzing / Failed ========== */
.state-card {
	display: flex;
	flex-direction: column;
	align-items: center;
	gap: 10px;
	padding: 44px 24px;
	text-align: center;
	background: var(--bg-card);
	border: 1px solid var(--line-card);
	border-radius: var(--radius-card);
	box-shadow: var(--shadow-card);

	&.failed {
		border-color: var(--line-danger);
	}
}

.state-title {
	font-size: 16px;
	font-weight: 650;
	color: var(--text-strong);
}

.state-desc {
	max-width: 640px;
	font-size: 13.5px;
	line-height: 1.7;
	color: var(--text-label);
	white-space: pre-wrap;
}

.state-icon {
	display: flex;
	align-items: center;
	justify-content: center;
	width: 44px;
	height: 44px;
	border-radius: 50%;
	background: var(--bg-danger-soft);
	color: var(--text-danger);
	font-size: 22px;
	font-weight: 700;
}

/* Analyzing: three-dot orbit animation */
.orbit {
	position: relative;
	width: 46px;
	height: 46px;
	animation: orbit-spin 1.4s linear infinite;

	span {
		position: absolute;
		width: 8px;
		height: 8px;
		border-radius: 50%;
		background: var(--primary-color);

		&:nth-child(1) {
			top: 0;
			left: 19px;
		}
		&:nth-child(2) {
			right: 4px;
			bottom: 8px;
			opacity: 0.65;
		}
		&:nth-child(3) {
			left: 4px;
			bottom: 8px;
			opacity: 0.35;
		}
	}
}

@keyframes orbit-spin {
	to {
		transform: rotate(360deg);
	}
}

/* ========== Dog-eared page preview (top-right in the form) ========== */
.preview-panel {
	flex: 0 0 480px;
	width: 480px;
}

.preview-sheet {
	position: relative;
	padding: 18px 16px 14px;
	background: var(--bg-card);
	border: 1px solid var(--line-card);
	/* Top-right corner yields to the dog-ear */
	border-radius: var(--radius-card);
	border-top-right-radius: 0;
	box-shadow: var(--shadow-card);
	overflow: hidden;
}

/* Dog-ear: a page folded back at the top-right corner */
.sheet-fold {
	position: absolute;
	top: 0;
	right: 0;
	width: 34px;
	height: 34px;
	background: linear-gradient(225deg, var(--bg-page) 0%, var(--bg-card) 70%);
	clip-path: polygon(100% 0, 100% 100%, 0 0);
	box-shadow: -2px 2px 6px rgba(31, 72, 133, 0.12);
}

.sheet-head {
	display: flex;
	align-items: center;
	justify-content: space-between;
	padding-right: 26px;
	padding-bottom: 12px;
	border-bottom: 1px solid var(--line-soft);
}

.sheet-title {
	font-size: 15px;
	font-weight: 700;
	color: var(--text-strong);
}

.sheet-title::before {
	content: '';
	display: inline-block;
	width: 4px;
	height: 14px;
	margin-right: 8px;
	border-radius: 2px;
	background: var(--grad-primary);
	vertical-align: -2px;
}

.sheet-count {
	font-size: 11.5px;
	color: var(--primary-deep);
	background: var(--primary-light);
	border: 1px solid var(--primary-border);
	border-radius: var(--radius-pill);
	padding: 1px 8px;
}

/* Matches exceed the analysis limit: orange warning */
.sheet-overflow {
	margin-top: 10px;
	padding: 8px 10px;
	border-radius: var(--radius-md);
	font-size: 12px;
	line-height: 1.55;
	color: var(--text-warning);
	background: var(--bg-warning-soft);
	border: 1px solid var(--line-warning);
}

.sheet-list {
	display: flex;
	flex-direction: column;
	margin: 10px 0 0;
	padding: 0;
	list-style: none;
}

.sheet-item {
	padding: 8px 2px;
	border-bottom: 1px dashed var(--line-soft);

	&:last-child {
		border-bottom: none;
	}
}

.sheet-meta {
	display: flex;
	align-items: center;
	gap: 6px;
	font-size: 11.5px;
	color: var(--text-muted);
}

.sheet-time {
	font-variant-numeric: tabular-nums;
}

.sheet-dot {
	width: 6px;
	height: 6px;
	border-radius: 50%;
	background: #9aa4b2;

	&.lv-error {
		background: #e5484d;
	}
	&.lv-warn {
		background: #f5a524;
	}
	&.lv-info {
		background: #3d8cff;
	}
	&.lv-debug {
		background: #9aa4b2;
	}
}

.sheet-text {
	margin: 4px 0 0;
	font-size: 12.5px;
	line-height: 1.55;
	color: var(--text-body);
	word-break: break-all;
	display: -webkit-box;
	-webkit-line-clamp: 2;
	-webkit-box-orient: vertical;
	overflow: hidden;
}

.sheet-empty {
	padding: 28px 8px;
	text-align: center;
	font-size: 12.5px;
	color: var(--text-muted);
}

.sheet-foot {
	margin-top: 10px;
	padding-top: 10px;
	border-top: 1px solid var(--line-soft);
	font-size: 11px;
	color: var(--text-faint);
	text-align: right;
}

@media (max-width: 1280px) {
	.filter-body {
		flex-direction: column;
	}

	.preview-panel {
		flex: none;
		width: 100%;
	}
}

@media (max-width: 760px) {
	.filter-grid {
		grid-template-columns: minmax(0, 1fr);
	}

	.filter-grid .span-2 {
		grid-column: auto;
	}

}
</style>
