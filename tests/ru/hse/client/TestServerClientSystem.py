import os
import re
import time
from pathlib import Path
from random import randint
from shutil import which
from subprocess import PIPE, STDOUT, Popen, TimeoutExpired

import pytest

from ru.hse.client.Client import Client


def _wait_for_server(process: Popen, log: Path) -> str:
    deadline = time.monotonic() + 12
    while True:
        output = log.read_text(encoding="utf-8", errors="replace")
        if process.poll() is not None or time.monotonic() >= deadline:
            pytest.fail(f"Java test server did not start.\n{output}")
        address = re.search(r"Listening on http://localhost:(\d+)/", output)
        if address and "Enter stop to stop a server:" in output:
            return f"http://127.0.0.1:{address[1]}"
        time.sleep(0.1)


class TestServerClientSystem:
    @pytest.fixture(scope="module")
    def server_for_tests(self, tmp_path_factory):
        server_url = os.getenv("SERVER_URL")
        if server_url:
            yield server_url
            return

        project_root = Path(__file__).resolve().parents[4]
        jar_path = project_root / "server" / "HomeTask04Java.jar"
        java = which("java")
        if java is None:
            pytest.fail("Java is required for the system tests")

        server_dir = tmp_path_factory.mktemp("server")
        log = server_dir / "server.log"
        with log.open("wb") as stream:
            process = Popen(
                [str(Path(java).resolve()), "-jar", str(jar_path), "0"],
                cwd=server_dir,
                stdin=PIPE,
                stdout=stream,
                stderr=STDOUT,
                text=True,
            )

        try:
            server_url = _wait_for_server(process, log)
            client = Client(server_url, None)
            first = client.register("initialSystemSession", "somePassword")
            if first is None or first.active_session is None:
                pytest.fail("The first session was not registered")
            client.logout(first)
            yield server_url
        finally:
            try:
                process.communicate("stop\n", timeout=5)
            except TimeoutExpired:
                process.terminate()
                try:
                    process.communicate(timeout=3)
                except TimeoutExpired:
                    process.kill()
                    process.communicate()

    def test_client_register_success(self, server_for_tests):
        # arrange
        client = Client(server_for_tests, None)
        rand_value = randint(0, 2000)
        login = f"loginRegisterCorrect_{rand_value}"

        # act
        account = client.register(login, "somePassword")

        # assert
        assert account is not None
        assert account.active_session

        client.logout(account)

    def test_client_login_success(self, server_for_tests):
        # arrange
        client = Client(server_for_tests, None)
        rand_value = randint(0, 2000)
        login = f"loginCorrectForRelogin_{rand_value}"
        account = client.register(login, "somePassword")
        client.logout(account)

        # act
        account = client.login(login, "somePassword")

        # assert
        assert account is not None
        assert account.active_session

        client.logout(account)
