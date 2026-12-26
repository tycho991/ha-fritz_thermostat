# Design

## Decisions

1. **Beide Kennungen vergleichen.** Alte Versionen bildeten die Gerätekennung aus `ain`, ersatzweise `UID`. Der Coordinator merkt sich beides je Gruppe.
2. **Regler abziehen:** Ein Gerät mit der AIN eines gemeldeten Reglers wird nie entfernt.
