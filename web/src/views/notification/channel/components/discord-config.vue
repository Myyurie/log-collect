<template>
	<el-form ref="formRef" :model="form" :rules="formRules" label-position="top" @submit.prevent>
		<div class="grid">
			<div class="field span-2">
				<el-form-item :label="t('notification.channel.discord.webhook')" prop="webhook">
					<el-input
						v-model="form.webhook"
						placeholder="https://discord.com/api/webhooks/xxxx/yyyy"
						maxlength="512"
						size="large"
						clearable
					/>
				</el-form-item>
			</div>

			<div class="field">
				<el-form-item :label="t('notification.channel.discord.username')">
					<el-input
						v-model="form.username"
						:placeholder="t('notification.channel.discord.usernamePlaceholder')"
						maxlength="80"
						size="large"
						clearable
					/>
				</el-form-item>
			</div>

			<div class="field">
				<el-form-item :label="t('notification.channel.discord.timeout')">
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

const DEFAULTS = { webhook: '', username: '', timeout: 30 }
const form = reactive({ ...DEFAULTS })
const formRef = ref<FormInstance>()

const formRules = computed<FormRules>(() => ({
	webhook: [
		{ required: true, message: t('notification.channel.discord.webhookRequired'), trigger: 'blur' },
		{
			validator: (_rule: any, value: string, callback: any) => {
				if (value && !/^https?:\/\/.+/i.test(value.trim())) {
					callback(new Error(t('notification.channel.discord.webhookInvalid')))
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

function toPayload() {
	return {
		webhook: form.webhook.trim(),
		username: form.username.trim(),
		timeout: form.timeout
	}
}

function fill() {
	const c = props.config ?? {}
	form.webhook = c.webhook ?? DEFAULTS.webhook
	form.username = c.username ?? DEFAULTS.username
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
