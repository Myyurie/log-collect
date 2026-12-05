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
				<el-form-item :label="t('notification.channel.email.smtpHost')" prop="smtp_host">
					<el-input
						v-model="form.smtp_host"
						:placeholder="t('notification.channel.email.smtpHostPlaceholder')"
						maxlength="128"
						size="large"
						clearable
					/>
				</el-form-item>
			</div>

			<div class="field">
				<el-form-item :label="t('notification.channel.email.port')">
					<el-input-number
						v-model="form.smtp_port"
						:min="1"
						:max="65535"
						size="large"
						controls-position="right"
						class="w-full"
					/>
				</el-form-item>
			</div>

			<div class="field">
				<el-form-item :label="t('notification.channel.email.timeout')">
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

			<div class="field span-2">
				<el-form-item :label="t('notification.channel.email.encryption')">
					<div class="status-seg">
						<button
							type="button"
							class="status-opt"
							:class="{ active: form.use_ssl }"
							@click="form.use_ssl = true"
						>
							<span class="status-dot" />
							<span class="status-copy">
								<span class="status-name">SSL</span>
								<span class="status-desc">{{ t('notification.channel.email.sslDesc') }}</span>
							</span>
							<el-icon v-if="form.use_ssl" class="status-check"><Check /></el-icon>
						</button>
						<button
							type="button"
							class="status-opt"
							:class="{ active: !form.use_ssl }"
							@click="form.use_ssl = false"
						>
							<span class="status-dot" />
							<span class="status-copy">
								<span class="status-name">{{ t('notification.channel.email.plain') }}</span>
								<span class="status-desc">{{ t('notification.channel.email.plainDesc') }}</span>
							</span>
							<el-icon v-if="!form.use_ssl" class="status-check"><Check /></el-icon>
						</button>
					</div>
				</el-form-item>
			</div>

			<div v-if="!form.use_ssl" class="field span-2">
				<el-form-item :label="t('notification.channel.email.starttls')">
					<div class="status-seg">
						<button
							type="button"
							class="status-opt"
							:class="{ active: form.use_starttls }"
							@click="form.use_starttls = true"
						>
							<span class="status-dot" />
							<span class="status-copy">
								<span class="status-name">{{ t('notification.channel.email.starttlsOn') }}</span>
								<span class="status-desc">{{ t('notification.channel.email.starttlsOnDesc') }}</span>
							</span>
							<el-icon v-if="form.use_starttls" class="status-check"><Check /></el-icon>
						</button>
						<button
							type="button"
							class="status-opt"
							:class="{ active: !form.use_starttls }"
							@click="form.use_starttls = false"
						>
							<span class="status-dot" />
							<span class="status-copy">
								<span class="status-name">{{ t('notification.channel.email.starttlsOff') }}</span>
								<span class="status-desc">{{ t('notification.channel.email.starttlsOffDesc') }}</span>
							</span>
							<el-icon v-if="!form.use_starttls" class="status-check"><Check /></el-icon>
						</button>
					</div>
				</el-form-item>
			</div>

						<div class="field">
				<el-form-item :label="t('notification.channel.email.username')" prop="username">
					<el-input
						v-model="form.username"
						:placeholder="t('notification.channel.email.usernamePlaceholder')"
						maxlength="128"
						size="large"
						clearable
					/>
				</el-form-item>
			</div>

			<div class="field">
				<el-form-item :label="t('notification.channel.email.password')" prop="password">
					<el-input
						v-model="form.password"
						type="password"
						:placeholder="t('notification.channel.email.passwordPlaceholder')"
						maxlength="128"
						size="large"
						show-password
					/>
				</el-form-item>
			</div>

			<div class="field span-2">
				<el-form-item :label="t('notification.channel.email.sender')" prop="sender">
					<el-input
						v-model="form.sender"
						:placeholder="t('notification.channel.email.senderPlaceholder')"
						maxlength="128"
						size="large"
						clearable
					/>
				</el-form-item>
			</div>

			<div class="field span-2">
				<el-form-item :label="t('notification.channel.email.recipients')" prop="recipients">
					<el-select
						v-model="form.recipients"
						multiple
						filterable
						allow-create
						default-first-option
						:reserve-keyword="false"
						:placeholder="t('notification.channel.email.recipientsPlaceholder')"
						size="large"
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
// Field-level validation lives in this component (the parent's el-form can't reach a child form outside its slot),
// and the parent calls validate() before submitting.
const props = defineProps<{ config: Record<string, any> }>()
const emit = defineEmits<{ (e: 'update:config', value: Record<string, any>): void }>()

const { t } = useI18n()

const EMAIL_RE = /^[^\s@]+@[^\s@]+\.[^\s@]+$/

const DEFAULTS = {
	smtp_host: '',
	smtp_port: 465,
	use_ssl: true,
	use_starttls: false,
	username: '',
	password: '',
	sender: '',
	recipients: [] as string[],
	timeout: 30
}

const form = reactive({ ...DEFAULTS, recipients: [] as string[] })

const formRef = ref<FormInstance>()

function checkEmail(_rule: any, value: string, callback: any) {
	if (value && !EMAIL_RE.test(value)) {
		callback(new Error(t('notification.channel.email.emailInvalid', { email: value })))
	} else callback()
}

function checkEmails(_rule: any, value: string[], callback: any) {
	const bad = (value ?? []).find(v => !EMAIL_RE.test(v))
	bad
		? callback(new Error(t('notification.channel.email.emailInvalid', { email: bad })))
		: callback()
}

const formRules = computed<FormRules>(() => ({
	smtp_host: [
		{
			required: true,
			message: t('notification.channel.email.smtpHostRequired'),
			trigger: 'blur'
		}
	],
	username: [
		{
			required: true,
			message: t('notification.channel.email.usernameRequired'),
			trigger: 'blur'
		}
	],
	// Auth code is optional: some intranet SMTP servers allow anonymous sending
	// Sender left empty falls back to the login account; if filled, it must be valid
	sender: [{ validator: checkEmail, trigger: 'blur' }],
	recipients: [
		{
			required: true,
			type: 'array',
			message: t('notification.channel.email.recipientsRequired'),
			trigger: 'change'
		},
		{ validator: checkEmails, trigger: 'change' }
	]
}))

defineExpose({
	/** Called by the parent before submit; returns whether validation passed */
	async validate(): Promise<boolean> {
		if (!formRef.value) return true
		return formRef.value.validate().then(() => true).catch(() => false)
	}
})

// Fixed key order makes equality comparison with props.config reliable to tell whether "this change came from an external fill-in"
function toPayload(): Record<string, any> {
	return {
		smtp_host: form.smtp_host.trim(),
		smtp_port: form.smtp_port,
		use_ssl: form.use_ssl,
		...(form.use_ssl ? {} : { use_starttls: form.use_starttls }),
		username: form.username.trim(),
		password: form.password,
		sender: form.sender.trim(),
		recipients: [...form.recipients]
	}
}

function fill() {
	const c = props.config ?? {}
	form.smtp_host = c.smtp_host ?? DEFAULTS.smtp_host
	form.smtp_port = c.smtp_port ?? DEFAULTS.smtp_port
	form.use_ssl = c.use_ssl ?? DEFAULTS.use_ssl
	form.use_starttls = c.use_starttls ?? DEFAULTS.use_starttls
	form.username = c.username ?? DEFAULTS.username
	form.password = c.password ?? DEFAULTS.password
	form.sender = c.sender ?? DEFAULTS.sender
	form.recipients = Array.isArray(c.recipients) ? [...c.recipients] : []
	form.timeout = c.timeout ?? DEFAULTS.timeout
}

watch(() => props.config, fill, { immediate: true, deep: true })

// After external fill-in, payload equals props, so nothing is emitted back; no extra flag needed
watch(
	form,
	() => {
		const payload = toPayload()
		payload.timeout = form.timeout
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
