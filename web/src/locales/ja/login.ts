// Copyright 2026 Myyurie (https://github.com/Myyurie)
/** Login page and change-password dialog */
export default {
	login: {
		title: 'Log-Collect',
		subtitle: 'LogCollect 管理コンソール',
		usernamePlaceholder: 'ユーザー名を入力',
		passwordPlaceholder: 'パスワードを入力',
		usernameRequired: 'ユーザー名を入力してください',
		passwordRequired: 'パスワードを入力してください',
		submit: 'サインイン',
		forgot: 'パスワードを忘れた場合',
		forgotTitle: 'パスワードの再設定',
		forgotTip: 'パスワードをリセットするには管理者に連絡してください。次のコマンドを実行します:',
		copy: 'コマンドをコピー',
		copied: 'コマンドをコピーしました',
		copyFailed: 'コピーに失敗しました。手動で選択してコピーしてください'
	},

	setup: {
		title: 'スーパー管理者の初期設定',
		subtitle: '初回設定: スーパー管理者アカウントを作成します',
		email: 'メールアドレス',
		emailPlaceholder: 'メールアドレスを入力（ログインアカウントとして使用）',
		emailRequired: 'メールアドレスを入力してください',
		emailInvalid: 'メールアドレスの形式が正しくありません',
		password: 'パスワード',
		passwordPlaceholder: 'パスワードを入力',
		passwordRequired: 'パスワードを入力してください',
		confirm: 'パスワードの確認',
		confirmPlaceholder: 'パスワードを再入力',
		confirmRequired: 'パスワードを確認してください',
		confirmMismatch: 'パスワードが一致しません',
		submit: '設定を完了',
		success: '設定が完了しました。サインインしてください',
		footerHint: '設定後、このメールアドレスとパスワードでサインインします'
	},

	password: {
		avatar: 'PW',
		subtitle: '変更後は再度サインインが必要です',
		old: '現在のパスワード',
		oldPlaceholder: '現在のパスワードを入力',
		oldRequired: '現在のパスワードを入力してください',
		new: '新しいパスワード',
		newRequired: '新しいパスワードを入力してください',
		lengthHint: '8〜128文字、英字と数字を含む',
		confirm: '新しいパスワードの確認',
		confirmPlaceholder: '新しいパスワードを再入力',
		confirmRequired: '新しいパスワードを確認してください',
		mismatch: 'パスワードが一致しません',
		submit: 'パスワードを変更'
	},
}
