// Copyright 2026 Myyurie (https://github.com/Myyurie)
export default {
	setting: {
		system: {
			title: 'システム設定',
			sectionRetention: 'ログの保持',
			retentionDays: 'ログ保持期間（日）',
			retentionPlaceholder: '0 はクリーンアップなし',
			retentionHint: 'この日数を超えたログは定期的に削除されます。既定値 0 はログを永久に保持します。',
			daysUnit: '日',
			indefinite: 'クリーンアップなし（永久に保持）',
			save: '保存',
			saved: 'システム設定を保存しました',
			invalidRange: '保持期間は 0〜36500 の整数である必要があります'
		},
		dateRange: {
			to: '〜',
			start: '開始時刻',
			end: '終了時刻'
		},
		log: {
			total: '合計 {total}',
			time: '時刻',
			user: '操作者',
			result: '結果',
			success: '成功',
			failed: '失敗'
		},
		user: {
			title: 'ユーザー管理',
			total: '合計 {total}',
			create: '新規ユーザー',
			username: 'ユーザー名',
			selfTag: '本人',
			name: '名前',
			globalRole: 'グローバルロール',
			roleSuper: 'スーパー管理者',
			roleViewer: '読み取り専用',
			projectPerm: 'プロジェクト権限',
			permAll: 'すべてのプロジェクトで読み取り/書き込み',
			permNone: 'プロジェクト権限なし',
			permOverrides: '{count} 件を個別設定',
			status: 'ステータス',
			lastLogin: '最終ログイン',
			operation: '操作',
			edit: '編集',
			delete: '削除',
			empty: 'ユーザーはまだありません。右上のボタンから作成してください。',
			saveSuccess: '保存しました',
			createSuccess: '作成しました',
			enabled: '有効',
			disabled: '無効',
			deleteTitle: '削除の確認',
			deleteConfirm:
				'ユーザー「{name}」を削除しますか？アカウントは直ちに無効化され、サインインできなくなります。',
			deleted: '削除しました'
		},
		userSet: {
			avatar: 'U',
			editTitle: 'ユーザーを編集',
			createTitle: '新規ユーザー',
			subtitle: 'グローバルロールとプロジェクトごとの権限を設定します。* の付いた項目は必須です',
			tabBase: '基本情報',
			tabPerms: '権限',
			username: 'ユーザー名',
			name: '名前',
			globalRole: 'グローバルロール',
			usernamePlaceholder: 'ログインアカウント',
			passwordLabel: 'パスワード',
			passwordEditLabel: 'パスワードをリセット（空欄の場合は変更なし）',
			passwordPlaceholder: '8 文字以上で、英字と数字を含む',
			passwordEditPlaceholder: '変更しない場合は空欄のまま',
			optional: '任意',
			email: 'メールアドレス',
			roleSuperDesc: 'スーパー管理者（すべて読み取り/書き込み）',
			roleViewerDesc: '読み取り専用ユーザー（既定ではプロジェクトなし）',
			roleHint: 'スーパー管理者は既定ですべてのプロジェクトの読み取り/書き込みが可能で、プロジェクトごとの設定は不要です。読み取り専用ユーザーは既定でプロジェクト権限を持たず、個別に割り当てる必要があります。',
			superHint: 'スーパー管理者はすべてのプロジェクトに読み取り/書き込みでアクセスでき、プロジェクトごとの設定は不要です。',
			matrixCount: '{count} / {total} を読み取り/書き込みまたは読み取り専用に設定',
			matrixHint: '明示的に設定されていないプロジェクトでは、読み取り専用ユーザーに権限は付与されず、保存もされません。',
			noProjects: 'プロジェクトがありません',
			permRw: '読み取り/書き込み',
			permViewer: '読み取り専用',
			permNone: 'アクセスなし',
			saveEdit: '変更を保存',
			createConfirm: '作成',
			usernameRequired: 'ユーザー名を入力してください',
			usernameLength: '3〜64 文字',
			passwordRequired: 'パスワードを入力してください',
			passwordMin: '8 文字以上で、英字と数字の両方を含む',
			passwordNeedLetterDigit: 'パスワードには英字と数字の両方を含める必要があります',
			emailInvalid: 'メールアドレスの形式が正しくありません'
		},
		loginLog: {
			title: 'ログインログ',
			userPlaceholder: '操作者（完全一致）',
			client: 'クライアント',
			message: 'メッセージ',
			empty: '一致するログインログはありません'
		},
		operationLog: {
			title: '操作ログ',
			method: 'メソッド',
			path: 'エンドポイント',
			detail: '説明',
			empty: '一致する操作ログはありません'
		}
	}
}
