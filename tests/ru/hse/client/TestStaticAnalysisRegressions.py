from subprocess import TimeoutExpired
from unittest.mock import Mock, patch

import pytest
import requests

from ru.hse.Account import Account
from ru.hse.IAccountDataSource import IAccountDataSource
from ru.hse.IAuthorizationSource import IAuthorizationSource
from ru.hse.OperationResponse import OperationResponse
from ru.hse.client.AccountManager import AccountManager
from ru.hse.client.ApiClient import ApiClient


@pytest.mark.parametrize(
    ("message", "expected_code", "expected_body"),
    [
        ("0", OperationResponse.SUCCEED, None),
        ("0|1|one|two", OperationResponse.SUCCEED, "one|two"),
        ("0|12", OperationResponse.UNDEFINED_ERROR, "12"),
        ("0|2|broken", OperationResponse.UNDEFINED_ERROR, "2|broken"),
        ("bad|1|value", OperationResponse.UNDEFINED_ERROR, "bad|1|value"),
    ],
)
def test_response_parse(message, expected_code, expected_body):
    response = OperationResponse.from_string(message)
    assert response.code == expected_code
    assert response.body == expected_body


def test_nested_response_retains_its_code_and_message():
    wire = "4|3|5|1|failure"
    response = OperationResponse.from_string(wire)
    assert response.code == OperationResponse.INCORRECT_RESPONSE
    assert response.body.code == OperationResponse.UNDEFINED_ERROR
    assert str(response.body) == "UNDEFINED ERROR[failure]"
    assert response.to_result_string() == wire


def test_zero_session_can_register_and_logout():
    auth = Mock(spec=IAuthorizationSource)
    auth.register.return_value = OperationResponse(OperationResponse.SUCCEED, 0)
    auth.logout.return_value = OperationResponse.SUCCEED_RESPONSE
    manager = AccountManager(auth, Mock(spec=IAccountDataSource))

    account = manager.register("initial", "test-pass")
    assert isinstance(account, Account)
    assert account.active_session == 0
    assert manager.logout(account)
    auth.logout.assert_called_once_with("initial", 0)


def test_withdraw_returns_response_and_sets_timeout():
    with patch.object(requests, "post") as post:
        post.return_value.text = "0"
        response = ApiClient("https://example.test").withdraw("test-user", 9, 2.5)

    post.assert_called_once_with(
        "https://example.test/account/withdraw",
        json={"login": "test-user", "session": 9, "amount": 2.5},
        timeout=(3, 10),
    )
    assert response.code == OperationResponse.SUCCEED


def test_deposit_timeout_is_a_connection_error():
    with patch.object(requests, "post", side_effect=requests.Timeout):
        response = ApiClient("https://example.test").deposit(
            "test-user", 9, balance=2.5
        )
    assert response.code == OperationResponse.CONNECTION_ERROR


def test_ping_retries_after_timeout():
    from ru.hse.client import ApiClient as api_module

    command = ["/usr/bin/ping", "-c", "1", "--", "localhost"]
    replies = [TimeoutExpired(command, 3), Mock(returncode=0)]
    with (
        patch.object(api_module, "which", return_value=command[0]),
        patch.object(api_module.subprocess, "run", side_effect=replies) as run,
    ):
        assert ApiClient("http://localhost:7000").ping("localhost", retry_count=2)

    assert run.call_count == 2
    assert all(
        call.args == (command,) and call.kwargs["timeout"] == 3
        for call in run.call_args_list
    )
