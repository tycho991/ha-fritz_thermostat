# Dashboard cards: guide

🇩🇪 [Deutsche Anleitung](cards.de.md) · back to the [README](../README.md)

The integration ships two dashboard cards for FRITZ!DECT thermostats. This guide explains how to
set them up, how they work together with the AVM integration **FRITZ!SmartHome** that is part of
Home Assistant, and how to control several thermostats in one room as a group.

- [Which card do I need?](#which-card-do-i-need)
- [Adding a card](#adding-a-card)
- [Thermostat card](#thermostat-card)
- [Together with FRITZ!SmartHome](#together-with-fritzsmarthome)
- [Thermostat dial card](#thermostat-dial-card)
- [Groups: several thermostats in one room](#groups-several-thermostats-in-one-room)
- [Troubleshooting](#troubleshooting)

## Which card do I need?

| Card | Needs | Shows |
|---|---|---|
| **FRITZ!DECT Thermostat** `custom:fritz-thermostat-card` | only this integration | Weekly schedule, comfort, eco and holiday temperature and holidays of one room at a time. You pick the room in a list at the top. |
| **FRITZ!DECT Thermostat (dial)** `custom:fritz-thermostat-dial` | this integration **and** FRITZ!SmartHome | Home Assistant's round thermostat card (current and target temperature, mode). A calendar button opens the thermostat card above for the same thermostat in a dialog. |

Use the dial card if you already use FRITZ!SmartHome or want the round thermostat card for the
current temperature. Use the thermostat card if you only installed this integration, or if you want
the schedules of several rooms in one card.

Both cards come with the integration. You don't need a resource entry or a separate download in
the Marketplace or HACS. After installing or updating the integration, restart Home Assistant once.

## Adding a card

Open a dashboard and select **✏️ Edit dashboard → Add card → By card**. Then search for
`FRITZ!DECT`. Both cards appear with a preview of your own thermostats:

![Card picker with both cards](../assets/guide/card-picker.png)

Each card has a visual editor. You can also write the configuration in the code editor
(**Show code editor**). The examples in this guide are in YAML.

## Thermostat card

```yaml
type: custom:fritz-thermostat-card
entities:                      # schedule sensors; leave out for all thermostats
  - sensor.living_room_schedule
  - sensor.office_schedule
```

| Option | Description |
|---|---|
| `entities` | List of **Schedule** sensors of this integration, one per thermostat. Without it the card shows all thermostats, sorted by name. |
| `linked` | `true`: the card treats all its rooms as one. Every change goes to all of them, see [Linked rooms](#linked-thermostat-card-without-fritzsmarthome). |
| `title` | Title for linked rooms. The default is the room names. |

![Thermostat card](../assets/card.png)

- **Status:** the current phase (comfort, eco or off) and the next change. Tap **Schedule active**
  to switch the weekly schedule on or off. The **Holiday** chip opens the holiday tab.
- **Temperatures:** comfort, eco and holiday temperature. The new value is sent when you leave the
  field or press Enter.
- **Schedule:** the orange blocks are the comfort times; the rest of the day is eco. Drag a block
  to move it, or drag one of its edges, in 15-minute steps. Double-click a free spot or use **+**
  to add a block of one hour. **⧉** copies a day to other days. Tap a block to see its start and
  end as fields and to delete it.
- **Today and now:** today's row is highlighted, and a line shows the current time: strong on
  today, faint on the other days, with the time above the grid. The line moves every minute and
  never gets in the way: you can tap and drag blocks under it as usual.
- **Rules:** the card checks the rules of the Fritzbox while you edit: 15-minute grid, no
  overlaps, at most 4 switches per day and kind, at least one comfort block. **Save** works only when the
  plan follows them. When saving, you can write the same plan to other rooms of the card.
- **Holiday:** the planned periods with **Remove**, **Away now until …** (**End absence** while a
  holiday runs) and a form for a new holiday. Both can apply to all rooms of the card.

The card follows the language of your user profile (German or English) and the time zone of
Home Assistant. It works in light and dark themes and on phones.

## Together with FRITZ!SmartHome

FRITZ!SmartHome (`fritzbox`) is the integration from AVM that comes with Home Assistant. This
integration does not replace it; the two complement each other:

| | FRITZ!SmartHome | Thermostat Presets for Fritzbox |
|---|---|---|
| Interface of the Fritzbox | AHA HTTP interface | Smart Home REST API (FRITZ!OS 8.20 or newer) |
| Current temperature, target temperature, heat/off | ✔ climate entity | – |
| Battery, open window, button lock | ✔ | – |
| Change the comfort and eco temperature | read only | ✔ number entities |
| Read and change the weekly schedule | next change only | ✔ sensor, switch, actions, cards |
| Holidays and absence | holiday mode (read only) | ✔ binary sensor, number, actions, cards |
| Fritzbox groups | not supported | hidden ([why](#fritzbox-groups)) |

You need FRITZ!SmartHome only for the dial card. Everything else in this integration works
without it.

### Set up FRITZ!SmartHome

1. Often Home Assistant finds the Fritzbox on its own and shows it under
   **Settings → Devices & services** as *Discovered*. Otherwise select **Add integration** and
   search for **FRITZ!SmartHome**.
2. Enter the host (`fritz.box` or the IP address), the user name and the password of a Fritzbox
   user with the right **Smart Home**. The user you created for this integration also works.
3. Every FRITZ!DECT device appears with its entities, a thermostat with a climate entity such as
   `climate.office`.

Both integrations then appear next to each other:

![FRITZ!SmartHome and Thermostat Presets for Fritzbox under Devices & services](../assets/guide/integrations.png)

### Every thermostat appears twice

Each integration creates its own device for a thermostat. Under **Settings → Devices** the
thermostat therefore appears twice, once per integration. This is expected and does no harm:

![The same thermostat as a device of each integration](../assets/guide/devices.png)

Tips:

- Put both devices in the same **area**. Then the area view and area targets of actions include
  all entities of the thermostat.
- Both integrations take the name from the Fritzbox. If you rename a thermostat in the Fritzbox,
  both device names follow (unless you renamed the device in Home Assistant).
- The dial card links the two devices by the AIN of the thermostat. You don't have to do anything
  for that.

### How the two work together

- The **target temperature** of the climate entity (the dial) changes the temperature right away.
  The Fritzbox keeps it until the next switch of the weekly schedule; then the thermostat follows
  the schedule again.
- The **comfort** and **eco temperature** of this integration are the temperatures the schedule
  switches to. The presets *comfort* and *eco* of the climate entity use the same values.
- The **weekly schedule** decides when comfort and eco apply. FRITZ!SmartHome shows the next
  change (for example *Next scheduled change time*), and this integration lets you change the plan.
- A new value can take a few minutes to show on the thermostat display: the Fritzbox sends it with
  the next radio contact of the thermostat.

## Thermostat dial card

```yaml
type: custom:fritz-thermostat-dial
entity: climate.office                     # climate entity of FRITZ!SmartHome or a group of them
schedule_entity: sensor.office_schedule    # optional, found automatically
name: Office                               # optional
```

| Option | Description |
|---|---|
| `entity` | Climate entity of FRITZ!SmartHome, or a [group](#groups-several-thermostats-in-one-room) of them. Required. |
| `schedule_entity` | **Schedule** sensor of this integration. Optional: the card finds it by itself. Also takes a list. |
| `name` and all other keys | Passed on to Home Assistant's thermostat card, for example `name`, `show_current_as_primary` or `features`. |

The card shows Home Assistant's own thermostat card unchanged. In the upper left corner it adds a
calendar button:

![Dial card for one thermostat and for a group](../assets/guide/dial-overview.png)

Tap the button to open the weekly schedule, temperatures and holidays of the same thermostat in a
dialog:

![Dialog of the dial card](../assets/guide/dial-dialog.png)

- **Closing:** with ✕, Escape or a tap next to the dialog. On phones the dialog fills the screen.
- **Unsaved changes** to the plan stay while the page is open. The button then shows a dot until
  you save or discard them.
- Everything in the dialog works as in the [thermostat card](#thermostat-card).

### How the card finds the schedule

Without `schedule_entity` the card looks for the **Schedule** sensor of the same thermostat:

1. by the **AIN**: FRITZ!SmartHome uses the AIN of the thermostat as the unique ID of its climate
   entity, and this integration uses it as the identifier of its device;
2. if that does not work: by the same **device name**, ignoring upper/lower case and spaces at the
   start and end.

If no sensor fits, or several, the button is disabled and says so under the card. Then set
`schedule_entity`.

### Visual editor

The editor offers the climate entities of FRITZ!SmartHome and groups of them, and the schedule
sensors of this integration. Leave **Schedule sensors** empty to let the card find them:

![Visual editor of the dial card](../assets/guide/dial-editor.png)

## Groups: several thermostats in one room

A room with two radiators has two thermostats. To control them as one, you have these options:

| Option | Dial | Schedule | Needs |
|---|---|---|---|
| **Climate group** (for example [Climate Group Helper](https://github.com/bjrnptrsn/climate_group_helper)) **with the dial card** | one dial for both | one plan for both, in the dialog | FRITZ!SmartHome, Climate Group Helper |
| **Thermostat card with `linked: true`** | – | one plan for both | only this integration |
| Group in the Fritzbox | – | – | not supported, [see below](#fritzbox-groups) |

### Fritzbox groups

The Fritzbox can group thermostats itself. Neither integration supports this:
FRITZ!SmartHome does not show the groups, and this integration hides them. The Fritzbox
keeps its own schedule for a group. Its user interface shows the plan of the group and, when you
save there, probably writes it back to the members. Changes from Home Assistant can then be lost.

If you manage schedules in Home Assistant, **delete the groups in the Fritzbox**
(**Smart Home → Groups**) and use one of the options above. The thermostats keep their settings.

### Create a climate group

Home Assistant's own group helper does not group climate entities. The custom integration
[Climate Group Helper](https://github.com/bjrnptrsn/climate_group_helper) does. You can install it
from the Marketplace or HACS.

1. Install **Climate Group Helper** and restart Home Assistant.
2. Go to **Settings → Devices & services → Helpers → Create helper → Climate Group Helper**.
3. **Group Name:** for example *Living room*. **Climate Devices:** the climate entities of
   FRITZ!SmartHome of both thermostats.
4. Optional: open **Settings → Devices & services → Climate Group Helper**, select **Configure**
   for the new group and set:

   | Setting | Value | Why |
   |---|---|---|
   | **Advanced Features** | on | Shows the settings below. |
   | **Target Temperature Precision** | *Half Degree (0.5°)* | The Fritzbox only accepts 0.5 °C steps. |
   | **Sync Mode** | *Mirror* | If someone turns one thermostat by hand, the other one follows. |
   | **Sync Attributes** | *HVAC Mode* and *Temperature (Target)* | Only the mode and the target temperature are mirrored. |

   *Mirror* is optional. With *Disabled*, the group only passes on changes you make through the
   group. **Expose Member List** is not needed; the dial card also reads the members without it.

The group gets a climate entity, for example `climate.living_room`.

### Dial card for the group

```yaml
type: custom:fritz-thermostat-dial
entity: climate.living_room
```

The card reads the members of the group (attribute `entity_id` or `member_entities`) and finds
the schedule sensor of each member, as described [above](#how-the-card-finds-the-schedule). The
dial controls the group. The calendar button opens one plan for all members:

![Dialog of a group: one plan for both thermostats](../assets/guide/dial-group.png)

- The title is the `name` of the card or the name of the group. Below it the dialog lists the
  thermostats it applies to.
- **Save** writes the plan to all members with one call.
- **Comfort**, **eco** and **holiday temperature** and **Schedule active** go to all members.
- **Holidays** and **absence** apply to all members. **Remove** removes the period from every
  member that has a period with the same start.
- There is no room list and no *Also save for*: the dialog edits the group as one room.

On a phone the dialog fills the screen:

<img src="../assets/guide/dial-phone.png" alt="Dialog of a group on a phone in the dark theme" width="320">

### When the thermostats differ

The dialog shows the values of the first member. If the members differ in the plan, the schedule
switch, the comfort, eco or holiday temperature, a notice says in what:

![Notice: the thermostats differ in comfort temperature](../assets/guide/card-linked.png)

Holidays are shown for all members together; a period that not every member has names the members
that have it.

Any change in the dialog applies to all members. To align them, save the plan once, or enter the
temperature again.

Keep the plans of the members equal. Each thermostat switches by its own plan. With different plans
they switch at different times, and with *Mirror* the group would pass one thermostat's switch on
to the other.

### Choosing the schedule sensors yourself

If the card cannot find the sensor of a member, the button is disabled and the card shows
*No weekly schedule found for every thermostat of the group*. Then give all sensors as a list:

```yaml
type: custom:fritz-thermostat-dial
entity: climate.living_room
schedule_entity:
  - sensor.living_room_left_schedule
  - sensor.living_room_right_schedule
```

The visual editor allows several **Schedule sensors** for this.

### Linked thermostat card (without FRITZ!SmartHome)

Without FRITZ!SmartHome, the thermostat card can treat several rooms as one:

```yaml
type: custom:fritz-thermostat-card
title: Living room
linked: true
entities:
  - sensor.living_room_left_schedule
  - sensor.living_room_right_schedule
```

The card then works like the group dialog above: one plan, all changes go to all thermostats,
and a notice appears if they differ. With `linked: true` and only one room, the card works as
usual.

Holidays of linked rooms:

- The chip and the list show the holidays of **all** rooms. A period that not every room has names
  its rooms (*only …*). With different ends the chip shows the latest one.
- **Remove** affects only rooms with exactly that start and end.
- While one room is on holiday, **Away now until …** applies only to the others, so that the running
  holiday keeps its end. To extend it, end the absence and start a new one.
- A room that cannot be read is named as *Not available*; the card then does not claim that there is
  no holiday.
- The holiday temperature is required as long as one of the rooms has none.

## Troubleshooting

| Problem | Solution |
|---|---|
| The calendar button is disabled: *No weekly schedule found* | The card could not link the thermostat to a schedule sensor, or found several. Set `schedule_entity`. Check that the thermostat is a device of this integration. |
| The button of a group is disabled | At least one member has no schedule sensor, or a member is not a climate entity of FRITZ!SmartHome. Check the members of the group or set `schedule_entity` as a list. |
| *… is not a schedule sensor of this integration* under the card | An entry in `schedule_entity` is wrong. Use the **Schedule** sensor (`sensor.…_schedule`, German `sensor.…_zeitplan`). |
| The card says it needs FRITZ!SmartHome | The dial card only works with climate entities of FRITZ!SmartHome. Set up FRITZ!SmartHome or use `custom:fritz-thermostat-card`. |
| *Custom element doesn't exist: fritz-thermostat-dial* | Restart Home Assistant after installing or updating the integration. |
| After an update the phone app still shows the old card | Clear the frontend cache of the companion app (**Settings → Companion app → Troubleshooting → Reset frontend cache**, on iOS under **Debugging**) or close the app completely. In the browser, reload the page with Ctrl+Shift+R. |
| The holiday tab says *Not available* | The thermostat could not be read for more than 25 minutes. Check the connection of the Fritzbox and the thermostat. |
| *Save* fails with *not available (…)* | One of the thermostats of the card is no longer reported by the Fritzbox. The others were saved. |
| *Save* fails with *The FRITZ!Box rejected the user name or password* | Log in again in the integration. |
| *Save* fails with *Access denied … needs the right 'FRITZ!Box Einstellungen'* | Give the Fritzbox user of this integration the right **FRITZ!Box Einstellungen**. |
| The plan shown in the Fritzbox differs from Home Assistant | The thermostat is probably still in a Fritzbox group. Delete the group in the Fritzbox ([why](#fritzbox-groups)). |
| A thermostat appears twice under Devices | Expected: one device per integration, see [above](#every-thermostat-appears-twice). |
