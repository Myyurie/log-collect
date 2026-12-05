<template>
	<el-form
		ref="formRef"
		:model="form"
		:rules="formRules"
		label-position="top"
		@submit.prevent
	>
		<div class="grid">
			<div class="field span-2">
				<el-form-item :label="t('notification.channel.feishu.webhook')" prop="webhook">
					<el-input
						v-model="form.webhook"
						placeholder="https://open.feishu.cn/open-apis/bot/v2/hook/xxxxxx"
						maxlength="512"
						size="large"
						clearable
					/>
				</el-form-item>
			</div>

			<div class="field span-2">
				<el-form-item :label="t('notification.channel.feishu.secret')">
					<el-input
						v-model="form.secret"
						type="password"
						:placeholder="t('notification.channel.feishu.secretPlaceholder')"
						maxlength="128"
						size="large"
						show-password
					/>
				</el-form-item>
			</div>

			<div class="field span-2">
				<el-form-item :label="t('notification.channel.feishu.msgFormat')">
					<div class="status-seg">
						<button
							type="button"
							class="status-opt"
							:class="{ active: form.msg_type === 'text' }"
							@click="form.msg_type = 'text'"
						>
							<span class="status-dot" />
							<span class="status-copy">
								<span class="status-name">{{ t('notification.channel.feishu.text') }}</span>
								<span class="status-desc">{{ t('notification.channel.feishu.textDesc') }}</span>
							</span>
							<el-icon v-if="form.msg_type === 'text'" class="status-check"><Check /></el-icon>
						</button>
						<button
							type="button"
							class="status-opt"
							:class="{ active: form.msg_type === 'interactive' }"
							@click="form.msg_type = 'interactive'"
						>
							<span class="status-dot" />
							<span class="status-copy">
								<span class="status-name">{{ t('notification.channel.feishu.card') }}</span>
								<span class="status-desc">{{ t('notification.channel.feishu.cardDesc') }}</span>
							</span>
							<el-icon v-if="form.msg_type === 'interactive'" class="status-check">
								<Check />
							</el-icon>
						</button>
					</div>
				</el-form-item>
			</div>

			<div class="field">
				<el-form-item :label="t('notification.channel.feishu.timeout')">
					<el-input-number
						v-model="form.timeout"
						:min="1"
						:max="600"
						size="large"
						controls-position="right"
						class="w-full"
					/>
				</el-form-item>
			</div>
		</div>
	</el-form>
</template>

<script setup lang="ts">
// Copyright 2026 Myyurie (https://github.com/Myyurie)
import { computed, reactive, ref, watch } from 'vue'
import { useI18n } from 'vue-i18n'
import type { FormInstance, FormRules } from 'element-plus'

// Controlled child component: the parent owns config; this component only renders fields and emits changes.
// Field-level validation lives in this component; the parent calls validate() before submitting.
const props = defineProps<{ config: Record<string, any> }>()
const emit = defineEmits<{ (e: 'update:config', value: Record<string, any>): void }>()

const { t } = useI18n()

const DEFAULTS = {
	webhook: '',
	secret: '',
	msg_type: 'text',
	timeout: 30
}

const form = reactive({ ...DEFAULTS })

const formRef = ref<FormInstance>()

const formRules = computed<FormRules>(() => ({
	webhook: [
		{
			required: true,
			message: t('notification.channel.feishu.webhookRequired'),
			trigger: 'blur'
		},
		{
			validator: (_rule: any, value: string, callback: any) => {
				if (value && !/^https?:\/\/.+/i.test(value.trim())) {
					callback(new Error(t('notification.channel.feishu.webhookInvalid')))
				} else {
					callback()
				}
			},
			trigger: 'blur'
		}
	]
}))

defineExpose({
	/** Called by the parent before submit; returns whether validation passed */
	async validate(): Promise<boolean> {
		if (!formRef.value) return true
		return formRef.value.validate().then(() => true).catch(() => false)
	}
})

function toPayload(): Record<string, any> {
	return {
		webhook: form.webhook.trim(),
		secret: form.secret.trim(),
		msg_type: form.msg_type,
		timeout: form.timeout
	}
}

function fill() {
	const c = props.config ?? {}
	form.webhook = c.webhook ?? DEFAULTS.webhook
	form.secret = c.secret ?? DEFAULTS.secret
	form.msg_type = c.msg_type ?? DEFAULTS.msg_type
	form.timeout = c.timeout ?? DEFAULTS.timeout
}

watch(() => props.config, fill, { immediate: true, deep: true })

// After external fill-in, payload equals props, so no change is emitted back
watch(
	form,
	() => {
		const payload = toPayload()
		if (JSON.stringify(payload) === JSON.stringify(props.config ?? {})) return
		emit('update:config', payload)
	},
	{ deep: true }
)
</script>

<style scoped lang="scss">
.w-full {
	width: 100%;
}
</style>
