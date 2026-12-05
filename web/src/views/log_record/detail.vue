<template>
	<el-dialog
		v-model="visible"
		width="720px"
		top="8vh"
		destroy-on-close
		:show-close="false"
		class="example-set-dialog"
		:close-on-click-modal="true"
		:close-on-press-escape="true"
	>
		<template #header>
			<div class="dlg-header">
				<div class="dlg-avatar">{{ t('log.detail.avatar') }}</div>
				<div class="dlg-heading">
					<div class="dlg-title-row">
						<h3 class="dlg-title">{{ t('log.detail.title') }}</h3>
						<span v-if="record" class="dlg-pill">{{ record.level }}</span>
					</div>
					<p class="dlg-subtitle">{{ record?.filename || '—' }}</p>
				</div>
				<button
					class="dlg-close"
					type="button"
					@click="visible = false"
					:title="t('common.close')"
				>
					<el-icon><Close /></el-icon>
				</button>
			</div>
		</template>

		<div v-loading="loading" class="detail-body">
			<template v-if="record">
				<div class="detail-meta">
					<div class="meta-item">
						<span class="meta-label">{{ t('log.detail.logTime') }}</span>
						<span class="meta-value">{{ fmtTime(record.timestamp) }}</span>
					</div>
					<div class="meta-item">
						<span class="meta-label">{{ t('log.detail.project') }}</span>
						<span class="meta-value">{{ projectName || '—' }}</span>
					</div>
					<div class="meta-item">
						<span class="meta-label">{{ t('log.detail.collectedAt') }}</span>
						<span class="meta-value">{{ fmtTime(record.collected_at) }}</span>
					</div>
					<div class="meta-item">
						<span class="meta-label">{{ t('log.detail.filename') }}</span>
						<span class="meta-value">{{ record.filename || '—' }}</span>
					</div>
					<div class="meta-item">
						<span class="meta-label">{{ t('log.detail.level') }}</span>
						<span class="meta-value">
							<el-tag :type="levelTagType(record.level)" size="small" effect="light">
								{{ record.level }}
							</el-tag>
						</span>
					</div>
				</div>

				<div class="detail-block">
					<div class="block-title">{{ t('log.detail.content') }}</div>
					<pre class="block-content">{{ record.content }}</pre>
				</div>

				<div v-if="record.message" class="detail-block">
					<div class="block-title">{{ t('log.detail.cleanedMessage') }}</div>
					<pre class="block-content">{{ record.message }}</pre>
				</div>

				<div v-if="record.extra" class="detail-block">
					<div class="block-title">{{ t('log.detail.extraFields') }}</div>
					<pre class="block-content">{{ record.extra }}</pre>
				</div>
			</template>
			<div v-else-if="!loading" class="cp-empty">{{ t('log.detail.notFound') }}</div>
		</div>

		<template #footer>
			<div class="dlg-footer">
				<span class="footer-hint">{{ t('log.detail.id', { id: recordId }) }}</span>
				<div class="footer-actions">
					<el-button size="large" @click="visible = false">{{ t('common.close') }}</el-button>
				</div>
			</div>
		</template>
	</el-dialog>
</template>

<script setup lang="ts">
// Copyright 2026 Myyurie (https://github.com/Myyurie)
import { computed, ref, watch } from 'vue'
import { useI18n } from 'vue-i18n'
import '@/styles/set.scss'
import { getLogDetail, type LogRecordItem } from '@/api/logRecord'

// Receives only the id; this component fetches detail data itself, the parent doesn't pass the whole record
const props = defineProps<{
	modelValue: boolean
	recordId: string | null
	/** Owning project name, resolved from project_id by the list page and passed in */
	projectName?: string
}>()

const emit = defineEmits<{
	(e: 'update:modelValue', value: boolean): void
}>()

const visible = computed({
	get: () => props.modelValue,
	set: value => emit('update:modelValue', value)
})

const { t } = useI18n()

const record = ref<LogRecordItem | null>(null)
const loading = ref(false)

async function fetchDetail() {
	if (!props.recordId) {
		record.value = null
		return
	}
	loading.value = true
	record.value = null
	try {
		const res = await getLogDetail(props.recordId)
		record.value = res.data
	} catch {
		// Error toasts are shown centrally by the request interceptor
	} finally {
		loading.value = false
	}
}

// Refetch by the passed-in id on every open; clear the residue after closing
watch(
	() => props.modelValue,
	open => {
		if (open) fetchDetail()
		else record.value = null
	}
)

function fmtTime(value: string | null): string {
	if (!value) return '—'
	return value.replace('T', ' ').slice(0, 19)
}

function levelTagType(level: string): 'info' | 'warning' | 'danger' | 'success' {
	if (level === 'error') return 'danger'
	if (level === 'warn') return 'warning'
	if (level === 'info') return 'success'
	return 'info'
}
</script>

<style scoped lang="scss">
.detail-body {
	min-height: 120px;
}

.detail-meta {
	display: grid;
	grid-template-columns: repeat(2, minmax(0, 1fr));
	gap: 12px 20px;
	margin-bottom: 18px;
}

.meta-item {
	display: flex;
	flex-direction: column;
	gap: 4px;
	min-width: 0;
}

.meta-label {
	font-size: 12px;
	color: var(--text-muted);
}

.meta-value {
	font-size: 13.5px;
	color: var(--text-body);
	word-break: break-all;
}

.detail-block {
	margin-bottom: 16px;

	&:last-child {
		margin-bottom: 0;
	}
}

.block-title {
	margin-bottom: 8px;
	font-size: 13px;
	font-weight: 600;
	color: var(--text-strong);
}

.block-content {
	max-height: 260px;
	margin: 0;
	padding: 12px 14px;
	overflow: auto;
	border: 1px solid var(--line-soft);
	border-radius: var(--radius-md);
	background: var(--fill-subtle);
	font-family: Consolas, Monaco, 'Courier New', monospace;
	font-size: 12.5px;
	line-height: 1.6;
	color: var(--text-body);
	white-space: pre-wrap;
	word-break: break-all;
}

.footer-hint {
	font-size: 12px;
	color: var(--text-muted);
}
</style>
