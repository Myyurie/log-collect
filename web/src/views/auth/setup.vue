<template>
	<div class="login-page">
		<div class="login-card">
			<div class="login-header">
				<div class="login-logo">
					<el-icon :size="26"><Monitor /></el-icon>
				</div>
				<h1 class="login-title">{{ t('setup.title') }}</h1>
				<p class="login-subtitle">{{ t('setup.subtitle') }}</p>
			</div>

			<el-form
				ref="formRef"
				:model="form"
				:rules="rules"
				size="large"
				@keyup.enter="handleSubmit"
			>
				<el-form-item prop="email">
					<el-input
						v-model="form.email"
						:placeholder="t('setup.emailPlaceholder')"
						:prefix-icon="Message"
						clearable
						autocomplete="username"
					/>
				</el-form-item>
				<el-form-item prop="password">
					<el-input
						v-model="form.password"
						type="password"
						:placeholder="t('setup.passwordPlaceholder')"
						:prefix-icon="Lock"
						show-password
						autocomplete="new-password"
					/>
				</el-form-item>
				<el-form-item prop="confirm">
					<el-input
						v-model="form.confirm"
						type="password"
						:placeholder="t('setup.confirmPlaceholder')"
						:prefix-icon="Lock"
						show-password
						autocomplete="new-password"
					/>
				</el-form-item>
				<el-form-item class="login-btn-item">
					<el-button
						class="login-btn"
						type="primary"
						:loading="loading"
						@click="handleSubmit"
					>
						{{ t('setup.submit') }}
					</el-button>
				</el-form-item>
			</el-form>

			<p class="setup-footer">{{ t('setup.footerHint') }}</p>
		</div>
	</div>
</template>

<script setup lang="ts">
// Copyright 2026 Myyurie (https://github.com/Myyurie)
import { computed, reactive, ref } from 'vue'
import { useRouter } from 'vue-router'
import { useI18n } from 'vue-i18n'
import { ElMessage } from 'element-plus'
import type { FormInstance, FormRules } from 'element-plus'
import { Lock, Message, Monitor } from '@element-plus/icons-vue'
import { setup, getSetupStatus } from '@/api/auth'
import { markSetupCompleted } from '@/router'
import { validatePasswordStrength } from '@/utils/validate'

const router = useRouter()
const { t } = useI18n()
const formRef = ref<FormInstance>()
const loading = ref(false)

const form = reactive({
	email: '',
	password: '',
	confirm: ''
})

const rules = computed<FormRules>(() => ({
	email: [
		{ required: true, message: t('setup.emailRequired'), trigger: 'blur' },
		{ type: 'email', message: t('setup.emailInvalid'), trigger: 'blur' }
	],
	password: [
		{ required: true, message: t('setup.passwordRequired'), trigger: 'blur' },
		{ validator: validatePasswordStrength, trigger: 'blur' }
	],
	confirm: [
		{ required: true, message: t('setup.confirmRequired'), trigger: 'blur' },
		{
			validator: (_r: unknown, value: string, cb: (e?: Error) => void) => {
				if (value !== form.password) return cb(new Error(t('setup.confirmMismatch')))
				cb()
			},
			trigger: 'blur'
		}
	]
}))

async function handleSubmit() {
	const valid = await formRef.value?.validate().catch(() => false)
	if (!valid) return

	loading.value = true
	try {
		await setup({
			email: form.email.trim(),
			password: form.password
		})
		markSetupCompleted()
		ElMessage.success(t('setup.success'))
		router.replace('/login')
	} catch (e: any) {
		// Re-check status after failure: if setup was completed elsewhere, go straight back to login; otherwise show the backend error
		try {
			const res = await getSetupStatus()
			if (!res.data?.needs_setup) {
				markSetupCompleted()
				router.replace('/login')
				return
			}
		} catch {
			// Status re-check also failed, fall back to the normal error message
		}
		ElMessage.error(e?.message || t('common.requestFailed'))
	} finally {
		loading.value = false
	}
}
</script>

<style scoped lang="scss">
.login-page {
	display: flex;
	align-items: center;
	justify-content: center;
	min-height: 100vh;
	background: var(--bg-page);
}

.login-card {
	width: 400px;
	padding: 48px 40px 32px;
	background: var(--bg-card);
	border-radius: 12px;
	box-shadow: 0 4px 24px rgb(0 0 0 / 6%);
}

.login-header {
	margin-bottom: 36px;
	text-align: center;
}

.login-logo {
	display: inline-flex;
	align-items: center;
	justify-content: center;
	width: 56px;
	height: 56px;
	margin-bottom: 16px;
	color: #fff;
	background: var(--grad-primary);
	border-radius: 14px;
}

.login-title {
	margin: 0;
	font-size: 22px;
	font-weight: 600;
	color: var(--text-strong);
}

.login-subtitle {
	margin: 8px 0 0;
	font-size: 13px;
	color: var(--text-muted);
}

.login-btn-item {
	margin-bottom: 0;
}

.login-btn {
	width: 100%;
}

.setup-footer {
	margin: 20px 0 0;
	text-align: center;
	font-size: 12.5px;
	color: var(--text-muted);
}
</style>
