<script setup lang="ts">
// Copyright 2026 Myyurie (https://github.com/Myyurie)
defineOptions({ name: "LlmProvider" })
import { onMounted, reactive, ref } from 'vue'
import { ElMessage, ElMessageBox } from 'element-plus'
import { useI18n } from 'vue-i18n'
import FilterBar from '@/components/FilterBar/index.vue'
import '@/styles/list.scss'
import { useActivatedRefresh } from '@/composables/useActivatedRefresh'
import {
	deleteProvider,
	formatMeta,
	getProviderList,
	restoreProvider,
	setProviderSelected,
	type ProviderItem
} from '@/api/llmProvider'
import ProviderSet from './provider-set.vue'

const { t } = useI18n()

const keyword = ref('')
const page = ref(1)
const pageSize = ref(10)
const total = ref(0)
const loading = ref(false)
const rows = ref<ProviderItem[]>([])
/** The row currently toggling its active switch, to prevent repeated clicks */
const switching = ref('')

async function fetchList() {
	loading.value = true
	try {
		const res = await getProviderList({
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

function doSearch() {
	page.value = 1
	fetchList()
}

function resetSearch() {
	keyword.value = ''
	page.value = 1
	fetchList()
}

function onPageChange(p: number) {
	page.value = p
	fetchList()
}

function onSizeChange(size: number) {
	pageSize.value = size
	page.value = 1
	fetchList()
}

onMounted(fetchList)
useActivatedRefresh(fetchList)

// ========== Create / edit dialog ==========
const setDialogData = reactive({
	visible: false,
	data: null as ProviderItem | null
})

function openEdit(row?: ProviderItem) {
	setDialogData.data = row ?? null
	setDialogData.visible = true
}

function onSaved() {
	ElMessage.success(setDialogData.data ? t('llm.provider.saveSuccess') : t('llm.provider.createSuccess'))
	fetchList()
}

// ========== Active switch: enabling one automatically disables the other providers on the backend ==========
async function toggleSelected(row: ProviderItem, value: boolean) {
	if (!value && row.selected !== 1) return
	switching.value = row.id
	try {
		const res = await setProviderSelected(row.id, value)
		ElMessage.success(res.message || t('llm.provider.switchSuccess'))
		fetchList()
	} catch {
		// Error toasts are shown centrally by the request interceptor; the switch state is corrected by refetching
		fetchList()
	} finally {
		switching.value = ''
	}
}

// ========== Delete (soft delete) / restore ==========
async function removeRow(row: ProviderItem) {
	try {
		await ElMessageBox.confirm(
			t('llm.provider.deleteConfirm', { name: row.name }),
			t('llm.provider.deleteTitle'),
			{
				type: 'warning',
				confirmButtonText: t('llm.provider.delete'),
				cancelButtonText: t('common.cancel')
			}
		)
	} catch {
		return // user cancelled
	}
	try {
		await deleteProvider(row.id)
		ElMessage.success(t('llm.provider.deleted'))
		// When deleting the only row left on the last page, step back one page
		if (rows.value.length === 1 && page.value > 1) page.value--
		fetchList()
	} catch {
		// Error toasts are shown centrally by the request interceptor
	}
}

async function restoreRow(row: ProviderItem) {
	try {
		await restoreProvider(row.id)
		ElMessage.success(t('llm.provider.restored', { name: row.name }))
		fetchList()
	} catch {
		// Error toasts are shown centrally by the request interceptor
	}
}

function fmtTime(value: string | null): string {
	if (!value) return '-'
	return value.replace('T', ' ').slice(0, 19)
}
</script>

<template>
	<div class="example-list">
		<div class="table-card">
			<div class="card-head">
				<div class="ph-title-row">
					<h2 class="ph-title">{{ t('llm.provider.title') }}</h2>
					<span class="ph-pill">{{ t('llm.provider.total', { total }) }}</span>
				</div>

				<div class="card-tools">
					<div class="toolbar-right">
						<el-tooltip :content="t('llm.provider.create')" placement="top">
							<el-button circle @click="openEdit()">
								<el-icon><Plus /></el-icon>
							</el-button>
						</el-tooltip>
						<el-tooltip :content="t('common.refresh')" placement="top">
							<el-button circle @click="fetchList">
								<el-icon><Refresh /></el-icon>
							</el-button>
						</el-tooltip>
					</div>
				</div>
			</div>

			<FilterBar class="card-search" :bordered="false">
				<el-input
					v-model="keyword"
					:placeholder="t('llm.provider.searchPlaceholder')"
					class="search-input"
					clearable
					@keyup.enter="doSearch"
					@clear="doSearch"
				>
					<template #suffix>
						<el-button class="search-btn" type="primary" @click="doSearch">
							<el-icon><Search /></el-icon>
						</el-button>
					</template>
				</el-input>
				<el-button @click="resetSearch">{{ t('common.reset') }}</el-button>
			</FilterBar>

			<div class="table-wrap">
				<el-table
					v-loading="loading"
					:data="rows"
					stripe
					style="width: 100%"
					:border="false"
					scrollbar-always-on
				>
					<el-table-column prop="name" :label="t('llm.provider.name')" min-width="160" show-overflow-tooltip />
          <el-table-column :label="t('llm.provider.active')" width="90">
            <template #default="{ row }">
              <el-switch
                  :model-value="row.selected === 1"
                  :loading="switching === row.id"
                  :disabled="row.enabled !== 1"
                  @change="(v: any) => toggleSelected(row, Boolean(v))"
              />
            </template>
          </el-table-column>
					<el-table-column prop="base_url" :label="t('llm.provider.baseUrl')" min-width="220" show-overflow-tooltip />
					<el-table-column :label="t('llm.provider.currentModel')" min-width="150" show-overflow-tooltip>
						<template #default="{ row }">
							<span v-if="row.selected_model" class="model-text">{{ row.selected_model }}</span>
							<span v-else class="model-none">{{ t('llm.provider.notSelected') }}</span>
						</template>
					</el-table-column>
					<el-table-column :label="t('llm.provider.createdAt')" width="170">
						<template #default="{ row }">
							{{ fmtTime(row.created_at) }}
						</template>
					</el-table-column>
					<el-table-column :label="t('llm.provider.operation')" width="140" fixed="right">
						<template #default="{ row }">
							<el-button link type="primary" size="small" @click="openEdit(row)">
								{{ t('llm.provider.edit') }}
							</el-button>
							<el-button
								v-if="row.enabled === 1"
								link
								type="danger"
								size="small"
								@click="removeRow(row)"
							>
								{{ t('llm.provider.delete') }}
							</el-button>
							<el-button v-else link type="primary" size="small" @click="restoreRow(row)">
								{{ t('llm.provider.restore') }}
							</el-button>
						</template>
					</el-table-column>
					<template #empty>
						<span>{{ t('llm.provider.empty') }}</span>
					</template>
				</el-table>

				<div class="pagination">
					<el-pagination
						v-model:current-page="page"
						v-model:page-size="pageSize"
						:total="total"
						:page-sizes="[10, 20, 50]"
						layout="total, sizes, prev, pager, next, jumper"
						background
						@current-change="onPageChange"
						@size-change="onSizeChange"
					/>
				</div>
			</div>
		</div>

		<ProviderSet v-model="setDialogData.visible" :data="setDialogData.data" @saved="onSaved" />
	</div>
</template>

<style scoped lang="scss">
.model-text {
	font-size: 12.5px;
	color: var(--text-body);
}

.model-none {
	font-size: 12.5px;
	color: var(--text-faint);
}
</style>
