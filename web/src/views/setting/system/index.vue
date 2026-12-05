<script setup lang="ts">
// Copyright 2026 Myyurie (https://github.com/Myyurie)
defineOptions({ name: 'SettingSystem' })
import { onMounted, reactive, ref } from 'vue'
import { ElMessage } from 'element-plus'
import { useI18n } from 'vue-i18n'
import '@/styles/list.scss'
import { getSystemConfig, updateSystemConfig } from '@/api/system'

const { t } = useI18n()

const loading = ref(false)
const saving = ref(false)
const form = reactive({ log_retention_days: 0 })

async function fetchConfig() {
	loading.value = true
	try {
		const res = await getSystemConfig()
		form.log_retention_days = Number(res.data?.log_retention_days ?? 0)
	} catch {
		// Error toasts are shown centrally by the request interceptor
	} finally {
		loading.value = false
	}
}

async function save() {
	const days = Number(form.log_retention_days)
	if (!Number.isInteger(days) || days < 0 || days > 36500) {
		ElMessage.error(t('setting.system.invalidRange'))
		return
	}
	saving.value = true
	try {
		await updateSystemConfig({ log_retention_days: days })
		ElMessage.success(t('setting.system.saved'))
	} catch {
		// Error toasts are shown centrally by the request interceptor
	} finally {
		saving.value = false
	}
}

onMounted(fetchConfig)
</script>

<template>
	<div class="example-list">
		<div class="table-card">
			<div class="card-head">
				<div class="ph-title-row">
					<h2 class="ph-title">{{ t('setting.system.title') }}</h2>
				</div>
			</div>

			<div v-loading="loading" class="system-body">
				<div class="system-content">
					<section class="setting-section">
						<div class="section-head">
							<h3 class="section-title">{{ t('setting.system.sectionRetention') }}</h3>
							<p class="section-desc">{{ t('setting.system.retentionHint') }}</p>
						</div>

						<div class="section-control">
							<label class="control-label">{{ t('setting.system.retentionDays') }}</label>
							<el-input-number
								v-model="form.log_retention_days"
								:min="0"
								:max="36500"
								:step="1"
								step-strictly
								controls-position="right"
								class="days-input"
							/>
							<span class="unit">{{ t('setting.system.daysUnit') }}</span>
							<span v-if="form.log_retention_days === 0" class="indefinite-pill">
								{{ t('setting.system.indefinite') }}
							</span>
						</div>
					</section>
				</div>
			</div>

			<div class="system-footer">
				<el-button type="primary" :loading="saving" @click="save">
					{{ t('setting.system.save') }}
				</el-button>
			</div>
		</div>
	</div>
</template>

<style scoped lang="scss">
.system-body {
	flex: 1;
	min-height: 0;
	overflow: auto;
	padding: 20px;
}

.system-content {
	max-width: 760px;
	display: flex;
	flex-direction: column;
	gap: 16px;
}

.setting-section {
	padding: 18px 20px 20px;
	background: var(--bg-card);
	border: 1px solid var(--line-card);
	border-radius: var(--radius-lg);
}

.section-head {
	margin-bottom: 16px;
}

.section-title {
	margin: 0;
	font-size: 14px;
	font-weight: 650;
	color: var(--text-strong);
	line-height: 1.4;
}

.section-desc {
	margin: 6px 0 0;
	font-size: 12.5px;
	line-height: 1.6;
	color: var(--text-muted);
}

.section-control {
	display: flex;
	align-items: center;
	flex-wrap: wrap;
	gap: 10px;
}

.control-label {
	font-size: 13px;
	font-weight: 600;
	color: var(--text-label);
}

.days-input {
	width: 160px;
}

.unit {
	font-size: 13px;
	color: var(--text-muted);
}

.indefinite-pill {
	padding: 2px 9px;
	border-radius: var(--radius-pill);
	font-size: 11px;
	font-weight: 600;
	color: var(--text-faint);
	background: var(--fill-subtle);
	border: 1px solid var(--line-card);
}

.system-footer {
	flex-shrink: 0;
	display: flex;
	justify-content: flex-end;
	padding: 14px 20px;
	border-top: 1px solid var(--line-soft);
	background: var(--fill-subtle);

	.el-button--primary {
		background: var(--grad-primary);
		border: none;
		font-weight: 600;
		box-shadow: var(--shadow-control);

		&:hover {
			background: var(--grad-primary-hover);
		}
	}
}
</style>
