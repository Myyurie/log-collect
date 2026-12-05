<script setup lang="ts">
// Copyright 2026 Myyurie (https://github.com/Myyurie)
defineOptions({ name: "NotificationChannel" })
import { onMounted, reactive, ref } from 'vue'
import { useI18n } from 'vue-i18n'
import { ElMessage, ElMessageBox } from 'element-plus'
import FilterBar from '@/components/FilterBar/index.vue'
import '@/styles/list.scss'
import { useActivatedRefresh } from '@/composables/useActivatedRefresh'
import {
	deleteChannel,
	getChannelList,
	restoreChannel,
	type ChannelItem
} from '@/api/notification'
import ChannelSet from './channel-set.vue'

const { t } = useI18n()

// Channel type display names switch with the language; backend enum values stay unchanged
function typeLabel(type: string): string {
	return t(`notification.channelType.${type}`)
}

const keyword = ref('')
const page = ref(1)
const pageSize = ref(10)
const total = ref(0)
const loading = ref(false)
const rows = ref<ChannelItem[]>([])

async function fetchList() {
	loading.value = true
	try {
		const res = await getChannelList({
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

onMounted(fetchList)
useActivatedRefresh(fetchList)

// ========== Create / edit dialog ==========
const setDialogData = reactive({
	visible: false,
	data: null as ChannelItem | null
})

function openEdit(row?: ChannelItem) {
	setDialogData.data = row ?? null
	setDialogData.visible = true
}

function onSaved() {
	ElMessage.success(setDialogData.data ? t('notification.channel.saved') : t('notification.channel.created'))
	fetchList()
}

// ========== Delete (soft delete) / restore ==========
async function removeRow(row: ChannelItem) {
	try {
		await ElMessageBox.confirm(
			t('notification.channel.deleteConfirm', { name: row.name }),
			t('notification.channel.deleteTitle'),
			{
				type: 'warning',
				confirmButtonText: t('notification.channel.delete'),
				cancelButtonText: t('common.cancel')
			}
		)
	} catch {
		return // user cancelled
	}
	try {
		await deleteChannel(row.id)
		ElMessage.success(t('notification.channel.deletedMsg'))
		// When deleting the only row left on the last page, step back one page
		if (rows.value.length === 1 && page.value > 1) page.value--
		fetchList()
	} catch {
		// Error toasts are shown centrally by the request interceptor
	}
}

async function restoreRow(row: ChannelItem) {
	try {
		await restoreChannel(row.id)
		ElMessage.success(t('notification.channel.restored', { name: row.name }))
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
					<h2 class="ph-title">{{ t('notification.channel.title') }}</h2>
					<span class="ph-pill">{{ t('notification.channel.total', { total }) }}</span>
				</div>

				<div class="card-tools">
					<div class="toolbar-right">
						<el-tooltip :content="t('notification.channel.create')" placement="top">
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
					:placeholder="t('notification.channel.searchPlaceholder')"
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
					<el-table-column prop="name" :label="t('notification.channel.colName')" min-width="180" show-overflow-tooltip />
					<el-table-column prop="type" :label="t('notification.channel.colType')" width="120">
						<template #default="{ row }">
							<el-tag size="small" effect="light">{{ typeLabel(row.type) }}</el-tag>
						</template>
					</el-table-column>
					<el-table-column prop="enabled" :label="t('notification.channel.colStatus')" width="90">
						<template #default="{ row }">
							<el-tag :type="row.enabled === 1 ? 'success' : 'info'" size="small" effect="light">
								{{ row.enabled === 1 ? t('notification.channel.enabled') : t('notification.channel.deleted') }}
							</el-tag>
						</template>
					</el-table-column>
					<el-table-column :label="t('notification.channel.colCreatedAt')" width="170">
						<template #default="{ row }">
							{{ fmtTime(row.created_at) }}
						</template>
					</el-table-column>
					<el-table-column :label="t('notification.channel.colActions')" width="140" fixed="right">
						<template #default="{ row }">
							<el-button link type="primary" size="small" @click="openEdit(row)">
								{{ t('notification.channel.edit') }}
							</el-button>
							<el-button
								v-if="row.enabled === 1"
								link
								type="danger"
								size="small"
								@click="removeRow(row)"
							>
								{{ t('notification.channel.delete') }}
							</el-button>
							<el-button v-else link type="primary" size="small" @click="restoreRow(row)">
								{{ t('notification.channel.restore') }}
							</el-button>
						</template>
					</el-table-column>
					<template #empty>
						<span>{{ t('notification.channel.empty') }}</span>
					</template>
				</el-table>

				<div class="pagination">
					<el-pagination
						v-model:current-page="page"
						v-model:page-size="pageSize"
						:total="total"
						:page-sizes="[10]"
						layout="total, prev, pager, next, jumper"
						background
						@current-change="onPageChange"
					/>
				</div>
			</div>
		</div>

		<ChannelSet v-model="setDialogData.visible" :data="setDialogData.data" @saved="onSaved" />
	</div>
</template>
