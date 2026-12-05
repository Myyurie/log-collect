<template>
	<el-dialog
		v-model="visible"
		width="900px"
		top="6vh"
		destroy-on-close
		:close-on-click-modal="false"
	>
		<template #header>
			<div class="files-dlg-head">
				<span class="files-dlg-title">{{ t('project.list.filesTitle') }}</span>
				<span class="files-dlg-sub">{{ projectName }}</span>
			</div>
		</template>

		<!-- FilterBar has its own 20px padding + track left padding; cancel it here so the input aligns with the table's left edge -->
		<FilterBar class="files-search" :bordered="false">
			<el-input
				v-model="keywordInput"
				class="files-search-input"
				:placeholder="t('project.list.files.searchPlaceholder')"
				clearable
				@keyup.enter="search"
				@clear="search"
			/>
			<el-button type="primary" @click="search">
				<el-icon><Search /></el-icon>
				<span>{{ t('project.list.files.search') }}</span>
			</el-button>
			<el-button @click="reset">{{ t('common.reset') }}</el-button>
		</FilterBar>

		<el-table
			v-loading="loading"
			:data="rows"
			stripe
			max-height="52vh"
			style="width: 100%"
			:border="false"
			scrollbar-always-on
		>
			<el-table-column prop="host_path" :label="t('project.list.files.colPath')" min-width="380" show-overflow-tooltip />
			<el-table-column :label="t('project.list.files.colUpdatedAt')" width="170">
				<template #default="{ row }">{{ fmtTime(row.updated_at) }}</template>
			</el-table-column>
			<el-table-column prop="record_count" :label="t('project.list.files.colRecords')" width="120" align="center" />
			<template #empty>
				<span>{{ t('project.list.files.empty') }}</span>
			</template>
		</el-table>

		<div class="files-pagination">
			<el-pagination
				v-model:current-page="page"
				v-model:page-size="pageSize"
				:total="total"
				:page-sizes="[10, 20, 50, 100]"
				layout="sizes, prev, pager, next, jumper"
				background
				@current-change="fetchFiles"
				@size-change="onSizeChange"
			/>
		</div>
	</el-dialog>
</template>

<script setup lang="ts">
// Copyright 2026 Myyurie (https://github.com/Myyurie)
import { computed, reactive, ref, watch } from 'vue'
import { useI18n } from 'vue-i18n'
import FilterBar from '@/components/FilterBar/index.vue'
import { getProjectFiles, type ProjectFileItem } from '@/api/project'

/** Project monitored-file details dialog. When opened, the parent passes projectId / projectName. */
const props = defineProps<{
	modelValue: boolean
	projectId: string
	projectName: string
}>()

const emit = defineEmits<{ (e: 'update:modelValue', value: boolean): void }>()

const visible = computed({
	get: () => props.modelValue,
	set: value => emit('update:modelValue', value)
})

const { t } = useI18n()

const keywordInput = ref('')
const page = ref(1)
const pageSize = ref(10)
const total = ref(0)
const loading = ref(false)
const rows = ref<ProjectFileItem[]>([])
// Committed search term (separate from the input box, to avoid a request on every keystroke)
const keyword = ref('')

async function fetchFiles() {
	if (!props.projectId) return
	loading.value = true
	try {
		const res = await getProjectFiles(props.projectId, {
			skip: (page.value - 1) * pageSize.value,
			limit: pageSize.value,
			keyword: keyword.value.trim() || undefined
		})
		rows.value = res.data.items ?? []
		total.value = res.data.total ?? 0
	} catch {
		// Error toasts are shown centrally by the request interceptor
	} finally {
		loading.value = false
	}
}

function search() {
	keyword.value = keywordInput.value
	page.value = 1
	fetchFiles()
}

function reset() {
	keywordInput.value = ''
	keyword.value = ''
	page.value = 1
	fetchFiles()
}

function onSizeChange(size: number) {
	pageSize.value = size
	page.value = 1
	fetchFiles()
}

// Each open starts from page one with an empty search, avoiding leftover state from the previous project
watch(
	() => props.modelValue,
	open => {
		if (!open) return
		keywordInput.value = ''
		keyword.value = ''
		page.value = 1
		pageSize.value = 10
		total.value = 0
		rows.value = []
		fetchFiles()
	}
)

function fmtTime(value: string | null): string {
	if (!value) return '-'
	return value.replace('T', ' ').slice(0, 19)
}
</script>

<style scoped lang="scss">
.files-dlg-head {
	display: flex;
	align-items: baseline;
	gap: 10px;
}

.files-dlg-title {
	font-size: 16px;
	font-weight: 600;
	color: var(--text-title, #1d2129);
}

.files-dlg-sub {
	font-size: 13px;
	color: var(--text-muted, #86909c);
}

/* Cancel FilterBar's built-in left/right padding so the input's left edge lines up with the table */
.files-search {
	padding-left: 0;
	padding-right: 0;
	margin: 0 0 12px;

	:deep(.bar-track) {
		padding-left: 0;
	}
}

.files-search-input {
	flex: 0 0 260px;
	width: 260px;

	:deep(.el-input__suffix) {
		right: 8px;
	}
}

.files-pagination {
	display: flex;
	justify-content: flex-end;
	margin-top: 12px;
}
</style>
