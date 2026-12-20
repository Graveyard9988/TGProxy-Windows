# Changelog

## 3.2.2

- Renamed the window and portable executable to TGProxy.
- Default to English on first launch and preserve saved language settings.
- Updated the standalone Windows build and download links.


## 3.2.1

- Copy actions clear the row selection and dismiss the copy/trash toolbar.
- Esc cancels selection from anywhere in the main window without changing data.
- Confirmed deletion clears the selection and current row; cancelled deletion
  preserves the selection.
- Removed the duplicate Copy selected text button; the icon and Ctrl+C remain.
- Clear results asks for confirmation before removing all proxies, with Cancel
  as the default button.
- Added regressions for actual mouse double-clicks, repeated keyboard copies,
  Esc, selection dismissal and clear-all confirmation/cancellation.

## 3.2.0

- Successful filter includes only nonce-matching MTProto responses and works
  with TCP or real-delay sorting.
- Clicking any cell highlights the whole row; Ctrl/Shift support multiple rows.
- Contextual copy and trash icons appear when rows are selected.
- Selected-row deletion and Remove failed require confirmation; cancellation
  is the default. Failed cleanup preserves successful and unfinished checks.
- Selection survives sorted updates and language changes without adding rows.
- Deletion updates exports and is disabled while a scan is running.
- Added regression coverage for selection, filtering and confirmation dialogs.
- Kept manual-only copying, Both tests by default and the full-width table.

## 3.1.0

- Both TCP and MTProto real-delay checks enabled by default, with a 4-second
  connection timeout and lowest TCP ping as the default sort.
- Full-width responsive table, subtle column separators and taller headers.
- User-adjustable column proportions persist while the table fills the window.
- Status filters and a Test button beside sorting, targeting visible rows.
- Failed real-delay checks are shown explicitly instead of an unexplained dash.
- Removed the Notepad button, extra footer text and connection-location label.
- Clipboard is still changed only by an explicit copy action.

## 3.0.0

- Standalone Windows executable; no Python installation needed for end users.
- Compact bilingual layout without the sidebar; header icon and language switch.
- Resizable, persistent table column widths and separate TCP/real-delay columns.
- Double-click copies one proxy. Ctrl/Shift selection and Ctrl+C copy multiple rows.
- Single-row, selected-row and batch tests with TCP, MTProto or combined modes.
- MTProto response probing for raw, secure (`dd`) and FakeTLS (`ee`) secrets.
- Clear results, a download-only log label, and grouped export controls.
- Clipboard writes happen only on explicit copy actions; no automatic copying.
- Portable data directory, clean source layout, bilingual documentation and a
  Windows CI build workflow.

## 2.1.0

- Qt interface with native bidirectional text and larger scrollable results.
- Concurrent source downloads, progressive results and bounded scan lifetimes.

