// Copyright 2026 Myyurie (https://github.com/Myyurie)
export default {
	LangKey: 'lang',
	// UI theme: light / dark
	ThemeKey: 'theme',
	TokenKey: 'token',
	RefreshTokenKey: 'refreshToken',
	TokenExpireAtKey: 'tokenExpireAt',
	SidebarOpenedKey: 'sidebarOpened',
	// id of a report the user actively dismissed via "New analysis"; after refresh, reading this id no longer auto-displays it
	AnalysisDismissedKey: 'analysisDismissedId',
	// Opened tab addresses (scoped by account), used only to restore the tab bar after F5; page state itself is not persisted
	TabsKey: 'tabs',
}
