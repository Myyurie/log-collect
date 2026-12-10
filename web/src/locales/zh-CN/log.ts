// Copyright 2026 Myyurie (https://github.com/Myyurie)
export default {
	log: {
		list: {
			title: '日志查询',
			total: '共 {total} 条',
			rangeSeparator: '至',
			startTime: '开始时间',
			endTime: '结束时间',
			projectPlaceholder: '全部项目',
			levelPlaceholder: '全部级别',
			filenamePlaceholder: '文件名（支持 * ?通配符）',
			contentPlaceholder: '日志内容包含',
			contentRegexPlaceholder: '日志内容匹配正则',
			contentRegexHint: '正则表达式（RE2）',
			colTime: '时间',
			colLevel: '级别',
			colProject: '项目',
			colFilename: '文件名',
			colContent: '内容',
			colAction: '操作',
			viewDetail: '查看详情',
			empty: '没有符合条件的日志',
			integratedBtn: '整合查看'
		},
		integrated: {
			title: '整合查看',
			total: '共 {total} 条',
			truncated: '结果超过 {max} 条，仅显示前 {max} 条，请缩小筛选范围或调高条数上限',
			fileSearch: '搜索文件名',
			selectAll: '全选',
			clearSelection: '清除选中',
			noFiles: '无文件',
			allFiles: '默认查全部文件',
			contentSearch: '搜索内容',
			caseSensitive: '区分大小写',
			regex: '正则表达式',
			prevMatch: '上一个',
			nextMatch: '下一个',
			showFilename: '显示文件名',
			limit: '条数上限',
			matches: '{current} / {total}',
			noMatch: '无匹配',
			empty: '没有符合条件的日志'
		},
		detail: {
			avatar: '志',
			title: '日志详情',
			logTime: '日志时间',
			project: '所属项目',
			collectedAt: '采集时间',
			filename: '文件名',
			level: '级别',
			content: '日志内容',
			cleanedMessage: '清洗后消息',
			extraFields: '扩展字段',
			notFound: '日志不存在或已过期',
			id: 'ID：{id}'
		}
	}
}
