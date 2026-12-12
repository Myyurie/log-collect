// Copyright 2026 Myyurie (https://github.com/Myyurie)
export default {
	analysis: {
		title: '分析レポート',
		subtitle: 'AI がこの期間のエラーログを分析し、修正案を提示します',
		status: {
			running: '分析中',
			done: '完了',
			failed: '失敗'
		},

		tabs: {
			analyze: '分析',
			history: '履歴'
		},

		history: {
			total: '{total} 件',
			colStatus: 'ステータス',
			colProject: 'プロジェクト',
			colCreator: '作成者',
			colTimeRange: 'ログ期間',
			colLevels: 'レベル',
			colKeywords: 'キーワード',
			colCounts: '一致 / 問題',
			colCreatedAt: '送信日時',
			colAction: '操作',
			viewReport: 'レポートを表示',
			failedTip: '失敗理由を表示',
			empty: 'レポートはまだありません'
		},

		filter: {
			project: 'プロジェクト',
			projectPlaceholder: 'プロジェクトを選択',
			timeRange: '期間',
			startTime: '開始時刻',
			endTime: '終了時刻',
			rangeSeparator: '〜',
			levels: 'ログレベル',
			levelsPlaceholder: 'ログレベルを選択',
			keywords: 'ログキーワード',
			keywordsPlaceholder: 'キーワードを入力して Enter を押してください。いずれかのキーワードが一致すれば対象です',
			keywordAdd: '追加',
			submit: '分析を開始',
			submitting: '分析中…',
			resubmit: '再送信',
			newAnalysis: '新規分析',
			viewReport: 'レポートを表示'
		},

		preview: {
			title: 'ログプレビュー',
			total: '{total} 件',
			overflow:
				'{total} 件のログが一致しました。1 回あたりの上限 {limit} 件を超えているため、先頭の {limit} 件のみを分析します',
			empty: '現在のフィルターに一致するログはありません',
			hint: '最新 8 件のログ'
		},

		progress: {
			title: '分析を実行中',
			desc: '{total} 件のログが一致しました。AI に送信して特徴抽出と根本原因の分析を行っています…',
			waiting: 'ログを読み込み、特徴を抽出しています…',
			cancel: 'キャンセル',
			doneDesc: '{total} 件のログが一致し、{groups} 個の問題に分類されました。詳細はレポートを表示してください'
		},

		report: {
			summaryTitle: '概要',
			dialogTitle: '分析レポート',
			totalLogs: '一致したログ',
			groupCount: '問題',
			finishedAt: '完了日時',
			group: '問題',
			groupCountLabel: '{count} 件のログ',
			feature: '共通の特徴',
			noFeature: '特徴値は抽出されませんでした',
			summary: 'エラーの概要',
			cause: '問題の分析',
			solution: '解決策',
			viewLogs: 'ログを表示',
			viewSampleLog: 'サンプルログを表示',
			copyForAgent: 'エージェント用にコピー',
			copySuccess: 'コピーしました。AI ツールに貼り付けてください',
			copyFailed: 'コピーに失敗しました。クリップボードの権限を確認してください',
			briefsCapped: 'ログが多数あります。先頭の {count} 件のみを表示しています。全期間を対象にするには、同じフィルターでログ検索を使用してください',
			sampleLabel: '代表的なログ',
			empty: '問題のグループは見つかりませんでした'
		},

		error: {
			noProject: '先にプロジェクトを選択してください',
			noTime: '期間を選択してください',
			noLevels: '少なくとも 1 つのログレベルを選択してください',
			timeInvalid: '開始時刻は終了時刻より後にできません',
			noLogs: 'このフィルターに一致するログはありません。期間またはレベルを調整してください',
			prepareFailed: 'ログプレビューの読み込みに失敗しました。もう一度お試しください'
		}
	}
}
