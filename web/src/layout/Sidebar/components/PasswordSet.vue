<template>
	<el-dialog
		v-model="visible"
		width="460px"
		top="12vh"
		destroy-on-close
		:show-close="false"
		class="example-set-dialog"
		:close-on-click-modal="false"
	>
		<template #header>
			<div class="dlg-header">
				<div class="dlg-avatar">{{ t('password.avatar') }}</div>
				<div class="dlg-heading">
					<div class="dlg-title-row">
						<h3 class="dlg-title">{{ t('user.changePassword') }}</h3>
					</div>
					<p class="dlg-subtitle">{{ t('password.subtitle') }}</p>
				</div>
				<button class="dlg-close" type="button" @click="visible = false" :title="t('common.close')">
					<el-icon><Close /></el-icon>
				</button>
			</div>
		</template>

		<el-form
			ref="formRef"
			:model="form"
			:rules="formRules"
			label-position="top"
			@submit.prevent
		>
			<div class="grid">
				<div class="field span-2">
					<el-form-item :label="t('password.old')" prop="old_password">
						<el-input
							v-model="form.old_password"
							type="password"
							:placeholder="t('password.oldPlaceholder')"
							show-password
							autocomplete="current-password"
						/>
					</el-form-item>
				</div>
				<div class="field span-2">
					<el-form-item :label="t('password.new')" prop="new_password">
						<el-input
							v-model="form.new_password"
							type="password"
							:placeholder="t('password.lengthHint')"
							show-password
							autocomplete="new-password"
						/>
					</el-form-item>
				</div>
				<div class="field span-2">
					<el-form-item :label="t('password.confirm')" prop="confirm_password">
						<el-input
							v-model="form.confirm_password"
							type="password"
							:placeholder="t('password.confirmPlaceholder')"
							show-password
							autocomplete="new-password"
							@keyup.enter="submit"
						/>
					</el-form-item>
				</div>
			</div>
		</el-form>

		<template #footer>
			<div class="dlg-footer">
				<div class="footer-actions">
					<el-button size="large" @click="visible = false">{{ t('common.cancel') }}</el-button>
					<el-button size="large" type="primary" :loading="loading" @click="submit">
						{{ t('password.submit') }}
					</el-button>
				</div>
			</div>
		</template>
	</el-dialog>
</template>

<script setup lang="ts">
// Copyright 2026 Myyurie (https://github.com/Myyurie)
import { computed, reactive, ref, watch } from 'vue'
import { useI18n } from 'vue-i18n'
import '@/styles/set.scss'
import { changePassword } from '@/api/auth'
import { validatePasswordStrength } from '@/utils/validate'

const props = defineProps<{ modelValue: boolean }>()

const emit = defineEmits<{
	(e: 'update:modelValue', value: boolean): void
	(e: 'success'): void
}>()

const visible = computed({
	get: () => props.modelValue,
	set: value => emit('update:modelValue', value)
})

const { t } = useI18n()
const formRef = ref()

const form = reactive({
	old_password: '',
	new_password: '',
	confirm_password: ''
})

const formRules = computed(() => ({
	old_password: [{ required: true, message: t('password.oldRequired'), trigger: 'blur' }],
	new_password: [
		{ required: true, message: t('password.newRequired'), trigger: 'blur' },
		{ validator: validatePasswordStrength, trigger: 'blur' }
	],
	confirm_password: [
		{ required: true, message: t('password.confirmRequired'), trigger: 'blur' },
		{
			validator: (_rule: any, value: string, callback: any) => {
				if (value !== form.new_password) {
					callback(new Error(t('password.mismatch')))
				} else {
					callback()
				}
			},
			trigger: 'blur'
		}
	]
}))

// Reset the form on each open, clear residual validation state when closed
watch(
	() => props.modelValue,
	open => {
		if (!open) return
		form.old_password = ''
		form.new_password = ''
		form.confirm_password = ''
		requestAnimationFrame(() => formRef.value?.clearValidate())
	}
)

const loading = ref(false)

function submit() {
	formRef.value?.validate(async (valid: boolean) => {
		if (!valid || loading.value) return
		loading.value = true
		try {
			await changePassword({
				old_password: form.old_password,
				new_password: form.new_password
			})
			visible.value = false
			emit('success')
		} catch {
			// Failure messages are shown by the request interceptor (e.g. "old password incorrect")
		} finally {
			loading.value = false
		}
	})
}
</script>
