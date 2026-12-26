"""Tests for the API client."""

import asyncio

from homeassistant.core import HomeAssistant
from homeassistant.helpers.aiohttp_client import async_get_clientsession
import pytest
from pytest_homeassistant_custom_component.test_util.aiohttp import AiohttpClientMocker, AiohttpClientMockResponse

from custom_components.fritzbox_thermostat_presets.api import (
    FritzAuthError,
    FritzConnectionError,
    FritzLoginBlockedError,
    FritzLoginError,
    FritzRequestError,
    FritzSmartHomeApi,
    _solve_pbkdf2_challenge,
    describe_error,
    groups_from_units,
    thermostats_from_units,
)

from .conftest import THERMOSTAT, UID, load_unit_config

LOGIN_URL = "http://fritz.box/login_sid.lua?version=2"
UNIT_URL = "http://fritz.box/api/v0/smarthome/configuration/units/12345%200000001-1"
SID_XML = "<SessionInfo><SID>abcdef0123456789</SID></SessionInfo>"
CHALLENGE_XML = (
    "<SessionInfo><SID>0000000000000000</SID><Challenge>2$10000$5A1711$2000$5A1722</Challenge></SessionInfo>"
)


def test_pbkdf2_challenge() -> None:
    # Example from AVM's "Technical Note - Session ID"
    assert (
        _solve_pbkdf2_challenge("2$10000$5A1711$2000$5A1722", "1example!")
        == "5A1722$1798a1672bca7c6463d6b245f82b53703b0f50813401b03e4045a5861e689adb"
    )


async def test_get_thermostats_filters_units(hass: HomeAssistant, aioclient_mock: AiohttpClientMocker) -> None:
    aioclient_mock.get(LOGIN_URL, text=CHALLENGE_XML)
    aioclient_mock.post(LOGIN_URL, text="<SessionInfo><SID>abcdef0123456789</SID></SessionInfo>")
    aioclient_mock.get(
        "http://fritz.box/api/v0/smarthome/overview/units",
        json=[THERMOSTAT, {"UID": "11111 2222222-1", "interfaces": {"onOffInterface": {}}}],
    )

    api = FritzSmartHomeApi(async_get_clientsession(hass), "fritz.box", "user", "1example!")
    assert await api.get_thermostats() == {UID: THERMOSTAT}
    assert aioclient_mock.mock_calls[-1][3]["Authorization"] == "AVM-SID abcdef0123456789"


GROUP = {
    "UID": "grp000000-0000001",
    "name": "Living room group",
    "isGroupUnit": True,
    "unitType": "thermostatGroup",
    "interfaces": {"thermostatInterface": {}},
}
# A version without isGroupUnit: the unit type alone marks the group
GROUP_WITHOUT_FLAG = {
    "UID": "grp000000-0000002",
    "name": "Kitchen",
    "unitType": "thermostatGroup",
    "interfaces": {"thermostatInterface": {}},
}
SOCKET = {"UID": "11111 2222222", "unitType": "avmPlugSocket", "interfaces": {"onOffInterface": {}}}


def test_groups_are_no_thermostats() -> None:
    units = [THERMOSTAT, GROUP, GROUP_WITHOUT_FLAG, SOCKET]
    assert thermostats_from_units(units) == {UID: THERMOSTAT}
    assert groups_from_units(units) == {"grp000000-0000001": "Living room group", "grp000000-0000002": "Kitchen"}


def test_unit_names_are_stripped() -> None:
    """The Fritzbox keeps spaces typed in its UI; HA shows them as part of the device name."""
    padded = {**THERMOSTAT, "name": "  Living room "}
    blank = {**THERMOSTAT, "UID": "12345 0000002-1", "name": "   "}
    group = {**GROUP, "name": " Living room group"}

    thermostats = thermostats_from_units([padded, blank, group])
    assert thermostats[UID] == {**THERMOSTAT, "name": "Living room"}
    assert "name" not in thermostats["12345 0000002-1"]
    assert groups_from_units([padded, group]) == {"grp000000-0000001": "Living room group"}
    # The response of the box is not changed
    assert padded["name"] == "  Living room "


async def test_get_thermostats_leaves_out_groups(hass: HomeAssistant, aioclient_mock: AiohttpClientMocker) -> None:
    _logged_in(aioclient_mock)
    aioclient_mock.get("http://fritz.box/api/v0/smarthome/overview/units", json=[THERMOSTAT, GROUP, SOCKET])

    api = FritzSmartHomeApi(async_get_clientsession(hass), "fritz.box", "user", "1example!")
    assert await api.get_units() == [THERMOSTAT, GROUP, SOCKET]
    assert await api.get_thermostats() == {UID: THERMOSTAT}


async def test_login_invalid(hass: HomeAssistant, aioclient_mock: AiohttpClientMocker) -> None:
    aioclient_mock.get(LOGIN_URL, text=CHALLENGE_XML)
    aioclient_mock.post(LOGIN_URL, text=CHALLENGE_XML)

    api = FritzSmartHomeApi(async_get_clientsession(hass), "fritz.box", "user", "wrong")
    with pytest.raises(FritzAuthError):
        await api.login()


async def test_set_temperature_payload(hass: HomeAssistant, aioclient_mock: AiohttpClientMocker) -> None:
    aioclient_mock.get(LOGIN_URL, text=CHALLENGE_XML)
    aioclient_mock.post(LOGIN_URL, text="<SessionInfo><SID>abcdef0123456789</SID></SessionInfo>")
    aioclient_mock.put("http://fritz.box/api/v0/smarthome/configuration/units/12345%200000001-1")

    api = FritzSmartHomeApi(async_get_clientsession(hass), "fritz.box", "user", "1example!")
    await api.set_temperature(UID, "comfortTemperature", 21.5)

    assert aioclient_mock.mock_calls[-1][2] == {
        "interfaces": {"thermostatInterface": {"comfortTemperature": {"mode": "temperature", "celsius": 21.5}}}
    }


async def test_set_temperature_relogins_on_stale_sid(hass: HomeAssistant, aioclient_mock: AiohttpClientMocker) -> None:
    """A stale SID yields HTTP 400 / code 3001 on writes; re-login and retry once."""
    sids = iter(["1111111111111111", "2222222222222222"])
    aioclient_mock.get(LOGIN_URL, text=CHALLENGE_XML)

    async def login_response(method, url, data):
        return AiohttpClientMockResponse(method, url, text=f"<SessionInfo><SID>{next(sids)}</SID></SessionInfo>")

    aioclient_mock.post(LOGIN_URL, side_effect=login_response)
    put_url = "http://fritz.box/api/v0/smarthome/configuration/units/12345%200000001-1"

    async def put_response(method, url, data):
        sid = aioclient_mock.mock_calls[-1][3]["Authorization"]
        if sid == "AVM-SID 1111111111111111":
            return AiohttpClientMockResponse(
                method, url, status=400, json={"errors": [{"message": "permission denied", "code": 3001}]}
            )
        return AiohttpClientMockResponse(method, url)

    aioclient_mock.put(put_url, side_effect=put_response)

    api = FritzSmartHomeApi(async_get_clientsession(hass), "fritz.box", "user", "1example!")
    await api.set_temperature(UID, "comfortTemperature", 21.5)

    assert aioclient_mock.mock_calls[-1][3]["Authorization"] == "AVM-SID 2222222222222222"


async def test_set_temperature_permission_denied_after_relogin(
    hass: HomeAssistant, aioclient_mock: AiohttpClientMocker
) -> None:
    aioclient_mock.get(LOGIN_URL, text=CHALLENGE_XML)
    aioclient_mock.post(LOGIN_URL, text="<SessionInfo><SID>abcdef0123456789</SID></SessionInfo>")
    aioclient_mock.put(
        "http://fritz.box/api/v0/smarthome/configuration/units/12345%200000001-1",
        status=400,
        json={"errors": [{"message": "permission denied", "code": 3001}]},
    )

    api = FritzSmartHomeApi(async_get_clientsession(hass), "fritz.box", "user", "1example!")
    with pytest.raises(FritzAuthError):
        await api.set_temperature(UID, "comfortTemperature", 21.5)


def _logged_in(aioclient_mock: AiohttpClientMocker) -> None:
    aioclient_mock.get(LOGIN_URL, text=CHALLENGE_XML)
    aioclient_mock.post(LOGIN_URL, text=SID_XML)


async def test_bad_request_raises_request_error(hass: HomeAssistant, aioclient_mock: AiohttpClientMocker) -> None:
    _logged_in(aioclient_mock)
    aioclient_mock.put(UNIT_URL, status=400, text='{"errors":["invalid timer"]}')

    api = FritzSmartHomeApi(async_get_clientsession(hass), "fritz.box", "user", "1example!")
    with pytest.raises(FritzRequestError) as excinfo:
        await api.set_weekly_timer(UID, [])

    assert isinstance(excinfo.value, FritzConnectionError)
    assert excinfo.value.status == 400
    assert excinfo.value.body == '{"errors":["invalid timer"]}'


async def test_error_detail_uses_documented_error_body(
    hass: HomeAssistant, aioclient_mock: AiohttpClientMocker
) -> None:
    _logged_in(aioclient_mock)
    body = (
        '{"errors":[{"code":1009,"field":"holidayPeriods->temperature","message":"[MISSING] provide a temperature"},'
        '{"code":2004}]}'
    )
    aioclient_mock.put(UNIT_URL, status=400, text=body)

    api = FritzSmartHomeApi(async_get_clientsession(hass), "fritz.box", "user", "1example!")
    with pytest.raises(FritzRequestError) as excinfo:
        await api.set_weekly_timer(UID, [])

    assert excinfo.value.detail == "[MISSING] provide a temperature (holidayPeriods->temperature); error 2004"


async def test_error_detail_falls_back_to_body(hass: HomeAssistant) -> None:
    assert FritzRequestError("PUT", "x", 400, " not json \n").detail == "not json"
    assert FritzRequestError("PUT", "x", 400, '{"errors": "odd"}').detail == '{"errors": "odd"}'


NO_PERMISSION = '{"errors":[{"code":3001,"message":"no permission"}]}'


async def test_no_permission_400_logs_in_again(hass: HomeAssistant, aioclient_mock: AiohttpClientMocker) -> None:
    """An expired SID is reported as HTTP 400 with code 3001: log in again and retry once."""
    _logged_in(aioclient_mock)
    responses = iter([(400, NO_PERMISSION), (200, '{"timer": {}}')])

    async def respond(method, url, data):  # noqa: ANN001, ANN202
        status, text = next(responses)
        return AiohttpClientMockResponse(method, url, status=status, text=text)

    aioclient_mock.get(UNIT_URL, side_effect=respond)

    api = FritzSmartHomeApi(async_get_clientsession(hass), "fritz.box", "user", "1example!")
    assert await api.get_unit_config(UID) == {"timer": {}}
    logins = [call for call in aioclient_mock.mock_calls if call[0] == "POST"]
    assert len(logins) == 2


@pytest.mark.parametrize(("status", "text"), [(400, NO_PERMISSION), (403, "")])
async def test_access_denied_after_relogin_raises_auth_error(
    hass: HomeAssistant, aioclient_mock: AiohttpClientMocker, status: int, text: str
) -> None:
    _logged_in(aioclient_mock)
    aioclient_mock.put(UNIT_URL, status=status, text=text)

    api = FritzSmartHomeApi(async_get_clientsession(hass), "fritz.box", "user", "1example!")
    with pytest.raises(FritzAuthError):
        await api.set_weekly_timer(UID, [])
    assert len([call for call in aioclient_mock.mock_calls if call[0] == "PUT"]) == 2


async def test_server_error_is_no_request_error(hass: HomeAssistant, aioclient_mock: AiohttpClientMocker) -> None:
    _logged_in(aioclient_mock)
    aioclient_mock.get(UNIT_URL, status=500, text="boom")

    api = FritzSmartHomeApi(async_get_clientsession(hass), "fritz.box", "user", "1example!")
    with pytest.raises(FritzConnectionError) as excinfo:
        await api.get_unit_config(UID)
    assert not isinstance(excinfo.value, FritzRequestError)


async def test_get_unit_config(hass: HomeAssistant, aioclient_mock: AiohttpClientMocker) -> None:
    _logged_in(aioclient_mock)
    aioclient_mock.get(UNIT_URL, json=load_unit_config())

    api = FritzSmartHomeApi(async_get_clientsession(hass), "fritz.box", "user", "1example!")
    config = await api.get_unit_config(UID)

    assert config == load_unit_config()
    assert config["timer"]["timerMode"] == "weekly"


async def test_set_weekly_timer_payload(hass: HomeAssistant, aioclient_mock: AiohttpClientMocker) -> None:
    _logged_in(aioclient_mock)
    aioclient_mock.put(UNIT_URL)
    entries = [{"time": 360, "temperaturePreset": "comfort"}, {"time": 480, "temperaturePreset": "reduced"}]

    api = FritzSmartHomeApi(async_get_clientsession(hass), "fritz.box", "user", "1example!")
    await api.set_weekly_timer(UID, entries)

    method, url, payload, _ = aioclient_mock.mock_calls[-1]
    assert method == "PUT"
    assert str(url) == UNIT_URL
    assert payload == {"timer": {"timerMode": "weekly", "weekly": entries}}


@pytest.mark.parametrize(
    ("mode", "entries", "timer"),
    [
        ("disabled", None, {"timerMode": "disabled"}),
        (
            "disabled",
            [{"time": 0, "temperaturePreset": "comfort"}],
            {
                "timerMode": "disabled",
                "weekly": [{"time": 0, "temperaturePreset": "comfort"}],
            },
        ),
        (
            "weekly",
            [{"time": 0, "temperaturePreset": "comfort"}],
            {
                "timerMode": "weekly",
                "weekly": [{"time": 0, "temperaturePreset": "comfort"}],
            },
        ),
    ],
)
async def test_set_timer_payload(
    hass: HomeAssistant, aioclient_mock: AiohttpClientMocker, mode: str, entries: list | None, timer: dict
) -> None:
    _logged_in(aioclient_mock)
    aioclient_mock.put(UNIT_URL)

    api = FritzSmartHomeApi(async_get_clientsession(hass), "fritz.box", "user", "1example!")
    await api.set_timer(UID, mode, entries)

    method, url, payload, _ = aioclient_mock.mock_calls[-1]
    assert (method, str(url)) == ("PUT", UNIT_URL)
    assert payload == {"timer": timer}


def test_describe_error() -> None:
    body = '{"errors":[{"code":2004,"field":"timer->weekly","message":"invalid timer"}]}'
    assert describe_error(FritzRequestError("PUT", "x", 400, body)) == "HTTP 400: invalid timer (timer->weekly)"
    assert describe_error(FritzRequestError("PUT", "x", 404, "")) == "HTTP 404"
    long = describe_error(FritzRequestError("PUT", "x", 400, "x" * 500))
    assert long == "HTTP 400: " + "x" * 300 + "…"
    assert describe_error(FritzConnectionError("timeout")) == "timeout"


@pytest.mark.parametrize(
    ("periods", "temperature", "holiday"),
    [
        (
            [{"startTime": 510240, "endTime": 4320}],
            16.0,
            {
                "periods": [{"startTime": 510240, "endTime": 4320}],
                "temperature": {"mode": "temperature", "celsius": 16.0},
            },
        ),
        ([{"startTime": 510240, "endTime": 4320}], None, {"periods": [{"startTime": 510240, "endTime": 4320}]}),
        ([], None, {"periods": []}),
    ],
)
async def test_set_holiday_periods_payload(
    hass: HomeAssistant, aioclient_mock: AiohttpClientMocker, periods: list, temperature: float | None, holiday: dict
) -> None:
    _logged_in(aioclient_mock)
    aioclient_mock.put(UNIT_URL)

    api = FritzSmartHomeApi(async_get_clientsession(hass), "fritz.box", "user", "1example!")
    await api.set_holiday_periods(UID, periods, temperature)

    method, url, payload, _ = aioclient_mock.mock_calls[-1]
    assert (method, str(url)) == ("PUT", UNIT_URL)
    assert payload == {"interfaces": {"thermostatInterface": {"holidayPeriods": holiday}}}


async def test_set_holiday_periods_box_error(hass: HomeAssistant, aioclient_mock: AiohttpClientMocker) -> None:
    """Real error body of the box (2026-11-29) for overlapping periods."""
    _logged_in(aioclient_mock)
    body = (
        '{"errors":[{"message":"item conflict: \'holidayPeriod #1\' and \'holidayPeriod #2\' are overlapping",'
        '"field":"holidayPeriods","code":2007}]}'
    )
    aioclient_mock.put(UNIT_URL, status=400, text=body)

    api = FritzSmartHomeApi(async_get_clientsession(hass), "fritz.box", "user", "1example!")
    with pytest.raises(FritzRequestError) as excinfo:
        await api.set_holiday_periods(UID, [], 16)

    assert describe_error(excinfo.value) == (
        "HTTP 400: item conflict: 'holidayPeriod #1' and 'holidayPeriod #2' are overlapping (holidayPeriods)"
    )


# --- Session handling and unreadable responses ---------------------------------------------------


class _Response:
    def __init__(self, status: int, text: str) -> None:
        self.status = status
        self._text = text

    async def text(self) -> str:
        return self._text

    async def __aenter__(self) -> "_Response":
        await asyncio.sleep(0)  # a real request gives other tasks a chance to run
        return self

    async def __aexit__(self, *exc: object) -> None:
        return None


class FakeBoxSession:
    """Like the box: a request with an unknown SID ends all sessions of the user (HTTP 400, code 3001)."""

    def __init__(self) -> None:
        self.valid: set[str] = set()
        self.logins = 0

    def get(self, url: str, **kwargs: object) -> _Response:
        return _Response(200, CHALLENGE_XML)

    def post(self, url: str, **kwargs: object) -> _Response:
        self.logins += 1
        sid = f"{self.logins:016d}"
        self.valid.add(sid)
        return _Response(200, f"<SessionInfo><SID>{sid}</SID></SessionInfo>")

    def request(self, method: str, url: str, headers: dict[str, str], **kwargs: object) -> _Response:
        if headers["Authorization"].removeprefix("AVM-SID ") in self.valid:
            return _Response(200, '{"ok": true}')
        self.valid.clear()
        return _Response(400, '{"errors": [{"code": 3001, "message": "no permission"}]}')


async def test_concurrent_requests_after_session_expiry_log_in_once() -> None:
    session = FakeBoxSession()
    api = FritzSmartHomeApi(session, "fritz.box", "user", "1example!")  # type: ignore[arg-type]
    api._sid = "expired"

    results = await asyncio.gather(api.get_units(), api.get_devices(), api.get_unit_config(UID))

    assert all(result for result in results)
    assert session.logins == 1


async def test_requests_are_sent_one_at_a_time() -> None:
    running = 0
    peak = 0

    class Session(FakeBoxSession):
        def request(self, method: str, url: str, headers: dict[str, str], **kwargs: object) -> _Response:
            outer = super().request(method, url, headers)

            class Counting(_Response):
                async def __aenter__(self) -> "_Response":
                    nonlocal running, peak
                    running += 1
                    peak = max(peak, running)
                    await asyncio.sleep(0)
                    return self

                async def __aexit__(self, *exc: object) -> None:
                    nonlocal running
                    running -= 1

            return Counting(outer.status, outer._text)

    api = FritzSmartHomeApi(Session(), "fritz.box", "user", "1example!")  # type: ignore[arg-type]
    await asyncio.gather(*(api.get_units() for _ in range(4)))

    assert peak == 1


@pytest.mark.parametrize(
    ("kwargs"),
    [
        {"text": "<html><body>Please wait</body></html>"},  # HTTP 200 with a page instead of JSON
        {"content": b"\xff\xfe\x00 invalid bytes"},  # cannot be decoded
        {"text": ""},  # no configuration at all
        {"text": "[]"},  # not an object
    ],
)
async def test_unreadable_unit_config_is_a_connection_error(
    hass: HomeAssistant, aioclient_mock: AiohttpClientMocker, kwargs: dict
) -> None:
    _logged_in(aioclient_mock)
    aioclient_mock.get(UNIT_URL, **kwargs)

    api = FritzSmartHomeApi(async_get_clientsession(hass), "fritz.box", "user", "1example!")
    with pytest.raises(FritzConnectionError) as excinfo:
        await api.get_unit_config(UID)
    assert not isinstance(excinfo.value, (FritzAuthError, FritzRequestError))
    assert "Please wait" not in str(excinfo.value)  # the content of the response stays out of the message


async def test_unreadable_overview_is_a_connection_error(
    hass: HomeAssistant, aioclient_mock: AiohttpClientMocker
) -> None:
    _logged_in(aioclient_mock)
    aioclient_mock.get("http://fritz.box/api/v0/smarthome/overview/units", text="<html>Please wait</html>")

    api = FritzSmartHomeApi(async_get_clientsession(hass), "fritz.box", "user", "1example!")
    with pytest.raises(FritzConnectionError):
        await api.get_units()


@pytest.mark.parametrize(
    "challenge",
    [
        "2$10000$5A1711",  # incomplete
        "2$abc$5A1711$2000$5A1722",  # iterations are no number
        "2$10000$ZZ$2000$5A1722",  # salt is no hex
    ],
)
async def test_broken_challenge_is_a_connection_error(
    hass: HomeAssistant, aioclient_mock: AiohttpClientMocker, challenge: str
) -> None:
    aioclient_mock.get(
        LOGIN_URL, text=f"<SessionInfo><SID>0000000000000000</SID><Challenge>{challenge}</Challenge></SessionInfo>"
    )

    api = FritzSmartHomeApi(async_get_clientsession(hass), "fritz.box", "user", "1example!")
    with pytest.raises(FritzConnectionError):
        await api.login()


def _logins(aioclient_mock: AiohttpClientMocker) -> int:
    return len([call for call in aioclient_mock.mock_calls if call[0] == "POST"])


async def test_rejected_login_is_not_repeated(hass: HomeAssistant, aioclient_mock: AiohttpClientMocker) -> None:
    """Every further attempt with a wrong password would extend the login block of the box."""
    aioclient_mock.get(LOGIN_URL, text=CHALLENGE_XML)
    aioclient_mock.post(LOGIN_URL, text=CHALLENGE_XML)
    api = FritzSmartHomeApi(async_get_clientsession(hass), "fritz.box", "user", "wrong")

    for _ in range(3):
        with pytest.raises(FritzAuthError):
            await api.get_unit_config(UID)

    assert _logins(aioclient_mock) == 1


async def test_blocked_login_is_a_connection_error(hass: HomeAssistant, aioclient_mock: AiohttpClientMocker) -> None:
    """During the block the box refuses correct credentials too: do not try, and do not ask for new ones."""
    blocked = CHALLENGE_XML.replace("</SessionInfo>", "<BlockTime>64</BlockTime></SessionInfo>")
    aioclient_mock.get(LOGIN_URL, text=blocked)
    api = FritzSmartHomeApi(async_get_clientsession(hass), "fritz.box", "user", "1example!")

    with pytest.raises(FritzLoginBlockedError, match="64 s"):
        await api.get_unit_config(UID)
    assert _logins(aioclient_mock) == 0

    aioclient_mock.clear_requests()
    aioclient_mock.get(LOGIN_URL, text=blocked.replace("64", "0"))
    aioclient_mock.post(LOGIN_URL, text=SID_XML)
    aioclient_mock.get(UNIT_URL, json=load_unit_config())
    assert await api.get_unit_config(UID) == load_unit_config()


async def test_wrong_password_that_starts_a_block_is_an_auth_error(
    hass: HomeAssistant, aioclient_mock: AiohttpClientMocker
) -> None:
    aioclient_mock.get(LOGIN_URL, text=CHALLENGE_XML)
    aioclient_mock.post(
        LOGIN_URL, text=CHALLENGE_XML.replace("</SessionInfo>", "<BlockTime>2</BlockTime></SessionInfo>")
    )
    api = FritzSmartHomeApi(async_get_clientsession(hass), "fritz.box", "user", "wrong")
    with pytest.raises(FritzAuthError):
        await api.login()


async def test_server_error_is_shortened(hass: HomeAssistant, aioclient_mock: AiohttpClientMocker) -> None:
    _logged_in(aioclient_mock)
    aioclient_mock.put(UNIT_URL, status=500, text="x" * 5000)
    api = FritzSmartHomeApi(async_get_clientsession(hass), "fritz.box", "user", "1example!")

    with pytest.raises(FritzConnectionError) as excinfo:
        await api.set_weekly_timer(UID, [])

    assert describe_error(excinfo.value) == "HTTP 500: " + "x" * 300 + "…"
    assert len(str(excinfo.value)) < 450


async def test_login_timeout_names_the_reason(hass: HomeAssistant, aioclient_mock: AiohttpClientMocker) -> None:
    aioclient_mock.get(LOGIN_URL, exc=TimeoutError())
    api = FritzSmartHomeApi(async_get_clientsession(hass), "fritz.box", "user", "1example!")
    with pytest.raises(FritzConnectionError, match="no answer in time"):
        await api.login()


async def test_rejected_login_is_told_apart_from_missing_rights(
    hass: HomeAssistant, aioclient_mock: AiohttpClientMocker
) -> None:
    aioclient_mock.get(LOGIN_URL, text=CHALLENGE_XML)
    aioclient_mock.post(LOGIN_URL, text=CHALLENGE_XML)
    api = FritzSmartHomeApi(async_get_clientsession(hass), "fritz.box", "user", "wrong")
    for _ in range(2):
        with pytest.raises(FritzLoginError):
            await api.get_unit_config(UID)
