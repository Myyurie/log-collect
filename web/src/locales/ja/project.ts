// Copyright 2026 Myyurie (https://github.com/Myyurie)
/** Project management: project list, project edit dialog, AI helper panels */
export default {
	project: {
		list: {
			title: 'マイプロジェクト',
			count: '合計 {total} 件',
			newProject: '新規プロジェクト',
			searchPlaceholder: 'プロジェクト名、説明、ログルートパスを検索',
			cols: {
				name: 'プロジェクト名',
				source: 'ログソース',
				description: '説明',
				initLoad: '初期読み込み',
				status: 'ステータス',
				fileCount: '監視ファイル数',
				lastActive: '最終取得',
				createdAt: '作成日時',
				actions: '操作'
			},
			filesTitle: '監視ファイル',
			files: {
				colPath: 'ファイルパス',
				colUpdatedAt: '最終更新',
				colRecords: 'ログレコード',
				searchPlaceholder: 'ファイル名で検索',
				search: '検索',
				empty: 'ファイルがありません'
			},
			sourceContainer: 'docker-container: {name}',
			load: '読み込む',
			skip: 'スキップ',
			enabled: '有効',
			deleted: '削除済み',
			edit: '編集',
			classification: '分類',
			delete: '削除',
			restore: '復元',
			empty: 'プロジェクトはまだありません。右上の「新規プロジェクト」をクリックしてください。',
			saveSuccess: '保存しました',
			createSuccess: '作成しました',
			deletedSuccess: '削除しました',
			restored: '「{name}」を復元しました',
			deleteConfirm: 'プロジェクト「{name}」を削除しますか？一覧に表示されなくなります。',
			deleteTitle: '削除の確認',
			deleteButton: '削除'
		},

		set: {
			avatar: 'P',
			titleEdit: 'プロジェクトを編集',
			titleCreate: '新規プロジェクト',
			subtitle: 'プロジェクトの基本情報を入力してください。* の付いた項目は必須です。',
			tabBase: '基本情報',
			tabRule: 'ルールエンジン',
			name: 'プロジェクト名',
			namePlaceholder: 'プロジェクト名を入力',
			sourceType: 'プロジェクト種類',
			sourceTypeFile: 'ログファイル',
			sourceTypeContainer: 'Docker コンテナ',
			sourceTypeFileDesc: 'ホストのディレクトリからログを収集',
			sourceTypeContainerDesc: 'docker-api 経由でコンテナログを収集',
			typeLockHint: 'プロジェクト種類は作成後に変更できません',
			rootPath: 'ログルートパス',
			rootPathPlaceholder: '例：/var/log/myapp',
			container: 'コンテナ',
			containerPlaceholder: '収集するコンテナを選択',
			containerOption: '{label}（{state}）',
			stdoutLevel: 'デフォルトの stdout レベル',
			stderrLevel: 'デフォルトの stderr レベル',
			levelFallbackPlaceholder: '分類が一致しない場合に使用',
			initLoad: '過去のログを読み込む',
			initLoadMax: '読み込む過去ログの最大件数',
			initLoadMaxHint:
				'初回収集時に遡って補完する履歴の最大件数。0 = 現在の末尾からのみ開始',
			description: 'プロジェクトの説明',
			descriptionPlaceholder: 'プロジェクトの説明を入力（任意）',
			initOptions: {
				load: '読み込む',
				loadDesc: '起動時に過去のログを読み込む',
				skip: 'スキップ',
				skipDesc: '現在の末尾からのみ開始'
			},
			filenamePattern: 'ファイル名一致正規表現',
			aiAssistant: 'AI アシスタント',
			aiFilenameHint: 'ファイル名の例を提示すると、AI が一致する正規表現を生成します',
			filenamePatternPlaceholder:
				'例：\\.log$ は .log ファイルのみ。空 = ファイル名での絞り込みなし',
			splitPattern: 'ログ分割正規表現',
			aiSplitHint: 'ログ内容を貼り付けると、AI が入力内容を推測します',
			splitPatternPlaceholder:
				'空 = 改行で分割（1行につき1ログエントリ）',
			dateFormats: '日付形式（複数選択可）',
			dateFormatsHint:
				'独自の形式を追加できます。選択した形式は順番に試され、空またはどれも一致しない場合は収集時刻が使用されます。例（ホバーで形式を表示）：',
			dateFormatsPlaceholder: '形式を選択または入力してEnterを押してください。例：%H:%M:%S %Y-%m-%d',
			smartDate: 'スマート日付認識',
			smartDateTip: 'パス/ファイル名から自動認識',
			dateFormatsTip: 'ログ内容から照合',
			pathDateFormat: 'パス日付フォーマット（任意）',
			pathDateFormatPlaceholder: '例：%Y/%m/%d は /2026/12/02.log に一致',
			defaultLevel: 'デフォルトレベル',
			defaultLevelPlaceholder: '任意',
			defaultRuleName: 'デフォルトルール',
			clearRule: 'ルールエンジンをクリア',
			confirmCreate: '作成',
			rules: {
				nameRequired: 'プロジェクト名を入力してください',
				nameLength: '長さは1～64文字にしてください',
				rootPathRequired: 'ログルートパスを入力してください',
				rootPathMax: '512文字を超えることはできません',
				containerRequired: 'コンテナを選択してください',
				descriptionMax: '400文字を超えることはできません'
			},
			validationFailed: '先に「基本情報」の必須項目を入力してください',
			ruleEmptyConfirm: 'ルールエンジンを編集していません。このまま保存しますか？',
			ruleEmptyTitle: 'お知らせ',
			ruleEmptyConfirmButton: '保存',
			composeRestartTitle: '再起動が必要です',
			composeRestartConfirm:
				'ターミナルを開いて：<br/>' +
				'1. プロジェクトの <b>docker</b> ディレクトリへ <code>cd</code> する<br/>' +
				'2. <code>docker compose up -d app</code> を実行する<br/><br/>' +
				'これにより新しいログパスが適用されます。',
			composeRestartDone: '了解'
		},

		aiRule: {
			title: 'AI 支援入力',
			collapse: '折りたたむ',
			tip: 'ログ内容のブロック（ファイル全体、または先頭の数エントリのみ）を貼り付けてください。AI がログ分割正規表現と日付形式を推測します。結果はフォームに入力されるだけなので、保存前に変更できます。',
			placeholder:
				'ここにログ内容を貼り付けてください。例：\n2026-09-27 10:12:33 ERROR [order] create failed\n2026-09-27 10:12:34 INFO [order] created',
			analyzing: '分析中…',
			submit: '分析',
			reasonTag: '推論',
			emptyWarning: '先にログ内容を貼り付けてください',
			success: '分析が完了しました。フォームに入力しました。'
		},

		aiFilename: {
			title: 'AI ファイル名正規表現アシスタント',
			tip: 'ファイル名の例をいくつか提示すると、AI がフォーム用の一致する正規表現を導き出します。第1グループは収集対象のファイル（必須）、第2グループは除外するファイル（任意。例：.gz、.bak、他サービスのログ）です。',
			includeLabel: '一致させるファイル名',
			required: '必須',
			excludeLabel: '除外するファイル名',
			optional: '任意',
			includePlaceholder: '1行に1つ、例：\napp-2026-09-27.log\napp-2026-09-26.log',
			excludePlaceholder:
				'1行に1つ、例：\napp-2026-09-27.log.gz\napp-2026-09-27.log.bak',
			generating: '生成中…',
			submit: '生成して入力',
			emptyWarning: '少なくとも1つの一致対象ファイル名を提示してください',
			success: 'パターンを適用しました：{matched}/{total} 例に一致{extra}',
			misfire: '。なお {files} にも一致しました',
			listSeparator: ', '
		}
	}
}
