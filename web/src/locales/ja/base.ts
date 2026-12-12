// Copyright 2026 Myyurie (https://github.com/Myyurie)
/**
 * Japanese messages. Keys mirror locales/en/base.ts one-to-one.
 */
export default {
	// ===== Common =====
	common: {
		confirm: '確認',
		cancel: 'キャンセル',
		save: '保存',
		reset: 'リセット',
		search: '検索',
		refresh: '更新',
		loading: '読み込み中',
		empty: 'データなし',
		scrollLeft: '左へスクロール（マウスホイールも使用可能）',
		scrollRight: '右へスクロール（マウスホイールも使用可能）',
		underConstruction: 'このページは準備中です',
		refreshTokenFailed: 'トークンの更新に失敗しました',
		loginExpired: 'セッションの有効期限が切れました。再度ログインしてください',
		requestFailed: 'リクエストに失敗しました',
		networkError: 'ネットワークエラーです。しばらくしてから再度お試しください',
		invalidEmail: 'メールアドレスの形式が正しくありません',
		passwordTooShort: 'パスワードは{len}文字以上にしてください',
		passwordNeedLetterDigit: 'パスワードは英字と数字の両方を含めてください',
		close: '閉じる',
		operationFailed: '操作に失敗しました',
		gotIt: '了解しました',
		aiProviderMissing: 'AIプロバイダーが設定されていません',
		goConfigure: '設定へ移動',
		unit: {
			item: '件',
			count: '個',
			piece: '項目'
		}
	},


	// ===== Sidebar menu =====
	menu: {
		home: 'ホーム',
		overview: '概要',
		project: 'プロジェクト',
		projectList: 'マイプロジェクト',
		classification: 'ログ分類',
		logs: 'ログ',
		logQuery: 'ログ検索',
		analysis: '分析レポート',
		notification: '通知',
		notificationConfig: '設定',
		notificationChannel: 'チャネル',
		systemLog: 'システムログ',
		loginLog: 'ログインログ',
		operationLog: '操作ログ',
		settings: '設定',
		userManage: 'ユーザー管理',
		llmProvider: 'AIプロバイダー',
		systemConfig: 'システム設定',
		noChild: 'このメニューにはサブページがありません'
	},

	// ===== Layout shell =====
	shell: {
		refresh: '更新',
		pageRefreshed: 'ページを更新しました',
		expandSidebar: 'サイドバーを展開',
		collapseSidebar: 'サイドバーを折りたたむ',
		home: 'ホーム',
		refreshTab: 'このタブを更新',
		closeTab: 'このタブを閉じる',
		closeOtherTabs: '他のタブを閉じる',
		closeAllTabs: 'すべてのタブを閉じる'
	},

	// ===== User menu =====
	user: {
		changePassword: 'パスワード変更',
		changeLanguage: '言語',
		logout: 'ログアウト',
		loggedOut: 'ログアウトしました',
		notLoggedIn: 'ログインしていません',
		passwordChanged: 'パスワードを変更しました。再度ログインしてください。',
		languageZh: '简体中文',
		languageEn: 'English',
		languageJa: '日本語',
		themeLight: 'ライトモード',
		themeDark: 'ダークモード'
	},

	// ===== Overview =====
	overview: {
		title: '概要',
		updatedAt: '{time}に更新',

		kpi: {
			todayTotal: '本日のログ',
			todayError: '本日のエラー',
			todayWarn: '本日の警告',
			todaySent: '本日のアラート',
			projectCount: '有効なプロジェクト',
			monitoredFiles: '監視ファイル'
		},

		health: {
			panelTitle: '稼働状況',
			collectorTitle: 'ログ収集',
			collectorRunning: 'コレクターは正常に動作しています',
			collectorInit: 'コレクターを初期化中です。ログファイルをスキャンして登録しています',
			// Medium latency (yellow): above LATENCY_OK_SECONDS
			collectorFair: 'コレクターにやや遅延があります',
			badgeFair: '遅延が大きい',
			// Poor latency (orange): above LATENCY_SLOW_SECONDS
			collectorPoor: 'コレクターに大きな遅延があります',
			badgePoor: '遅延が非常に大きい',
			// Appends ", collection latency X" after {status}
			collectorWithLatency: '{status}、収集遅延 {latency}',
			collectorStopped: 'コレクターが動作していません。確認してください',
			badgeRunning: '稼働中',
			badgeInit: '初期化中',
			badgeStopped: '停止',
			diskTotal: '合計',
			diskFree: '空き',
			chUsed: 'ClickHouse使用量',
			diskLabel: 'ディスク {path}',
			cpuCores: '論理コア数',
			cpuLoad: '現在の負荷',
			cpuLabel: 'CPU負荷',
			memUsed: '使用中',
			memTotal: '合計',
			memLabel: 'メモリ'
		},

		trend: {
			title: '24時間のログ推移',
			subtitle: 'レベル別に積み上げ',
			empty: '過去24時間にログはありません',
			seriesUnit: '{value}件'
		},

		latestErrors: {
			title: '最新のエラー',
			more: 'すべて表示',
			empty: 'エラーログはありません'
		},

		latestNotifications: {
			title: '最近のアラート',
			empty: 'アラート履歴はありません',
			statusSent: '送信済み',
			statusFailed: '失敗'
		}
	},

	// ===== Backend error messages (keys match main/i18n/catalog.py) =====
	errors: {
		'error.internal': 'サーバー内部エラー',
		'error.validation.failed': 'リクエストパラメータが不正です',
		'error.auth.invalid_token': 'トークンが無効または期限切れです',
		'error.auth.session_expired': 'セッションの有効期限が切れました。再度ログインしてください',
		'error.auth.credentials_stale': '認証情報が無効になりました。再度ログインしてください',
		'error.auth.bad_credentials': 'ユーザー名またはパスワードが正しくありません',
		'error.auth.locked': '試行回数が多すぎます。アカウントは一時的にロックされています。しばらくしてから再度お試しください。',
		'error.permission.denied': '権限がありません',
		'error.permission.super_required': 'スーパー管理者権限が必要です',
		'error.not_found.project': 'プロジェクトが見つかりません',
		'error.not_found.resource': 'リソースが見つかりません',
		'error.project.type_immutable': 'プロジェクトの種類は作成後に変更できません',
		'error.project.container_no_root_path': 'コンテナ型プロジェクトではログのルートパスを使用しません',
		'error.project.container_no_rule_engine': 'コンテナ型プロジェクトではルールエンジンを使用しません',
		'error.classification.matcher_required':
			'マッチパターンとキーワードの少なくとも一方が必要です'
	}
}
