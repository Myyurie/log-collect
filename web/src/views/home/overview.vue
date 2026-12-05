<script setup lang="ts">
// Copyright 2026 Myyurie (https://github.com/Myyurie)
defineOptions({ name: "HomeOverview" })
import { computed, onActivated, onBeforeUnmount, onMounted, ref, shallowRef } from 'vue'
import { useRouter } from 'vue-router'
import { useI18n } from 'vue-i18n'
import * as echarts from 'echarts/core'
import { BarChart } from 'echarts/charts'
import { GridComponent, LegendComponent, TooltipComponent } from 'echarts/components'
import { CanvasRenderer } from 'echarts/renderers'
import { getOverview, type OverviewData } from '@/api/overview'

echarts.use([BarChart, GridComponent, LegendComponent, TooltipComponent, CanvasRenderer])

// Frontend polling interval (ms). The server has a shorter TTL cache, so multiple pages open at once won't hit the DB repeatedly
const POLL_INTERVAL = 6_000

// Fixed order and colors for trend-chart levels. Array order is stack order: error at the bottom, the most important anchored on the axis
const LEVELS = [
	{ key: 'error', color: '#e5484d' },
	{ key: 'warn', color: '#f5a524' },
	{ key: 'info', color: '#3d8cff' },
	{ key: 'debug', color: '#9aa4b2' }
] as const

const router = useRouter()
const { t } = useI18n()

const data = ref<OverviewData | null>(null)
const loading = ref(false)
const chartEl = ref<HTMLDivElement | null>(null)
const chart = shallowRef<echarts.ECharts | null>(null)

/** Bytes -> readable string */
function formatBytes(bytes: number): string {
	if (!bytes) return '0 B'
	const units = ['B', 'KB', 'MB', 'GB', 'TB', 'PB']
	const i = Math.min(Math.floor(Math.log(bytes) / Math.log(1024)), units.length - 1)
	const value = bytes / Math.pow(1024, i)
	return `${i === 0 || value >= 100 ? Math.round(value) : value.toFixed(2)} ${units[i]}`
}

/** Usage tier colors: below 60 green, 60~90 dark yellow, above 90 red */
function usageColor(percent: number): string {
	if (percent >= 90) return '#e5484d'
	if (percent >= 60) return '#d99b00'
	return '#0f9d58'
}

const diskPercent = computed(() => data.value?.health.host_disk_used_percent ?? 0)
const diskColor = computed(() => usageColor(diskPercent.value))

const cpuPercent = computed(() => data.value?.health.cpu_percent ?? 0)
const cpuColor = computed(() => usageColor(cpuPercent.value))

const memPercent = computed(() => data.value?.health.memory_used_percent ?? 0)
const memColor = computed(() => usageColor(memPercent.value))

const collectorRunning = computed(() => data.value?.health.collector_running ?? false)

/** Collection status has three states; when the backend field is missing, derive from running/stopped for backward compatibility */
const collectorStatus = computed<'running' | 'init' | 'stopped'>(() => {
	const status = data.value?.health.collector_status
	if (status === 'running' || status === 'init' || status === 'stopped') return status
	return collectorRunning.value ? 'running' : 'stopped'
})

// Store only i18n keys and style classes; copy is fetched in the current language at render time
const COLLECTOR_COPY = {
	running: {
		titleKey: 'overview.health.collectorRunning',
		badgeKey: 'overview.health.badgeRunning',
		cls: 'ok'
	},
	init: {
		titleKey: 'overview.health.collectorInit',
		badgeKey: 'overview.health.badgeInit',
		cls: 'init'
	},
	stopped: {
		titleKey: 'overview.health.collectorStopped',
		badgeKey: 'overview.health.badgeStopped',
		cls: 'bad'
	}
} as const

/**
 * Collection latency tier thresholds (seconds). Judged only on the frontend; the backend only provides raw latency seconds.
 * - <= LATENCY_OK_SECONDS: good, green
 * - (OK, SLOW]: medium, yellow
 * - > LATENCY_SLOW_SECONDS: poor, orange
 */
const LATENCY_OK_SECONDS = 5
const LATENCY_SLOW_SECONDS = 120

// Copy and color class for each of the three latency tiers
const LATENCY_COPY = {
	ok: {
		titleKey: 'overview.health.collectorRunning',
		badgeKey: 'overview.health.badgeRunning',
		cls: 'ok'
	},
	slow: {
		titleKey: 'overview.health.collectorFair',
		badgeKey: 'overview.health.badgeFair',
		cls: 'slow'
	},
	stalled: {
		titleKey: 'overview.health.collectorPoor',
		badgeKey: 'overview.health.badgePoor',
		cls: 'stalled'
	}
} as const

/** Collection latency (seconds): 0 means no data */
const collectorLatency = computed(() => data.value?.health.collector_latency_seconds ?? 0)

/** Latency tier: all judged on the frontend by the thresholds above */
const latencyLevel = computed<'ok' | 'slow' | 'stalled' | 'unknown'>(() => {
	const seconds = collectorLatency.value
	if (seconds <= 0) return 'unknown'
	if (seconds <= LATENCY_OK_SECONDS) return 'ok'
	if (seconds <= LATENCY_SLOW_SECONDS) return 'slow'
	return 'stalled'
})

/** Latency copy: show seconds within 45 seconds, minutes otherwise */
const latencyText = computed(() => {
	const seconds = collectorLatency.value
	if (!seconds) return ''
	if (seconds < 60) return `${seconds.toFixed(seconds < 10 ? 1 : 0)} s`
	return `${Math.round(seconds / 60)} min`
})

const collectorCopy = computed(() => COLLECTOR_COPY[collectorStatus.value])

/**
 * Latency tier copy while running. When there's no latency data (unknown), treat it as good,
 * to avoid reporting "poor" right at startup before the first heartbeat.
 */
const latencyCopy = computed(
	() => LATENCY_COPY[latencyLevel.value === 'unknown' ? 'ok' : latencyLevel.value]
)

/** Card color class: non-running states use the state's own class; the running state uses the latency tier's color */
const collectorCardClass = computed(() =>
	collectorStatus.value === 'running' ? latencyCopy.value.cls : collectorCopy.value.cls
)

/** Status-bar title: while running, splice in the latency tier and value */
const collectorTitleText = computed(() => {
	if (collectorStatus.value !== 'running' || !latencyText.value) {
		return t(collectorCopy.value.titleKey)
	}
	return t('overview.health.collectorWithLatency', {
		status: t(latencyCopy.value.titleKey),
		latency: latencyText.value
	})
})

/** Badge copy: while running show the latency tier, otherwise keep the status copy */
const collectorBadgeText = computed(() =>
	t(collectorStatus.value === 'running' ? latencyCopy.value.badgeKey : collectorCopy.value.badgeKey)
)

/** Whether the trend chart has data. When there are no logs in the last 24h all are 0, used to show the empty hint */
const trendEmpty = computed(
	() => !data.value?.trend.some(p => Object.values(p.levels).some(c => c > 0))
)

const lastUpdated = computed(() =>
	data.value ? data.value.collected_at.replace('T', ' ').slice(0, 19) : ''
)

function renderChart() {
	const trend = data.value?.trend ?? []
	if (!chartEl.value) return
	if (!chart.value) {
		chart.value = echarts.init(chartEl.value)
	}

	const times = trend.map(p => p.time.slice(11, 16))
	const series = LEVELS.map(lv => ({
		name: lv.key,
		type: 'bar' as const,
		stack: 'log',
		barMaxWidth: 22,
		itemStyle: { color: lv.color },
		emphasis: { focus: 'series' as const },
		data: trend.map(p => p.levels[lv.key] ?? 0)
	}))

	chart.value.setOption(
		{
			tooltip: {
				trigger: 'axis',
				axisPointer: { type: 'shadow' },
				valueFormatter: (v: number) => t('overview.trend.seriesUnit', { value: v })
			},
			legend: { right: 0, top: 0, itemWidth: 10, itemHeight: 10, textStyle: { color: '#56637a' } },
			grid: { left: 8, right: 8, top: 36, bottom: 4, containLabel: true },
			xAxis: {
				type: 'category',
				data: times,
				axisLine: { lineStyle: { color: '#e6edf7' } },
				axisTick: { show: false },
				axisLabel: { color: '#8b97a8', interval: 2 }
			},
			yAxis: {
				type: 'value',
				minInterval: 1,
				splitLine: { lineStyle: { color: '#f0f4fb' } },
				axisLabel: { color: '#8b97a8' }
			},
			series
		},
		true
	)
	chart.value.resize()
}

async function fetchData() {
	loading.value = true
	try {
		const res = await getOverview()
		data.value = res.data
		renderChart()
	} catch {
		// Error toasts are shown centrally by the request interceptor
	} finally {
		loading.value = false
	}
}

function goErrorList() {
	router.push({ path: '/log_record', query: { level: 'error' } })
}

let timer: number | null = null

function handleResize() {
	chart.value?.resize()
}

onMounted(() => {
	fetchData()
	timer = window.setInterval(fetchData, POLL_INTERVAL)
	window.addEventListener('resize', handleResize)
})

// The page is cached and polling keeps running when switched away; refresh immediately on switch-back to avoid seeing the gap from the previous round
onActivated(fetchData)

onBeforeUnmount(() => {
	if (timer !== null) {
		clearInterval(timer)
		timer = null
	}
	window.removeEventListener('resize', handleResize)
	chart.value?.dispose()
	chart.value = null
})
</script>

<template>
	<div v-loading="loading && !data" class="overview">
		<!-- Page header -->
		<div class="page-head">
			<div class="page-title">{{ t('overview.title') }}</div>
			<div class="page-meta">
				<span v-if="lastUpdated">{{ t('overview.updatedAt', { time: lastUpdated }) }}</span>
				<span class="dot" />
			</div>
		</div>

		<!-- KPI row -->
		<div class="kpi-row">
			<div class="stat-card">
				<div class="stat-label">{{ t('overview.kpi.todayTotal') }}</div>
				<div class="stat-value">{{ data?.kpi.today_total ?? 0 }}</div>
				<div class="stat-foot"><span class="muted">{{ t('common.unit.item') }}</span></div>
			</div>

			<div class="stat-card">
				<div class="stat-label">{{ t('overview.kpi.todayError') }}</div>
				<div class="stat-value level-error">{{ data?.kpi.today_error ?? 0 }}</div>
				<div class="stat-foot"><span class="muted">{{ t('common.unit.item') }}</span></div>
			</div>

			<div class="stat-card">
				<div class="stat-label">{{ t('overview.kpi.todayWarn') }}</div>
				<div class="stat-value level-warn">{{ data?.kpi.today_warn ?? 0 }}</div>
				<div class="stat-foot"><span class="muted">{{ t('common.unit.item') }}</span></div>
			</div>

			<div class="stat-card">
				<div class="stat-label">{{ t('overview.kpi.todaySent') }}</div>
				<div class="stat-value">{{ data?.kpi.today_sent_notification ?? 0 }}</div>
				<div class="stat-foot"><span class="muted">{{ t('common.unit.item') }}</span></div>
			</div>

			<div class="stat-card">
				<div class="stat-label">{{ t('overview.kpi.projectCount') }}</div>
				<div class="stat-value">{{ data?.kpi.project_count ?? 0 }}</div>
				<div class="stat-foot"><span class="muted">{{ t('common.unit.count') }}</span></div>
			</div>

			<div class="stat-card">
				<div class="stat-label">{{ t('overview.kpi.monitoredFiles') }}</div>
				<div class="stat-value">{{ data?.kpi.monitored_files ?? 0 }}</div>
				<div class="stat-foot"><span class="muted">{{ t('common.unit.count') }}</span></div>
			</div>
		</div>

		<!-- Health + trend -->
		<div class="grid-main">
			<div class="panel">
				<div class="panel-head">
					<span class="panel-title">{{ t('overview.health.panelTitle') }}</span>
				</div>
				<div class="panel-body">
					<!-- Collector process status on top: it's the prerequisite for "being able to receive logs", so it should be seen first before other metrics -->
					<div class="collector-card" :class="collectorCardClass">
						<span class="collector-pulse" />
						<div class="collector-text">
							<div class="collector-title">{{ t('overview.health.collectorTitle') }}</div>
							<div class="collector-sub">{{ collectorTitleText }}</div>
						</div>
						<span class="collector-badge">{{ collectorBadgeText }}</span>
					</div>

					<div class="divider" />

					<div class="ring-row">
						<!-- Disk: hover to show capacity details and ClickHouse usage -->
						<el-tooltip placement="top" effect="dark">
							<template #content>
								<div style="display: flex; justify-content: space-between; gap: 20px; line-height: 1.9">
									<span>{{ t('overview.health.diskTotal') }}</span>
									<span>{{ formatBytes(data?.health.host_disk_total ?? 0) }}</span>
								</div>
								<div style="display: flex; justify-content: space-between; gap: 20px; line-height: 1.9">
									<span>{{ t('overview.health.diskFree') }}</span>
									<span>{{ formatBytes(data?.health.host_disk_free ?? 0) }}</span>
								</div>
								<div style="display: flex; justify-content: space-between; gap: 20px; line-height: 1.9">
									<span>{{ t('overview.health.chUsed') }}</span>
									<span>{{ formatBytes(data?.health.ch_total_bytes ?? 0) }}</span>
								</div>
							</template>
							<div class="ring-item">
								<el-progress
									type="circle"
									:width="102"
									:stroke-width="9"
									:percentage="diskPercent"
									:color="diskColor"
								/>
								<div class="ring-label">
									{{ t('overview.health.diskLabel', { path: data?.health.host_disk_path ?? '-' }) }}
								</div>
							</div>
						</el-tooltip>

						<el-tooltip placement="top" effect="dark">
							<template #content>
								<div style="display: flex; justify-content: space-between; gap: 20px; line-height: 1.9">
									<span>{{ t('overview.health.cpuCores') }}</span>
									<span>{{ data?.health.cpu_cores ?? 0 }}</span>
								</div>
								<div style="display: flex; justify-content: space-between; gap: 20px; line-height: 1.9">
									<span>{{ t('overview.health.cpuLoad') }}</span>
									<span>{{ cpuPercent }}%</span>
								</div>
							</template>
							<div class="ring-item">
								<el-progress
									type="circle"
									:width="102"
									:stroke-width="9"
									:percentage="cpuPercent"
									:color="cpuColor"
								/>
								<div class="ring-label">{{ t('overview.health.cpuLabel') }}</div>
							</div>
						</el-tooltip>

						<el-tooltip placement="top" effect="dark">
							<template #content>
								<div style="display: flex; justify-content: space-between; gap: 20px; line-height: 1.9">
									<span>{{ t('overview.health.memUsed') }}</span>
									<span>{{ formatBytes(data?.health.memory_used ?? 0) }}</span>
								</div>
								<div style="display: flex; justify-content: space-between; gap: 20px; line-height: 1.9">
									<span>{{ t('overview.health.memTotal') }}</span>
									<span>{{ formatBytes(data?.health.memory_total ?? 0) }}</span>
								</div>
							</template>
							<div class="ring-item">
								<el-progress
									type="circle"
									:width="102"
									:stroke-width="9"
									:percentage="memPercent"
									:color="memColor"
								/>
								<div class="ring-label">{{ t('overview.health.memLabel') }}</div>
							</div>
						</el-tooltip>
					</div>
				</div>
			</div>

			<div class="panel">
				<div class="panel-head">
					<span class="panel-title">{{ t('overview.trend.title') }}</span>
					<span class="panel-sub">{{ t('overview.trend.subtitle') }}</span>
				</div>
				<div class="panel-body chart-body">
					<div ref="chartEl" class="chart" />
					<div v-if="trendEmpty" class="chart-empty">{{ t('overview.trend.empty') }}</div>
				</div>
			</div>
		</div>

		<!-- Latest errors + recent pushes -->
		<div class="grid-lists">
			<div class="panel">
				<div class="panel-head">
					<span class="panel-title">{{ t('overview.latestErrors.title') }}</span>
					<el-button link type="primary" @click="goErrorList">
						{{ t('overview.latestErrors.more') }}
					</el-button>
				</div>
				<div class="panel-body list-body">
					<div v-if="!data?.latest_errors.length" class="empty">
						{{ t('overview.latestErrors.empty') }}
					</div>
					<div
						v-for="row in data?.latest_errors ?? []"
						:key="row.id"
						class="error-row"
					>
						<!-- Three columns: project name / content preview / time. grid aligns column widths across rows -->
						<span class="error-project" :title="row.project_name">{{ row.project_name }}</span>
						<span class="error-text" :title="row.preview">{{ row.preview }}</span>
						<span class="error-time">{{ row.timestamp.replace('T', ' ').slice(5, 19) }}</span>
					</div>
				</div>
			</div>

			<div class="panel">
				<div class="panel-head">
					<span class="panel-title">{{ t('overview.latestNotifications.title') }}</span>
				</div>
				<div class="panel-body list-body">
					<div v-if="!data?.latest_notifications.length" class="empty">
						{{ t('overview.latestNotifications.empty') }}
					</div>
					<div
						v-for="row in data?.latest_notifications ?? []"
						:key="row.id"
						class="list-row"
					>
						<div class="row-main">
							<span class="row-text">{{ row.title || '—' }}</span>
							<el-tag
								size="small"
								:type="row.status === 'sent' ? 'success' : 'danger'"
								effect="light"
							>
								{{
									row.status === 'sent'
										? t('overview.latestNotifications.statusSent')
										: t('overview.latestNotifications.statusFailed')
								}}
							</el-tag>
						</div>
						<span class="row-time">{{ row.created_at.replace('T', ' ').slice(5, 19) }}</span>
					</div>
				</div>
			</div>
		</div>
	</div>
</template>

<style scoped lang="scss">
.overview {
	display: flex;
	flex-direction: column;
	gap: 16px;
	min-height: 100%;
}

.page-head {
	display: flex;
	align-items: baseline;
	justify-content: space-between;
	flex-wrap: wrap;
	gap: 8px;
}

.page-title {
	font-size: 19px;
	font-weight: 650;
	letter-spacing: 0.2px;
	color: var(--text-strong);
}

.page-meta {
	display: flex;
	align-items: center;
	gap: 8px;
	font-size: 12px;
	color: var(--text-muted);

	.dot {
		width: 3px;
		height: 3px;
		border-radius: 50%;
		background: var(--text-faint);
	}
}

/* ---------- KPI ---------- */
.kpi-row {
	display: grid;
	grid-template-columns: repeat(6, minmax(0, 1fr));
	gap: 12px;
}

.stat-card {
	padding: 14px 16px;
	background: var(--bg-card);
	border: 1px solid var(--line-card);
	border-radius: var(--radius-card);
	box-shadow: var(--shadow-card);
}

.stat-label {
	font-size: 12px;
	color: var(--text-muted);
}

.stat-value {
	margin-top: 6px;
	font-size: 26px;
	font-weight: 650;
	line-height: 1.2;
	font-variant-numeric: tabular-nums;
	color: var(--text-strong);

	/* error red / warn orange: consistent with the industry colors for log levels */
	&.level-error {
		color: #e5484d;
	}

	&.level-warn {
		color: #f5a524;
	}
}

.stat-foot {
	display: flex;
	align-items: center;
	gap: 8px;
	margin-top: 6px;
	min-height: 18px;
	font-size: 12px;
}

.muted {
	color: var(--text-muted);
}

/* ---------- Panels ---------- */
.grid-main {
	display: grid;
	grid-template-columns: minmax(0, 2fr) minmax(0, 3fr);
	gap: 16px;
}

.grid-lists {
	display: grid;
	grid-template-columns: repeat(2, minmax(0, 1fr));
	gap: 16px;
}

.panel {
	display: flex;
	flex-direction: column;
	min-width: 0;
	background: var(--bg-card);
	border: 1px solid var(--line-card);
	border-radius: var(--radius-card);
	box-shadow: var(--shadow-card);
	overflow: hidden;
}

.panel-head {
	display: flex;
	align-items: center;
	justify-content: space-between;
	gap: 12px;
	padding: 14px 18px;
	border-bottom: 1px solid var(--line-soft);
}

.panel-title {
	font-size: 15px;
	font-weight: 650;
	color: var(--text-strong);
}

.panel-sub {
	font-size: 12px;
	color: var(--text-muted);
}

.panel-body {
	flex: 1;
	padding: 16px 18px;
	min-height: 0;
}

/* ---------- Health ---------- */
/* Collector status bar: the background is tinted by status, breathing pulse while running, pulse extinguished when stopped */
.collector-card {
	display: flex;
	align-items: center;
	gap: 12px;
	padding: 12px 14px;
	border: 1px solid transparent;
	border-radius: var(--radius-lg);

	&.ok {
		border-color: rgba(15, 157, 88, 0.22);
		background: linear-gradient(135deg, rgba(15, 157, 88, 0.09), rgba(15, 157, 88, 0.02));
	}

	&.bad {
		border-color: rgba(229, 72, 77, 0.22);
		background: linear-gradient(135deg, rgba(229, 72, 77, 0.09), rgba(229, 72, 77, 0.02));
	}

	&.init {
		border-color: rgba(230, 153, 23, 0.24);
		background: linear-gradient(135deg, rgba(230, 153, 23, 0.1), rgba(230, 153, 23, 0.02));
	}

	/* Medium latency: yellow */
	&.slow {
		border-color: rgba(217, 155, 0, 0.26);
		background: linear-gradient(135deg, rgba(245, 165, 36, 0.12), rgba(245, 165, 36, 0.02));
	}

	/* Poor latency: orange */
	&.stalled {
		border-color: rgba(230, 103, 23, 0.28);
		background: linear-gradient(135deg, rgba(230, 103, 23, 0.12), rgba(230, 103, 23, 0.02));
	}
}

/* Status dot. While running, an extra outward-expanding halo ring is added; static when idle */
.collector-pulse {
	position: relative;
	flex-shrink: 0;
	width: 10px;
	height: 10px;
	border-radius: 50%;

	.collector-card.ok & {
		background: #0f9d58;
	}

	.collector-card.bad & {
		background: #e5484d;
		box-shadow: 0 0 0 3px rgba(229, 72, 77, 0.16);
	}

	.collector-card.init & {
		background: #e69917;
		box-shadow: 0 0 0 3px rgba(230, 153, 23, 0.16);
	}

	.collector-card.slow & {
		background: #d99b00;
		box-shadow: 0 0 0 3px rgba(217, 155, 0, 0.18);
	}

	.collector-card.stalled & {
		background: #e66717;
		box-shadow: 0 0 0 3px rgba(230, 103, 23, 0.18);
	}

	.collector-card.ok &::after {
		content: '';
		position: absolute;
		inset: 0;
		border-radius: 50%;
		background: inherit;
		animation: pulse-ring 2s ease-out infinite;
	}

	/* Initializing: also has the expanding halo, but faster, hinting "working" */
	.collector-card.init &::after {
		content: '';
		position: absolute;
		inset: 0;
		border-radius: 50%;
		background: inherit;
		animation: pulse-ring 1.2s ease-out infinite;
	}

	/* Medium latency: still has the halo but slower, meaning "still moving, just not timely enough" */
	.collector-card.slow &::after {
		content: '';
		position: absolute;
		inset: 0;
		border-radius: 50%;
		background: inherit;
		animation: pulse-ring 3s ease-out infinite;
	}

	/* Poor latency: static dot, no breathing, to avoid confusion with "normal" */
}

@keyframes pulse-ring {
	0% {
		transform: scale(1);
		opacity: 0.55;
	}
	70%,
	100% {
		transform: scale(2.4);
		opacity: 0;
	}
}

/* The pulse is a looped animation; users sensitive to vestibular motion may be uncomfortable, honor the system setting to turn it off */
@media (prefers-reduced-motion: reduce) {
	.collector-card.ok .collector-pulse::after,
	.collector-card.init .collector-pulse::after,
	.collector-card.slow .collector-pulse::after {
		animation: none;
	}
}

.collector-text {
	flex: 1;
	min-width: 0;
}

.collector-title {
	font-size: 13px;
	font-weight: 600;
	color: var(--text-strong);
}

.collector-sub {
	margin-top: 2px;
	font-size: 12px;
	color: var(--text-muted);
}

.collector-badge {
	flex-shrink: 0;
	padding: 3px 10px;
	border-radius: var(--radius-pill);
	font-size: 12px;
	font-weight: 650;

	.collector-card.ok & {
		color: #0f9d58;
		background: rgba(15, 157, 88, 0.14);
	}

	.collector-card.bad & {
		color: #e5484d;
		background: rgba(229, 72, 77, 0.14);
	}

	.collector-card.init & {
		color: #b97308;
		background: rgba(230, 153, 23, 0.16);
	}

	.collector-card.slow & {
		color: #a87400;
		background: rgba(245, 165, 36, 0.18);
	}

	.collector-card.stalled & {
		color: #b84a0b;
		background: rgba(230, 103, 23, 0.16);
	}
}

.divider {
	height: 1px;
	margin: 14px 0;
	background: var(--line-soft);
}

/* Three rings in a row; the percentage is drawn centered by el-progress, details go in the tooltip */
.ring-row {
	display: flex;
	align-items: flex-start;
	justify-content: space-between;
	gap: 12px;
}

.ring-item {
	display: flex;
	flex-direction: column;
	align-items: center;
	gap: 8px;
	cursor: default;
}

.ring-label {
	font-size: 12px;
	font-weight: 600;
	line-height: 1.4;
	text-align: center;
	color: var(--text-body);
}

/* ---------- Trend chart ---------- */
.chart-body {
	position: relative;
	min-height: 260px;
}

.chart {
	width: 100%;
	height: 260px;
}

.chart-empty {
	position: absolute;
	inset: 0;
	display: flex;
	align-items: center;
	justify-content: center;
	font-size: 13px;
	color: var(--text-muted);
}

/* ---------- Lists ---------- */
.list-body {
	display: flex;
	flex-direction: column;
	padding: 6px 0;
}

/* Latest errors: three-column grid, column widths aligned across rows */
.error-row {
	display: grid;
	grid-template-columns: minmax(60px, 96px) minmax(0, 1fr) auto;
	align-items: center;
	gap: 10px;
	padding: 9px 18px;
	font-size: 13px;
	transition: background 0.15s ease;

	&:hover {
		background: var(--fill-subtle);
	}
}

.error-project {
	overflow: hidden;
	text-overflow: ellipsis;
	white-space: nowrap;
	font-weight: 600;
	color: var(--text-strong);
}

.error-text {
	overflow: hidden;
	text-overflow: ellipsis;
	white-space: nowrap;
	color: var(--text-body);
}

.error-time {
	font-size: 12px;
	font-variant-numeric: tabular-nums;
	color: var(--text-muted);
}

.list-row {
	display: flex;
	align-items: center;
	justify-content: space-between;
	gap: 12px;
	padding: 9px 18px;
	font-size: 13px;
	transition: background 0.15s ease;

	&:hover {
		background: var(--fill-subtle);
	}
}

.row-main {
	display: flex;
	align-items: center;
	gap: 10px;
	min-width: 0;
}

.row-text {
	overflow: hidden;
	text-overflow: ellipsis;
	white-space: nowrap;
	color: var(--text-body);
}

.row-time {
	flex-shrink: 0;
	font-size: 12px;
	font-variant-numeric: tabular-nums;
	color: var(--text-muted);
}

.empty {
	padding: 24px 18px;
	text-align: center;
	font-size: 13px;
	color: var(--text-muted);
}

/* ---------- Responsive ---------- */
@media (max-width: 1400px) {
	.kpi-row {
		grid-template-columns: repeat(3, minmax(0, 1fr));
	}
}

@media (max-width: 1100px) {
	.grid-main,
	.grid-lists {
		grid-template-columns: minmax(0, 1fr);
	}
}
</style>
