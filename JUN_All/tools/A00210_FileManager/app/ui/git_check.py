# Python Script by Ji Hun Park
# last Update date : 2026-12-13
# A00210_FileManager - Pull / Push 알림용 원격 확인 스레드 (v01.67)
#
# GitSync.remote_status(fetch) 를 QThread 에서 돌린다 - git fetch 가 네트워크를 기다리는 동안 창이 멈추지 않게.
# 결과 dict 는 done 시그널로 메인 스레드에 넘긴다. 예외는 error 문자열로 바꿔 넘긴다(스레드에서 죽지 않게).
# DeathCalendar 의 SyncWorker + controller.check_remote 와 같은 흐름.

from Framework.qt.qt import QThread, Signal


class GitCheckThread(QThread):

    done = Signal(object)

    def __init__(self, git, fetch, parent=None):
        super().__init__(parent)
        self._git = git
        self._fetch = fetch

    def run(self):
        try:
            st = self._git.remote_status(fetch=self._fetch)
        except Exception as exc:  # noqa: BLE001
            st = {"behind": 0, "incoming": [], "ahead": 0, "pending": [], "fetched": False,
                  "error": "Check failed: {0}".format(exc)}
        self.done.emit(st)
