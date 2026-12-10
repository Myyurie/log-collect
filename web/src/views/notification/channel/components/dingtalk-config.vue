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
				<el-form-item :label="t('notification.channel.dingtalk.webhook')" prop="webhook">
					<el-input
						v-model="form.webhook"
						placeholder="https://oapi.dingtalk.com/robot/send?access_token=xxxxxx"
						maxlength="512"
						size="large"
						clearable
					/>
				</el-form-item>
			</div>

			<div class="field span-2">
				<el-form-item :label="t('notification.channel.dingtalk.secret')">
					<el-input
						v-model="form.secret"
						type="password"
						:placeholder="t('notification.channel.dingtalk.secretPlaceholder')"
						maxlength="256"
						size="large"
						show-password
					/>
				</el-form-item>
			</div>

			<div class="field span-2">
				<el-form-item :label="t('notification.channel.dingtalk.atMobiles')">
					<el-input
						v-model="form.atMobilesText"
						type="textarea"
						:rows="2"
						resize="none"
						:placeholder="t('notification.channel.dingtalk.atMobilesPlaceholder')"
						maxlength="512"
					/>
				</el-form-item>
			</div>

			<div class="field span-2">
				<el-form-item>
					<el-checkbox v-model="form.at_all">
						{{ t('notification.channel.dingtalk.atAll') }}
					</el-checkbox>
				</el-form-item>
			</div>

			<div class="field">
				<el-form-item :label="t('notification.channel.dingtalk.timeout')">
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

const props = defineProps<{ config: Record<string, any> }>()
const emit = defineEmits<{ (e: 'update:config', value: Record<string, any>): void }>()

const { t } = useI18n()

const DEFAULTS = {
	webhook: '',
	secret: '',
	atMobilesText: '',
	at_all: false,
	timeout: 30
}

const form = reactive({ ...DEFAULTS })
const formRef = ref<FormInstance>()

const formRules = computed<FormRules>(() => ({
	webhook: [
		{
			required: true,
			message: t('notification.channel.dingtalk.webhookRequired'),
			trigger: 'blur'
		},
		{
			validator: (_rule: any, value: string, callback: any) => {
				if (value && !/^https?:\/\/.+/i.test(value.trim())) {
					callback(new Error(t('notification.channel.dingtalk.webhookInvalid')))
				} else {
					callback()
				}
			},
			trigger: 'blur'
		}
	]
}))

defineExpose({
	async validate(): Promise<boolean> {
		if (!formRef.value) return true
		return formRef.value.validate().then(() => true).catch(() => false)
	}
})

/** Textarea lines -> array of phone numbers (comma / newline separated) */
function parseMobiles(text: string): string[] {
	return text
		.split(/[\n,，\s]+/)
		.map(s => s.trim())
		.filter(Boolean)
}

function toPayload(): Record<string, any> {
	return {
		webhook: form.webhook.trim(),
		secret: form.secret.trim(),
		at_mobiles: parseMobiles(form.atMobilesText),
		at_all: form.at_all,
		timeout: form.timeout
	}
}

function fill() {
	const c = props.config ?? {}
	form.webhook = c.webhook ?? DEFAULTS.webhook
	form.secret = c.secret ?? DEFAULTS.secret
	form.atMobilesText = Array.isArray(c.at_mobiles) ? c.at_mobiles.join('\n') : ''
	form.at_all = c.at_all ?? DEFAULTS.at_all
	form.timeout = c.timeout ?? DEFAULTS.timeout
}

watch(() => props.config, fill, { immediate: true, deep: true })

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
