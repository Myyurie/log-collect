<template>
	<el-form ref="formRef" :model="form" :rules="formRules" label-position="top" @submit.prevent>
		<div class="grid">
			<div class="field span-2">
				<el-form-item :label="t('notification.channel.webhook.url')" prop="url">
					<el-input
						v-model="form.url"
						placeholder="https://example.com/hook"
						maxlength="1024"
						size="large"
						clearable
					/>
				</el-form-item>
			</div>

			<div class="field span-2">
				<el-form-item
					:label="t('notification.channel.webhook.headers')"
					:error="headersError"
				>
					<el-input
						v-model="headersText"
						type="textarea"
						:rows="3"
						:placeholder="t('notification.channel.webhook.headersPlaceholder')"
					/>
				</el-form-item>
			</div>

			<div class="field">
				<el-form-item :label="t('notification.channel.webhook.timeout')">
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

const DEFAULTS = { url: '', timeout: 30 }
const form = reactive({ ...DEFAULTS })
const formRef = ref<FormInstance>()

// Extra headers are edited as "Key: Value" per line, avoiding a separate key-value editor
const headersText = ref('')
const headersError = ref('')

const formRules = computed<FormRules>(() => ({
	url: [
		{ required: true, message: t('notification.channel.webhook.urlRequired'), trigger: 'blur' },
		{
			validator: (_rule: any, value: string, callback: any) => {
				if (value && !/^https?:\/\/.+/i.test(value.trim())) {
					callback(new Error(t('notification.channel.webhook.urlInvalid')))
				} else {
					callback()
				}
			},
			trigger: 'blur'
		}
	]
}))

function parseHeaders(text: string): { headers: Record<string, string>; error: string } {
	const headers: Record<string, string> = {}
	for (const raw of text.split('\n')) {
		const line = raw.trim()
		if (!line) continue
		const idx = line.indexOf(':')
		if (idx <= 0) {
			return { headers, error: t('notification.channel.webhook.headersInvalid', { line }) }
		}
		headers[line.slice(0, idx).trim()] = line.slice(idx + 1).trim()
	}
	return { headers, error: '' }
}

defineExpose({
	async validate(): Promise<boolean> {
		const parsed = parseHeaders(headersText.value)
		headersError.value = parsed.error
		if (parsed.error) return false
		if (!formRef.value) return true
		return formRef.value.validate().then(() => true).catch(() => false)
	}
})

function toPayload() {
	return {
		url: form.url.trim(),
		headers: parseHeaders(headersText.value).headers,
		timeout: form.timeout
	}
}

function fill() {
	const c = props.config ?? {}
	form.url = c.url ?? DEFAULTS.url
	form.timeout = c.timeout ?? DEFAULTS.timeout
	const headers = (c.headers ?? {}) as Record<string, string>
	headersText.value = Object.entries(headers)
		.map(([k, v]) => `${k}: ${v}`)
		.join('\n')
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

.el-form-item__error {
	white-space: pre-wrap;
}
</style>
