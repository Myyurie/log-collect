// Copyright 2026 Myyurie (https://github.com/Myyurie)
export default {
	log: {
		list: {
			title: 'ログ検索',
			total: '{total} 件',
			rangeSeparator: '〜',
			startTime: '開始時刻',
			endTime: '終了時刻',
			projectPlaceholder: 'すべてのプロジェクト',
			levelPlaceholder: 'すべてのレベル',
			filenamePlaceholder: 'ファイル名（* ? ワイルドカード対応）',
			contentPlaceholder: 'ログ内容に含む',
			contentRegexPlaceholder: 'ログ内容が正規表現に一致',
			contentRegexHint: '正規表現（RE2）',
			colTime: '時刻',
			colLevel: 'レベル',
			colProject: 'プロジェクト',
			colFilename: 'ファイル名',
			colContent: '内容',
			colAction: '操作',
			viewDetail: '詳細を表示',
			empty: '一致するログはありません',
			integratedBtn: '統合ビュー'
		},
		integrated: {
			title: '統合ビュー',
			total: '{total} 件',
			truncated: '結果が {max} 件を超えています。先頭の {max} 件を表示しています。フィルターを絞り込むか、上限を引き上げてください。',
			fileSearch: 'ファイル名を検索',
			selectAll: 'すべて選択',
			clearSelection: '選択をクリア',
			noFiles: 'ファイルがありません',
			allFiles: '既定ではすべてのファイル',
			contentSearch: '内容を検索',
			caseSensitive: '大文字と小文字を区別',
			regex: '正規表現',
			prevMatch: '前へ',
			nextMatch: '次へ',
			showFilename: 'ファイル名を表示',
			limit: '上限',
			matches: '{current} / {total}',
			noMatch: '一致なし',
			empty: '一致するログはありません'
		},
		detail: {
			avatar: 'L',
			title: 'ログ詳細',
			logTime: 'ログ時刻',
			project: 'プロジェクト',
			collectedAt: '収集時刻',
			filename: 'ファイル名',
			level: 'レベル',
			content: 'ログ内容',
			cleanedMessage: '整形済みメッセージ',
			extraFields: '追加フィールド',
			notFound: 'ログが見つからないか、期限切れです',
			id: 'ID: {id}'
		}
	}
}
