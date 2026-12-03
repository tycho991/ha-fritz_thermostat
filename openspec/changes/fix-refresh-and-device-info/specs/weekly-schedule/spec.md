# Spec Delta

## MODIFIED Requirements

### Requirement: Zielauswahl der Aktionen
Beide Aktionen MUST Thermostate über Gerät, Bereich oder eine Entität der Integration als Ziel annehmen und auf die zugehörigen Heizkörperregler dieser Integration auflösen. Geräte anderer Integrationen im Ziel MUST sie übergehen. Ziele, die keinen solchen Regler ergeben, MUST zu einer Ablehnung führen.

#### Scenario: Ziel über Bereich
- **WHEN** die Aktion den Bereich `wohnung` mit zwei Heizkörperreglern als Ziel hat
- **THEN** wirkt sie auf beide Regler

#### Scenario: Ziel über bestehende Entität
- **WHEN** die Aktion `number.bad_komfort_temperatur` als Ziel hat
- **THEN** wirkt sie auf den Heizkörperregler, zu dem diese Entität gehört

#### Scenario: Kein passendes Ziel
- **WHEN** das Ziel kein Gerät dieser Integration enthält
- **THEN** wird die Aktion mit einer Meldung abgelehnt und nichts gesendet

#### Scenario: Fremdes Gerät mit ungewöhnlicher Kennung
- **WHEN** der Ziel-Bereich neben einem Heizkörperregler ein Gerät einer anderen Integration enthält, dessen Kennung aus drei Teilen besteht
- **THEN** wirkt die Aktion auf den Heizkörperregler
