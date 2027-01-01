"""데스크톱 앱(.exe) 진입점.

PyInstaller로 패키징할 때 이 파일을 시작점으로 사용한다. Streamlit 서버를
별도 프로세스로 띄운 뒤, 브라우저 탭 대신 pywebview로 띄운 네이티브 창에
화면을 보여줘서 더블클릭 한 번으로 실행되는 일반 프로그램처럼 보이게 한다.
빌드 방법은 build_exe.bat 참고.

Streamlit의 CLI는 내부적으로 signal.signal()을 호출하는데, 이는 메인
스레드에서만 동작한다. 그래서 같은 프로세스의 백그라운드 스레드에서 돌리면
크래시한다 (직접 테스트로 확인). 이를 피하기 위해 이 실행파일 자신을
"서버 모드" 인자를 붙여 별도 프로세스로 재실행하고, 그 프로세스의 메인
스레드에서 Streamlit을 구동한다.
"""
from __future__ import annotations

import os
import socket
import subprocess
import sys
import time

_SERVER_FLAG = "--run-streamlit-server"


def _free_port() -> int:
    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as s:
        s.bind(("127.0.0.1", 0))
        return s.getsockname()[1]


def _app_script_path() -> str:
    # PyInstaller onefile로 빌드되면 sys._MEIPASS 아래에 번들된 파일들이
    # 풀리므로, 거기서 app.py를 찾는다. 일반 실행 시에는 이 파일과 같은
    # 폴더의 app.py를 사용한다.
    base = getattr(sys, "_MEIPASS", os.path.dirname(os.path.abspath(__file__)))
    return os.path.join(base, "app.py")


def _run_streamlit_server(port: int) -> None:
    """이 프로세스의 메인 스레드에서 Streamlit 서버를 구동한다 (블로킹)."""
    from streamlit.web import cli as stcli

    sys.argv = [
        "streamlit",
        "run",
        _app_script_path(),
        "--server.headless=true",
        f"--server.port={port}",
        "--browser.gatherUsageStats=false",
        "--server.fileWatcherType=none",
    ]
    stcli.main()


def _wait_until_ready(port: int, timeout_seconds: float = 30.0) -> bool:
    deadline = time.time() + timeout_seconds
    while time.time() < deadline:
        try:
            with socket.create_connection(("127.0.0.1", port), timeout=0.5):
                return True
        except OSError:
            time.sleep(0.3)
    return False


def _server_subprocess_command(port: int) -> list[str]:
    if getattr(sys, "frozen", False):
        # PyInstaller onefile: 이 .exe 자신을 서버 모드로 재실행한다.
        return [sys.executable, _SERVER_FLAG, f"--port={port}"]
    # 일반 python 실행 중일 때는 이 스크립트를 그대로 재실행한다.
    return [sys.executable, os.path.abspath(__file__), _SERVER_FLAG, f"--port={port}"]


def main() -> None:
    # 서버 모드로 재실행된 경우: Streamlit만 구동하고 끝낸다 (이 프로세스의
    # 메인 스레드이므로 signal 관련 문제가 없다).
    if _SERVER_FLAG in sys.argv:
        port = 8765
        for arg in sys.argv:
            if arg.startswith("--port="):
                port = int(arg.split("=", 1)[1])
        _run_streamlit_server(port)
        return

    # 런처 모드: 서버를 별도 프로세스로 띄우고, 준비되면 데스크톱 창을 연다.
    port = _free_port()
    creationflags = 0
    if os.name == "nt":
        creationflags = subprocess.CREATE_NO_WINDOW  # 콘솔 창이 또 뜨지 않게

    proc = subprocess.Popen(_server_subprocess_command(port), creationflags=creationflags)
    try:
        if not _wait_until_ready(port):
            raise RuntimeError("Streamlit 서버가 제한 시간 안에 시작되지 않았습니다.")

        import webview  # 런처 모드에서만 필요 (서버 모드 프로세스는 이 import를 거치지 않음)

        webview.create_window(
            "채용공고 근로자성 리스크 점검",
            f"http://127.0.0.1:{port}",
            width=1280,
            height=860,
        )
        webview.start()
    finally:
        proc.terminate()
        try:
            proc.wait(timeout=5)
        except subprocess.TimeoutExpired:
            proc.kill()


if __name__ == "__main__":
    main()
