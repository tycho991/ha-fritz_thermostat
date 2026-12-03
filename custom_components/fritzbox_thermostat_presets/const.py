"""Constants for the Thermostat Presets for Fritzbox integration."""

from datetime import timedelta
import logging

DOMAIN = "fritzbox_thermostat_presets"
LOGGER = logging.getLogger(__package__)

DEFAULT_HOST = "fritz.box"
UPDATE_INTERVAL = timedelta(seconds=60)
# Unit configurations (weekly timer) change rarely and cost one request per thermostat
SCHEDULE_UPDATE_INTERVAL = timedelta(minutes=10)
# How long the last values stay valid while the box does not answer. Then the entities become
# unavailable instead of showing old values as current. The schedule limit lies between two polls
# (the second failed poll keeps the data, the third does not).
MAX_AGE_PRESETS = timedelta(minutes=10)
MAX_AGE_SCHEDULE = timedelta(minutes=25)

# Limits of the FRITZ! Smart Home REST API (helper_temperature schema)
MIN_TEMPERATURE = 8.0
MAX_TEMPERATURE = 28.0
TEMPERATURE_STEP = 0.5
