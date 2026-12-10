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
				<el-form-item :label="t('notification.channel.wecom.webhook')" prop="webhook">
					<el-input
						v-model="form.webhook"
						placeholder="https://qyapi.weixin.qq.com/cgi-bin/webhook/send?key=xxxxxx"
						maxlength="512"
						size="large"
						clearable
					/>
				</el-form-item>
			</div>

			<div class="field span-2">
				<el-form-item :label="t('notification.channel.wecom.msgFormat')">
					<div class="status-seg">
						<button
							type="button"
							class="status-opt"
							:class="{ active: form.msg_type === 'markdown' }"
							@click="form.msg_type = 'markdown'"
						>
							<span class="status-dot" />
							<span class="status-copy">
								<span class="status-name">{{ t('notification.channel.wecom.markdown') }}</span>
								<span class="status-desc">{{ t('notification.channel.wecom.markdownDesc') }}</span>
							</span>
							<el-icon v-if="form.msg_type === 'markdown'" class="status-check"><Check /></el-icon>
						</button>
						<button
							type="button"
							class="status-opt"
							:class="{ active: form.msg_type === 'text' }"
							@click="form.msg_type = 'text'"
						>
							<span class="status-dot" />
							<span class="status-copy">
								<span class="status-name">{{ t('notification.channel.wecom.text') }}</span>
								<span class="status-desc">{{ t('notification.channel.wecom.textDesc') }}</span>
							</span>
							<el-icon v-if="form.msg_type === 'text'" class="status-check"><Check /></el-icon>
						</button>
					</div>
				</el-form-item>
			</div>

			<template v-if="form.msg_type === 'text'">
				<div class="field span-2">
					<el-form-item :label="t('notification.channel.wecom.mentionedMobiles')">
						<el-input
							v-model="form.mobilesText"
							type="textarea"
							:rows="2"
							resize="none"
							:placeholder="t('notification.channel.wecom.mentionedMobilesPlaceholder')"
							maxlength="512"
						/>
					</el-form-item>
				</div>

				<div class="field span-2">
					<el-form-item>
						<el-checkbox v-model="form.mentioned_all">
							{{ t('notification.channel.wecom.mentionedAll') }}
						</el-checkbox>
					</el-form-item>
				</div>
			</template>

			<div class="field">
				<el-form-item :label="t('notification.channel.wecom.timeout')">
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
	msg_type: 'markdown',
	mobilesText: '',
	mentioned_all: false,
	timeout: 30
}

const form = reactive({ ...DEFAULTS })
const formRef = ref<FormInstance>()

const formRules = computed<FormRules>(() => ({
	webhook: [
		{
			required: true,
			message: t('notification.channel.wecom.webhookRequired'),
			trigger: 'blur'
		},
		{
			validator: (_rule: any, value: string, callback: any) => {
				if (value && !/^https?:\/\/.+/i.test(value.trim())) {
					callback(new Error(t('notification.channel.wecom.webhookInvalid')))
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

function parseMobiles(text: string): string[] {
	return text
		.split(/[\n,，\s]+/)
		.map(s => s.trim())
		.filter(Boolean)
}

function toPayload(): Record<string, any> {
	return {
		webhook: form.webhook.trim(),
		msg_type: form.msg_type,
		mentioned_mobiles: parseMobiles(form.mobilesText),
		mentioned_all: form.mentioned_all,
		timeout: form.timeout
	}
}

function fill() {
	const c = props.config ?? {}
	form.webhook = c.webhook ?? DEFAULTS.webhook
	form.msg_type = c.msg_type ?? DEFAULTS.msg_type
	form.mobilesText = Array.isArray(c.mentioned_mobiles) ? c.mentioned_mobiles.join('\n') : ''
	form.mentioned_all = c.mentioned_all ?? DEFAULTS.mentioned_all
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
