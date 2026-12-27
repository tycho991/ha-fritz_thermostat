"""Minimal async client for the FRITZ! Smart Home REST API (FRITZ!OS 8.20+)."""

from __future__ import annotations

import asyncio
import hashlib
import json
from typing import Any
from urllib.parse import quote
import xml.etree.ElementTree as ET

import aiohttp

INVALID_SID = "0000000000000000"
TIMEOUT = aiohttp.ClientTimeout(total=10)
# REST API error code "no permission / not enough rights". Reported to come with HTTP 400
# for an expired SID and for missing rights alike, instead of 401/403.
ERROR_NO_PERMISSION = 3001
# Longest error text of the FRITZ!Box shown in messages
MAX_ERROR_DETAIL = 300


class FritzError(Exception):
    """Base error."""


class FritzConnectionError(FritzError):
    """FRITZ!Box not reachable or unexpected response."""


class FritzLoginBlockedError(FritzConnectionError):
    """The FRITZ!Box accepts no login for a while after failed ones, not even a correct one."""


class FritzAuthError(FritzError):
    """Login failed or missing user rights."""


class FritzLoginError(FritzAuthError):
    """The FRITZ!Box rejected user name or password, as opposed to missing user rights."""


class FritzHttpError(FritzConnectionError):
    """The FRITZ!Box answered with an HTTP error, e.g. 5xx."""

    def __init__(self, method: str, path: str, status: int, body: str) -> None:
        super().__init__(f"{method} {path} failed: HTTP {status} {_shorten(body.strip())}")
        self.status = status
        self.body = body

    @property
    def detail(self) -> str:
        """Messages of the documented error body {"errors": [{code, field, message}]}, else the raw body."""
        messages = []
        for error in _errors(self.body):
            if isinstance(error, dict):
                message = str(error.get("message") or f"error {error.get('code')}")
                messages.append(f"{message} ({error['field']})" if error.get("field") else message)
            else:
                messages.append(str(error))
        return "; ".join(messages) or self.body.strip()


class FritzRequestError(FritzHttpError):
    """The FRITZ!Box rejected a request (HTTP 4xx, not access denied), e.g. an invalid timer."""


def _shorten(text: str) -> str:
    return text[:MAX_ERROR_DETAIL] + "…" if len(text) > MAX_ERROR_DETAIL else text


def describe_error(err: FritzError) -> str:
    """Short readable description of an error, e.g. ``HTTP 400: message (field)``."""
    if isinstance(err, FritzHttpError):
        detail = _shorten(err.detail)
        return f"HTTP {err.status}: {detail}" if detail else f"HTTP {err.status}"
    return str(err)


def _errors(body: str) -> list[Any]:
    try:
        data = json.loads(body)
    except ValueError:
        return []
    errors = data.get("errors") if isinstance(data, dict) else None
    return errors if isinstance(errors, list) else []


def _is_access_denied(status: int, body: str) -> bool:
    if status in (401, 403):
        return True
    return status == 400 and any(
        isinstance(error, dict) and error.get("code") == ERROR_NO_PERMISSION for error in _errors(body)
    )


def is_group_unit(unit: dict[str, Any]) -> bool:
    """A Fritzbox group: ``isGroupUnit``, or the unit type in case a version leaves the flag out."""
    return bool(unit.get("isGroupUnit")) or unit.get("unitType") == "thermostatGroup"


def _unit_name(unit: dict[str, Any]) -> str | None:
    """Name of a unit without surrounding spaces, which the Fritzbox keeps from its UI; None if blank."""
    name = unit.get("name")
    return name.strip() or None if isinstance(name, str) else None


def _with_clean_name(unit: dict[str, Any]) -> dict[str, Any]:
    """The unit with its name stripped, or without a name if it is blank (callers fall back to the UID)."""
    name = _unit_name(unit)
    if name == unit.get("name"):
        return unit
    cleaned = {key: value for key, value in unit.items() if key != "name"}
    if name is not None:
        cleaned["name"] = name
    return cleaned


def thermostats_from_units(units: list[dict[str, Any]]) -> dict[str, dict[str, Any]]:
    """Thermostat units keyed by UID; groups also have a thermostatInterface and are left out."""
    return {
        unit["UID"]: _with_clean_name(unit)
        for unit in units
        if "thermostatInterface" in (unit.get("interfaces") or {}) and not is_group_unit(unit)
    }


def groups_from_units(units: list[dict[str, Any]]) -> dict[str, str]:
    """Names of the group units keyed by UID."""
    return {unit["UID"]: _unit_name(unit) or unit["UID"] for unit in units if is_group_unit(unit)}


def group_identifiers(units: list[dict[str, Any]]) -> set[str]:
    """UIDs and AINs of the group units: older versions identified their devices by AIN, else UID."""
    groups = [unit for unit in units if is_group_unit(unit)]
    return {unit["UID"] for unit in groups} | {unit["ain"] for unit in groups if unit.get("ain")}


def device_details(device: dict[str, Any]) -> dict[str, str]:
    """Manufacturer, model, model ID and firmware of a device of overview/devices, as device registry fields.

    Only fields the box reports as a non-empty text are returned.
    """
    fields = {
        "manufacturer": device.get("manufacturer"),
        "model": device.get("productName"),
        "model_id": device.get("hardwareModelId"),
        "sw_version": device.get("firmwareVersion"),
    }
    return {key: value.strip() for key, value in fields.items() if isinstance(value, str) and value.strip()}


def _solve_pbkdf2_challenge(challenge: str, password: str) -> str:
    # Format: 2$<iter1>$<salt1>$<iter2>$<salt2>
    _, iter1, salt1, iter2, salt2 = challenge.split("$")
    hash1 = hashlib.pbkdf2_hmac("sha256", password.encode(), bytes.fromhex(salt1), int(iter1))
    hash2 = hashlib.pbkdf2_hmac("sha256", hash1, bytes.fromhex(salt2), int(iter2))
    return f"{salt2}${hash2.hex()}"


class FritzSmartHomeApi:
    """Talks to the FRITZ!Box via login_sid.lua and /api/v0/smarthome."""

    def __init__(self, session: aiohttp.ClientSession, host: str, username: str, password: str) -> None:
        self._session = session
        self._base_url = f"http://{host}"
        self._username = username
        self._password = password
        self._sid: str | None = None
        # The box rejected these credentials: every further attempt would extend its login block. New
        # credentials (reauth) reload the config entry and with it this client
        self._rejected = False
        # One request at a time: a request with an expired SID ends the valid session of the same user on
        # the box, so concurrent requests would log each other out
        self._lock = asyncio.Lock()

    async def login(self) -> None:
        if self._rejected:
            raise FritzLoginError("Invalid username or password")
        url = f"{self._base_url}/login_sid.lua?version=2"
        try:
            async with self._session.get(url, timeout=TIMEOUT) as resp:
                session_info = ET.fromstring(await resp.text())
            # Checked before the attempt: afterwards the block can also come from wrong credentials
            block_time = session_info.findtext("BlockTime", "").strip()
            if block_time.isdecimal() and int(block_time) > 0:
                raise FritzLoginBlockedError(f"The FRITZ!Box blocks logins for {int(block_time)} s after failed ones")
            challenge = session_info.findtext("Challenge", "")
            if not challenge.startswith("2$"):
                raise FritzConnectionError(f"Unsupported login challenge: {challenge}")

            # PBKDF2 is CPU heavy, keep it off the event loop
            response = await asyncio.get_running_loop().run_in_executor(
                None, _solve_pbkdf2_challenge, challenge, self._password
            )
            data = {"username": self._username, "response": response}
            async with self._session.post(url, data=data, timeout=TIMEOUT) as resp:
                sid = ET.fromstring(await resp.text()).findtext("SID")
        except (aiohttp.ClientError, TimeoutError, ET.ParseError, ValueError) as err:
            # ValueError: undecodable text or a malformed challenge
            raise FritzConnectionError(str(err) or "login_sid.lua: no answer in time") from err

        if not sid or sid == INVALID_SID:
            self._rejected = True
            raise FritzLoginError("Invalid username or password")
        self._sid = sid

    async def _request(self, method: str, path: str, payload: dict | None = None) -> Any:
        """Send a request; log in first, and once more if the box denies access (expired SID)."""
        url = f"{self._base_url}/api/v0/smarthome/{path}"
        async with self._lock:
            for attempt in (1, 2):
                if self._sid is None:
                    await self.login()
                headers = {"Authorization": f"AVM-SID {self._sid}"}
                try:
                    async with self._session.request(
                        method, url, json=payload, headers=headers, timeout=TIMEOUT
                    ) as resp:
                        status = resp.status
                        text = await resp.text()
                except (aiohttp.ClientError, TimeoutError, ValueError) as err:
                    raise FritzConnectionError(str(err) or f"{method} {path}: unreadable response") from err

                if _is_access_denied(status, text):
                    # SID expired or user lacks rights: log in again once
                    self._sid = None
                    if attempt == 1:
                        continue
                    raise FritzAuthError(f"Access denied for {method} {path} (check user rights)")
                if 400 <= status < 500:
                    raise FritzRequestError(method, path, status, text)
                if status >= 400:
                    raise FritzHttpError(method, path, status, text)
                try:
                    return json.loads(text) if text else None
                except ValueError as err:
                    raise FritzConnectionError(f"{method} {path} returned no JSON (HTTP {status})") from err
        raise AssertionError("unreachable")  # pragma: no cover

    async def get_units(self) -> list[dict[str, Any]]:
        """Return all units of overview/units (thermostats, groups, other devices)."""
        return await self._request("GET", "overview/units") or []

    async def get_devices(self) -> list[dict[str, Any]]:
        """Return all devices of overview/devices (product name, firmware, units of each device)."""
        return await self._request("GET", "overview/devices") or []

    async def get_thermostats(self) -> dict[str, dict[str, Any]]:
        """Return all thermostat units keyed by UID, without groups."""
        return thermostats_from_units(await self.get_units())

    async def set_temperature(self, uid: str, key: str, celsius: float) -> None:
        """Set comfortTemperature or reducedTemperature of a thermostat unit."""
        payload = {"interfaces": {"thermostatInterface": {key: {"mode": "temperature", "celsius": celsius}}}}
        await self._request("PUT", f"configuration/units/{quote(uid)}", payload)

    async def get_unit_config(self, uid: str) -> dict[str, Any]:
        """Return the full configuration of one unit, including its timer."""
        config = await self._request("GET", f"configuration/units/{quote(uid)}")
        if not isinstance(config, dict) or not config:
            raise FritzConnectionError(f"configuration/units/{uid} returned no configuration")
        return config

    async def set_timer(self, uid: str, mode: str, entries: list[dict[str, Any]] | None = None) -> None:
        """Set the timer mode of a unit ("weekly" or "disabled"), with the weekly list if given."""
        timer: dict[str, Any] = {"timerMode": mode}
        if entries is not None:
            timer["weekly"] = entries
        await self._request("PUT", f"configuration/units/{quote(uid)}", {"timer": timer})

    async def set_weekly_timer(self, uid: str, entries: list[dict[str, Any]]) -> None:
        """Replace the weekly timer of a unit and switch the timer to weekly mode."""
        await self.set_timer(uid, "weekly", entries)

    async def set_holiday_periods(
        self, uid: str, periods: list[dict[str, int]], temperature: float | None = None
    ) -> None:
        """Replace the holiday periods of a unit, with the shared holiday temperature if given.

        The FRITZ!Box merges inside ``holidayPeriods``: without ``temperature`` the stored one is
        kept, but an empty list resets it.
        """
        holiday: dict[str, Any] = {"periods": periods}
        if temperature is not None:
            holiday["temperature"] = {"mode": "temperature", "celsius": temperature}
        payload = {"interfaces": {"thermostatInterface": {"holidayPeriods": holiday}}}
        await self._request("PUT", f"configuration/units/{quote(uid)}", payload)
