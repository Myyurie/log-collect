// Copyright 2026 Myyurie (https://github.com/Myyurie)
export default {
	analysis: {
		title: 'Analysis Reports',
		subtitle: 'AI analyzes the error logs from this time range and provides fixes',
		status: {
			running: 'Analyzing',
			done: 'Completed',
			failed: 'Failed'
		},

		tabs: {
			analyze: 'Analyze',
			history: 'History'
		},

		history: {
			total: '{total} total',
			colStatus: 'Status',
			colProject: 'Project',
			colCreator: 'Created by',
			colTimeRange: 'Log time range',
			colLevels: 'Levels',
			colKeywords: 'Keywords',
			colCounts: 'Matched / Issues',
			colCreatedAt: 'Submitted at',
			colAction: 'Actions',
			viewReport: 'View Report',
			failedTip: 'See failure reason',
			empty: 'No reports yet'
		},

		filter: {
			project: 'Project',
			projectPlaceholder: 'Select a project',
			timeRange: 'Time range',
			startTime: 'Start time',
			endTime: 'End time',
			rangeSeparator: 'to',
			levels: 'Log levels',
			levelsPlaceholder: 'Select log levels',
			keywords: 'Log keywords',
			keywordsPlaceholder: 'Type a keyword and press Enter; any keyword matching is enough',
			keywordAdd: 'Add',
			submit: 'Start Analysis',
			submitting: 'Analyzing…',
			resubmit: 'Resubmit',
			newAnalysis: 'New Analysis',
			viewReport: 'View Report'
		},

		preview: {
			title: 'Log Preview',
			total: '{total} total',
			overflow:
				'{total} logs matched, above the per-run limit of {limit}; only the first {limit} will be analyzed',
			empty: 'No logs match the current filters',
			hint: 'Latest 8 logs'
		},

		progress: {
			title: 'Analysis in progress',
			desc: 'Matched {total} logs, sending them to AI for feature extraction and root-cause analysis…',
			waiting: 'Loading logs and extracting features…',
			cancel: 'Cancel',
			doneDesc: 'Matched {total} logs, grouped into {groups} issues. View the report for details'
		},

		report: {
			summaryTitle: 'Overview',
			dialogTitle: 'Analysis Report',
			totalLogs: 'Matched logs',
			groupCount: 'Issues',
			finishedAt: 'Finished at',
			group: 'Issue',
			groupCountLabel: '{count} logs',
			feature: 'Common feature',
			noFeature: 'No feature value extracted',
			summary: 'Error summary',
			cause: 'Issue analysis',
			solution: 'Solution',
			viewLogs: 'View logs',
			viewSampleLog: 'View sample log',
			copyForAgent: 'Copy for Agent',
			copySuccess: 'Copied — paste it into your AI tool',
			copyFailed: 'Copy failed, please check clipboard permission',
			briefsCapped: 'Many logs — showing the first {count} only. Use Log Search with the same filters for the full range',
			sampleLabel: 'Representative log',
			empty: 'No issue groups were found'
		},

		error: {
			noProject: 'Please select a project first',
			noTime: 'Please select a time range',
			noLevels: 'Please select at least one log level',
			timeInvalid: 'Start time cannot be later than end time',
			noLogs: 'No logs match these filters, please adjust the time range or levels',
			prepareFailed: 'Failed to load the log preview, please try again'
		}
	}
}
