<template>
	<el-dialog
		v-model="visible"
		width="1080px"
		top="4vh"
		destroy-on-close
		:show-close="false"
		class="integrated-dialog"
		:close-on-click-modal="false"
		:close-on-press-escape="true"
	>
		<template #header>
			<div class="iv-header">
				<div class="iv-avatar">整</div>
				<div class="iv-heading">
					<div class="iv-title-row">
						<h3 class="iv-title">{{ t('log.integrated.title') }}</h3>
						<span class="iv-pill">{{ t('log.integrated.total', { total: data.total }) }}</span>
					</div>
					<p v-if="data.truncated" class="iv-subtitle-warn">
						{{ t('log.integrated.truncated', { max: data.limit }) }}
					</p>
				</div>
				<button class="iv-close" type="button" :title="t('common.close')" @click="visible = false">
					<el-icon><Close /></el-icon>
				</button>
			</div>
		</template>

		<div class="iv-body" v-loading="loading">
			<!-- Left: file list -->
			<aside class="iv-side">
				<div class="side-search">
					<el-input v-model="fileKeyword" :placeholder="t('log.integrated.fileSearch')" clearable size="small">
						<template #suffix>
							<el-tooltip :content="t('log.integrated.clearSelection')" placement="top">
								<button class="side-clear" type="button" @click.stop="clearSelected">
									<svg viewBox="0 0 24 24" width="16" height="16" aria-hidden="true">
										<circle cx="12" cy="12" r="9" fill="none" stroke="currentColor" stroke-width="2" />
										<line x1="6" y1="18" x2="18" y2="6" stroke="currentColor" stroke-width="2" stroke-linecap="round" />
									</svg>
								</button>
							</el-tooltip>
						</template>
					</el-input>
					<div v-if="fileQuery.trim()" class="side-search-tools">
						<el-checkbox
							v-model="allChecked"
							:indeterminate="someChecked && !allChecked"
							@change="toggleAll"
						>
							{{ t('log.integrated.selectAll') }}
						</el-checkbox>
					</div>
				</div>

				<div class="side-hint">{{ t('log.integrated.allFiles') }}</div>

				<ul class="file-list">
					<li
						v-for="f in filteredFiles"
						:key="f"
						class="file-item"
						:class="{ active: isSelected(f) }"
						@click="toggleFile(f)"
					>
						<el-icon v-if="isSelected(f)" class="file-check"><Check /></el-icon>
						<span class="file-name" v-html="highlight(f)" />
					</li>
					<li v-if="!filteredFiles.length" class="file-empty">{{ t('log.integrated.noFiles') }}</li>
				</ul>
			</aside>

			<!-- Right: toolbar + timeline -->
			<section class="iv-main">
				<div class="main-toolbar">
					<el-input
						v-model="searchText"
						:placeholder="t('log.integrated.contentSearch')"
						size="small"
						class="content-input"
						clearable
						@keyup.enter="gotoMatch(1)"
					>
						<template #suffix>
							<span v-if="query" class="match-count">{{ matchLabel }}</span>
						</template>
					</el-input>

					<el-tooltip :content="t('log.integrated.caseSensitive')" placement="top">
						<button class="tool-toggle" :class="{ on: caseSensitive }" type="button" @click="toggleCase">Cc</button>
					</el-tooltip>
					<el-tooltip :content="t('log.integrated.regex')" placement="top">
						<button class="tool-toggle" :class="{ on: useRegex }" type="button" @click="toggleRegex">.*</button>
					</el-tooltip>

					<el-tooltip :content="t('log.integrated.prevMatch')" placement="top">
						<button class="tool-arrow" type="button" :disabled="!matchCount" @click="gotoMatch(-1)">
							<el-icon><ArrowUp /></el-icon>
						</button>
					</el-tooltip>
					<el-tooltip :content="t('log.integrated.nextMatch')" placement="top">
						<button class="tool-arrow" type="button" :disabled="!matchCount" @click="gotoMatch(1)">
							<el-icon><ArrowDown /></el-icon>
						</button>
					</el-tooltip>

					<el-checkbox v-model="showFilename" class="tool-filename">
						{{ t('log.integrated.showFilename') }}
					</el-checkbox>

					<span class="tool-limit">
						<span class="tool-limit-label">{{ t('log.integrated.limit') }}</span>
						<el-input-number
							v-model="limitValue"
							:min="100"
							:max="50000"
							:step="1000"
							size="small"
							controls-position="right"
							class="limit-input"
							@change="onLimitChange"
						/>
					</span>
				</div>

				<div ref="timelineRef" class="timeline" @scroll="onScroll">
					<div v-if="!renderedRows.length && !loading" class="iv-empty">{{ t('log.integrated.empty') }}</div>
					<div
						v-for="row in renderedRows"
						:key="row.id"
						class="tl-row"
						:class="{ current: row.index === currentRowIndex }"
						:data-row="row.index"
					>
						<div class="tl-content">
							<span v-if="showFilename && row.filename" class="tl-file">{{ row.filename }}</span>
							<span class="tl-text" v-html="row.html" />
						</div>
						<div class="tl-axis">
							<span class="tl-dot" />
							<span class="tl-time">
								<span class="tl-date">{{ row.date }}</span>
								<span class="tl-clock">{{ row.clock }}</span>
							</span>
						</div>
					</div>
				</div>
			</section>
		</div>
	</el-dialog>
</template>

<script setup lang="ts">
// Copyright 2026 Myyurie (https://github.com/Myyurie)
import { computed, nextTick, reactive, ref, watch } from 'vue'
import { useI18n } from 'vue-i18n'
import '@/styles/set.scss'
import { getIntegratedLogs, type IntegratedLogs, type LogRecordItem } from '@/api/logRecord'

const props = defineProps<{
	modelValue: boolean
	/** Current list filters, forwarded to the integrated query */
	filters: {
		project_id?: string
		level?: string
		start_time?: string
		end_time?: string
		filename?: string
		content?: string
		content_regex?: boolean
	}
}>()

const emit = defineEmits<{
	(e: 'update:modelValue', value: boolean): void
}>()

const { t } = useI18n()

const visible = computed({
	get: () => props.modelValue,
	set: v => emit('update:modelValue', v)
})

const loading = ref(false)
const data = reactive<IntegratedLogs>({ total: 0, truncated: false, limit: 5000, files: [], items: [] })
// User-adjustable result cap (page-size / row limit), default 5000
const limitValue = ref(5000)

// ---- file selection ----
const fileKeyword = ref('')
const fileQuery = ref('')
let fileTimer: ReturnType<typeof setTimeout> | null = null
watch(fileKeyword, v => {
	if (fileTimer) clearTimeout(fileTimer)
	fileTimer = setTimeout(() => { fileQuery.value = v }, 150)
})
const selected = ref<Set<string>>(new Set())

const filteredFiles = computed(() => {
	const kw = fileQuery.value.trim().toLowerCase()
	if (!kw) return data.files
	return data.files.filter(f => f.toLowerCase().includes(kw))
})
const allChecked = computed({
	get: () => filteredFiles.value.length > 0 && filteredFiles.value.every(f => selected.value.has(f)),
	set: () => {}
})
const someChecked = computed(() => filteredFiles.value.some(f => selected.value.has(f)))

function isSelected(f: string): boolean {
	return selected.value.has(f)
}
function toggleFile(f: string) {
	const next = new Set(selected.value)
	next.has(f) ? next.delete(f) : next.add(f)
	selected.value = next
}
function toggleAll(v: boolean | string | number) {
	const next = new Set(selected.value)
	if (v) filteredFiles.value.forEach(f => next.add(f))
	else filteredFiles.value.forEach(f => next.delete(f))
	selected.value = next
}
function clearSelected() {
	selected.value = new Set()
}

// ---- content search / match navigation ----
const searchText = ref('')
// Debounced query actually used for matching: avoids recomputing on every keystroke
const query = ref('')
let debounceTimer: ReturnType<typeof setTimeout> | null = null
watch(searchText, v => {
	if (debounceTimer) clearTimeout(debounceTimer)
	debounceTimer = setTimeout(() => {
		query.value = v
		currentMatch.value = 0
	}, 180)
})

const caseSensitive = ref(false)
const useRegex = ref(false)
const showFilename = ref(false)
const currentMatch = ref(0)
const timelineRef = ref<HTMLElement | null>(null)

function toggleCase() {
	caseSensitive.value = !caseSensitive.value
	currentMatch.value = 0
}
function toggleRegex() {
	useRegex.value = !useRegex.value
	currentMatch.value = 0
}

function escapeRegex(s: string): string {
	return s.replace(/[.*+?^${}()|[\]\\]/g, '\\$&')
}

const regexError = ref(false)
const matcher = computed<RegExp | null>(() => {
	const q = query.value
	if (!q) {
		regexError.value = false
		return null
	}
	try {
		const flags = caseSensitive.value ? 'g' : 'gi'
		const re = new RegExp(useRegex.value ? q : escapeRegex(q), flags)
		regexError.value = false
		return re
	} catch {
		regexError.value = true
		return null
	}
})

// ---- filtering by selected files (identity-stable list of source items) ----
const visibleItems = computed(() => {
	const sel = selected.value
	if (!sel.size) return data.items
	return data.items.filter(it => it.filename && sel.has(it.filename))
})

// renderedRows depends ONLY on (matcher, visibleItems) — NOT on currentMatch or showFilename.
// Toggling filename display or navigating matches never recomputes the heavy per-row v-html.
const renderedRows = computed(() => {
	const re = matcher.value
	const rows: { index: number; id: string; filename: string | null; html: string; date: string; clock: string; rowMatches: number }[] = []
	visibleItems.value.forEach((it, index) => {
		let html: string
		let rowMatches = 0
		if (re) {
			const rx = new RegExp(re.source, re.flags)
			let n = 0
			html = esc(it.content).replace(rx, m => {
				n++
				return `<mark class="m">${m}</mark>`
			})
			rowMatches = n
		} else {
			html = esc(it.content)
		}
		rows.push({
			index,
			id: it.id,
			filename: it.filename,
			html,
			date: dateOf(it.timestamp),
			clock: clockOf(it.timestamp),
			rowMatches
		})
	})
	return rows
})

// Flat match index: cumulative per-row counts, so navigating is O(1) lookup
const rowPrefix = computed(() => {
	const prefix: number[] = []
	let sum = 0
	for (const r of renderedRows.value) {
		prefix.push(sum)
		sum += r.rowMatches
	}
	return prefix
})
const matchCount = computed(() => {
	const rows = renderedRows.value
	if (!rows.length) return 0
	const last = rows.length - 1
	return rowPrefix.value[last] + rows[last].rowMatches
})

// Row index that holds the active match
const currentRowIndex = computed(() => {
	if (!matchCount.value) return -1
	const target = currentMatch.value
	const prefix = rowPrefix.value
	const rows = renderedRows.value
	// binary search for the row whose [prefix, prefix+rowMatches) contains target
	let lo = 0
	let hi = rows.length - 1
	while (lo < hi) {
		const mid = (lo + hi + 1) >> 1
		if (prefix[mid] <= target) lo = mid
		else hi = mid - 1
	}
	return lo
})

const matchLabel = computed(() =>
	regexError.value
		? t('log.integrated.noMatch')
		: matchCount.value
			? t('log.integrated.matches', { current: currentMatch.value + 1, total: matchCount.value })
			: t('log.integrated.noMatch')
)

function gotoMatch(dir: number) {
	const total = matchCount.value
	if (!total) return
	currentMatch.value = (currentMatch.value + dir + total) % total
	scrollToCurrent()
}

// Scroll the active row into view (instant, not smooth: smooth on a long list lags)
let lastHitEl: HTMLElement | null = null
function scrollToCurrent() {
	nextTick(() => {
		const root = timelineRef.value
		if (!root) return
		// Remove only the previously-active hit (avoid scanning the whole list)
		lastHitEl?.classList.remove('hit')
		lastHitEl = null
		const rowEl = root.querySelector<HTMLElement>(`[data-row="${currentRowIndex.value}"]`)
		if (!rowEl) return
		rowEl.scrollIntoView({ block: 'center' })
		// Mark the exact hit inside this row (only touch this row's DOM)
		const inRow = currentMatch.value - rowPrefix.value[currentRowIndex.value]
		const marks = rowEl.querySelectorAll<HTMLElement>('mark.m')
		const target = marks[inRow]
		if (target) {
			target.classList.add('hit')
			lastHitEl = target
		}
	})
}

function onScroll() {
	/* reserved for future virtual scrolling */
}

// When a new query produces matches (and currentMatch was reset to 0), snap to the first hit
watch([query, matchCount], () => {
	if (query.value && matchCount.value > 0) scrollToCurrent()
}, { flush: 'post' })

function esc(s: string): string {
	return s
		.replace(/&/g, '&amp;')
		.replace(/</g, '&lt;')
		.replace(/>/g, '&gt;')
		.replace(/"/g, '&quot;')
}

// File-name search highlight — only depends on (query matcher, file name)
function highlight(text: string): string {
	const re = matcher.value
	if (!re) return esc(text)
	const rx = new RegExp(re.source, re.flags)
	return esc(text).replace(rx, m => `<mark>${m}</mark>`)
}

function pad(n: number): string {
	return String(n).padStart(2, '0')
}
function dateOf(ts: string): string {
	const d = new Date(ts)
	return `${d.getFullYear()}-${pad(d.getMonth() + 1)}-${pad(d.getDate())}`
}
function clockOf(ts: string): string {
	const d = new Date(ts)
	return `${pad(d.getHours())}:${pad(d.getMinutes())}:${pad(d.getSeconds())}`
}

async function fetchData() {
	loading.value = true
	try {
		const res = await getIntegratedLogs({ ...props.filters, limit: limitValue.value })
		Object.assign(data, {
			total: res.data.total ?? 0,
			truncated: res.data.truncated ?? false,
			limit: res.data.limit ?? limitValue.value,
			files: res.data.files ?? [],
			items: res.data.items ?? []
		})
	} catch {
		// Error toasts are shown centrally by the request interceptor
	} finally {
		loading.value = false
	}
}

// Re-query when the user changes the result cap
function onLimitChange() {
	currentMatch.value = 0
	fetchData()
}

// Load on every open; reset transient state
watch(
	() => props.modelValue,
	open => {
		if (!open) return
		selected.value = new Set()
		fileKeyword.value = ''
		searchText.value = ''
		query.value = ''
		currentMatch.value = 0
		showFilename.value = false
		limitValue.value = 5000
		fetchData()
	}
)
</script>

<style scoped lang="scss">
/* Dialog shell modeled on example-set-dialog */
:deep(.el-dialog__body) {
	padding: 0;
}

.iv-header {
	display: flex;
	align-items: center;
	gap: 14px;
	padding: 18px 24px 14px;
	background:
		radial-gradient(120% 160% at 0% 0%, rgba(61, 140, 255, 0.12), transparent 62%),
		linear-gradient(180deg, var(--bg-card) 0%, var(--bg-header-tint) 100%);
}

.iv-avatar {
	flex-shrink: 0;
	display: flex;
	align-items: center;
	justify-content: center;
	width: 42px;
	height: 42px;
	border-radius: var(--radius-xl);
	font-size: 18px;
	font-weight: 600;
	color: #fff;
	background: var(--grad-avatar);
	box-shadow: var(--primary-glow);
}

.iv-heading {
	flex: 1;
	min-width: 0;
}

.iv-title-row {
	display: flex;
	align-items: center;
	gap: 10px;
}

.iv-title {
	margin: 0;
	font-size: 17px;
	font-weight: 650;
	color: var(--text-strong);
}

.iv-pill {
	padding: 2px 9px;
	border-radius: var(--radius-pill);
	font-size: 11px;
	font-weight: 600;
	color: var(--primary-deep);
	background: var(--primary-light);
	border: 1px solid var(--primary-border);
}

.iv-subtitle-warn {
	margin: 4px 0 0;
	font-size: 12px;
	color: var(--el-color-warning);
}

.iv-close {
	flex-shrink: 0;
	display: flex;
	align-items: center;
	justify-content: center;
	width: 30px;
	height: 30px;
	border: none;
	border-radius: var(--radius-md);
	background: var(--bg-elevated);
	color: var(--text-faint);
	cursor: pointer;

	&:hover {
		background: var(--primary-light);
		color: var(--primary-color);
	}
}

/* Two-column body */
.iv-body {
	display: flex;
	height: 72vh;
	border-top: 1px solid var(--line-soft);
}

/* ---- Left file panel ---- */
.iv-side {
	flex: 0 0 240px;
	display: flex;
	flex-direction: column;
	border-right: 1px solid var(--line-soft);
	background: var(--fill-subtle);
	overflow: hidden;
}

.side-search {
	padding: 12px 12px 8px;
}

.side-search-tools {
	display: flex;
	align-items: center;
	margin-top: 6px;
	min-height: 24px;
}

.side-clear {
	display: inline-flex;
	align-items: center;
	justify-content: center;
	width: 20px;
	height: 20px;
	border: none;
	border-radius: var(--radius-sm);
	background: transparent;
	color: var(--text-faint);
	cursor: pointer;

	&:hover {
		color: var(--danger-color, #f56c6c);
	}
}

.side-hint {
	padding: 0 14px 8px;
	font-size: 11.5px;
	color: var(--text-faint);
}

.file-list {
	flex: 1;
	margin: 0;
	padding: 4px 8px 12px;
	list-style: none;
	overflow: auto;
}

.file-item {
	display: flex;
	align-items: center;
	gap: 6px;
	padding: 7px 10px;
	margin-bottom: 2px;
	border-radius: var(--radius-md);
	font-size: 12.5px;
	color: var(--text-body);
	cursor: pointer;
	/* Tab-like: rounded on the right so it hugs the right edge */
	border-radius: 0 var(--radius-md) var(--radius-md) 0;
	margin-left: -8px;
	padding-left: 18px;
	transition:
		background 0.18s ease,
		color 0.18s ease,
		box-shadow 0.18s ease,
		transform 0.18s ease;

	&:hover {
		background: var(--bg-card);
		transform: translateX(2px);
	}

	&.active {
		background: var(--primary-light);
		color: var(--primary-deep);
		font-weight: 600;
		box-shadow: inset 3px 0 0 var(--primary-color);
	}
}

.file-check {
	flex-shrink: 0;
	font-size: 13px;
	color: var(--primary-color);
}

.file-name {
	overflow: hidden;
	text-overflow: ellipsis;
	white-space: nowrap;

	:deep(mark) {
		background: #e7e9ee;
		color: inherit;
		border-radius: 2px;
	}
}

.file-empty {
	padding: 12px;
	font-size: 12px;
	color: var(--text-faint);
	text-align: center;
}

/* ---- Right main panel ---- */
.iv-main {
	flex: 1;
	display: flex;
	flex-direction: column;
	min-width: 0;
}

.main-toolbar {
	display: flex;
	align-items: center;
	gap: 8px;
	padding: 10px 14px;
	border-bottom: 1px solid var(--line-soft);
	flex-wrap: wrap;
}

.content-input {
	flex: 1;
	min-width: 200px;
}

.match-count {
	font-size: 11.5px;
	color: var(--text-faint);
	white-space: nowrap;
}

.tool-toggle {
	height: 28px;
	min-width: 34px;
	padding: 0 8px;
	border: 1px solid var(--line-field);
	border-radius: var(--radius-md);
	background: var(--bg-card);
	color: var(--text-muted);
	font-size: 12.5px;
	font-weight: 600;
	cursor: pointer;
	transition:
		background 0.15s ease,
		color 0.15s ease,
		box-shadow 0.15s ease,
		transform 0.08s ease;

	&:active {
		transform: translateY(1px) scale(0.97);
	}

	&.on {
		background: var(--primary-light);
		color: var(--primary-color);
		border-color: var(--primary-border);
		box-shadow: inset 0 2px 3px rgba(61, 140, 255, 0.18);
	}
}

.tool-arrow {
	display: inline-flex;
	align-items: center;
	justify-content: center;
	width: 28px;
	height: 28px;
	border: 1px solid var(--line-field);
	border-radius: var(--radius-md);
	background: var(--bg-card);
	color: var(--text-muted);
	cursor: pointer;

	&:hover:not(:disabled) {
		color: var(--primary-color);
		border-color: var(--line-hover);
	}

	&:disabled {
		opacity: 0.45;
		cursor: not-allowed;
	}
}

.tool-filename {
	/* let the limit control take the right edge */
	margin-left: auto;
}

.tool-limit {
	display: inline-flex;
	align-items: center;
	gap: 6px;
}

.tool-limit-label {
	font-size: 12.5px;
	color: var(--text-muted);
	white-space: nowrap;
}

.limit-input {
	width: 118px;
}

/* ---- Timeline ---- */
.timeline {
	flex: 1;
	overflow: auto;
	padding: 8px 18px 24px 16px;
}

.iv-empty {
	padding: 48px;
	text-align: center;
	color: var(--text-faint);
}

.tl-row {
	display: flex;
	align-items: flex-start;
	gap: 0;
	/* Skip layout/paint for off-screen rows: only ~visible rows are actually rendered,
	   so toggling filename / navigating matches stays cheap even at 2000 rows. */
	content-visibility: auto;
	contain-intrinsic-size: 0 48px;
}

.tl-content {
	flex: 1;
	min-width: 0;
	padding: 8px 14px 8px 0;
	font-family: Consolas, Monaco, 'Courier New', monospace;
	font-size: 12.5px;
	line-height: 1.6;
	color: var(--text-body);
	white-space: pre-wrap;
	word-break: break-all;
	border-bottom: 1px dashed var(--line-soft);
}

.tl-file {
	display: inline-block;
	margin-right: 8px;
	padding: 0 6px;
	border-radius: var(--radius-sm);
	background: var(--fill-subtle);
	color: var(--text-faint);
	font-size: 11.5px;
	font-weight: 600;
}

:deep(.iv-file-inline) {
	margin-right: 8px;
	padding: 0 6px;
	border-radius: var(--radius-sm);
	background: var(--fill-subtle);
	color: var(--text-faint);
	font-size: 11.5px;
	font-weight: 600;
}

.tl-text :deep(mark.m) {
	background: #e7e9ee;
	color: inherit;
	border-radius: 2px;
}

/* The single active hit stands out in solid warning color */
:deep(mark.m.hit) {
	background: var(--el-color-warning, #e6a23c);
	color: #fff;
	border-radius: 2px;
}

/* Current match row: subtle highlight + left accent, no full re-render cost */
.tl-row.current {
	background: linear-gradient(90deg, var(--primary-light, #eaf3ff) 0%, transparent 70%);
}

.tl-row.current .tl-dot {
	box-shadow: 0 0 0 4px var(--primary-color);
}

/* Axis: dashed vertical line + dot + date/time, hugging the right edge */
.tl-axis {
	flex: 0 0 96px;
	position: relative;
	display: flex;
	align-items: flex-start;
	gap: 8px;
	padding: 8px 0 8px 10px;

	/* dashed line running through the whole row */
	&::before {
		content: '';
		position: absolute;
		left: 3px;
		top: 0;
		bottom: 0;
		border-left: 1px dashed var(--line-strong);
	}
}

.tl-dot {
	flex-shrink: 0;
	width: 7px;
	height: 7px;
	margin-top: 6px;
	margin-left: -10px;
	border-radius: 50%;
	background: var(--primary-color);
	box-shadow: 0 0 0 3px var(--primary-light);
	z-index: 1;
}

.tl-time {
	display: flex;
	flex-direction: column;
	font-variant-numeric: tabular-nums;
	line-height: 1.35;
}

.tl-date {
	font-size: 11px;
	color: var(--text-faint);
}

.tl-clock {
	font-size: 12px;
	font-weight: 600;
	color: var(--text-muted);
}
</style>
