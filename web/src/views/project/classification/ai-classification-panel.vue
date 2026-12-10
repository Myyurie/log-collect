<template>
	<Teleport to="body">
		<Transition name="ai-drawer-fade">
			<div v-if="visible" class="ai-drawer-mask" @click="onMaskClick" />
		</Transition>

		<Transition name="ai-drawer-slide">
			<div v-if="visible" class="ai-drawer">
				<div class="ai-drawer-head">
					<div class="ai-drawer-title">
						<el-icon class="ai-drawer-icon"><MagicStick /></el-icon>
						<span>{{ t('classification.ai.title') }}</span>
					</div>
					<button
						class="ai-drawer-close"
						type="button"
						:title="t('common.close')"
						@click="close"
					>
						<el-icon><Close /></el-icon>
					</button>
				</div>

				<p class="ai-drawer-tip">
					{{ t('classification.ai.tip') }}
				</p>

				<el-input
					v-model="requirement"
					class="ai-drawer-req"
					type="textarea"
					:rows="2"
					resize="none"
					maxlength="2000"
					show-word-limit
					:placeholder="t('classification.ai.requirementPlaceholder')"
				/>

				<el-input
					v-model="text"
					class="ai-drawer-textarea"
					type="textarea"
					:rows="10"
					resize="none"
					maxlength="20000"
					show-word-limit
					:placeholder="t('classification.ai.placeholder')"
				/>

				<div class="ai-drawer-actions">
					<el-button size="large" @click="close">{{ t('common.cancel') }}</el-button>
					<el-button
						class="ai-drawer-submit"
						size="large"
						type="primary"
						:loading="loading"
						@click="submit"
					>
						{{ loading ? t('classification.ai.analyzing') : t('classification.ai.submit') }}
					</el-button>
				</div>

				<div v-if="suggestions.length" class="ai-cp-result">
					<div class="ai-cp-result-head">
						<span class="ai-cp-count">
							{{
								t('classification.ai.count', {
									n: suggestions.length,
									m: picked.length
								})
							}}
						</span>
						<div class="ai-cp-result-tools">
							<el-button link type="primary" size="small" @click="pickAll(true)">
								{{ t('classification.ai.selectAll') }}
							</el-button>
							<el-button link type="primary" size="small" @click="pickAll(false)">
								{{ t('classification.ai.selectNone') }}
							</el-button>
						</div>
					</div>

					<div v-if="reason" class="ai-cp-reason">
						<span class="ai-cp-reason-tag">{{ t('classification.ai.reasonTag') }}</span>
						<span>{{ reason }}</span>
					</div>

					<div v-if="baseItems.length" class="ai-cp-group">
						<div class="ai-cp-group-head">
							<span class="ai-cp-group-name is-base">
								{{ t('classification.ai.baseGroupName') }}
							</span>
							<span class="ai-cp-group-desc">
								{{ t('classification.ai.baseGroupDesc') }}
							</span>
							<span class="ai-cp-group-count">{{ pickedBase }}/{{ baseItems.length }}</span>
						</div>

						<div class="ai-cp-list">
							<div
								v-for="entry in baseItems"
								:key="entry.index"
								class="ai-cp-card is-base"
								:class="{ active: picked.includes(entry.index) }"
								@click="togglePick(entry.index)"
							>
								<div class="ai-cp-card-head">
									<el-checkbox
										:model-value="picked.includes(entry.index)"
										@click.stop
										@change="togglePick(entry.index)"
									/>
									<span class="ai-cp-name">{{ entry.item.name }}</span>
									<el-tag
										:type="levelTagType(entry.item.level)"
										size="small"
										effect="light"
									>
										{{ entry.item.level }}
									</el-tag>
									<span class="ai-cp-priority">
										{{ t('classification.ai.priority', { n: entry.item.priority }) }}
									</span>
								</div>

								<div class="ai-cp-row">
									<span class="ai-cp-key">{{ t('classification.ai.matchPattern') }}</span>
									<code class="ai-cp-code">{{ entry.item.match_pattern }}</code>
								</div>
								<div v-if="entry.item.reason" class="ai-cp-row">
									<span class="ai-cp-key">{{ t('classification.ai.basis') }}</span>
									<span class="ai-cp-val">{{ entry.item.reason }}</span>
								</div>
							</div>
						</div>
					</div>

					<div v-if="refinedItems.length" class="ai-cp-group">
						<div class="ai-cp-group-head">
							<span class="ai-cp-group-name">
								{{ t('classification.ai.refinedGroupName') }}
							</span>
							<span class="ai-cp-group-desc">
								{{ t('classification.ai.refinedGroupDesc') }}
							</span>
							<span class="ai-cp-group-count">{{ pickedRefined }}/{{ refinedItems.length }}</span>
						</div>

						<div class="ai-cp-list">
							<div
								v-for="entry in refinedItems"
								:key="entry.index"
								class="ai-cp-card"
								:class="{ active: picked.includes(entry.index) }"
								@click="togglePick(entry.index)"
							>
								<div class="ai-cp-card-head">
									<el-checkbox
										:model-value="picked.includes(entry.index)"
										@click.stop
										@change="togglePick(entry.index)"
									/>
									<span class="ai-cp-name">{{ entry.item.name }}</span>
									<el-tag
										:type="levelTagType(entry.item.level)"
										size="small"
										effect="light"
									>
										{{ entry.item.level }}
									</el-tag>
									<span class="ai-cp-priority">
										{{ t('classification.ai.priority', { n: entry.item.priority }) }}
									</span>
								</div>

								<div class="ai-cp-row">
									<span class="ai-cp-key">{{ t('classification.ai.matchPattern') }}</span>
									<code class="ai-cp-code">{{ entry.item.match_pattern }}</code>
								</div>
								<div v-if="entry.item.category || entry.item.keywords" class="ai-cp-row">
									<span class="ai-cp-key">{{ t('classification.ai.categoryKeywords') }}</span>
									<span class="ai-cp-val">
										{{ entry.item.category || '-' }}
										<span v-if="entry.item.keywords"> · {{ entry.item.keywords }}</span>
									</span>
								</div>
								<div v-if="entry.item.reason" class="ai-cp-row">
									<span class="ai-cp-key">{{ t('classification.ai.basis') }}</span>
									<span class="ai-cp-val">{{ entry.item.reason }}</span>
								</div>
							</div>
						</div>
					</div>

					<div class="ai-cp-create">
						<el-button
							class="ai-drawer-submit"
							size="large"
							type="primary"
							:loading="creating"
							:disabled="!picked.length"
							@click="createPicked"
						>
							{{ creating ? t('classification.ai.creating') : t('classification.ai.createPicked', { n: picked.length }) }}
						</el-button>
					</div>
				</div>
			</div>
		</Transition>
	</Teleport>
</template>

<script setup lang="ts">
// Copyright 2026 Myyurie (https://github.com/Myyurie)
import { computed, ref, watch } from 'vue'
import { useI18n } from 'vue-i18n'
import { ElMessage, ElMessageBox } from 'element-plus'
import '@/styles/ai-drawer.scss'
import { createClassification } from '@/api/classification'
import { suggestClassifications, type SuggestedClassification } from '@/api/ai'

const props = defineProps<{
	modelValue: boolean
	projectId: string
}>()

const emit = defineEmits<{
	(e: 'update:modelValue', value: boolean): void
	/** A classification was created; the parent refreshes the list */
	(e: 'created'): void
}>()

const visible = computed({
	get: () => props.modelValue,
	set: value => emit('update:modelValue', value)
})

const { t } = useI18n()

const text = ref('')
const requirement = ref('')
const loading = ref(false)
const creating = ref(false)
const reason = ref('')
const suggestions = ref<SuggestedClassification[]>([])
/** Indices of the checked items, all selected by default */
const picked = ref<number[]>([])

// Each open is a new analysis; clear the previous result
watch(
	() => props.modelValue,
	open => {
		if (!open) return
		text.value = ''
		requirement.value = ''
		reason.value = ''
		suggestions.value = []
		picked.value = []
	}
)

function close() {
	visible.value = false
}

function onMaskClick() {
	if (loading.value || creating.value) return
	close()
}

function togglePick(index: number) {
	const at = picked.value.indexOf(index)
	if (at >= 0) picked.value.splice(at, 1)
	else picked.value.push(index)
}

function pickAll(all: boolean) {
	picked.value = all ? suggestions.value.map((_, i) => i) : []
}

function levelTagType(level: string): 'info' | 'warning' | 'danger' | 'success' {
	if (level === 'error') return 'danger'
	if (level === 'warn') return 'warning'
	if (level === 'info') return 'success'
	return 'info'
}

/** Group by type for display; carries the original index, so the checked state still keys off the index */
const refinedItems = computed(() =>
	suggestions.value
		.map((item, index) => ({ item, index }))
		.filter(entry => entry.item.kind !== 'base')
)

const baseItems = computed(() =>
	suggestions.value
		.map((item, index) => ({ item, index }))
		.filter(entry => entry.item.kind === 'base')
)

function pickedCount(entries: { index: number }[]): number {
	return entries.filter(entry => picked.value.includes(entry.index)).length
}

const pickedRefined = computed(() => pickedCount(refinedItems.value))
const pickedBase = computed(() => pickedCount(baseItems.value))

async function submit() {
	const value = text.value.trim()
	if (!value) {
		ElMessage.warning(t('classification.ai.emptyWarning'))
		return
	}
	loading.value = true
	try {
		const res = await suggestClassifications(props.projectId, value, requirement.value.trim())
		suggestions.value = res.data.items ?? []
		reason.value = res.data.reason || ''
		picked.value = suggestions.value.map((_, i) => i)
		ElMessage.success(
			res.message || t('classification.ai.suggestionsReady', { n: suggestions.value.length })
		)
	} catch {
		// Error toasts are shown centrally by the request interceptor; keep the panel open so the user can retry
	} finally {
		loading.value = false
	}
}

async function createPicked() {
	if (!picked.value.length || creating.value) return
	creating.value = true
	const failed: string[] = []
	let done = 0
	// Create one at a time: ClickHouse writes are slower than PostgreSQL; serial to avoid concurrent version conflicts
	for (const index of [...picked.value].sort((a, b) => a - b)) {
		const item = suggestions.value[index]
		if (!item) continue
		try {
			await createClassification({
				project_id: props.projectId,
				name: item.name,
				category: item.category || undefined,
				match_pattern: item.match_pattern || undefined,
				keywords: item.keywords || undefined,
				keyword_mode: item.keyword_mode || 'any',
				level: item.level,
				priority: item.priority
			}, { silent: true })
			done += 1
		} catch {
			failed.push(item.name)
		}
	}
	creating.value = false

	if (done) {
		ElMessage.success(t('classification.ai.created', { n: done }))
		emit('created')
	}
	if (failed.length) {
		ElMessageBox.alert(
			t('classification.ai.createFailed', {
				n: failed.length,
				names: failed.join(t('classification.ai.nameSeparator'))
			}),
			t('common.operationFailed'),
			{
				type: 'error',
				confirmButtonText: t('common.gotIt')
			}
		).catch(() => {})
	}
	// Close the panel only when all succeed; on partial failure stay open for retry
	if (!failed.length) close()
}
</script>

<style scoped lang="scss">
.ai-drawer-req {
	margin-bottom: 10px;
}

.ai-cp-result {
	margin-top: 18px;
	padding-top: 16px;
	border-top: 1px dashed var(--line-field);
}

.ai-cp-result-head {
	display: flex;
	align-items: center;
	justify-content: space-between;
}

.ai-cp-count {
	font-size: 13px;
	font-weight: 600;
	color: var(--text-body);
}

.ai-cp-result-tools {
	display: flex;
	align-items: center;
	gap: 8px;
}

.ai-cp-reason {
	margin-top: 10px;
	padding: 9px 12px;
	border-radius: var(--radius-md);
	background: var(--primary-fill-soft);
	font-size: 12px;
	line-height: 1.6;
	color: var(--text-body);
}

.ai-cp-reason-tag {
	margin-right: 6px;
	font-weight: 700;
	color: var(--primary-deep);
}

.ai-cp-list {
	display: flex;
	flex-direction: column;
	gap: 10px;
	margin-top: 12px;
}

/* Grouping: refined and base classifications listed separately */.ai-cp-group {
	margin-top: 16px;
}

.ai-cp-group-head {
	display: flex;
	align-items: baseline;
	gap: 8px;
	margin-bottom: 2px;
}

.ai-cp-group-name {
	font-size: 13px;
	font-weight: 700;
	/* Refined classifications use violet, to separate the hue from the base classifications' brown and echo the AI brand color */
	color: #7c3aed;

	/* Base classifications use brown */
	&.is-base {
		color: #b45309;
	}
}

.ai-cp-group-desc {
	flex: 1;
	font-size: 11.5px;
	color: var(--text-faint);
}

.ai-cp-group-count {
	font-size: 11.5px;
	font-variant-numeric: tabular-nums;
	color: var(--text-muted);
}

.ai-cp-card {
	padding: 12px 14px;
	border: 1px solid var(--line-field);
	border-radius: var(--radius-lg);
	background: var(--fill-field);
	cursor: pointer;
	transition:
		border-color 0.16s ease,
		background 0.16s ease,
		box-shadow 0.16s ease;

	&:hover {
		border-color: var(--line-hover);
		background: var(--bg-card);
	}

	&.active {
		border-color: var(--primary-border-strong);
		background: var(--primary-fill-soft);
		box-shadow: 0 0 0 3px rgba(61, 140, 255, 0.1);
	}

	/* Base classifications are fallback rules; weaken background and primary-color differentiation so they don't compete for attention with refined classifications */
	&.is-base {
		background: var(--bg-card-soft);
		border-style: dashed;
	}
}

.ai-cp-card-head {
	display: flex;
	align-items: center;
	gap: 8px;
}

.ai-cp-name {
	flex: 1;
	font-size: 13.5px;
	font-weight: 600;
	color: var(--text-strong);
}

.ai-cp-priority {
	font-size: 11.5px;
	color: var(--text-faint);
}

.ai-cp-row {
	display: flex;
	gap: 8px;
	margin-top: 6px;
	font-size: 12px;
	line-height: 1.6;
}

.ai-cp-key {
	flex: 0 0 58px;
	color: var(--text-faint);
}

.ai-cp-val {
	flex: 1;
	color: var(--text-body);
	word-break: break-all;
}

.ai-cp-code {
	flex: 1;
	padding: 1px 6px;
	border-radius: 4px;
	background: var(--fill-subtle);
	font-family: Consolas, Monaco, monospace;
	color: var(--text-body);
	word-break: break-all;
}

.ai-cp-create {
	display: flex;
	justify-content: flex-end;
	margin-top: 16px;
}

</style>
