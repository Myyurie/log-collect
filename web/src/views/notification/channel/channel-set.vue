<template>
	<el-dialog
		v-model="visible"
		width="760px"
		top="6vh"
		destroy-on-close
		:show-close="false"
		class="example-set-dialog"
		:close-on-click-modal="false"
		:close-on-press-escape="false"
	>
		<template #header>
			<div class="dlg-header">
				<div class="dlg-avatar">{{ step === 'pick' ? t('notification.channel.avatarPick') : typeLabel(activeType).slice(0, 1) }}</div>

				<div class="dlg-heading">
					<div class="dlg-title-row">
						<h3 class="dlg-title">{{ title }}</h3>
						<span v-if="isEdit" class="dlg-pill">{{ form.name }}</span>
					</div>
					<p class="dlg-subtitle">{{ subtitle }}</p>
				</div>

				<button class="dlg-close" type="button" :title="t('common.close')" @click="visible = false">
					<el-icon><Close /></el-icon>
				</button>
			</div>
		</template>

		<!-- Step container: forward slides in from the right, back slides out in reverse -->
		<Transition :name="slideName" mode="out-in">
			<div v-if="step === 'pick'" key="pick" class="channel-picker">
				<div class="cp-title-row">
					<span class="cp-hint">{{ t('notification.channel.pickHint') }}</span>

					<div class="cp-title-actions">
						<!-- Expand animation: width 0 -> 220px, spreading leftward from the right-side button -->
						<div class="cp-search" :class="{ 'is-open': searchOpen }">
							<el-input
								v-model="searchKeyword"
								class="cp-search-input"
								:placeholder="t('notification.channel.searchPlaceholderPick')"
								clearable
								@keyup.esc="toggleSearch"
							/>
						</div>
						<button
							class="cp-search-btn"
							type="button"
							:class="{ active: searchOpen }"
							:title="searchOpen ? t('notification.channel.collapseSearch') : t('notification.channel.searchChannel')"
							@click="toggleSearch"
						>
							<el-icon><Search /></el-icon>
						</button>
					</div>
				</div>

				<div class="cp-list">
					<button
						v-for="opt in filteredOptions"
						:key="opt.value"
						type="button"
						class="cp-option"
						:class="{ active: pickedType === opt.value }"
						@click="pickAndGo(opt.value)"
					>
						<span class="cp-opt-icon">
							<el-icon><component :is="opt.icon" /></el-icon>
						</span>
						<span class="cp-opt-copy">
							<span class="cp-opt-name">{{ typeLabel(opt.value) }}</span>
							<span class="cp-opt-desc">{{ typeDesc(opt.value) || opt.value }}</span>
						</span>
						<el-icon v-if="pickedType === opt.value" class="cp-opt-check"><Check /></el-icon>
					</button>

					<div v-if="!filteredOptions.length" class="cp-empty">{{ t('notification.channel.noMatch') }}</div>
				</div>
			</div>

			<div v-else key="config" class="config-pane">
				<!-- Config-step top bar: provide a re-pick entry when going back is allowed -->
				<div v-if="canGoBack" class="config-bar">
					<button class="cp-back-btn" type="button" @click="backToPick">
						<el-icon><ArrowLeft /></el-icon>
						<span>{{ t('notification.channel.backToPick') }}</span>
					</button>
					<span class="cp-hint">{{ t('notification.channel.backHint') }}</span>
				</div>

				<el-form
					ref="formRef"
					:model="form"
					:rules="formRules"
					label-position="top"
					@submit.prevent
				>
					<div class="field">
						<el-form-item :label="t('notification.channel.name')" prop="name">
							<el-input
								v-model="form.name"
								:placeholder="t('notification.channel.namePlaceholder')"
								maxlength="64"
								show-word-limit
								size="large"
								clearable
								@input="nameTouched = true"
							/>
						</el-form-item>
					</div>
				</el-form>

				<!-- Dynamically mount each channel's own config child component; the child only renders fields, and this component handles submit uniformly -->
				<component
					:is="configComponent"
					v-if="configComponent"
					ref="configRef"
					:config="configValue"
					@update:config="configValue = $event"
				/>
				<div v-else class="cp-empty">{{ t('notification.channel.noConfig') }}</div>
			</div>
		</Transition>

		<template #footer>
			<div class="dlg-footer">
				<span class="footer-hint">{{ footerHint }}</span>
				<div class="footer-actions">
					<el-button
						v-if="step === 'config'"
						size="large"
						class="test-btn"
						:loading="testing"
						@click="runTest"
					>
						{{ t('notification.channel.test') }}
					</el-button>
					<el-button size="large" @click="visible = false">{{ t('common.cancel') }}</el-button>
					<el-button
						v-if="step === 'config'"
						size="large"
						type="primary"
						:loading="loading"
						@click="submit"
					>
						{{ isEdit ? t('common.save') : t('notification.channel.confirmCreate') }}
					</el-button>
				</div>
			</div>
		</template>
	</el-dialog>
</template>

<script setup lang="ts">
// Copyright 2026 Myyurie (https://github.com/Myyurie)
import { computed, onMounted, reactive, ref, watch, type Component } from 'vue'
import { useI18n } from 'vue-i18n'
import { ElMessage } from 'element-plus'
import '@/styles/set.scss'
import '@/styles/picker.scss'
import {
	createChannel,
	getChannelOptions,
	testChannel,
	updateChannel,
	type ChannelItem,
	type ChannelOption
} from '@/api/notification'
import EmailConfig from './components/email-config.vue'
import DiscordConfig from './components/discord-config.vue'
import SlackConfig from './components/slack-config.vue'
import MattermostConfig from './components/mattermost-config.vue'
import GoogleChatConfig from './components/googlechat-config.vue'
import MSTeamsConfig from './components/msteams-config.vue'
import TwitchConfig from './components/twitch-config.vue'
import WebhookConfig from './components/webhook-config.vue'
import FeishuConfig from './components/feishu-config.vue'
import DingTalkConfig from './components/dingtalk-config.vue'
import WeComConfig from './components/wecom-config.vue'

// Channel type -> config child component. To add a channel, write a child component and add an entry in
// CHANNEL_TYPES of src/api/notification.ts; registering one line here is enough.
const CONFIG_COMPONENTS: Record<string, Component> = {
	email: EmailConfig,
	feishu: FeishuConfig,
	dingtalk: DingTalkConfig,
	wecom: WeComConfig,
	discord: DiscordConfig,
	slack: SlackConfig,
	mattermost: MattermostConfig,
	googlechat: GoogleChatConfig,
	msteams: MSTeamsConfig,
	twitch: TwitchConfig,
	webhook: WebhookConfig
}

const props = defineProps<{
	modelValue: boolean
	data?: ChannelItem | null
}>()

const emit = defineEmits<{
	(e: 'update:modelValue', value: boolean): void
	(e: 'saved'): void
}>()

const visible = computed({
	get: () => props.modelValue,
	set: value => emit('update:modelValue', value)
})

const isEdit = computed(() => Boolean(props.data?.id))

const { t } = useI18n()

// Channel type display names and descriptions switch with the language; backend enum values stay unchanged
function typeLabel(type: string): string {
	return t(`notification.channelType.${type}`)
}

function typeDesc(type: string): string {
	return t(`notification.channelTypeDesc.${type}`)
}

// When editing, the type is fixed and can't go back; the create flow can go back and re-pick
const canGoBack = computed(() => !isEdit.value)

const step = ref<'pick' | 'config'>('pick')
// Slide direction: forward (pick type -> config) slides in from the right, back in reverse
const slideName = ref('slide-forward')
const pickedType = ref('')
const searchOpen = ref(false)
const searchKeyword = ref('')
const options = ref<ChannelOption[]>([])
const loading = ref(false)
const testing = ref(false)
const formRef = ref()
// Current channel config child component instance; call its validate() before submitting
const configRef = ref<{ validate?: () => Promise<boolean> } | null>(null)

const form = reactive({ name: '' })
const configValue = ref<Record<string, any>>({})
// Once the user manually changed the name, don't auto-rename when switching channel type
const nameTouched = ref(false)

const formRules = computed(() => ({
	name: [
		{ required: true, message: t('notification.channel.nameRequired'), trigger: 'blur' },
		{ min: 1, max: 64, message: t('notification.channel.nameLength'), trigger: 'blur' }
	]
}))

// Currently effective type: the picked state takes priority, otherwise the edit target's type
const activeType = computed(() => pickedType.value || props.data?.type || '')
const configComponent = computed<Component | undefined>(
	() => CONFIG_COMPONENTS[activeType.value]
)

const title = computed(() => {
	if (step.value === 'pick') return t('notification.channel.titlePick')
	return isEdit.value
		? t('notification.channel.titleEdit', { type: typeLabel(activeType.value) })
		: t('notification.channel.titleConfig', { type: typeLabel(activeType.value) })
})

const subtitle = computed(() =>
	step.value === 'pick'
		? t('notification.channel.subtitlePick')
		: t('notification.channel.subtitleConfig', {
				type: typeLabel(activeType.value),
				code: activeType.value
			})
)

const footerHint = computed(() => {
	if (step.value === 'pick') return ''
	return isEdit.value ? t('notification.channel.typeImmutable') : ''
})

const filteredOptions = computed(() => {
	const kw = searchKeyword.value.trim().toLowerCase()
	if (!kw) return options.value
	return options.value.filter(
		o =>
			o.label.toLowerCase().includes(kw) || o.value.toLowerCase().includes(kw)
	)
})

async function fetchOptions() {
	if (options.value.length) return
	try {
		const res = await getChannelOptions()
		options.value = res.data.channels ?? []
	} catch {
		// Error toasts are shown centrally by the request interceptor
	}
}

onMounted(fetchOptions)

function toggleSearch() {
	searchOpen.value = !searchOpen.value
	if (!searchOpen.value) searchKeyword.value = ''
}

// Selecting goes straight to the config page; no "next" button needed
function pickAndGo(type: string) {
	// When changing type, the old config's keys are meaningless for the new channel, so clear them; re-entering the same type keeps filled values
	if (pickedType.value && pickedType.value !== type) configValue.value = {}
	pickedType.value = type
	slideName.value = 'slide-forward'
	step.value = 'config'
	// If the user hasn't manually renamed, the default name follows the channel type (Email Alert Channel -> Feishu Alert Channel)
	if (!nameTouched.value) {
		form.name = t('notification.channel.defaultName', { type: typeLabel(type) })
	}
}

// Go back and re-pick: the filled name and config stay locally and remain usable after re-picking
function backToPick() {
	slideName.value = 'slide-back'
	step.value = 'pick'
}

// Rebuild from the passed-in data on every open; clear leftover state after closing
watch(
	() => props.modelValue,
	async open => {
		if (!open) return
		await fetchOptions()
		searchOpen.value = false
		searchKeyword.value = ''

		if (props.data?.id) {
			// Edit: the type is fixed; go straight to the config page
			pickedType.value = ''
			step.value = 'config'
			form.name = props.data.name
			configValue.value = { ...(props.data.config ?? {}) }
		} else {
			// Create: start by picking a type, and reset "whether the name was manually changed"
			pickedType.value = ''
			step.value = 'pick'
			form.name = ''
			configValue.value = {}
		}
		nameTouched.value = false
		requestAnimationFrame(() => formRef.value?.clearValidate())
	}
)

// When moving from the pick page to the config page, if the name is still empty, prefill one from the channel label
watch(step, value => {
	if (value === 'config' && !form.name) {
		form.name = t('notification.channel.defaultName', { type: typeLabel(activeType.value) })
	}
})

function submit() {
	formRef.value?.validate(async (valid: boolean) => {
		if (!valid || loading.value || !activeType.value) return

		// Each channel's field validation lives in the child form, which the parent form can't reach; run it separately
		const configValid = (await configRef.value?.validate?.()) ?? true
		if (!configValid) return

		loading.value = true
		try {
			if (isEdit.value && props.data) {
				await updateChannel(props.data.id, {
					name: form.name.trim(),
					config: configValue.value
				}, true)
			} else {
				await createChannel({
					name: form.name.trim(),
					type: activeType.value,
					config: configValue.value
				}, true)
			}
			visible.value = false
			emit('saved')
		} catch {
			// Error toasts are shown centrally by the request interceptor; keep the dialog open so the user can fix the config
		} finally {
			loading.value = false
		}
	})
}

// Test: don't persist; actually send a test message with the current form config to verify the channel connects
async function runTest() {
	if (testing.value || !activeType.value) return
	// Validate only the channel config fields (name is irrelevant to the test, don't block on it)
	const configValid = (await configRef.value?.validate?.()) ?? true
	if (!configValid) return

	testing.value = true
	try {
		await testChannel({ type: activeType.value, config: configValue.value })
		ElMessage.success(t('notification.channel.testSuccess'))
	} catch {
		// The failure reason is shown centrally by the request interceptor; don't repeat it here
	} finally {
		testing.value = false
	}
}
</script>

<style scoped lang="scss">
.config-pane {
	display: flex;
	flex-direction: column;
}

/* Step switch: mode="out-in", leave then enter, to avoid the two screens overlapping when height jumps */
.slide-forward-enter-active,
.slide-forward-leave-active,
.slide-back-enter-active,
.slide-back-leave-active {
	transition: opacity 0.2s ease, transform 0.26s cubic-bezier(0.4, 0, 0.2, 1);
}

/* Forward: the config page slides in from the right, the pick page exits to the left */
.slide-forward-enter-from {
	opacity: 0;
	transform: translateX(40px);
}

.slide-forward-leave-to {
	opacity: 0;
	transform: translateX(-40px);
}

/* Back: reverse direction */
.slide-back-enter-from {
	opacity: 0;
	transform: translateX(-40px);
}

.slide-back-leave-to {
	opacity: 0;
	transform: translateX(40px);
}

/* Config-step top bar: back button on the left + explanatory text */
.config-bar {
	display: flex;
	align-items: center;
	gap: 10px;
	margin-bottom: 14px;
}

.cp-back-btn {
	display: flex;
	align-items: center;
	gap: 5px;
	padding: 8px 15px 8px 12px;
	border: 1px solid var(--line-strong);
	border-radius: var(--radius-md);
	background: var(--bg-page);
	color: var(--text-muted);
	font-size: 13px;
	cursor: pointer;
	transition:
		border-color 0.16s ease,
		background 0.16s ease,
		color 0.16s ease;

	&:hover {
		border-color: var(--line-hover);
		background: var(--primary-light);
		color: var(--primary-color);
	}
}

.footer-hint {
	font-size: 12px;
	color: var(--text-muted);
}

/* Test button: distinguished from cancel/save, using the secondary alert color */
.test-btn {
	color: var(--primary-color);
	border-color: var(--primary-color);

	&:hover,
	&:focus {
		color: var(--primary-color);
		border-color: var(--primary-color);
		background: var(--primary-light);
	}
}
</style>
