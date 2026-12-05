// Copyright 2026 Myyurie (https://github.com/Myyurie)
import { i18n } from '@/i18n'

export const isExternalLink = (path: string): boolean => {
	return /^(https?:|mailto:|tel:)/.test(path)
}

export const validateEmail = (rule: any, value: any, callback: (e?: Error) => any) => {
	const reg =
		/^(([^<>()\[\]\\.,;:\s@"]+(\.[^<>()\[\]\\.,;:\s@"]+)*)|(".+"))@((\[[0-9]{1,3}\.[0-9]{1,3}\.[0-9]{1,3}\.[0-9]{1,3}\])|(([a-zA-Z\-0-9]+\.)+[a-zA-Z]{2,}))$/

	if (reg.test(value)) {
		callback()
	} else {
		callback(new Error(i18n.global.t('common.invalidEmail')))
	}
}

export const validatePassword = (rule: any, value: any, callback: (e?: Error) => any) => {
	if (value.length < 8) {
		callback(new Error(i18n.global.t('common.passwordTooShort', { len: 8 })))
	} else {
		callback()
	}
}

/** Password complexity: at least 8 characters, must contain both letters and digits (consistent with backend schemas/password_rules) */
export const validatePasswordStrength = (
	_rule: any,
	value: any,
	callback: (e?: Error) => any
) => {
	if (!value) {
		callback()
		return
	}
	if (value.length < 8) {
		callback(new Error(i18n.global.t('common.passwordTooShort', { len: 8 })))
		return
	}
	if (!/[A-Za-z]/.test(value) || !/[0-9]/.test(value)) {
		callback(new Error(i18n.global.t('common.passwordNeedLetterDigit')))
		return
	}
	callback()
}
