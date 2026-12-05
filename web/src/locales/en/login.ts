// Copyright 2026 Myyurie (https://github.com/Myyurie)
/** Login page and change-password dialog */
export default {
	login: {
		title: 'Log-Collect',
		subtitle: 'LogCollect Admin Console',
		usernamePlaceholder: 'Enter username',
		passwordPlaceholder: 'Enter password',
		usernameRequired: 'Please enter username',
		passwordRequired: 'Please enter password',
		submit: 'Sign In',
		forgot: 'Forgot password',
		forgotTitle: 'Forgot Password',
		forgotTip: 'Please contact the administrator to reset your password. Run this command:',
		copy: 'Copy command',
		copied: 'Command copied',
		copyFailed: 'Copy failed, please select and copy manually'
	},

	setup: {
		title: 'Initialize Super Admin',
		subtitle: 'First-time setup: create the super admin account',
		email: 'Email',
		emailPlaceholder: 'Enter email (used as login account)',
		emailRequired: 'Please enter email',
		emailInvalid: 'Invalid email format',
		password: 'Password',
		passwordPlaceholder: 'Enter password',
		passwordRequired: 'Please enter password',
		confirm: 'Confirm Password',
		confirmPlaceholder: 'Enter password again',
		confirmRequired: 'Please confirm the password',
		confirmMismatch: 'The two passwords do not match',
		submit: 'Complete Setup',
		success: 'Setup complete, please sign in',
		footerHint: 'After setup, sign in with this email and password'
	},

	password: {
		avatar: 'PW',
		subtitle: 'You will need to sign in again after changing',
		old: 'Current Password',
		oldPlaceholder: 'Enter current password',
		oldRequired: 'Please enter current password',
		new: 'New Password',
		newRequired: 'Please enter new password',
		lengthHint: '8 to 128 characters, with letters and digits',
		confirm: 'Confirm New Password',
		confirmPlaceholder: 'Enter new password again',
		confirmRequired: 'Please confirm the new password',
		mismatch: 'The two passwords do not match',
		submit: 'Change Password'
	},
}
