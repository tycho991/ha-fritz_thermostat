"""Tests for the API client."""

from homeassistant.core import HomeAssistant
from homeassistant.helpers.aiohttp_client import async_get_clientsession
import pytest
from pytest_homeassistant_custom_component.test_util.aiohttp import AiohttpClientMocker, AiohttpClientMockResponse

from custom_components.fritzbox_thermostat_presets.api import (
    FritzAuthError,
    FritzConnectionError,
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
