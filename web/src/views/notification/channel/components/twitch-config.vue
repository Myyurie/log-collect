<template>
	<el-form ref="formRef" :model="form" :rules="formRules" label-position="top" @submit.prevent>
		<div class="grid">
			<div class="field">
				<el-form-item :label="t('notification.channel.twitch.clientId')" prop="client_id">
					<el-input v-model="form.client_id" maxlength="64" size="large" clearable />
				</el-form-item>
			</div>

			<div class="field">
				<el-form-item :label="t('notification.channel.twitch.broadcasterId')" prop="broadcaster_id">
					<el-input v-model="form.broadcaster_id" maxlength="64" size="large" clearable />
				</el-form-item>
			</div>

			<div class="field span-2">
				<el-form-item :label="t('notification.channel.twitch.accessToken')" prop="access_token">
					<el-input
						v-model="form.access_token"
						type="password"
						:placeholder="t('notification.channel.twitch.accessTokenPlaceholder')"
						maxlength="256"
						size="large"
						show-password
					/>
				</el-form-item>
			</div>

			<div class="field">
				<el-form-item :label="t('notification.channel.twitch.senderId')" prop="sender_id">
					<el-input v-model="form.sender_id" maxlength="64" size="large" clearable />
				</el-form-item>
			</div>

			<div class="field">
				<el-form-item :label="t('notification.channel.twitch.timeout')">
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

const DEFAULTS = { client_id: '', access_token: '', broadcaster_id: '', sender_id: '', timeout: 30 }
const form = reactive({ ...DEFAULTS })
const formRef = ref<FormInstance>()

const required = (key: string) => ({
	required: true,
	message: t(`notification.channel.twitch.${key}Required`),
	trigger: 'blur'
})

const formRules = computed<FormRules>(() => ({
	client_id: [required('clientId')],
	access_token: [required('accessToken')],
	broadcaster_id: [required('broadcasterId')],
	sender_id: [required('senderId')]
}))

defineExpose({
	async validate(): Promise<boolean> {
		if (!formRef.value) return true
		return formRef.value.validate().then(() => true).catch(() => false)
	}
})

function toPayload() {
	return {
		client_id: form.client_id.trim(),
		access_token: form.access_token.trim(),
		broadcaster_id: form.broadcaster_id.trim(),
		sender_id: form.sender_id.trim(),
		timeout: form.timeout
	}
}

function fill() {
	const c = props.config ?? {}
	form.client_id = c.client_id ?? DEFAULTS.client_id
	form.access_token = c.access_token ?? DEFAULTS.access_token
	form.broadcaster_id = c.broadcaster_id ?? DEFAULTS.broadcaster_id
	form.sender_id = c.sender_id ?? DEFAULTS.sender_id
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
