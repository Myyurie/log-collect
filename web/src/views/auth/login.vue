<template>
	<div class="login-page">
		<div class="login-card">
			<div class="login-header">
				<div class="login-logo">
					<el-icon :size="26"><Monitor /></el-icon>
				</div>
				<h1 class="login-title">{{ t('login.title') }}</h1>
				<p class="login-subtitle">{{ t('login.subtitle') }}</p>
			</div>

			<el-form
				ref="formRef"
				:model="form"
				:rules="rules"
				size="large"
				@keyup.enter="handleLogin"
			>
				<el-form-item prop="username">
					<el-input
						v-model="form.username"
						:placeholder="t('login.usernamePlaceholder')"
						:prefix-icon="User"
						clearable
						autocomplete="username"
					/>
				</el-form-item>
				<el-form-item prop="password">
					<el-input
						v-model="form.password"
						type="password"
						:placeholder="t('login.passwordPlaceholder')"
						:prefix-icon="Lock"
						show-password
						autocomplete="current-password"
					/>
				</el-form-item>
				<div class="login-forgot">
					<el-button link type="primary" @click="forgotVisible = true">
						{{ t('login.forgot') }}
					</el-button>
				</div>
				<el-form-item class="login-btn-item">
					<el-button
						class="login-btn"
						type="primary"
						:loading="loading"
						@click="handleLogin"
					>
						{{ t('login.submit') }}
					</el-button>
				</el-form-item>
			</el-form>
		</div>

		<el-dialog
			v-model="forgotVisible"
			:title="t('login.forgotTitle')"
			width="460px"
			align-center
		>
			<p class="forgot-tip">{{ t('login.forgotTip') }}</p>
			<div class="forgot-command">
				<code>{{ RESET_SUPER_PASSWORD_COMMAND }}</code>
				<el-button link type="primary" @click="copyCommand">{{ t('login.copy') }}</el-button>
			</div>
			<template #footer>
				<el-button type="primary" @click="forgotVisible = false">
					{{ t('common.gotIt') }}
				</el-button>
			</template>
		</el-dialog>
	</div>
</template>

<script setup lang="ts">
// Copyright 2026 Myyurie (https://github.com/Myyurie)
import { computed, reactive, ref } from 'vue'
import { useRouter } from 'vue-router'
import { useI18n } from 'vue-i18n'
import { ElMessage } from 'element-plus'
import type { FormInstance, FormRules } from 'element-plus'
import { User, Lock, Monitor } from '@element-plus/icons-vue'
import { userStore } from '@/store/modules/user'
import { RESET_SUPER_PASSWORD_COMMAND } from '@/consts/auth'
import { copyText } from '@/utils/tool'

const router = useRouter()
const { t } = useI18n()
const formRef = ref<FormInstance>()
const loading = ref(false)
const forgotVisible = ref(false)
const store = userStore()

const form = reactive({
	username: '',
	password: '',
})

// rules must follow the active language: use computed so validation messages switch too
const rules = computed<FormRules>(() => ({
	username: [{ required: true, message: t('login.usernameRequired'), trigger: 'blur' }],
	password: [{ required: true, message: t('login.passwordRequired'), trigger: 'blur' }],
}))

async function handleLogin() {
	const valid = await formRef.value?.validate().catch(() => false)
	if (!valid) return

	loading.value = true
	try {
		await store.loginAction({
			username: form.username.trim(),
			password: form.password,
		})
		router.replace('/')
	} catch {
		// Error toasts are shown centrally by the request interceptor
	} finally {
		loading.value = false
	}
}

async function copyCommand() {
	const ok = await copyText(RESET_SUPER_PASSWORD_COMMAND)
	if (ok) ElMessage.success(t('login.copied'))
	else ElMessage.error(t('login.copyFailed'))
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

.login-forgot {
	display: flex;
	justify-content: flex-end;
	margin: -8px 0 16px;
}

.forgot-tip {
	margin: 0 0 12px;
	font-size: 13px;
	line-height: 1.6;
	color: var(--text-label);
}

.forgot-command {
	display: flex;
	align-items: center;
	gap: 10px;
	padding: 10px 12px;
	background: var(--fill-subtle);
	border: 1px solid var(--line-field);
	border-radius: 8px;

	code {
		flex: 1;
		min-width: 0;
		font-family: ui-monospace, SFMono-Regular, Menlo, Consolas, monospace;
		font-size: 12.5px;
		line-height: 1.5;
		color: var(--text-strong);
		word-break: break-all;
		user-select: all;
	}
}
</style>
