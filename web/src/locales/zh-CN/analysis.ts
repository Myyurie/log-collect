// Copyright 2026 Myyurie (https://github.com/Myyurie)
export default {
	analysis: {
		title: '分析报告',
		subtitle: 'AI分析这段时间的错误日志并给出解决方式',
		status: {
			running: '分析中',
			done: '已分析完成',
			failed: '分析失败'
		},

		tabs: {
			analyze: '分析',
			history: '历史报告'
		},

		history: {
			total: '共 {total} 条',
			colStatus: '状态',
			colProject: '项目',
			colCreator: '创建人',
			colTimeRange: '日志时间范围',
			colLevels: '日志级别',
			colKeywords: '关键词',
			colCounts: '命中 / 问题组',
			colCreatedAt: '提交时间',
			colAction: '操作',
			viewReport: '查看报告',
			failedTip: '查看失败原因',
			empty: '暂无历史报告'
		},

		filter: {
			project: '项目',
			projectPlaceholder: '请选择项目',
			timeRange: '时间范围',
			startTime: '开始时间',
			endTime: '结束时间',
			rangeSeparator: '至',
			levels: '日志级别',
			levelsPlaceholder: '选择日志级别',
			keywords: '日志关键词',
			keywordsPlaceholder: '输入关键词后回车添加，可添加多组（命中任一即可）',
			keywordAdd: '添加',
			submit: '提交分析',
			submitting: '分析中…',
			resubmit: '重新提交',
			newAnalysis: '新的分析',
			viewReport: '查看分析报告'
		},

		preview: {
			title: '日志预览',
			total: '共 {total} 条',
			overflow: '日志数量 {total} 条，超过单次分析上限 {limit} 条，将只截取前 {limit} 条进行分析',
			empty: '当前筛选条件下没有日志',
			hint: '按最新时间展示前 8 条'
		},

			progress: {
				title: '分析进行中',
				desc: '已命中 {total} 条日志，正在交给 AI 抽取特征并归因，请稍候…',
				waiting: '正在读取日志并抽取特征…',
				cancel: '取消分析',
				doneDesc: '已命中 {total} 条日志，归并出 {groups} 组问题，可查看分析报告'
			},

		report: {
			summaryTitle: '问题概览',
			totalLogs: '命中日志',
			groupCount: '问题组数',
			finishedAt: '完成时间',
			dialogTitle: '分析报告',
			group: '问题组',
			groupCountLabel: '{count} 条日志',
			feature: '共同特征',
			noFeature: '未提取到特征值',
			summary: '错误摘要',
			cause: '问题分析',
			solution: '解决方式',
			viewLogs: '查看具体日志',
			viewSampleLog: '查看日志',
			copyForAgent: '复制给 Agent',
			copySuccess: '已复制到剪贴板，可直接粘贴给 AI 工具',
			copyFailed: '复制失败，请检查浏览器剪贴板权限',
			briefsCapped: '日志较多，此处仅列出前 {count} 条；完整范围请到日志查询页用相同条件查看',
			sampleLabel: '代表日志',
			empty: '本次分析未归并出问题组'
		},

		error: {
			noProject: '请先选择项目',
			noTime: '请选择时间范围',
			noLevels: '请至少选择一个日志级别',
			timeInvalid: '开始时间不能晚于结束时间',
			noLogs: '该筛选条件下没有日志，请调整时间范围或日志级别',
			prepareFailed: '读取日志预览失败，请稍后重试'
		}
	}
}
